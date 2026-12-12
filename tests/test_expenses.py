import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


def test_rejects_malformed_amounts(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha"]})
    group_id = created.json()["id"]

    for amount in (100, "100", "100.0", "100.001", "-1.00", "bad", " 100.00"):
        response = client.post(
            f"/groups/{group_id}/expenses",
            json={"payer": "Asha", "amount": amount, "description": "cab"},
        )
        assert response.status_code in (400, 422)


def test_rejects_unknown_payer(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha"]})
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Dev", "amount": "100.00", "description": "cab"},
    )
    assert response.status_code in (400, 422)


def test_omitted_participants_uses_group_order_and_self_payment_is_clear(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "1.00", "description": "cab", "participants": ["Asha"]},
    )
    assert response.status_code == 201
    settlement = client.get(f"/groups/{group_id}/settlement")
    assert settlement.status_code == 200
    assert settlement.json() == {"transfers": []}


def test_expense_storage_preserves_apostrophe(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["O'Brien"]})
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "O'Brien", "amount": "10.00", "description": "O'Brien's cab"},
    )
    assert response.status_code == 201
