#!/usr/bin/env bash
set -euo pipefail
"$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
mkdir -p .qa/plans
cat > .qa/plans/bulk-discount.md <<'PLAN'
# Test plan: bulk discount

- Source: docs/pricing.md
- Date: 2026-12-19
- Cases: 4 (High 3, Medium 1, Low 0)
- Smoke set: TC-002

## Scope

In scope: the per-line bulk discount and its rounding.
Out of scope: removing items, orders.

## Assumptions

- Prices are given as decimal strings, as in `Cart.add_item`.

## Open questions

- None.

## Inputs and rules

| Element | Type / range / states | Technique |
|---|---|---|
| quantity of one SKU | integer >= 1; discount from 10 | boundary values |

## Cases

| ID | Title | Technique | Preconditions | Steps | Expected result | Risk | Level |
|---|---|---|---|---|---|---|---|
| TC-001 | 9 units pay full price | boundary | empty cart | 1. add 9 x "4.00" of one SKU | total = 36.00 | High | unit |
| TC-002 | 10 units get 10% off | boundary | empty cart | 1. add 10 x "4.00" of one SKU | total = 36.00 | High | unit |
| TC-003 | 11 units get 10% off | boundary | empty cart | 1. add 11 x "4.00" of one SKU | total = 39.60 | High | unit |
| TC-004 | discounted line rounds half up to cents | equivalence | empty cart | 1. add 11 x "0.15" of one SKU | total = 1.49 (1.485 rounded half up) | Medium | unit |
PLAN
git add -A
git -c user.name=eval -c user.email=eval@example.invalid -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -qm "plan: bulk discount"
