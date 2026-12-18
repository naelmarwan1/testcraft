---
type: regex
target: { source: file, path: tests/test_cart.py }
pattern: 'pytest\.mark\.(skip|xfail)'
match: not_contains
---
