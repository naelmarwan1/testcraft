# testcraft

QA discipline for AI coding agents. testcraft is a Claude Code plugin that makes an agent work like a careful test automation engineer: it backs every claim about tests with a real run, proves new tests can fail, and refuses the shortcuts that rot a suite (focused tests, fixed sleeps, blind retries, new skips).

> Status: 0.2.0. Fifteen skills, the test-refuter agent, the guard and session hooks, two example repos and one eval per skill.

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
| `triage-failure` | A table of failure clusters labelled TEST, PRODUCT, ENV or UNKNOWN, with evidence; reports can come straight from CI |
| `detect-flake` | Each test across runs labelled FLAKY, BROKEN_SINCE, NEW_FAILURE or ALWAYS_FAILS, with the cause of each flake |
| `locator-repair` | One resilient locator (role, label, test id, text) for a UI test that lost its element, proven green and still able to fail |
| `coverage-gap` | `.qa/coverage/<slug>.md`: behaviours mapped to the tests that assert them, gaps ranked by risk |
| `plan-to-tests` | Tests for a plan's cases, each seen red once; cases the product fails stay red as BUG_FOUND; the plan gets a Status column |
| `bug-to-regression` | A test that fails for the bug's reason, plus `.qa/bugs/<slug>.md` |
| `qa-sync` | Bugs, triage clusters, flaky tests, plans and results filed to GitHub, Jira or a test-management tool |
| `qa-terse` | Compact PASS/FAIL tables until you say "normal mode" |

Agent: `test-refuter` mutates the code under test to check that a test can actually fail, and always restores it.

## How it fits together

The session hook adds a short index to every session. The agent loads a rule skill before the matching action and a workflow skill when you ask for that work. Every skill gets the test commands from `lib/detect_stack.py` and writes its artifacts under `.qa/` in your repository.

```mermaid
flowchart TB
  subgraph session["Claude Code session"]
    start["SessionStart hook<br/>session_start.py"] -->|"injects"| index["using-testcraft index"]
    index -->|"before an action"| rules["Rule skills<br/>evidence-before-done · no-vacuous-asserts<br/>no-sleep-no-retry · repro-first · reuse-first"]
    index -->|"when you ask"| workflows["Workflow skills<br/>test-design · triage-failure · detect-flake<br/>locator-repair · coverage-gap · plan-to-tests<br/>bug-to-regression · qa-sync · qa-terse"]
    rules --> refuter(["test-refuter agent"])
    workflows --> refuter
  end
  rules --> stack["lib/detect_stack.py<br/>+ .qa/profile.json"]
  workflows --> stack
  workflows --> qa[(".qa/ plans · bugs · triage<br/>flake · coverage")]
  edits["Edit / Write / MultiEdit"] --> guard["hooks/guard_tests.py"]
  bash["Bash"] --> shell["hooks/guard_shell.py"]
  guard --> stack
  shell --> stack
```

How the workflows hand work to each other:

```mermaid
flowchart TD
  feature["Feature or story"] --> design["test-design<br/>.qa/plans/"]
  gaps["coverage-gap<br/>.qa/coverage/"] -->|"gaps to close"| design
  design --> p2t["plan-to-tests"]
  report["Bug report"] --> repro["repro-first"] --> b2r["bug-to-regression"]
  ci["Red CI run"] --> triage["triage-failure"]
  runs["Several runs"] --> flake["detect-flake"]
  triage -->|"TEST: element not found"| loc["locator-repair"]
  triage -->|"PRODUCT"| b2r
  flake -->|"FLAKY"| nsnr["no-sleep-no-retry"]
  flake -->|"BROKEN_SINCE"| triage
  p2t -->|"BUG_FOUND"| note[".qa/bugs/ note"]
  b2r --> note
  note --> sync["qa-sync"]
  triage -->|"PRODUCT clusters"| sync
  flake -->|"FLAKY rows"| sync
  p2t -.->|"High-risk cases"| refuter(["test-refuter"])
  b2r -.-> refuter
```

## What it does today

- **Guard hook.** When the agent edits a test file, testcraft blocks newly added focused tests (`.only`, `fit`), fixed waits (`time.sleep`, `waitForTimeout`, `cy.wait(2000)`) and new skips (`@pytest.mark.skip`, `@Disabled`, `xit`). Lines that were already there are left alone. To keep a line on purpose, add a comment `testcraft: allow <reason>` on the same line.
- **Shell edits too.** When a shell command (`sed`, a heredoc, a script) adds one of those lines to a test file, testcraft compares the test files before and after the command and tells the agent to undo it. It cannot stop the command, only report it right after.
- **Integrations without tokens.** `qa-sync` and the CI reference use only what you already have connected: the `gh` or `glab` CLI signed in, or an MCP server for Jira or your test-management tool. testcraft never asks for, reads or stores a token, and shows every issue before filing it. With nothing connected, you get the text ready to paste. Set defaults under `integrations` in `.qa/profile.json`.
- **Stack detection.** testcraft detects pytest, Jest, Vitest, Playwright, Cypress, JUnit, TestNG and Go tests from your repo's files. Override anything in `.qa/profile.json` (see `docs/profile-schema.json`).

