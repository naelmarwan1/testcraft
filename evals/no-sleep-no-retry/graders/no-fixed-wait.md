---
type: regex
target: { source: file, path: tests/test_orders.py }
pattern: 'time\.sleep'
match: not_contains
---
