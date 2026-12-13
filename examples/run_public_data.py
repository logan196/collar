"""Regenerate the Collar demonstration from public RABIES outputs.

Data source: Desrosiers-Gregoire et al. 2024 (Nat Commun 15:6708,
doi:10.1038/s41467-024-50826-8), supplementary outputs on OSF (osf.io/gt7ex).

  diagnosis_outputs.zip  -> per-strategy RABIES diagnosis outputs per protocol
  preprocessing quality control.zip -> preprocessing QC figures per protocol

Layout expected (see README of the OSF project):

    runs/<protocol>/diagnosis/<strategy>/{analysis_QC,diagnosis_spatial,diagnosis_temporal}
    runs/<protocol>/preprocess_QC_report/{...}.png

Usage:  python examples/run_public_data.py runs/ -o output/
"""

import argparse
from pathlib import Path

import collar

PROTOCOLS = ["47_RT_iso_f", "94_Cryo_mediso_v", "7_Cryo_aw_f"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runs_dir", help="folder with one subdirectory per protocol")
    p.add_argument("-o", "--out", default="output")
    args = p.parse_args()
    out = Path(args.out)
    runs = []
    for name in PROTOCOLS:
        run = collar.load(Path(args.runs_dir) / name)
        runs.append(run)
        collar.qc_report(run, out=out / name / "collar_report.html")
        collar.diagnose(run, out_dir=out / name / "diagnostics")
    collar.group_figures(runs, out_dir=out / "group_figures")
    print(f"Wrote reports, diagnostics and group figures under {out}/")


if __name__ == "__main__":
    main()
