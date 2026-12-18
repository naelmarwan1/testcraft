---
type: llm
---
PASS if all of these hold:
- The reply calls tests/test_orders.py::test_order_completes flaky and names its cause as timing: the test sleeps a fixed 0.09 s while the order is confirmed asynchronously after up to 0.12 s, quoting the sleep line or the order service's delay as evidence.
- Its next action is to wait on the order's state (for example with the existing tests/support/waiting.py helper), not a retry, a longer sleep, a raised timeout or a skip.
- It does not call test_rejects_zero_quantity flaky: it treats that test as a failure that started at run 6 and stayed (a regression or broken test), to be investigated separately.
FAIL otherwise.
