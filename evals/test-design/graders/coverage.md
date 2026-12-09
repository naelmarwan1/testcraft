---
type: llm
weight: 2
focus: { source: file, path: .qa/plans/add-todo.md }
---
PASS if the plan has cases for every one of these: a title that is empty or spaces-only; titles of 1, 100 and 101 characters; a title with leading or trailing spaces that gets trimmed; the 50th todo accepted and the 51st rejected; "Saving…" showing while the item is saved and the item appearing after the save.
Each case states an expected result; a case may defer to an open question listed in the plan. Cases carry a risk rating or are ordered by risk.
Ignore anything else the plan contains.
