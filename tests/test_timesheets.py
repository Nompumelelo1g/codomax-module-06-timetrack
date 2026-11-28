import pytest
from types import SimpleNamespace

from app import create_app
from app.database import entries_by_user
import importlib

auth_module = importlib.import_module("app.auth")

@pytest.fixture
def client(monkeypatch):
    app = create_app()
    app.config["TESTING"] = True

    entries_by_user.clear()

    monkeypatch.setattr(
        auth_module.jwks_client,
        "get_signing_key_from_jwt",
        lambda token: SimpleNamespace(key="test-key")
    )

    monkeypatch.setattr(
        auth_module.jwt,
        "decode",
        lambda *args, **kwargs: {
            "token_use": "access",
            "client_id": auth_module.CLIENT_ID,
            "sub": "test-user"
        }
    )

    with app.test_client() as client:
        client.set_cookie("timetrack_access_token", "test-token")
        yield client

    entries_by_user.clear()


def test_add_entry(client):
    response = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "08:00",
        "end_time": "17:00",
        "break_minutes": 60
    })

    assert response.status_code == 201
    assert response.json["total_minutes"] == 480


def test_get_entries(client):
    client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "08:00",
        "end_time": "17:00",
        "break_minutes": 60
    })

    response = client.get("/entries")

    assert response.status_code == 200
    assert len(response.json) == 1


def test_update_entry(client):
    created = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "08:00",
        "end_time": "17:00",
        "break_minutes": 60
    })

    entry_id = created.json["entry_id"]

    response = client.put(f"/entries/{entry_id}", json={
        "break_minutes": 30
    })

    assert response.status_code == 200
    assert response.json["total_minutes"] == 510


def test_delete_entry(client):
    created = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "08:00",
        "end_time": "17:00",
        "break_minutes": 60
    })

    entry_id = created.json["entry_id"]

    response = client.delete(f"/entries/{entry_id}")

    assert response.status_code == 200
    assert len(entries_by_user["test-user"]) == 0


def test_invalid_working_hours(client):
    response = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "17:00",
        "end_time": "08:00",
        "break_minutes": 60
    })

    assert response.status_code == 400
def test_users_cannot_access_each_others_entries(client, monkeypatch):
    created = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "08:00",
        "end_time": "17:00",
        "break_minutes": 60
    })

    entry_id = created.json["entry_id"]

    # Switch the authenticated identity to User B.
    monkeypatch.setattr(
        auth_module.jwt,
        "decode",
        lambda *args, **kwargs: {
            "token_use": "access",
            "client_id": auth_module.CLIENT_ID,
            "sub": "user-b"
        }
    )

    response = client.get("/entries")
    assert response.status_code == 200
    assert len(response.json) == 0

    response = client.put(f"/entries/{entry_id}", json={
        "break_minutes": 30
    })
    assert response.status_code == 404

    response = client.delete(f"/entries/{entry_id}")
    assert response.status_code == 404
