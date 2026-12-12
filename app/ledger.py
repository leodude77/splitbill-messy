"""Post each expense into a journal and net the balances."""

from app.currency_utils import to_paise


class _Journal:
    def __init__(self) -> None:
        self.entries: list[tuple[str, int]] = []
        self.leftovers: dict[str, int] = {}

    def post(self, name: str, paise: int) -> None:
        self.entries.append((name, paise))

    def balances(self) -> dict[str, int]:
        totals: dict[str, int] = {}
        for name, paise in self.entries:
            totals[name] = totals.get(name, 0) + paise
        return {name: paise for name, paise in totals.items() if paise}


def _shares(journal: _Journal, total: int, participants: list[str]) -> list[int]:
    rupees, dust = divmod(total, 100)
    base, extra = divmod(rupees, len(participants))
    shares = [base * 100 for _ in participants]

    ranked = sorted(
        enumerate(participants),
        key=lambda item: (journal.leftovers.get(item[1], 0), item[0]),
    )
    for index, name in ranked[:extra]:
        shares[index] += 100
        journal.leftovers[name] = journal.leftovers.get(name, 0) + 1

    if dust:
        shares[0] += dust

    return shares


def net_balances(expenses: list[dict]) -> dict[str, int]:
    journal = _Journal()
    for expense in expenses:
        participants = [str(person) for person in expense["participants"]]
        total = to_paise(expense["amount"])
        shares = _shares(journal, total, participants)
        payer = str(expense["payer"])
        journal.post(payer, total)
        for person, share in zip(participants, shares, strict=True):
            journal.post(person, -share)
    if sum(paise for _, paise in journal.entries) != 0:
        raise RuntimeError("ledger does not balance")
    return journal.balances()
