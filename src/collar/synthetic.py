"""Generate a tiny synthetic RABIES-shaped output tree for tests and docs."""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd


def make_synthetic_run(root: str | Path, n_scans: int = 8, strategies: List[str] = ("mot6_FD_standard", "mot6_FD_AROMA"), seed: int = 0) -> Path:
    """Write a minimal RABIES-shaped tree and return its root path.

    The tree mirrors the shared-layout Collar parses: per-strategy
    ``analysis_QC`` tables plus diagnosis figure placeholders, a
    ``preprocess_QC_report`` section, and one scan with native confound
    and FD series.
    """
    rng = np.random.default_rng(seed)
    root = Path(root)
    scans = [f"sub-{i:03d}_ses-1_task-rest_acq-EPI_bold" for i in range(1, n_scans + 1)]

    for strat in strategies:
        s_dir = root / "diagnosis" / strat
        (s_dir / "analysis_QC" / "analysis_QC" / "sample_distributions").mkdir(parents=True)
        (s_dir / "diagnosis_temporal").mkdir(parents=True)
        (s_dir / "diagnosis_spatial").mkdir(parents=True)
        (s_dir / "analysis_QC" / "analysis_QC" / "analysis_QC_scanlist.txt").write_text("\n".join(scans))
        base_fd = rng.uniform(0.01, 0.09, n_scans)
        if strat.endswith("AROMA"):
            tdof = rng.uniform(60, 140, n_scans)
        else:
            tdof = rng.uniform(200, 400, n_scans)
        df = pd.DataFrame({
            "scan ID": scans,
            "QC inclusion?": base_fd < 0.08,
            "Component variance": rng.uniform(5, 15, n_scans),
            "Dice overlap": rng.uniform(0.1, 0.4, n_scans),
            "DR confound corr.": rng.uniform(0.02, 0.3, n_scans),
            "$CR_{SD}$": rng.uniform(0.3, 0.9, n_scans),
            "mean FD": base_fd,
            "tDOF": tdof.astype(int),
        })
        df.to_csv(s_dir / "analysis_QC" / "analysis_QC" / "sample_distributions" / "DR0_outlier_detection.csv", index=False)
        for scan in scans:
            svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="40">'
                   f'<text x="4" y="24" font-size="10">{scan}</text></svg>')
            (s_dir / "diagnosis_temporal" / f"{scan}_temporal_diagnosis.svg").write_text(svg)
            (s_dir / "diagnosis_spatial" / f"{scan}_spatial_diagnosis.svg").write_text(svg)

    qc_dir = root / "preprocess_QC_report" / "temporal_features"
    qc_dir.mkdir(parents=True)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for scan in scans[:3]:
        fig, ax = plt.subplots(figsize=(2, 1))
        ax.plot(rng.standard_normal(50).cumsum(), lw=0.6)
        fig.savefig(qc_dir / f"{scan}_temporal_features.png", dpi=50)
        plt.close(fig)

    native = scans[0]
    conf = pd.DataFrame({
        "WM_signal": rng.standard_normal(300),
        "CSF_signal": rng.standard_normal(300),
        "mot6_x": rng.standard_normal(300) * 0.05,
    })
    conf.to_csv(root / f"{native}_combined_confounds.csv", index=False)
    pd.DataFrame({"Mean": np.abs(rng.standard_normal(300)) * 0.02}).to_csv(
        root / f"{native}_combined_FD_file.csv", index=False)
    return root
