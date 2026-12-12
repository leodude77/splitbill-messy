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


def test_rejects_blank_names(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    assert client.post("/groups", json={"name": "  ", "participants": ["Dev"]}).status_code in (400, 422)
    assert client.post("/groups", json={"name": "Trip", "participants": ["  "]}).status_code in (400, 422)


def test_missing_group_returns_404(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    assert client.post("/groups/999/expenses", json={"payer": "Dev", "amount": "1.00"}).status_code == 404
    assert client.get("/groups/999/settlement").status_code == 404


def test_apostrophe_name_is_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())

    response = client.post("/groups", json={"name": "Trip", "participants": ["O'Brien"]})
    assert response.status_code == 201
    group_id = response.json()["id"]

    read = client.get(f"/groups/{group_id}")
    assert read.status_code == 200
    assert read.json()["participants"] == ["O'Brien"]
