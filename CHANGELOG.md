# Changelog

## Unreleased

- Examples and evals: `examples/pytest-shop` and `examples/playwright-todo` with planted bugs, flaky tests and a red CI report; one `claude plugin eval` case per skill; skill triggers tightened where the evals showed skills being skipped (the using-testcraft index, no-vacuous-asserts, reuse-first and repro-first now lead to evidence-before-done; qa-terse count order and empty-table rule).
- 0.0.2: 10 skills (using-testcraft index, five discipline rules, test-design, triage-failure, bug-to-regression, qa-terse), the test-refuter agent, plugin-root expansion in the session index, several JUnit files per triage run, terminal escape codes stripped before signatures.
- Foundation: stack detection, test-file guard hook, session-start hook, failure signatures, plugin checker, CI.
- Review fixes: guard false positives (`model.fit`), chained `.only`/`.skip`, whole-line diffs, `CLAUDE_PROJECT_DIR` root, fail-open imports; JUnit signatures for Playwright and Go reports; path, id and HTTP-status normalization; BOM handling.
- Known gaps: signature rules can over-match some tokens (`test_case_123`, MIME types with `+`, `expected:<200> but was:<500>`); Kotlin projects report language "java".
- Verified: 77 unit tests on Python 3.9 and 3.15, `claude plugin validate` passes, guard hook blocks a fixed wait in a real headless Claude Code session.
