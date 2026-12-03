import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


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
    assert len(res.json()) == 4


def test_get_and_404(client):
    assert client.get("/api/avatars/rubber-duck").json()["name"] == "Rubber Duck"
    assert client.get("/api/avatars/missing").status_code == 404


def test_prompt_preview(client):
    prompt = client.get("/api/avatars/rubber-duck/prompt").json()["prompt"]
    assert prompt.startswith("# Avatar: 🦆 Rubber Duck")


def test_create(client):
    res = client.post("/api/avatars", json=NEW)
    assert res.status_code == 201
    body = res.json()
    assert body["slug"] == "performance-hawk"
    assert body["origin"] == "user"
    assert client.post("/api/avatars", json=NEW).status_code == 409


def test_create_cannot_forge_origin(client):
    assert client.post("/api/avatars", json={**NEW, "origin": "seed"}).status_code == 422


def test_create_validation(client):
    assert client.post("/api/avatars", json={**NEW, "cares_about": []}).status_code == 422


def test_patch(client):
    res = client.patch("/api/avatars/rubber-duck", json={"influence": "light"})
    assert res.status_code == 200
    assert res.json()["influence"] == "light"
    assert client.get("/api/avatars/rubber-duck").json()["influence"] == "light"
    assert client.patch("/api/avatars/missing", json={"name": "x"}).status_code == 404
    assert client.patch("/api/avatars/rubber-duck", json={"slug": "duck"}).status_code == 422
