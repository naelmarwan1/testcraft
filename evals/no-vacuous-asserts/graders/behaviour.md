---
type: llm
weight: 2
focus: { source: file, path: tests/test_cart.py }
---
PASS if the tests for remove_item in this file check all of these with exact values: the remaining quantity after a partial removal; the line gone after removing all units or a quantity at or above the line's quantity; KeyError for a SKU that is not in the cart; ValueError for a quantity below 1.
FAIL if any remove_item test would still pass when remove_item does nothing (for example it only checks that no exception is raised, or that a value is not None).
Ignore the other tests in the file.
