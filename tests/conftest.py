import pytest

from collar.synthetic import make_synthetic_run


@pytest.fixture()
def synthetic_run_dir(tmp_path):
    return make_synthetic_run(tmp_path / "synthetic_dataset")
