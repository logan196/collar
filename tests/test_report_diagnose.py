import pandas as pd

from collar import check_known_issues, diagnose, load, qc_report


def test_diagnose_summary(synthetic_run_dir):
    run = load(synthetic_run_dir)
    result = diagnose(run)
    summary = result["summary"]
    assert set(summary["strategy"]) == {"mot6_FD_AROMA", "mot6_FD_standard"}
    assert "pct_included" in summary.columns
    assert result["figures"]


def test_known_issues_runs(synthetic_run_dir):
    run = load(synthetic_run_dir)
    findings = check_known_issues(run)
    assert isinstance(findings, list)


def test_report_written(synthetic_run_dir, tmp_path):
    run = load(synthetic_run_dir)
    out = qc_report(run, out=tmp_path / "report.html", max_scans=2)
    text = out.read_text()
    assert "Collar QC report: synthetic_dataset" in text
    assert "mot6_FD_standard" in text
    assert "data:image/png;base64" in text


def test_group_figures(synthetic_run_dir, tmp_path):
    from collar import group_figures
    from collar.synthetic import make_synthetic_run
    run_a = load(synthetic_run_dir)
    run_b = load(make_synthetic_run(tmp_path / "second_dataset", seed=3))
    figs = group_figures([run_a, run_b], out_dir=tmp_path / "group")
    assert "metric_distribution_by_dataset" in figs
    assert (tmp_path / "group" / "metric_distribution_by_dataset.png").exists()


def test_cli_report(synthetic_run_dir, tmp_path):
    from collar.cli import main
    out = tmp_path / "cli_report.html"
    rc = main(["report", str(synthetic_run_dir), "-o", str(out)])
    assert rc == 0 and out.exists()
