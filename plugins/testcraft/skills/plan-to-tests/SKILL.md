---
name: plan-to-tests
description: Use when the user wants a test plan automated, the tests for a whole feature written, or several planned cases turned into code ("automate .qa/plans/x.md", "write the tests for this feature"). Works through the plan by risk, reuses existing helpers, proves each new test can fail, keeps tests that expose product bugs red and records a status per case in the plan. Never fixes the product.
---

# Plan to tests

Output: tests for the automatable cases of one plan, each seen red once, and the plan file updated with a Status and Test column. A plan case that the product fails is a finding, not a test to bend.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

## 1. Get the plan

- A `.qa/plans/<slug>.md` file: read it.
- No plan: load `testcraft:test-design`, write the plan, show the case count and open questions, and get the user's go-ahead before writing code.
- Open questions that block a case: that case is **BLOCKED** until answered. Never guess the expected result.

## 2. Pick the batch

Take cases with level unit, API or UI, highest risk first; skip `manual` (status **MANUAL**). At most 10 cases per batch. After a batch, report and ask before the next one.

## 3. For each case

1. **Reuse first.** Load `testcraft:reuse-first` once per batch: find the existing test file for this unit, its fixtures, factories, page objects and helpers. New tests go next to their neighbours and follow their style.
2. **Write the test** at the case's level. Name it after the expected behaviour. Put the case id in a one-line comment (`# TC-004`) so plan and code stay linked. Follow `testcraft:no-vacuous-asserts`: assert the exact expected result from the plan.
3. **Run the single test.**
   - **Green:** prove it can fail. Flip one expected value, run, see red with expected vs actual, restore, run green. High-risk cases also get the refuter: dispatch the Agent tool with `subagent_type: "testcraft:test-refuter"`, mode normal, following the backup-dir and `git diff --stat` steps in `testcraft:bug-to-regression` step 6. One refuter at a time. Status **AUTOMATED**.
   - **Red because the product disagrees with the plan** (the actual value is the one the plan calls wrong): keep the test exactly as the plan says. Do not change the expectation, do not mark it skip or xfail, do not touch product code. Start `.qa/bugs/<slug>.md` from `${CLAUDE_PLUGIN_ROOT}/skills/bug-to-regression/references/bug-note.md` with the red run as the reproduction. Status **BUG_FOUND**.
   - **Red for another reason** (import error, fixture crash, wrong selector): fix the test and rerun. If you cannot, status **BLOCKED** with the reason.
   - **The command does not start:** report **ENV** with the output and stop the batch.
4. **Update the plan row** right away (below), so an interrupted run leaves an honest plan.

## 4. Update the plan

Add two columns to the Cases table if they are missing, `Status` and `Test`, and fill them per row:

| Status | Test column |
|---|---|
| AUTOMATED | `<path>::<name>` |
| BUG_FOUND | `<path>::<name>`, plus the bug note path |
| BLOCKED | the reason, or the open question |
| MANUAL | empty |

Rows not yet processed keep an empty Status. Change nothing else in the plan; if a case looks wrong, add an open question instead of rewriting it.

## 5. Finish the batch

- Run every new test together with its neighbours (the test file or folder), so shared state and order show up. Report the command and the counts.
- Load `testcraft:evidence-before-done` before you report.

## Report

```text
Plan:     .qa/plans/<slug>.md  (batch <n>: TC-001..TC-010)
| Case | Status | Test | Proof |
|------|--------|------|-------|
| TC-002 | AUTOMATED | tests/test_cart.py::test_nine_units_pay_full_price | flip red -> restored green |
| TC-003 | BUG_FOUND | tests/test_cart.py::test_ten_units_get_bulk_discount | red: 40.00 != 36.00; .qa/bugs/bulk-discount-at-10.md |
Suite:    <command> -> <counts>; red by design: <BUG_FOUND tests>
Next:     <next batch | answer open questions | fix the bugs, then these tests go green>
```

BUG_FOUND tests are red on purpose: say so, and say they must not be committed to a branch that has to stay green until the bug is fixed, unless the user decides otherwise.
