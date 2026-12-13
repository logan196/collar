from collar import load


def test_load_strategies(synthetic_run_dir):
    run = load(synthetic_run_dir)
    assert run.strategy_names == ["mot6_FD_AROMA", "mot6_FD_standard"]
    assert run.name == "synthetic_dataset"


def test_default_strategy_prefers_standard(synthetic_run_dir):
    run = load(synthetic_run_dir)
    assert run.default_strategy().name == "mot6_FD_standard"


def test_scan_tables_parsed(synthetic_run_dir):
    run = load(synthetic_run_dir)
    st = run.default_strategy()
    assert "DR0" in st.scan_tables
    df = st.scan_tables["DR0"]
    assert len(df) == 8
    assert "mean FD" in df.columns


def test_preprocess_qc_and_series(synthetic_run_dir):
    run = load(synthetic_run_dir)
    assert "temporal_features" in run.preprocess_qc
    assert len(run.series) == 1
    series = next(iter(run.series.values()))
    assert series.confounds is not None and len(series.confounds) == 300
    assert series.fd is not None


def test_missing_dir_raises(tmp_path):
    import pytest
    with pytest.raises(NotADirectoryError):
        load(tmp_path / "nope")
