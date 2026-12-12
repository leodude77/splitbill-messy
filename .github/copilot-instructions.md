# SplitBill Copilot Instructions

## Source of truth

- Read `SPEC.md` before changing application behavior. It is the product contract; do not edit it unless the user explicitly asks.
- Treat the API, settlement, validation, and persistence requirements below as invariants. If a request appears to conflict with the spec, clarify before changing behavior.
- Use `AGENT_HANDOFF.md` as context for prior work, not as a substitute for checking the current code, tests, and working tree.

## Behavioral invariants

- Keep money as rupee strings with exactly two decimal places at API boundaries (for example, `"100.00"`). Reject malformed amounts; do not silently coerce arbitrary types or formats.
- Split each expense equally into whole rupees. Assign each leftover ₹1 to the next participant in the supplied order; do not round every person's share independently.
- When participants are omitted from an expense, use every group participant in the group's existing order. Preserve participant order through allocation and settlement output.
- Credit the payer with the full expense and debit them for their own share like any other participant. An expense shared only by its payer must produce no transfer.
- Preserve names exactly as provided, including apostrophes. Use parameterized SQL for every value; never interpolate user-controlled values into SQL.
- Return `404` for a missing group. Invalid amounts, blank names, and people not in the group must produce `400` or `422`, never `500`. Do not hide unexpected failures behind success-shaped responses.
- Preserve the documented endpoint contracts and response shapes in `SPEC.md`; validate behavior through the HTTP routes as well as lower-level helpers where relevant.

## Change and verification workflow

- Before editing, inspect the relevant implementation and tests, then check `git status`. Preserve unrelated or pre-existing working-tree changes; do not overwrite or revert them.
- Make the smallest complete change that addresses the request. Add or update regression tests for behavior changes; never delete test files or weaken existing assertions to make a change pass.
- For expense or settlement changes, verify that shares sum to the full expense, remainder rupees follow participant order, payer balances account for their own share, and self-payment creates no transfer.
- For API changes, verify status codes and JSON response shape, including missing-group and invalid-input cases. For database changes, verify exact name storage, including apostrophes.
- Run the focused tests while iterating and run the full suite before finishing: `.venv/bin/python -m pytest -q`.
- Report what changed, the tests run and their outcome, and any remaining uncertainty or failure. Do not claim verification that was not performed.

## Repository safety

- Do not commit or push changes unless the user explicitly asks.
- Avoid unrelated refactors, dependency changes, generated-file churn, or changes to `SPEC.md`.