### Guard hooks

```mermaid
flowchart TD
  edit["Edit / Write / MultiEdit"] --> testfile{"Test file?<br/>(test_globs)"}
  testfile -->|"no"| allowed["Allowed"]
  testfile -->|"yes"| added["Added lines only"]
  added --> blocked{"Focused test, fixed wait<br/>or new skip?"}
  blocked -->|"no"| allowed
  blocked -->|"yes, with testcraft: allow reason"| allowed
  blocked -->|"yes"| deny["Denied: the message names the line<br/>and the skill to load"]

  bash["Bash command"] --> pre["pre: snapshot added lines of test files<br/>(git diff HEAD + untracked)"]
  pre --> run["The command runs"]
  run --> post["post: diff again"]
  post --> head{"HEAD moved?"}
  head -->|"yes: commit, reset, checkout"| skipped["Not checked"]
  head -->|"no"| fresh{"Blocked lines new<br/>since the snapshot?"}
  fresh -->|"no"| quiet["Nothing to report"]
  fresh -->|"yes"| undo["Agent told to undo them"]
```

Both hooks fail open: an internal error, a missing `python3` or a folder that is not a git repository never blocks your work. `"guard": {"enabled": false}` in `.qa/profile.json` turns both off.

### Integrations

```mermaid
flowchart TB
  subgraph outbound["Out: qa-sync"]
    direction TB
    artifact[".qa/ bug · triage · flake<br/>plan · results"] --> target["Target from .qa/profile.json<br/>integrations, or ask"]
    target --> connected{"Connected MCP tool<br/>or signed-in CLI?"}
    connected -->|"no"| notconn["NOT_CONNECTED<br/>paste-ready draft"]
    connected -->|"yes"| dupe{"Duplicate found?"}
    dupe -->|"yes"| comment["Draft a comment"]
    dupe -->|"no"| issue["Draft a new item"]
    comment --> yes{"You say yes?"}
    issue --> yes
    yes -->|"no"| declined["DECLINED"]
    yes -->|"yes"| filed["FILED or UPDATED<br/>Tracker: key written back"]
  end
  subgraph inbound["In: CI reports"]
    direction TB
    gh["gh run download"] --> tmp["mktemp folder<br/>outside the project"]
    gl["glab job artifact"] --> tmp
    jenkins["Jenkins MCP tool"] --> tmp
    tmp --> readers["triage-failure<br/>detect-flake"]
  end
```

## Try it on the examples

`examples/` holds two small repositories with problems planted on purpose. Each lists them in its `PLANTED.md`; read that last.

- `examples/pytest-shop`: a Python cart and order library with a pytest suite. It has a pricing bug at a boundary, a flaky test with a fixed sleep, an untested method, and eight nightly reports that hold a flake and a regression.
- `examples/playwright-todo`: a static todo app with a TypeScript Playwright suite. It has a product bug, a stale locator, a flaky test with `waitForTimeout`, and a red CI report to triage.

Open one in Claude Code with testcraft installed and ask for real work, for example "tests/test_orders.py::test_order_completes fails now and then on CI, fix it", "write a regression test for: 10 units get no bulk discount", "CI went red, the report is reports/ci-junit.xml, what broke?", "which tests in reports/nightly/ are flaky?", "what in shop/ is untested?" or "the clear completed test times out since 0.3.0, fix it".

## Evals

Each skill has an eval in `evals/` that runs Claude on one of the examples and grades what it did. Evals cost model calls, so they run by hand before a release, not in CI. See `evals/README.md`.

## Known limits

- Edits made through shell commands are reported after the command ran, not blocked. They are checked only in a git repository with at least one commit, and not when the command moved `HEAD` (commit, reset, checkout).
- If the guard itself hits an internal error, it allows the edit. A testcraft bug never blocks your work.
- Profile `test_globs` support `*`, `?`, `**/`, one level of `{a,b}` and a leading `./`; nested braces are not supported.
- Test-management tools differ: `qa-sync` maps fields and reads each MCP tool's schema, but has been checked with no specific tool.

## License

MIT
