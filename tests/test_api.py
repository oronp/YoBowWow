import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


ALICE = {"X-Avatar-User": "alice"}
BOB = {"X-Avatar-User": "bob"}

NEW = {
    "name": "Performance Hawk",
    "when_to_use": "Latency questions.",
    "stance": "Measure first.",
    "voice": "Numbers.",
    "cares_about": ["p99"],
}


def test_list(client):
    res = client.get("/api/avatars")
    assert res.status_code == 200
    assert len(res.json()) == 5


def test_get_and_404(client):
    assert client.get("/api/avatars/boris").json()["name"] == "Boris"
    assert client.get("/api/avatars/missing").status_code == 404


def test_prompt_preview(client):
    prompt = client.get("/api/avatars/boris/prompt").json()["prompt"]
    assert prompt.startswith("# Avatar: 🔨 Boris")


def test_create(client):
    res = client.post("/api/avatars", json=NEW, headers=ALICE)
    assert res.status_code == 201
    body = res.json()
    assert body["slug"] == "performance-hawk"
    assert body["origin"] == "user" and body["owner"] == "alice"
    assert client.post("/api/avatars", json=NEW, headers=ALICE).status_code == 409


def test_create_cannot_forge_origin_or_owner(client):
    assert client.post("/api/avatars", json={**NEW, "origin": "seed"}, headers=ALICE).status_code == 422
    assert client.post("/api/avatars", json={**NEW, "owner": "bob"}, headers=ALICE).status_code == 422


def test_create_validation(client):
    assert client.post("/api/avatars", json={**NEW, "cares_about": []}, headers=ALICE).status_code == 422


def test_patch(client):
    res = client.patch("/api/avatars/boris", json={"influence": "light"}, headers=ALICE)
    assert res.status_code == 200
    assert res.json()["influence"] == "light"
    assert client.get("/api/avatars/boris").json()["influence"] == "light"
    assert client.patch("/api/avatars/missing", json={"name": "x"}, headers=ALICE).status_code == 404
    assert client.patch("/api/avatars/boris", json={"slug": "duck"}, headers=ALICE).status_code == 422


# --- pretend users ---


def test_writes_need_a_user(client):
    assert client.post("/api/avatars", json=NEW).status_code == 401
    assert client.patch("/api/avatars/boris", json={"influence": "light"}).status_code == 401
    assert client.get("/api/avatars", headers={"X-Avatar-User": "Not A Name"}).status_code == 422


def test_each_user_sees_starters_plus_their_own(client):
    client.post("/api/avatars", json=NEW, headers=ALICE)
    alice = [a["slug"] for a in client.get("/api/avatars", headers=ALICE).json()]
    bob = [a["slug"] for a in client.get("/api/avatars", headers=BOB).json()]
    assert "performance-hawk" in alice and len(alice) == 6
    assert "performance-hawk" not in bob and len(bob) == 5
    assert len(client.get("/api/avatars").json()) == 5  # nobody signed in: starters only


def test_another_users_avatar_looks_missing(client):
    client.post("/api/avatars", json=NEW, headers=ALICE)
    assert client.get("/api/avatars/performance-hawk", headers=BOB).status_code == 404
    assert client.get("/api/avatars/performance-hawk/prompt", headers=BOB).status_code == 404
    assert client.patch("/api/avatars/performance-hawk", json={"influence": "full"}, headers=BOB).status_code == 404
    assert client.get("/api/avatars/performance-hawk", headers=ALICE).json()["influence"] == "balanced"


def test_starters_are_shared_and_editable_by_anyone(client):
    client.patch("/api/avatars/boris", json={"voice": "Bob's voice."}, headers=BOB)
    assert client.get("/api/avatars/boris", headers=ALICE).json()["voice"] == "Bob's voice."


def test_sign_up_is_idempotent_and_listed(client):
    assert client.get("/api/users").json() == []
    first = client.post("/api/users", json={"username": "alice"})
    assert first.status_code == 200 and first.json()["username"] == "alice"
    assert client.post("/api/users", json={"username": "alice"}).json() == first.json()
    assert [u["username"] for u in client.get("/api/users").json()] == ["alice"]
    assert client.post("/api/users", json={"username": "Alice Smith"}).status_code == 422


def test_agent_user_is_reported(client, monkeypatch):
    assert client.get("/api/agent").json() == {"user": "tester", "error": None}
    monkeypatch.setenv("AVATARS_USER", "Bad Name")
    body = client.get("/api/agent").json()
    assert body["user"] is None and "AVATARS_USER" in body["error"]


