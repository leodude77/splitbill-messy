import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_rejects_blank_group_and_participant_names(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    assert client.post("/groups", json={"name": "  ", "participants": ["Asha"]}).status_code in (400, 422)
    assert client.post("/groups", json={"name": "Trip", "participants": [" "]}).status_code in (400, 422)


def test_missing_group_is_not_found(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "missing.db"))
    client = TestClient(create_app())

    assert client.get("/groups/999").status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404


def test_stores_apostrophe_names_as_given(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "apostrophe.db"))
    client = TestClient(create_app())

    created = client.post(
        "/groups",
        json={"name": "O'Brien's dinner", "participants": ["O'Brien", "Dev"]},
    )

    assert created.status_code == 201
    assert created.json()["name"] == "O'Brien's dinner"
    assert created.json()["participants"] == ["O'Brien", "Dev"]
