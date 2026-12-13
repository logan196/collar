"""Collar: QC reports, confound diagnostics and group figures for RABIES outputs.

Collar reads the output tree of a RABIES (Rodent Automated Bold Improvement of
EPI Sequences) run and turns it into a reviewer-ready QC report, a cross-strategy
confound diagnostic, and a fixed group figure set. It never runs RABIES itself.
"""

__version__ = "0.1.0"

from .loader import RabiesRun, load
from .report import qc_report
from .diagnose import diagnose
from .figures import group_figures
from .known_issues import check_known_issues, Finding

__all__ = [
    "RabiesRun",
    "load",
    "qc_report",
    "diagnose",
    "group_figures",
    "check_known_issues",
    "Finding",
    "__version__",
]
