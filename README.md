# testcraft

QA discipline for AI coding agents. testcraft is a Claude Code plugin that makes an agent work like a careful test automation engineer: it backs every claim about tests with a real run, proves new tests can fail, and refuses the shortcuts that rot a suite (focused tests, fixed sleeps, blind retries, new skips).

> Status: 0.1.0, the first release. Ten skills, the test-refuter agent, two hooks, two example repos and one eval per skill.

## Install

```text
/plugin marketplace add naelmarwan1/testcraft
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

## Try it on the examples

`examples/` holds two small repositories with problems planted on purpose. Each lists them in its `PLANTED.md`; read that last.

- `examples/pytest-shop`: a Python cart and order library with a pytest suite. It has a pricing bug at a boundary, a flaky test with a fixed sleep, and an untested method.
- `examples/playwright-todo`: a static todo app with a TypeScript Playwright suite. It has a product bug, a stale locator, a flaky test with `waitForTimeout`, and a red CI report to triage.

Open one in Claude Code with testcraft installed and ask for real work, for example "tests/test_orders.py::test_order_completes fails now and then on CI, fix it", "write a regression test for: 10 units get no bulk discount", or "CI went red, the report is reports/ci-junit.xml, what broke?".

## Evals

Each skill has an eval in `evals/` that runs Claude on one of the examples and grades what it did. Evals cost model calls, so they run by hand before a release, not in CI. See `evals/README.md`.

## Known limits

- The guard inspects edits made through Claude Code's edit tools. Edits made through shell commands (`sed`, heredocs) are not inspected.
- If the guard itself hits an internal error, it allows the edit. A testcraft bug never blocks your work.
- Profile `test_globs` support `*`, `?` and `**/` only (no `{a,b}` braces or leading `./`).

## License

MIT
