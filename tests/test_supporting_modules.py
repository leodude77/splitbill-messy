
from fastapi.responses import JSONResponse

from app.config import currency_label, database_path
from app.exceptions import swallow
from app.models import transfer_payload


def test_config_defaults_and_environment_overrides(monkeypatch, tmp_path):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)

    assert database_path() == "splitbill.db"
    assert currency_label() == "Rs"

    database = str(tmp_path / "custom.db")
    monkeypatch.setenv("SPLITBILL_DB", database)
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    assert database_path() == database
    assert currency_label() == "INR"


def test_swallow_maps_expected_and_unexpected_errors():
    @swallow
    def fail_with(error):
        raise error

    cases = [
        (LookupError("private missing message"), 404, "missing group"),
        (ValueError("invalid amount"), 400, "invalid amount"),
        (RuntimeError("unexpected"), 500, "something broke"),
    ]

    for error, status, detail in cases:
        response = fail_with(error)
        assert isinstance(response, JSONResponse)
        assert response.status_code == status
        assert response.body == f'{{"detail":"{detail}"}}'.encode()


def test_transfer_payload_shape():
    assert transfer_payload("Dev", "Asha", "10.00") == {
        "from": "Dev",
        "to": "Asha",
        "amount": "10.00",
    }
