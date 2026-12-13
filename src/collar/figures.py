"""Fixed group figure set comparing datasets on the same footing."""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .diagnose import canonical_table, strategy_summary

_HOUSE = {
    "figure.facecolor": "white",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "font.size": 9,
}
_PALETTE = ["#3b6ea5", "#b5533c", "#5b8c5a", "#8c6bb1", "#b58900", "#2a9d8f"]


def _fig_to_b64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _column(run, col: str, strategy: Optional[str] = None) -> pd.Series:
    st = run.strategies.get(strategy) if strategy else run.default_strategy()
    if st is None:
        return pd.Series(dtype=float)
    df = canonical_table(st)
    if df is None or col not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[col], errors="coerce").dropna()


def group_figures(runs: Sequence, out_dir=None, metric: str = "mean FD") -> Dict[str, str]:
    """Build the fixed cross-dataset group figure set.

    Parameters
    ----------
    runs : sequence of RabiesRun
        Two or more parsed runs to compare.
    out_dir : path, optional
        If given, each figure is also written there as PNG.
    metric : str
        Per-scan QC metric to compare across datasets (default mean FD).

    Returns
    -------
    dict mapping figure name to base64-encoded PNG.
    """
    runs = list(runs)
    figures: Dict[str, str] = {}

    with matplotlib.rc_context(_HOUSE):
        fig, ax = plt.subplots(figsize=(5.0, 3.2))
        data, labels = [], []
        for i, run in enumerate(runs):
            vals = _column(run, metric)
            if len(vals):
                data.append(vals.values)
                labels.append(run.name)
        if data:
            parts = ax.violinplot(data, showmedians=True)
            for i, body in enumerate(parts["bodies"]):
                body.set_facecolor(_PALETTE[i % len(_PALETTE)])
                body.set_alpha(0.7)
            ax.set_xticks(range(1, len(labels) + 1), labels, rotation=15, ha="right")
            ax.set_ylabel(metric)
            figures["metric_distribution_by_dataset"] = _fig_to_b64(fig)

        summaries = {run.name: strategy_summary(run) for run in runs}
        strategies = sorted({s for df in summaries.values() for s in df.get("strategy", [])})
        if strategies and all("pct_included" in df for df in summaries.values()):
            mat = np.full((len(summaries), len(strategies)), np.nan)
            for i, (name, df) in enumerate(summaries.items()):
                for j, strat in enumerate(strategies):
                    hit = df[df["strategy"] == strat]
                    if len(hit):
                        mat[i, j] = hit["pct_included"].iloc[0]
            fig, ax = plt.subplots(figsize=(max(6.5, 0.55 * len(strategies)),
                                            0.8 + 0.5 * len(summaries)))
            im = ax.imshow(mat, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
            ax.set_xticks(range(len(strategies)), strategies, rotation=35, ha="right")
            ax.set_yticks(range(len(summaries)), list(summaries))
            for i in range(mat.shape[0]):
                for j in range(mat.shape[1]):
                    if not np.isnan(mat[i, j]):
                        ax.text(j, i, f"{mat[i, j]:.0f}", ha="center", va="center", fontsize=7)
            fig.colorbar(im, ax=ax, label="scans passing group QC (%)")
            figures["retention_heatmap"] = _fig_to_b64(fig)

    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        for name, b64 in figures.items():
            (out / f"{name}.png").write_bytes(base64.b64decode(b64))
    return figures
