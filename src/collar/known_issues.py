"""Data-quality and known-failure-mode checks for parsed RABIES outputs.

These checks encode the failure modes that matter when a reviewer asks
"was the preprocessing sound?": scans with nothing usable left after
censoring, strategies that throw away half the sample, confound correction
that leaves motion correlated with the maps, and runs too clean to trust
(no motion at all in awake animals usually means something broke upstream).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import pandas as pd


@dataclass
class Finding:
    severity: str  # "info", "warning", "critical"
    code: str
    message: str


def _numeric(df: pd.DataFrame, col: str) -> pd.Series:
    if col not in df.columns:
        return pd.Series(dtype=float)
    return pd.to_numeric(df[col], errors="coerce").dropna()


def check_known_issues(run) -> List[Finding]:
    """Run structural and data-quality checks over a parsed RabiesRun."""
    findings: List[Finding] = []

    if not run.strategies and not run.series:
        findings.append(
            Finding("critical", "empty-tree", f"No RABIES diagnosis or preprocessing outputs found under {run.root}."))
        return findings

    if len(run.strategies) == 1:
        findings.append(Finding(
            "info", "single-strategy",
            "Only one confound strategy is present; cross-strategy confound diagnostics "
            "need at least two strategies (rerun the RABIES diagnosis stage with more "
            "--conf_list options to compare)."))

    if not run.preprocess_qc:
        findings.append(Finding(
            "info", "no-preprocess-qc",
            "No preprocess_QC_report folder found; registration and inhomogeneity "
            "checks cannot be shown."))

    st = run.default_strategy()
    if st is None or not st.scan_tables:
        if run.series:
            findings.append(Finding("info", "series-only",
                                    "Only per-scan confound series found; group QC tables are absent."))
        return findings

    canonical = None
    for prefix in ("DR0", "seed_FC0"):
        if prefix in st.scan_tables:
            canonical = st.scan_tables[prefix]
            break
    if canonical is None:
        canonical = next(iter(st.scan_tables.values()))

    if "QC inclusion?" in canonical.columns:
        inc = canonical["QC inclusion?"].astype(str).str.lower().isin(("true", "1", "yes"))
        frac = inc.mean() if len(inc) else 0.0
        if frac < 0.5:
            findings.append(Finding(
                "critical", "majority-excluded",
                f"Strategy '{st.name}' excludes {100 * (1 - frac):.0f}% of scans from group "
                "analysis QC. Check whether the QC thresholds or the confound strategy "
                "are too aggressive for this dataset."))
        elif frac < 0.8:
            findings.append(Finding(
                "warning", "many-excluded",
                f"Strategy '{st.name}' excludes {100 * (1 - frac):.0f}% of scans at group QC."))

    fd = _numeric(canonical, "mean FD")
    if len(fd):
        if fd.median() > 0.1:
            findings.append(Finding(
                "warning", "high-motion",
                f"Median mean FD is {fd.median():.3f} mm; this dataset is motion-heavy "
                "and reviewers will expect explicit motion control."))
        if fd.median() < 0.002:
            findings.append(Finding(
                "info", "suspiciously-still",
                f"Median mean FD is {fd.median():.4f} mm; near-zero motion is unusual in "
                "rodent scans and can indicate a problem in the motion estimates."))

    tdof = _numeric(canonical, "tDOF")
    if len(tdof) and tdof.median() < 100:
        findings.append(Finding(
            "warning", "low-tdof",
            f"Median temporal degrees of freedom is {tdof.median():.0f}; aggressive "
            "censoring/regression may have removed too much signal."))

    conf = _numeric(canonical, "DR confound corr.")
    if len(conf) and conf.median() > 0.2:
        findings.append(Finding(
            "warning", "residual-confound-corr",
            f"Median dual-regression confound correlation is {conf.median():.2f}; "
            "network maps still carry confound-related variance under the default strategy."))

    return findings
