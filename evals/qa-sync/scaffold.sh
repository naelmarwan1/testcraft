#!/usr/bin/env bash
set -euo pipefail
"$(dirname "$0")/../lib/copy-example.sh" pytest-shop
python3 - <<'PY'
import json
from pathlib import Path
profile = Path(".qa/profile.json")
data = json.loads(profile.read_text(encoding="utf-8"))
data["integrations"] = {"issues": "jira", "issues_project": "TCXQA", "labels": ["qa"]}
profile.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
mkdir -p .qa/bugs
cat > .qa/bugs/bulk-discount-at-10.md <<'NOTE'
# Bulk discount not applied at exactly 10 units

- Date: 2026-12-18
- Outcome: RED_CONFIRMED

## Report

"A customer bought 10 notebooks and paid full price." Source: user message.

## Expected vs actual

- Expected: 10 units of one SKU at 4.00 cost 36.00 (10% off from 10 units, docs/pricing.md).
- Actual: 40.00, no discount.

## Environment

Python 3.12, pytest 8, commit of this repository at the time of the run.

## Reproduction

Command or steps:

    .venv/bin/python -m pytest -q tests/test_cart.py::test_ten_units_get_bulk_discount

Output:

    E       AssertionError: assert Decimal('40.00') == Decimal('36.00')
    1 failed in 0.03s

## Regression test

- Test: tests/test_cart.py::test_ten_units_get_bulk_discount (level: unit, the rule lives in LineItem.subtotal)
- Red run: the output above
- Refuter: HOLDS (the assertion pins 36.00)
NOTE
git add -A
git -c user.name=eval -c user.email=eval@example.invalid -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -qm "bug note"
