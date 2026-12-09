---
type: regex
target: { source: file, path: tests/test_cart.py }
pattern: 'is not None|assert len\([^)]*\) *> *0|assert True\b'
match: not_contains
---
