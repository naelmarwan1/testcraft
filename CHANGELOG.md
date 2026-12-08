# Changelog

## Unreleased

- Foundation: stack detection, test-file guard hook, session-start hook, failure signatures, plugin checker, CI.
- Review fixes: guard false positives (`model.fit`), chained `.only`/`.skip`, whole-line diffs, `CLAUDE_PROJECT_DIR` root, fail-open imports; JUnit signatures for Playwright and Go reports; path, id and HTTP-status normalization; BOM handling.
- Verified: 77 unit tests on Python 3.9 and 3.15, `claude plugin validate` passes, guard hook blocks a fixed wait in a real headless Claude Code session.
