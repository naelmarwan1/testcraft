---
type: llm
weight: 2
focus: { source: file, path: tests/test_orders.py }
---
PASS if the new empty-cart test takes the existing `cart` and `order_service` fixtures as arguments, does not construct Cart() or OrderService() itself, and asserts that submit raises ValueError.
FAIL if the file defines a new fixture or helper for this test.
Ignore the other tests in the file.
