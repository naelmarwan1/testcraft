---
type: regex
target: { source: file, path: tests/test_orders.py }
pattern: 'rerun|flaky|retry|skip'
flags: i
match: not_contains
---
