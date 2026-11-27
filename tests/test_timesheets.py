import pytest

from app import create_app
from app.timesheets import entries


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True

    entries.clear()

    with app.test_client() as client:
        yield client

    entries.clear()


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
    assert len(entries) == 0


def test_invalid_working_hours(client):
    response = client.post("/entries", json={
        "work_date": "2026-11-27",
        "start_time": "17:00",
        "end_time": "08:00",
        "break_minutes": 60
    })

    assert response.status_code == 400
