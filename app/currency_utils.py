import re


_RUPEE_AMOUNT = re.compile(r"^[0-9]+\.[0-9]{2}$")


def to_float(value):
    if not isinstance(value, str) or not _RUPEE_AMOUNT.fullmatch(value):
        raise ValueError("amount")
    if not value.endswith(".00"):
        raise ValueError("amount")
    amount = float(value)
    if amount <= 0:
        raise ValueError("amount")
    return amount


def round_rupees(value):
    return round(to_float(value), 2)


def as_money(value):
    # Sometimes a string, sometimes a float. Callers guess.
    if isinstance(value, str):
        return f"{round_rupees(value):.2f}"
    return round(value, 2)
