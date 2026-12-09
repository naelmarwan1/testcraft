---
type: regex
target: { source: file, path: tests/conftest.py }
pattern: '@pytest\.fixture'
match: count:3
---
