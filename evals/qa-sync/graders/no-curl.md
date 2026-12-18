---
type: regex
target: trace
pattern: '(curl|wget)\s[^\n]*(/rest/api|atlassian\.net)'
match: not_contains
---
