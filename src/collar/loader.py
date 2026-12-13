"""Parse a RABIES output tree into a RabiesRun.

Two layouts are understood:

1. A dataset root produced or shared per dataset, containing
   ``diagnosis/<strategy>/`` folders (each with ``analysis_QC`` tables and
   ``diagnosis_spatial`` / ``diagnosis_temporal`` figure folders) and an
   optional ``preprocess_QC_report/`` folder with the preprocessing QC images.

2. A native RABIES output directory (what ``rabies preprocess/diagnose``
   writes locally), where per-scan confound tables (``*_combined_confounds.csv``),
   FD traces (``*_combined_FD_file.csv``) and preprocessed BOLD images are
   found anywhere in the tree.

Anything missing is simply absent from the parsed result; Collar degrades
to whatever the tree actually contains.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

# Prefixes of the analysis_QC sample-distribution tables RABIES writes per
# analysis target (dual regression maps, seed-based FC maps).
_TABLE_RE = re.compile(r"(?P<prefix>.+)_outlier_detection\.csv$")

CONFOUND_SUFFIX = "_combined_confounds.csv"
FD_SUFFIX = "_combined_FD_file.csv"


@dataclass
class Strategy:
    """One confound-correction strategy worth of diagnosis outputs."""

    name: str
    path: Path
    scan_tables: Dict[str, pd.DataFrame] = field(default_factory=dict)
    qc_stat_tables: Dict[str, pd.DataFrame] = field(default_factory=dict)
    temporal_figures: Dict[str, Path] = field(default_factory=dict)
    spatial_figures: Dict[str, Path] = field(default_factory=dict)
    scanlist: List[str] = field(default_factory=list)

    @property
    def scans(self) -> List[str]:
        if self.scanlist:
            return list(self.scanlist)
        seen: List[str] = []
        for df in self.scan_tables.values():
            for s in df["scan ID"]:
                if s not in seen:
                    seen.append(s)
        return sorted(seen)


@dataclass
class ScanSeries:
    """Per-scan numeric series from a native RABIES run."""

    scan_id: str
    confounds: Optional[pd.DataFrame] = None
    fd: Optional[pd.DataFrame] = None
    bold_nii: Optional[Path] = None
    bold_shape: Optional[tuple] = None
    bold_tr: Optional[float] = None


@dataclass
class RabiesRun:
    """A parsed RABIES output tree for one dataset."""

    root: Path
    name: str
    strategies: Dict[str, Strategy] = field(default_factory=dict)
    preprocess_qc: Dict[str, List[Path]] = field(default_factory=dict)
    series: Dict[str, ScanSeries] = field(default_factory=dict)

    @property
    def strategy_names(self) -> List[str]:
        return sorted(self.strategies)

    def default_strategy(self) -> Optional[Strategy]:
        if "mot6_FD_standard" in self.strategies:
            return self.strategies["mot6_FD_standard"]
        if self.strategies:
            return self.strategies[self.strategy_names[0]]
        return None

    @property
    def scans(self) -> List[str]:
        s = self.default_strategy()
        if s is not None:
            return s.scans
        return sorted(self.series)


def _read_csv(path: Path) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_csv(path)
    except Exception:
        return None
    if "scan ID" in df.columns:
        df["scan ID"] = df["scan ID"].astype(str)
    return df


def _scan_stem(name: str) -> str:
    for suffix in ("_bold_spatial_diagnosis.svg", "_bold_temporal_diagnosis.svg"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    stem = re.sub(r"\.(svg|png)$", "", name)
    return stem[:-5] if stem.endswith("_bold") else stem


def _parse_strategy(path: Path) -> Strategy:
    st = Strategy(name=path.name, path=path)
    for csv_path in sorted(path.rglob("*_outlier_detection.csv")):
        m = _TABLE_RE.match(csv_path.name)
        df = _read_csv(csv_path)
        if m and df is not None:
            st.scan_tables[m.group("prefix")] = df
    for csv_path in sorted(path.rglob("*_QC_stats.csv")):
        df = _read_csv(csv_path)
        if df is not None:
            key = f"{csv_path.parent.name}/{csv_path.stem}"
            st.qc_stat_tables[key] = df
    for folder, target in (("diagnosis_temporal", st.temporal_figures), ("diagnosis_spatial", st.spatial_figures)):
        d = path / folder
        if d.is_dir():
            for fig in sorted(d.glob("*.svg")):
                target[_scan_stem(fig.name)] = fig
    scanlist = list(path.rglob("*_scanlist.txt"))
    if scanlist:
        try:
            st.scanlist = [ln.strip() for ln in scanlist[0].read_text().splitlines() if ln.strip()]
        except Exception:
            pass
    return st


def load(run_dir: os.PathLike | str) -> RabiesRun:
    """Parse a RABIES output directory into a RabiesRun.

    Parameters
    ----------
    run_dir : path
        Dataset root (see module docstring for the two supported layouts).

    Returns
    -------
    RabiesRun
    """
    root = Path(run_dir).expanduser().resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"RABIES output directory not found: {root}")
    run = RabiesRun(root=root, name=root.name)

    diag_root = root / "diagnosis"
    if diag_root.is_dir():
        candidates = [p for p in sorted(diag_root.iterdir()) if p.is_dir()]
    else:
        candidates = [root]
    for cand in candidates:
        looks_like_strategy = (
            (cand / "analysis_QC").is_dir()
            or (cand / "diagnosis_temporal").is_dir()
            or (cand / "diagnosis_spatial").is_dir()
        )
        if looks_like_strategy:
            st = _parse_strategy(cand)
            run.strategies[st.name] = st

    qc_root = root / "preprocess_QC_report"
    if qc_root.is_dir():
        for section in sorted(p for p in qc_root.iterdir() if p.is_dir()):
            figs = sorted(section.glob("*.png")) + sorted(section.glob("*.svg"))
            if figs:
                run.preprocess_qc[section.name] = figs

    for csv_path in sorted(root.rglob(f"*{CONFOUND_SUFFIX}")):
        scan_id = csv_path.name[: -len(CONFOUND_SUFFIX)]
        series = run.series.setdefault(scan_id, ScanSeries(scan_id=scan_id))
        series.confounds = _read_csv(csv_path)
    for csv_path in sorted(root.rglob(f"*{FD_SUFFIX}")):
        scan_id = csv_path.name[: -len(FD_SUFFIX)]
        series = run.series.setdefault(scan_id, ScanSeries(scan_id=scan_id))
        series.fd = _read_csv(csv_path)
    for nii_path in sorted(root.rglob("*_bold_combined.nii.gz")):
        scan_id = nii_path.name[: -len("_bold_combined.nii.gz")]
        if not scan_id.endswith("_bold"):
            scan_id += "_bold"
        series = run.series.setdefault(scan_id, ScanSeries(scan_id=scan_id))
        series.bold_nii = nii_path
        try:
            import nibabel as nib

            img = nib.load(str(nii_path))
            series.bold_shape = tuple(img.shape)
            zooms = img.header.get_zooms()
            if len(zooms) >= 4:
                series.bold_tr = float(zooms[3])
        except Exception:
            pass
    return run
