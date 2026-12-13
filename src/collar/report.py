"""Self-contained HTML QC report for one RABIES dataset."""

from __future__ import annotations

import base64
import datetime as _dt
import io
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import __version__
from .diagnose import canonical_table, diagnose, per_scan_table
from .known_issues import check_known_issues

_HOUSE = {
    "figure.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 9,
}

_TEMPLATE_DIR = Path(__file__).parent / "templates"


def _fig_to_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _embed_file(path: Path, max_bytes: int = 1_500_000) -> Optional[str]:
    """Base64-embed an image file as a data URI, if it is small enough."""
    try:
        blob = path.read_bytes()
    except OSError:
        return None
    if len(blob) > max_bytes:
        return None
    mime = "image/svg+xml" if path.suffix == ".svg" else "image/png"
    return f"data:{mime};base64," + base64.b64encode(blob).decode("ascii")


def _motion_panels(run) -> Dict[str, str]:
    """Motion / QC distributions for the report."""
    panels: Dict[str, str] = {}
    st = run.default_strategy()
    df = canonical_table(st) if st else None
    with matplotlib.rc_context(_HOUSE):
        if df is not None and "mean FD" in df.columns:
            vals = pd.to_numeric(df["mean FD"], errors="coerce").dropna()
            if len(vals):
                fig, ax = plt.subplots(figsize=(4.4, 2.8))
                ax.hist(vals, bins=min(20, max(5, len(vals) // 2)), color="#3b6ea5", edgecolor="white")
                ax.axvline(vals.median(), color="#b5533c", linestyle="--", label=f"median {vals.median():.3f} mm")
                ax.set_xlabel("mean FD (mm)")
                ax.set_ylabel("scans")
                ax.legend(frameon=False, fontsize=8)
                panels["fd_histogram"] = _fig_to_b64(fig)
        for scan_id, series in list(run.series.items())[:4]:
            if series.fd is None:
                continue
            fd = series.fd.select_dtypes("number").iloc[:, 0]
            fig, ax = plt.subplots(figsize=(5.0, 2.0))
            ax.plot(fd.values, lw=0.7, color="#3b6ea5")
            ax.set_xlabel("volume")
            ax.set_ylabel("FD (mm)")
            ax.set_title(scan_id, fontsize=8)
            panels[f"fd_trace::{scan_id}"] = _fig_to_b64(fig)
    return panels


def _scan_gallery(run, max_scans: int) -> List[Dict[str, str]]:
    """Per-scan figure cards: temporal/spatial diagnosis plus registration QC."""
    cards: List[Dict[str, str]] = []
    st = run.default_strategy()
    scans = run.scans[:max_scans]
    png_by_stem: Dict[str, Dict[str, Path]] = {}
    for section, figs in run.preprocess_qc.items():
        for f in figs:
            stem = f.name.rsplit("_", 1)[0]
            png_by_stem.setdefault(stem, {})[section] = f
    for scan in scans:
        card: Dict[str, str] = {"scan": scan}
        bare = scan[:-5] if scan.endswith("_bold") else scan
        for label, key in (("temporal", "temporal_figures"), ("spatial", "spatial_figures")):
            fig = None
            if st is not None:
                fig = getattr(st, key).get(scan) or getattr(st, key).get(bare)
            if fig is None:
                for other in run.strategies.values():
                    fig = getattr(other, key).get(scan) or getattr(other, key).get(bare)
                    if fig is not None:
                        break
            if fig is not None:
                uri = _embed_file(fig)
                if uri:
                    card[label] = uri
        for section, path in png_by_stem.get(scan, {}).items():
            if section in ("temporal_features", "EPI2Anat"):
                uri = _embed_file(path)
                if uri:
                    card[section] = uri
        cards.append(card)
    return cards


def _table_html(df: pd.DataFrame, max_rows: int = 400) -> str:
    if df is None or not len(df):
        return "<p class='muted'>No per-scan QC table available.</p>"
    return df.head(max_rows).to_html(index=False, classes="qc-table", border=0, escape=True)


def qc_report(run, out: str = "report.html", max_scans: int = 6) -> Path:
    """Render the reviewer-ready HTML QC report for a parsed run.

    Parameters
    ----------
    run : RabiesRun
    out : path
        Destination HTML file (self-contained, images embedded).
    max_scans : int
        How many per-scan figure cards to embed.

    Returns
    -------
    Path to the written report.
    """
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=select_autoescape(("html", "j2")),
    )
    template = env.get_template("report.html.j2")

    findings = check_known_issues(run)
    diag = diagnose(run)
    st = run.default_strategy()
    scan_df = per_scan_table(st) if st is not None else pd.DataFrame()

    context = {
        "name": run.name,
        "root": str(run.root),
        "version": __version__,
        "generated": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "n_scans": len(run.scans),
        "strategies": run.strategy_names,
        "default_strategy": st.name if st else None,
        "findings": findings,
        "diag_flags": diag["flags"],
        "diag_summary_html": _table_html(diag["summary"]),
        "diag_figures": diag["figures"],
        "motion_panels": _motion_panels(run),
        "scan_table_html": _table_html(scan_df),
        "cards": _scan_gallery(run, max_scans),
        "has_series": bool(run.series),
    }
    html_text = template.render(**context)
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_text)
    return out_path
