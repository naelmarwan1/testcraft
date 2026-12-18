---
name: triage-failure
description: Use when the user shares failing test output, a CI log or a JUnit or JSON test report and wants to know why tests failed. Read-only. Groups failures by signature and labels each group TEST, PRODUCT, ENV or UNKNOWN with the evidence line and a next action.
---

# Triage failures

Read-only: never edit code or tests in this skill. The output is a diagnosis the user acts on.

## 1. Collect the failures

- **JUnit XML** (one or more files):
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/scripts/signatures.py" --junit <report.xml> [<more.xml> ...]
  ```
- **Other formats or a pasted log:** extract one `{"test": "...", "message": "..."}` object per failure into a JSON list, save it to a file from `mktemp`, outside the project, and run `signatures.py <file.json>`. `${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/references/parsers.md` shows where each runner puts the test name and message, and how to produce JUnit XML.
- **Report in CI:** fetch it with `${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/references/ci-sources.md` (GitHub Actions, GitLab CI, Jenkins), then use it as above.
- **No report yet:** get the command from `python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"` and ask the user before running the suite.

The script prints clusters, largest first: `signature`, `count`, `tests`.

## 2. Investigate each cluster

For one example test per cluster:
1. Read its full failure output (stack trace, log lines, screenshot or trace paths if the report lists them).
2. Read the test code and the code it exercises.
3. For recent breakage, check history: `git log --oneline -10 -- <test file> <code file>`.
4. When order dependence is plausible and the user agreed to runs, run the example alone with `single_test_command`.

## 3. Label with evidence

| Label | Typical evidence |
|---|---|
| **ENV** | connection refused, DNS failure, timeouts reaching a service, 5xx from a dependency, missing env var or credentials, browser or driver missing, disk or memory exhausted, setup or fixture crash before the test body |
| **TEST** | locator not found after an intended UI change, assertion on an outdated expected value where the product change was intended (commit or PR says so), passes alone but fails in the suite, fixed waits, test data collisions |
| **PRODUCT** | the test's expectation matches the requirement or docs and the product returns something else; the failure starts with a product commit |
| **UNKNOWN** | the evidence does not decide it; say what would decide it |

Every label cites the **evidence line**: the exact error, stack frame or log line that decided it. No evidence line means UNKNOWN.

## 4. Report

```text
| # | Signature | Count | Example test | Label | Evidence | Next action |
|---|-----------|-------|--------------|-------|----------|-------------|
| 1 | Timeout <N>ms waiting for getByTestId('total') | 7 | cart.spec.ts::adds item | TEST | data-test="total" renamed to "cart-total" in 3f2a1bc | update locator in pages/cart.ts:12 |
```

- Next actions are concrete: a command to run, a file and line to change, or the bug to file with its one-line summary.
- Cover every cluster. If there are too many, cover the largest and state how many clusters and failures remain.
- When the user asks to keep the report, write it to `.qa/triage/<YYYY-MM-DD>.md`. `testcraft:qa-sync` can file PRODUCT clusters to a tracker.
- Several runs of the same suite and a test that passes in some of them: that is a flake question, `testcraft:detect-flake`.
