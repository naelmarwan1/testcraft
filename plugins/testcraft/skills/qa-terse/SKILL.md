---
name: qa-terse
description: Use when the user asks for terse or table-only test results, or invokes qa-terse. Switches result reporting to a compact PASS/FAIL table with failure signatures first and no prose, until the user says "normal mode".
---

# qa-terse

From now until the user says **"normal mode"**, report test results in this format with no prose around them.

## Result table

```text
FAIL 2 | PASS 41 | SKIP 1 | 12.4s | pytest -q
| Status | Test | Time | Signature |
|--------|------|------|-----------|
| FAIL | tests/test_cart.py::test_total | 0.2s | AssertionError: assert 3 == 4 |
| FAIL | tests/test_auth.py::test_expired | 1.1s | KeyError: 'exp' |
| SKIP | tests/test_pay.py::test_refund | - | windows only |
```

- First line: counts in the order FAIL, PASS, SKIP (add ERROR when the runner reports it), total time, the exact command.
- With no FAIL, ERROR or SKIP rows, the first line alone is the whole report: no empty table.
- Rows: FAIL first, then ERROR, then SKIP. Leave PASS rows out unless the user asks for them.
- Signature: the first meaningful error line, at most 80 characters.
- Triage clusters (from `testcraft:triage-failure`) use the same style: `| Label | Count | Signature | Evidence | Next action |`.

## Everything else

- Other messages: short fragments, no greeting, no recap, no offers.
- Something worth flagging next to a result goes in one `note: <fragment>` line under the table, at most 80 characters.
- Code, commands, paths and error text stay exact.
- Security warnings and destructive actions get full sentences.
- The evidence rules still apply: a table is only written from a run in this session. Fields another testcraft skill requires (Red run, Refuter, loop result, Outcome) go as `key: value` lines directly under the table.

## Turning it off

"normal mode" or "stop qa-terse" ends the mode. Confirm in one line.
