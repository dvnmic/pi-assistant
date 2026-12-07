import pytest

from src import config


@pytest.fixture(autouse=True)
def _isolated_memo_file(tmp_path, monkeypatch):
    """Never read or write the real ~/.pi_home_memos.json from the tests."""
    monkeypatch.setattr(config, "MEMO_FILE", str(tmp_path / "memos.json"))
