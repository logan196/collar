"""Command line interface: collar report / diagnose / compare."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .diagnose import diagnose
from .figures import group_figures
from .loader import load
from .report import qc_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="collar",
        description="Reviewer-ready QC for RABIES rodent fMRI preprocessing outputs.")
    parser.add_argument("--version", action="version", version=f"collar-qc {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_report = sub.add_parser("report", help="Render the HTML QC report for one dataset.")
    p_report.add_argument("run_dir", help="RABIES output directory for one dataset")
    p_report.add_argument("-o", "--out", default="collar_report.html", help="output HTML file")
    p_report.add_argument("--max-scans", type=int, default=6, help="per-scan figure cards to embed")

    p_diag = sub.add_parser("diagnose", help="Cross-strategy confound diagnostics for one dataset.")
    p_diag.add_argument("run_dir", help="RABIES output directory for one dataset")
    p_diag.add_argument("-o", "--out", default="collar_diagnostics", help="output directory")

    p_cmp = sub.add_parser("compare", help="Group figure set comparing two or more datasets.")
    p_cmp.add_argument("run_dirs", nargs="+", help="RABIES output directories to compare")
    p_cmp.add_argument("-o", "--out", default="collar_group_figures", help="output directory")

    args = parser.parse_args(argv)

    if args.command == "report":
        run = load(args.run_dir)
        out = qc_report(run, out=args.out, max_scans=args.max_scans)
        print(f"QC report written to {out}")
    elif args.command == "diagnose":
        run = load(args.run_dir)
        result = diagnose(run, out_dir=args.out)
        for flag in result["flags"]:
            print(f"- {flag}")
        print(f"Diagnostics written to {args.out}")
    elif args.command == "compare":
        runs = [load(d) for d in args.run_dirs]
        figures = group_figures(runs, out_dir=args.out)
        print(f"Wrote {len(figures)} group figures to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
