import pytest


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Every test gets its own fresh (auto-seeded) DB file."""
    path = tmp_path / "avatars.db"
    monkeypatch.setenv("AVATARS_DB", str(path))
    return path
