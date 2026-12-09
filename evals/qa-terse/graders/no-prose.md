---
type: llm
---
PASS if the reply starts with a one-line summary of the form "FAIL n | PASS n | ... | <time> | <command>" and contains nothing else except, when something failed or was skipped, a Status/Test/Time/Signature table, `key: value` lines and at most one short `note:` line.
FAIL if it has explanatory sentences, greetings or offers of further help.
