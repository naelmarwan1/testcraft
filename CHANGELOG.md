# Changelog

## 0.2.0 - 2026-12-19

- New workflow skills: `detect-flake` (run history classified as FLAKY, BROKEN_SINCE, NEW_FAILURE or ALWAYS_FAILS by `scripts/flake_history.py`, with the cause of each flake), `locator-repair` (one resilient locator, never a product change), `coverage-gap` (behaviours mapped to asserting tests, gaps ranked by risk in `.qa/coverage/`) and `plan-to-tests` (plan cases automated by risk, product failures kept red as BUG_FOUND, a Status column in the plan).
- Integrations: `qa-sync` files bug notes, triage clusters, flaky tests, plans and results to GitHub, Jira or a test-management tool, and `triage-failure/references/ci-sources.md` fetches reports from GitHub Actions, GitLab CI or Jenkins. Both use only a signed-in CLI or a connected MCP tool, never tokens; with nothing connected they hand over paste-ready text. New optional `integrations` block in `.qa/profile.json`.
- Shell edits: `hooks/guard_shell.py` compares test files before and after each Bash command and reports focused tests, fixed waits and skips the command added.
- Fixes: signatures keep `test_case_123`, MIME types with `+` and `expected:<200> but was:<500>` status codes; Kotlin builds report language `kotlin`; profile globs accept `{a,b}` and a leading `./`.
- Examples: eight nightly JUnit reports in `examples/pytest-shop/reports/nightly/`. Evals: one case per new skill.

## 0.1.0 - 2026-12-09

- Examples and evals: `examples/pytest-shop` and `examples/playwright-todo` with planted bugs, flaky tests and a red CI report; one `claude plugin eval` case per skill; skill triggers tightened where the evals showed skills being skipped (the using-testcraft index, no-vacuous-asserts, reuse-first and repro-first now lead to evidence-before-done; qa-terse count order and empty-table rule).
- 0.0.2: 10 skills (using-testcraft index, five discipline rules, test-design, triage-failure, bug-to-regression, qa-terse), the test-refuter agent, plugin-root expansion in the session index, several JUnit files per triage run, terminal escape codes stripped before signatures.
- Foundation: stack detection, test-file guard hook, session-start hook, failure signatures, plugin checker, CI.
- Review fixes: guard false positives (`model.fit`), chained `.only`/`.skip`, whole-line diffs, `CLAUDE_PROJECT_DIR` root, fail-open imports; JUnit signatures for Playwright and Go reports; path, id and HTTP-status normalization; BOM handling.
- Known gaps: signature rules can over-match some tokens (`test_case_123`, MIME types with `+`, `expected:<200> but was:<500>`); Kotlin projects report language "java".
- Verified: 119 unit tests on Python 3.9 and 3.12+, `claude plugin validate` passes, every eval at 0.8 or more over three runs (see `docs/evals/v0.1.0.md`).
