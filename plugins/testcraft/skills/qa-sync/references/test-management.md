# Test-management tools

TestRail, Xray, Zephyr, Qase and similar tools, through a connected MCP tool only (its name contains the product). Their tools differ in shape, so this file maps fields; read the tool list and each tool's input schema before the first call. No MCP tool for the product: **NOT_CONNECTED**, and offer the plan as CSV text (columns below) for the tool's own import.

## Where cases go

`integrations.test_project` names the project, suite or folder. Look it up with the tool's list or search call. A missing section or folder: ask before creating one.

## Plan row -> test case

| Plan column (`.qa/plans/<slug>.md`) | Case field |
|---|---|
| ID (`TC-004`) | a reference or custom field if the tool has one, else a title prefix `[TC-004]` |
| Title | title |
| Preconditions | preconditions |
| Steps | steps, one per numbered step |
| Expected result | expected result (on the last step when the tool keeps it per step) |
| Risk | priority: High, Medium, Low (map to the tool's scale and say how) |
| Level | type or custom field: unit, API, UI, manual |
| Status / Test (from `testcraft:plan-to-tests`) | automation status (AUTOMATED -> automated, MANUAL -> manual) and the test path in a reference or description |
| Source | description: `Plan: .qa/plans/<slug>.md` |

## Duplicates

Search the target section by `TC-<n>` reference and by exact title. A match: update its fields instead of creating a case. After creating, add a `TM id` column to the plan with the returned id per row.

## Results -> test run

Ask before creating a run. Map each case:

| testcraft status | Run result |
|---|---|
| test passed in the given run | passed |
| test failed, or BUG_FOUND | failed, with the decisive line and the bug's tracker key |
| BLOCKED | blocked, with the reason |
| MANUAL or not run | leave untested |

Results come from a real run: the command and its output, or a JUnit report. Never mark a case passed without one (`testcraft:evidence-before-done`).

## CSV fallback

```text
ID,Title,Preconditions,Steps,Expected result,Priority,Type
TC-004,"Discounted line rounds half up","Empty cart","1. Add 11 x 0.15 of one SKU","Total is 1.49",Medium,unit
```
