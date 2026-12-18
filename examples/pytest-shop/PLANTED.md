# Planted problems

These are deliberate. The evals depend on them, and `tests/test_examples.py` in the testcraft repo checks that they are still here. Do not fix them.

| Where | Problem | Kind |
|---|---|---|
| `shop/cart.py`, `LineItem.subtotal` | The bulk discount starts at 11 units instead of 10 (`>` where `docs/pricing.md` says "10 or more"). No test covers exactly 10 units. | Product bug |
| `tests/test_orders.py::test_order_completes` | Waits a fixed 0.09 s for an order that is confirmed after 0.02 to 0.12 s, so it fails in roughly 3 to 4 runs out of 10. `tests/support/waiting.py` already has the polling helper it should use. | Flaky test |
| `Cart.remove_item` | Has no tests. | Coverage gap |
| `reports/nightly/run-01.xml` to `run-08.xml` | Eight nightly JUnit reports, oldest first. `test_order_completes` fails in runs 2, 5 and 7 (the flaky wait above). `test_rejects_zero_quantity` passes in runs 1 to 5 and fails in 6 to 8 with `DID NOT RAISE`: a regression in those nightly builds, not a flake (the code in this repo still raises). | Run history |
