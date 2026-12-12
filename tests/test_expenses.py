import os

import pytest
from fastapi.testclient import TestClient

from app.currency_utils import as_money, to_float
from app.main import create_app
from app.routes_expenses import _check_expense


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


def test_splits_rupees_across_participants_in_reversed_extra_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )

    response = client.post(
        f"/groups/{created.json()['id']}/expenses",
        json={
            "payer": "Asha",
            "amount": "100.00",
            "description": "Dinner",
            "participants": ["Dev", "Rhea", "Asha"],
        },
    )

    assert response.status_code == 201
    settlement = client.get(f"/groups/{created.json()['id']}/settlement")
    assert settlement.status_code == 200
    assert settlement.json()["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


@pytest.mark.parametrize(
    "value",
    ["bad", "100", "100.0", "100.001", "100.50", "0.01", "-1.00", 100],
)
def test_rejects_malformed_rupee_strings(value):
    with pytest.raises(ValueError):
        to_float(value)


def test_accepts_exact_rupee_string():
    assert to_float("100.00") == 100.00


def test_currency_helpers_cover_zero_and_float_paths():
    with pytest.raises(ValueError):
        to_float("0.00")
    assert as_money("100.00") == "100.00"
    assert as_money(100.126) == 100.13


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        ([], "body"),
        ({}, "payer"),
        ({"payer": " "}, "payer"),
        ({"payer": "Nobody"}, "payer"),
        ({"payer": "Asha", "amount": "50.00", "description": 1}, "description"),
        (
            {"payer": "Asha", "amount": "50.00", "participants": []},
            "participants",
        ),
        (
            {"payer": "Asha", "amount": "50.00", "participants": ["Nobody"]},
            "participant",
        ),
        (
            {"payer": "Asha", "amount": "50.00", "participants": ["Asha", "Asha"]},
            "duplicate",
        ),
    ],
)
def test_expense_validation_rejects_invalid_fields(payload, error):
    with pytest.raises(ValueError, match=error):
        _check_expense(payload, ["Asha", "Dev"])


def test_expense_validation_trims_fields_and_defaults_participants():
    assert _check_expense(
        {"payer": " Asha ", "amount": "50.00", "description": " cab "},
        ["Asha", "Dev"],
    ) == ("Asha", "50.00", "cab", ["Asha", "Dev"])


def test_rejects_bad_expense_requests(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]

    assert client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Nobody", "amount": "50.00", "description": "cab"},
    ).status_code in (400, 422)
    assert client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50", "description": "cab"},
    ).status_code in (400, 422)
    assert client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.50", "description": "cab"},
    ).status_code in (400, 422)


def test_omitted_participants_uses_group_order(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Dev", "Rhea", "Asha"]},
    )
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "shared"},
    )

    assert response.status_code == 201
    settlement = client.get(f"/groups/{group_id}/settlement").json()
    assert settlement["transfers"] == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]


def test_self_payment_creates_no_transfer(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha"]})
    group_id = created.json()["id"]

    response = client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "20.00",
            "description": "personal",
            "participants": ["Asha"],
        },
    )

    assert response.status_code == 201
    assert client.get(f"/groups/{group_id}/settlement").json()["transfers"] == []


def test_expense_and_summary_routes_handle_missing_groups(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "missing.db"))
    client = TestClient(create_app())

    assert client.post(
        "/groups/999/expenses",
        json={"payer": "Asha", "amount": "20.00", "description": "cab"},
    ).status_code == 404
    assert client.get("/groups/999/summary").status_code == 404


def test_summary_route_formats_transfers_and_settled_state(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "summary.db"))
    monkeypatch.setenv("CURRENCY", "₹")
    client = TestClient(create_app())
    created = client.post(
        "/groups",
        json={"name": "Trip", "participants": ["Dev", "Asha"]},
    )
    group_id = created.json()["id"]

    assert client.get(f"/groups/{group_id}/summary").json() == {
        "summary": "Trip is settled"
    }
    client.post(
        f"/groups/{group_id}/expenses",
        json={
            "payer": "Asha",
            "amount": "20.00",
            "description": "cab",
        },
    )
    assert client.get(f"/groups/{group_id}/summary").json() == {
        "summary": "Trip | Dev pays Asha ₹ 10.00"
    }
