# testcraft

QA discipline for AI coding agents. testcraft is a Claude Code plugin that makes an agent work like a careful test automation engineer: it backs every claim about tests with a real run, proves new tests can fail, and refuses the shortcuts that rot a suite (focused tests, fixed sleeps, blind retries, new skips).

> Status: pre-release (0.0.2). Skills, agent and hooks are in place; examples and evals land in v0.1.0.

## Install

```text
/plugin marketplace add <owner>/testcraft
/plugin install testcraft@testcraft
```

## Skills

Rules, loaded before the matching action (an index is added to every session):

| Skill | Rule |
|---|---|
| `evidence-before-done` | No "tests pass" without the command and its output from this session; every new test seen red once |
| `no-vacuous-asserts` | Every test checks real behaviour; proven by flipping an expected value |
| `no-sleep-no-retry` | Fix flakiness at the cause; wait on conditions, never on time |
| `repro-first` | Reproduce a reported bug before changing anything |
| `reuse-first` | Search for an existing fixture or helper before writing one |

Workflows:

| Skill | Produces |
|---|---|
| `test-design` | `.qa/plans/<slug>.md`: technique-driven, risk-ranked test cases |
| `triage-failure` | A table of failure clusters labelled TEST, PRODUCT, ENV or UNKNOWN, with evidence |
| `bug-to-regression` | A test that fails for the bug's reason, plus `.qa/bugs/<slug>.md` |
| `qa-terse` | Compact PASS/FAIL tables until you say "normal mode" |

Agent: `test-refuter` mutates the code under test to check that a test can actually fail, and always restores it.

## What it does today

- **Guard hook.** When the agent edits a test file, testcraft blocks newly added focused tests (`.only`, `fit`), fixed waits (`time.sleep`, `waitForTimeout`, `cy.wait(2000)`) and new skips (`@pytest.mark.skip`, `@Disabled`, `xit`). Lines that were already there are left alone. To keep a line on purpose, add a comment `testcraft: allow <reason>` on the same line.
- **Stack detection.** testcraft detects pytest, Jest, Vitest, Playwright, Cypress, JUnit, TestNG and Go tests from your repo's files. Override anything in `.qa/profile.json` (see `docs/profile-schema.json`).

## Known limits

- The guard inspects edits made through Claude Code's edit tools. Edits made through shell commands (`sed`, heredocs) are not inspected.
- If the guard itself hits an internal error, it allows the edit. A testcraft bug never blocks your work.
- Profile `test_globs` support `*`, `?` and `**/` only (no `{a,b}` braces or leading `./`).

## License

MIT
