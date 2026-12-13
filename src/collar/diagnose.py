"""Cross-strategy confound diagnostics.

RABIES runs the diagnosis stage once per confound-correction strategy, so a
shared output tree naturally carries the same scans under several strategies.
Collar puts those side by side: which strategy keeps the most scans, which
leaves the least confound correlation in the maps, and what each one costs in
temporal degrees of freedom.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

_HOUSE = {
    "figure.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 9,
}

_CANONICAL_PREFIXES = ("DR0", "seed_FC0", "DR1", "seed_FC1")


def canonical_table(strategy) -> Optional[pd.DataFrame]:
    """Pick the most informative per-scan QC table of a strategy."""
    for prefix in _CANONICAL_PREFIXES:
        if prefix in strategy.scan_tables:
            return strategy.scan_tables[prefix]
    if strategy.scan_tables:
        return next(iter(strategy.scan_tables.values()))
    return None


def _num(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[col], errors="coerce")


def strategy_summary(run) -> pd.DataFrame:
    """One row per confound strategy: retention, motion, confound control, cost."""
    rows: List[Dict] = []
    for name in run.strategy_names:
        st = run.strategies[name]
        df = canonical_table(st)
        row: Dict = {"strategy": name, "n_scans": len(st.scans)}
        if df is None or not len(df):
            rows.append(row)
            continue
        if "QC inclusion?" in df.columns:
            inc = df["QC inclusion?"].astype(str).str.lower().isin(("true", "1", "yes"))
            row["n_included"] = int(inc.sum())
            row["pct_included"] = round(100 * inc.mean(), 1)
        for col, out in (("mean FD", "mean_FD"), ("tDOF", "mean_tDOF"),
                         ("DR confound corr.", "mean_DR_confound_corr"),
                         ("$CR_{SD}$", "mean_CR_SD")):
            vals = _num(df, col).dropna()
            if len(vals):
                row[out] = round(float(vals.mean()), 4)
        rows.append(row)
    return pd.DataFrame(rows)


def per_scan_table(strategy) -> pd.DataFrame:
    """Merge a strategy's per-scan QC tables into one wide table."""
    frames: List[pd.DataFrame] = []
    for prefix, df in sorted(strategy.scan_tables.items()):
        keep = [c for c in df.columns if c == "scan ID" or not c.endswith("?")]
        sub = df[keep].copy()
        sub.columns = ["scan ID" if c == "scan ID" else (c if len(strategy.scan_tables) == 1 else f"{prefix}: {c}") for c in keep]
        flags = [c for c in df.columns if c.endswith("?")]
        for f in flags:
            sub[f"{prefix}: {f}"] = df[f]
        frames.append(sub)
    if not frames:
        return pd.DataFrame()
    out = frames[0]
    for f in frames[1:]:
        out = out.merge(f, on="scan ID", how="outer")
    return out.sort_values("scan ID").reset_index(drop=True)


def _fig_to_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def diagnose(run, out_dir=None) -> Dict:
    """Compare confound strategies and flag the tradeoffs.

    Parameters
    ----------
    run : RabiesRun
    out_dir : path, optional
        If given, writes ``strategy_summary.csv`` and the figure set there.

    Returns
    -------
    dict with keys ``summary`` (DataFrame), ``figures`` (dict of name to
    base64 PNG), and ``flags`` (list of str).
    """
    summary = strategy_summary(run)
    figures: Dict[str, str] = {}
    flags: List[str] = []

    with matplotlib.rc_context(_HOUSE):
        if "pct_included" in summary:
            fig, ax = plt.subplots(figsize=(6.5, 3.2))
            order = summary.sort_values("pct_included", ascending=False)
            ax.barh(order["strategy"], order["pct_included"], color="#3b6ea5")
            ax.set_xlabel("scans passing group QC (%)")
            ax.set_xlim(0, 100)
            ax.invert_yaxis()
            figures["retention_by_strategy"] = _fig_to_b64(fig)

        if {"mean_FD", "mean_tDOF"} <= set(summary.columns):
            fig, ax = plt.subplots(figsize=(4.2, 3.6))
            ax.scatter(summary["mean_tDOF"], summary["mean_FD"], s=40, color="#b5533c")
            for _, r in summary.iterrows():
                ax.annotate(r["strategy"], (r["mean_tDOF"], r["mean_FD"]),
                            textcoords="offset points", xytext=(4, 4), fontsize=7)
            ax.set_xlabel("mean temporal degrees of freedom")
            ax.set_ylabel("mean FD (mm)")
            figures["motion_vs_tdof"] = _fig_to_b64(fig)

        if "mean_DR_confound_corr" in summary:
            fig, ax = plt.subplots(figsize=(6.5, 3.0))
            order = summary.sort_values("mean_DR_confound_corr")
            ax.barh(order["strategy"], order["mean_DR_confound_corr"], color="#5b8c5a")
            ax.set_xlabel("mean dual-regression confound correlation")
            ax.invert_yaxis()
            figures["confound_corr_by_strategy"] = _fig_to_b64(fig)

    if "mean_DR_confound_corr" in summary and len(summary):
        worst = summary.loc[summary["mean_DR_confound_corr"].idxmax()]
        best = summary.loc[summary["mean_DR_confound_corr"].idxmin()]
        flags.append(
            f"Highest residual confound correlation: {worst['strategy']} "
            f"({worst['mean_DR_confound_corr']:.3f}); lowest: {best['strategy']} "
            f"({best['mean_DR_confound_corr']:.3f}).")
    if "pct_included" in summary and len(summary):
        for _, r in summary.iterrows():
            if r["pct_included"] < 50:
                flags.append(f"Strategy {r['strategy']} excludes over half the sample "
                             f"({100 - r['pct_included']:.0f}% of scans).")
    if "mean_tDOF" in summary and len(summary):
        low = summary[summary["mean_tDOF"] < 100]
        for _, r in low.iterrows():
            flags.append(f"Strategy {r['strategy']} leaves only {r['mean_tDOF']:.0f} "
                         "mean temporal degrees of freedom.")

    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        summary.to_csv(out / "strategy_summary.csv", index=False)
        for name, b64 in figures.items():
            (out / f"{name}.png").write_bytes(base64.b64decode(b64))

    return {"summary": summary, "figures": figures, "flags": flags}