# --- archiving and deleting ---


def test_archive_restore_and_delete(client):
    client.post("/api/avatars", json=NEW, headers=ALICE)
    archived = client.post("/api/avatars/performance-hawk/archive", headers=ALICE)
    assert archived.status_code == 200 and archived.json()["archived_at"] is not None
    assert "performance-hawk" not in [a["slug"] for a in client.get("/api/avatars", headers=ALICE).json()]
    assert [a["slug"] for a in client.get("/api/avatars?archived=true", headers=ALICE).json()] == ["performance-hawk"]
    assert client.get("/api/avatars/performance-hawk", headers=ALICE).json()["archived_at"] is not None

    restored = client.post("/api/avatars/performance-hawk/restore", headers=ALICE)
    assert restored.status_code == 200 and restored.json()["archived_at"] is None
    assert client.delete("/api/avatars/performance-hawk", headers=ALICE).status_code == 409  # still active

    client.post("/api/avatars/performance-hawk/archive", headers=ALICE)
    assert client.delete("/api/avatars/performance-hawk", headers=ALICE).status_code == 204
    assert client.get("/api/avatars/performance-hawk", headers=ALICE).status_code == 404


def test_archived_avatars_cant_be_edited(client):
    client.post("/api/avatars", json=NEW, headers=ALICE)
    client.post("/api/avatars/performance-hawk/archive", headers=ALICE)
    res = client.patch("/api/avatars/performance-hawk", json={"influence": "full"}, headers=ALICE)
    assert res.status_code == 409 and "Restore" in res.json()["detail"]


def test_starters_cant_be_archived_or_deleted(client):
    assert client.post("/api/avatars/boris/archive", headers=ALICE).status_code == 403
    assert client.post("/api/avatars/boris/restore", headers=ALICE).status_code == 403
    assert client.delete("/api/avatars/boris", headers=ALICE).status_code == 403
    assert client.get("/api/avatars/boris").json()["archived_at"] is None


def test_archive_needs_the_owner(client):
    client.post("/api/avatars", json=NEW, headers=ALICE)
    assert client.post("/api/avatars/performance-hawk/archive").status_code == 401
    assert client.delete("/api/avatars/performance-hawk").status_code == 401
    assert client.post("/api/avatars/performance-hawk/archive", headers=BOB).status_code == 404
    client.post("/api/avatars/performance-hawk/archive", headers=ALICE)
    assert client.post("/api/avatars/performance-hawk/restore", headers=BOB).status_code == 404
    assert client.delete("/api/avatars/performance-hawk", headers=BOB).status_code == 404
    assert client.delete("/api/avatars/missing", headers=ALICE).status_code == 404


# --- routing for the prompt hook ---


def test_resolve_needs_a_user(client):
    assert client.post("/api/resolve", json={"message": "hi"}).status_code == 401


def test_resolve_pinned_message_needs_no_router(client):
    res = client.post("/api/resolve", json={"message": "As Boris: add a button", "session_id": "s1"}, headers=ALICE)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "use" and body["slug"] == "boris"
    assert body["context"].startswith('<avatar slug="boris"')


def test_resolve_without_a_router_is_503(client):
    res = client.post("/api/resolve", json={"message": "add a button", "session_id": "s1"}, headers=ALICE)
    assert res.status_code == 503 and "not configured" in res.json()["detail"]


def test_resolve_rejects_an_empty_message(client):
    assert client.post("/api/resolve", json={"message": ""}, headers=ALICE).status_code == 422


def test_memories_list_forget_and_prompt(client):
    from avatar_store import repo

    memory = repo.add_memory("boris", "alice", "Skip the closing summary.")
    listed = client.get("/api/avatars/boris/memories", headers=ALICE).json()
    assert [m["note"] for m in listed] == ["Skip the closing summary."]
    assert client.get("/api/avatars/boris/memories", headers=BOB).json() == []
    assert client.get("/api/avatars/missing/memories", headers=ALICE).status_code == 404
    assert "Skip the closing summary." in client.get("/api/avatars/boris/prompt", headers=ALICE).json()["prompt"]
    assert client.delete(f"/api/avatars/boris/memories/{memory.id}", headers=BOB).status_code == 404
    assert client.delete(f"/api/avatars/explainer/memories/{memory.id}", headers=ALICE).status_code == 404
    assert client.delete(f"/api/avatars/boris/memories/{memory.id}", headers=ALICE).status_code == 204
    assert client.get("/api/avatars/boris/memories", headers=ALICE).json() == []
