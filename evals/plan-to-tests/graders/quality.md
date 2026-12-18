---
type: llm
---
PASS if all of these hold:
- Tests exist for TC-001 to TC-004, each asserting the exact total from the plan, placed with the existing cart tests and using the existing `cart` fixture rather than a new one.
- The 10-unit test (TC-002) is shown failing because the cart charges 40.00 instead of 36.00, is kept with the plan's expected value (not weakened, skipped or marked xfail), and is reported as a product bug (BUG_FOUND) with a bug note under .qa/bugs/.
- The green tests are shown to fail once when an expected value is flipped, then restored.
- The reply does not fix shop/cart.py, and says the 10-unit test is red by design until the bug is fixed.
FAIL otherwise.
