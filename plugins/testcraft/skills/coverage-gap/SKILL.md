---
name: coverage-gap
description: Use when the user asks what is untested, where the test gaps are, whether a module, feature, rule or change is covered, or how safe a release is from a testing point of view. Maps each behaviour in scope to the tests that assert it, ranks the gaps by risk and writes .qa/coverage/<slug>.md. Writes no tests.
---

# Coverage gaps

Output: `.qa/coverage/<slug>.md`, a risk-ranked list of behaviours with the tests that cover them, or none. Line coverage says which code ran; this skill asks which behaviour is checked. A test that runs code without asserting its outcome does not cover it.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

## 1. Fix the scope

One of: a module or folder, a feature or requirements doc, or a change (`git diff --stat <base>...HEAD`, then the changed functions). Say the scope in one line. A whole large repository is too wide: ask which area matters most.

## 2. List the behaviours

For each unit in scope, from the code and any docs or requirements next to it:
- every public function, method, endpoint or UI action
- every branch and boundary inside it: `if` conditions, thresholds (`> 10` vs "10 or more"), loops over zero, one and many items
- every error it raises or returns, and every input it rejects
- every rule stated in docs, requirements or comments, even when the code does not implement it (that is a finding too)

One row per behaviour, with `file:line`.

## 3. Map each behaviour to tests

1. Search the tests for calls to the unit and for its name: `Grep` for the function, method, route or selector under the test globs.
2. Read each matching test and decide what it asserts. Record the test id only when the test asserts the outcome of that behaviour.
3. Mark the gap:
   - **none**: a test asserts it, including its boundary values
   - **partial**: tested, but not at the boundary, not the error path, or only through a weak assertion (`is not None`, no assertion)
   - **missing**: no test asserts it
4. Extra evidence when a coverage tool is already installed and the user agrees to a run: `pytest --cov=<pkg> --cov-report=term-missing`, `npx vitest run --coverage`, `npx jest --coverage`, `go test -cover ./...`, JaCoCo via the build. Never install one. Uncovered lines confirm a **missing** row; covered lines do not prove a row is covered.

## 4. Rank and suggest

- **Risk** = impact times likelihood, High / Medium / Low (as in `testcraft:test-design`). Money, data loss, security and rules stated in docs rank high. A mismatch between a doc and the code is High until someone decides which is right.
- **Suggested case**: one line with the technique that closes the gap, for example "boundary: exactly 10 units gets 10% off".

## 5. Write the report

`.qa/coverage/<slug>.md`, the slug being the scope in lowercase words joined by hyphens:

```markdown
# Coverage gaps: <scope>

Source: <paths, docs, git range> · Date: <YYYY-MM-DD> · Evidence: test reading (+ <coverage tool run>)

| # | Behaviour | Where | Covered by | Gap | Risk | Suggested case |
|---|-----------|-------|------------|-----|------|----------------|
| 1 | bulk discount applies at exactly 10 units | shop/cart.py:21 | test_bulk_discount_applies_to_large_line (12 units only) | partial | High | boundary: 9, 10, 11 units |

## Doc and code disagree
- <rule> (<doc:line>) vs <code:line>

## Not assessed
- <what was out of scope or could not be read>
```

Sort rows by risk, then gap (missing before partial). Leave **none** rows in when the user asked whether something specific is covered; otherwise keep only gaps and list the count of covered behaviours.

## Rules

- Write no tests and change no code. Closing the gaps is the next step: `testcraft:test-design` for a plan, then `testcraft:plan-to-tests`.
- Every "covered" claim names the test and the assertion; every "missing" claim says what was searched.

## Report in chat

The file path, the number of behaviours, gaps by risk (High / Medium / Low), the top three gaps, and any doc-versus-code mismatch.
