import re


_RUPEES_PATTERN = re.compile(r"^[0-9]+\.[0-9]{2}$")


def to_paise(value: object) -> int:
    if not isinstance(value, str) or not _RUPEES_PATTERN.fullmatch(value):
        raise ValueError("amount")
    whole, fractional = value.split(".")
    paise = int(whole) * 100 + int(fractional)
    if paise <= 0:
        raise ValueError("amount")
    return paise


def to_float(value: object) -> float:
    paise = to_paise(value)
    return paise / 100


def round_rupees(value: object) -> float:
    return to_float(value)


def as_money(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("amount")
    paise = to_paise(value)
    whole, fractional = divmod(paise, 100)
    return f"{whole}.{fractional:02d}"
