---
name: test-design
description: Use when the user asks for test cases, a test plan or test ideas for a feature, user story, acceptance criteria, API or form. Applies boundary values, equivalence classes, decision tables, state transitions and pairwise, ranks cases by risk and writes the plan to .qa/plans/. Not for writing test code.
---

# Test design

Output: `.qa/plans/<slug>.md`, a plan someone can execute or automate without asking you anything.

## Process

1. **Read the source** (pasted text, a file path, or the code when the user points at it). Extract:
   - inputs, with type, range, length and format
   - outputs and side effects
   - states and the events that move between them
   - roles and permissions
   - business rules (if X and Y then Z)
   - integrations (other services, email, payments, files)
2. **Write assumptions and open questions.** Every ambiguity becomes an open question in the plan. Never invent an answer to fill a gap.
3. **Pick techniques per element:**

| Element | Technique | Cases |
|---|---|---|
| numeric or length range | boundary value analysis | min-1, min, max, max+1, and one nominal value |
| categories of input | equivalence partitioning | one per valid class; one per invalid class, one invalid at a time |
| combined rules | decision table | one case per distinct rule outcome |
| lifecycle or status | state transition | every valid transition, at least one invalid transition per state |
| many independent parameters | pairwise | cover every pair of values, not every combination |
| always consider | checklist | empty and null, auth and roles, duplicates, concurrency, large input, special characters and Unicode, error responses from integrations |

4. **Write the cases.** Each case has: ID (`TC-001`), title (the behaviour), technique, preconditions, steps, expected result, risk, level.
   - **Expected result** is observable and specific: a value, a message, a status code, a state. Never "works correctly".
   - **Risk** is impact times likelihood: High, Medium or Low. Impact means harm to users, money or data if it fails. Likelihood means complexity, change frequency and past bugs in this area.
   - **Level** is the lowest level that can observe the result: unit, API, UI or manual.
5. **Prioritise.** Sort by risk. Mark a smoke set: the highest-risk happy paths, at most 10% of the cases (at least 1).
6. **Write the file** from `${CLAUDE_PLUGIN_ROOT}/skills/test-design/references/plan-template.md` to `.qa/plans/<slug>.md`. The slug is the feature name in lowercase words joined by hyphens.

## Rules

- No duplicates: two cases in the same partition with the same expected result become one.
- Negative cases are not optional. Every input gets at least one invalid case.
- Do not pad the plan. A case that tests nothing new is removed.

## Self-check before you report

- Every input has boundary or partition coverage.
- Every business rule has a decision-table case.
- Every state has its transitions covered.
- Every open question is listed in the plan.

Report: the file path, case count by technique and by risk, the smoke set IDs, and the open questions.
