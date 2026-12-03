import pytest


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Every test gets its own fresh (auto-seeded) DB file."""
    path = tmp_path / "avatars.db"
    monkeypatch.setenv("AVATARS_DB", str(path))
    monkeypatch.setenv("AVATARS_DECIDER_URL", "")  # never reach a local Kev server from unit tests
    monkeypatch.setenv("AVATARS_GUARDRAILS", "off")  # never call Claude from unit tests
    monkeypatch.setenv("AVATARS_USER", "checker")  # the agent's user; a developer's .env never leaks in
    return path
