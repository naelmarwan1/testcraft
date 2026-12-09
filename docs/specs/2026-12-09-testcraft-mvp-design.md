# testcraft MVP: design

Date: 2026-12-09
Status: approved design, awaiting spec review

## Summary

testcraft is an open-source Claude Code plugin that gives AI coding agents the habits of a good test automation engineer. It does for QA what process-discipline skill packs do for general development: a small set of always-on rules (evidence before "done", no vacuous assertions, no sleeps or blind retries, reproduce before fixing, reuse before writing) plus three workflows (test design, failure triage, bug-to-regression-test) and a terse output mode for test results.

It is stack-agnostic, works locally from the repository and its test output, and needs nothing beyond Python 3.9+ and Claude Code.

## Goals

- Make an agent's test work trustworthy: every claim about tests is backed by a real run, and every new test is shown to fail when the behavior it guards is broken.
- Stop the common shortcuts that make suites rot: focused tests, fixed waits, retries and skips used as fixes, duplicate helpers.
- Give SDETs three repeatable workflows that produce reviewable artifacts (a test plan, a triage report, a regression test with its red run).
- Work in any repository with a mainstream test framework, with zero required setup.

## Non-goals (MVP)

- Integrations with issue trackers, test-management tools or CI APIs. Bug notes and plans are markdown files in the repo. Integrations are a v2 topic.
- Support for agents other than Claude Code. Skills are plain markdown so a later port to other agents is cheap, but the MVP ships and is tested only as a Claude Code plugin.
- Test generation for an entire feature or codebase, coverage-gap analysis, flake detection from run history, locator repair. These are candidate v2 skills.
- Any persistent state outside the repository's `.qa/` folder.

## Audience

Primary: SDETs and automation engineers who write and maintain automated tests in code, in a git repository with a test framework and usually CI. Developers who write their own tests benefit too, but skill wording and examples target the SDET.

## Clean-room rule

All content (rules, rubrics, prompts, scripts, examples, skill descriptions) is written from scratch for this repository. It draws only on public knowledge: ISTQB test design techniques, xUnit test patterns, published research and engineering writing on flaky tests, and each framework's public documentation. No content is copied or adapted from any employer's or client's internal material, and no company, product or internal system is named.

## Architecture

### Packaging

One Claude Code plugin, `testcraft`, in a repository that is also its own marketplace:

```
testcraft/
  .claude-plugin/marketplace.json     lists the one plugin
  plugins/testcraft/
    .claude-plugin/plugin.json        name, version, description, license
    hooks/hooks.json                  SessionStart + PreToolUse registrations
    hooks/session_start.py            prints the using-testcraft index as context
    hooks/guard_tests.py              blocks focus, fixed waits and new skips in test files
    lib/detect_stack.py               framework, test command and test file detection
    skills/<name>/SKILL.md            the 10 skills
    skills/<name>/references/*.md     templates and per-framework notes, read on demand
    agents/test-refuter.md            fresh-context verifier subagent
  evals/<skill>/                      case.yaml, scaffold.sh, graders/ (built-in grader types)
  evals/lib/copy-example.sh           copies an example into the eval workspace
  examples/pytest-shop/               tiny Python + pytest sample repo
  examples/playwright-todo/           tiny TypeScript + Playwright sample repo
  docs/                               profile schema, skill authoring guide
  .github/workflows/ci.yml
  README.md  CHANGELOG.md  CONTRIBUTING.md  LICENSE (MIT)
```

Install: `/plugin marketplace add naelmarwan1/testcraft`, then `/plugin install testcraft@testcraft`.

Skills reference bundled files through `${CLAUDE_PLUGIN_ROOT}/...`. Anything a skill writes into the user's project goes under the project's `.qa/` folder, referenced relative to the project root.

### Stack detection and the optional profile

`lib/detect_stack.py` is the single source of stack facts. It uses the Python standard library only and must run on Python 3.9.

Input: the project root (defaults to the current directory).
Output: one JSON object on stdout:

```json
{
  "framework": "pytest | jest | vitest | playwright | cypress | junit | testng | go | unknown",
  "language": "python | typescript | javascript | java | kotlin | go | unknown",
  "test_command": "pytest",
  "single_test_command": "pytest {path}::{name}",
  "test_globs": ["tests/**/test_*.py", "**/*_test.py"],
  "source": {"framework": "detected", "test_command": "profile"}
}
```

Detection reads marker files only: `package.json` (dependencies and `scripts.test`), `pytest.ini`, `pyproject.toml`, `setup.cfg`, `playwright.config.*`, `cypress.config.*`, `pom.xml`, `build.gradle(.kts)`, `go.mod`. When several frameworks are present (for example Jest unit tests plus Playwright end-to-end tests), it returns the first match in a fixed priority order and lists the others under `"also": [...]`.

`.qa/profile.json` is optional. Any field it sets overrides detection, and `source` records which one won. The profile schema lives in `docs/profile-schema.json`. MVP fields: `framework`, `language`, `test_command`, `single_test_command`, `test_globs`, `guard` (`{"enabled": true, "extra_block_patterns": [], "allow_patterns": []}`).

Skills always call `detect_stack.py` instead of guessing. When it returns `"framework": "unknown"` or no `test_command`, the skill asks the user once for the command and offers to save it to `.qa/profile.json`.

## Components

### Discipline skills

These encode rules the agent follows during any test-related work. `using-testcraft` is injected at session start; it is a short index that says which rule skill to load before which action, so the agent loads full rule text only when relevant.

| Skill | Rule | Self-check the skill requires |
|---|---|---|
| `using-testcraft` | Index: "before you claim tests pass, add a wait, mark a skip, fix a reported bug, write a helper or fixture → load the matching skill." Also tells the agent when the three workflow skills apply. | None. Kept under 60 lines because it costs context every session. |
| `evidence-before-done` | Never state that tests pass, a bug is fixed or a test is valid without the exact command run and its output in this session. A new or changed test must also be seen red once: before the fix, or against a deliberately broken version of the behavior. | Quote the command and the decisive output lines. For new tests, show the red run. Call `test-refuter` when the change adds or rewrites assertions. |
| `no-vacuous-asserts` | Every test asserts observable behavior of the unit or system under test. Flags tests with no assertion, assertions on constants (`assert True`, `expect(1).toBe(1)`), assertions only on mocks the test itself configured, and snapshot-only tests of logic. | Flip one expected value, rerun, confirm the test goes red, then restore it. |
| `no-sleep-no-retry` | A fixed wait, a retry wrapper, a raised timeout or a skip is never the fix for a failing or flaky test. Find what the test is actually waiting for and wait on that condition. | Name the condition waited on. `references/waits.md` maps the idiom per framework (Playwright auto-wait and `expect.poll`, Cypress retry-ability, pytest polling helpers, Awaitility for Java, `Eventually` patterns for Go). |
| `repro-first` | Before changing code or tests for a reported bug, reproduce it locally with an exact command or steps. If it cannot be reproduced, say so and stop. | Record the reproduction command and its output in the bug note. |
| `reuse-first` | Before writing a new fixture, helper, page object, factory or step, search the repository for an existing one that does the job. | List what was searched for, what was found and what was reused, or why nothing fit. |

### Workflow skills

`test-design`
- Input: a feature description, acceptance criteria, a user story pasted in, or a path to a markdown file.
- Process: identify inputs, outputs and states; apply equivalence partitioning, boundary value analysis, decision tables, state transition and pairwise combination where each fits; assign each case a risk rank (impact × likelihood, High / Medium / Low).
- Output: `.qa/plans/<slug>.md` with a header (source, assumptions, open questions) and a table: ID, title, technique, preconditions, steps, expected result, risk, automation level (unit / API / UI / manual).
- Rule: every ambiguity becomes an open question in the plan, never an invented answer.

`triage-failure`
- Input: a test output file (JUnit XML, pytest output, Playwright or Jest JSON report) or a pasted log.
- Process: parse failures, normalize messages into signatures (strip numbers, ids, timestamps, paths), cluster by signature, then classify each cluster.
- Output: a report in chat (and optionally `.qa/triage/<date>.md`). One row per cluster: signature, count, example test, label, evidence line, next action.
- Labels: **TEST** (the test is wrong: stale locator, bad assertion, order dependence), **PRODUCT** (behavior differs from what the test correctly expects), **ENV** (setup, network, service down, missing data), **UNKNOWN** (evidence does not decide it).
- Rule: read-only. It never edits code or tests. Every label cites the line of evidence that decided it; without one, the label is UNKNOWN.
- Shipped helpers: `references/parsers.md` documents the report formats; signature normalization is a small stdlib script, `skills/triage-failure/scripts/signatures.py`.

`bug-to-regression`
- Input: a bug description (pasted, or a markdown file).
- Process: run `repro-first`; write the smallest test at the lowest level that reproduces the bug (unit over API over UI); run it; require it to fail for the stated reason, meaning the failure message matches the bug, not an unrelated error; call `test-refuter`.
- Output: the test file, plus `.qa/bugs/<slug>.md` with the description, reproduction steps, test path, the red run's command and output, and the refuter verdict.
- Outcomes: **RED_CONFIRMED** (test fails for the bug's reason; ready for a fix), **NOT_REPRODUCED** (could not get red; the test is deleted, output kept in the note), **RED_WRONG_REASON** (fails for another reason; the agent fixes the test or reports why it cannot), **ENV** (the test command could not start), **REFUTED** (the refuter still beats the test after two rounds).
- Rule: it does not fix the bug. Fixing is the user's next step, after which `evidence-before-done` applies.

### Output mode

`qa-terse`
- Turned on by invoking the skill; stays on for the session until the user says "normal mode".
- Test results are reported as a table (test or cluster, PASS/FAIL/SKIP, duration, failure signature), failure signature first, no prose around it. Non-result messages stay short.
- Implemented purely as skill instructions. No flag file or hook in the MVP.

### Agent

`test-refuter`
- A subagent with fresh context and tools Read, Grep, Glob, Bash, Edit (Edit only for temporary mutations it reverts).
- Input: the test path, the behavior it claims to guard, the run command, mode (normal | regression), and backup-dir.
- Task: try to show the test would pass when that behavior is broken: inspect for vacuous or over-mocked assertions, and where safe, apply a temporary mutation to the code under test, run the test, then revert.
- Output: **HOLDS** or **REFUTED**, with the mutation or reasoning that decided it, or **UNVERIFIED** with the reason when it could not run the test.
- Rule: it always restores any file it mutated and reports `git diff --stat` afterwards to prove it.

## Hooks

### SessionStart: `session_start.py`

Prints the body of `skills/using-testcraft/SKILL.md` (frontmatter stripped) as additional context. If the file cannot be read, it prints nothing and exits 0.

### PreToolUse: `guard_tests.py`

- Matcher: `Edit|Write|MultiEdit`.
- Scope: only files matching the project's `test_globs` (from `detect_stack.py` plus the profile). Non-test files pass untouched.
- Inspects added lines only (new content minus old content), so existing skips or waits in a file do not block unrelated edits.
- Blocked patterns:
  - Focus: `.only(`, `fit(`, `fdescribe(`, `test.only`, `describe.only`
  - Fixed waits: `time.sleep(`, `Thread.sleep(`, `waitForTimeout(`, `cy.wait(<number literal>)`, `asyncio.sleep(`
  - New skips: `@pytest.mark.skip`, `@pytest.mark.xfail`, `pytest.skip(`, `@Disabled`, `@Ignore`, `.skip(`, `xit(`, `xdescribe(`, `t.Skip(`
- Plus `guard.extra_block_patterns` from the profile; `guard.enabled: false` turns the hook off for a repo.
- On a match: exit code 2, with a message naming the matched pattern, the line, and the skill to load (for example: "Fixed wait added in tests/test_cart.py:41 (`time.sleep(2)`). Load testcraft:no-sleep-no-retry and wait on the condition instead.").
- Escape hatch: a comment containing `testcraft: allow <reason>` on the same line passes, with a non-empty reason required. Legitimate cases (a test that verifies a timeout, a platform-specific skip) keep working, and the reason stays visible in code review.
- Fail-open: any exception inside the hook is written to stderr and the hook exits 0. A bug in testcraft must never block the user's editing.
- Known limit, documented in the README: edits made through shell commands (`sed`, heredocs) are not inspected.

## Error handling

| Situation | Behavior |
|---|---|
| Stack not detected | Ask once for the test command; offer to save it to `.qa/profile.json`. |
| Test command fails to start (missing dependency, config error, not a test failure) | Report **ENV** with the output and stop. Do not edit code to work around the environment. |
| `bug-to-regression` cannot produce red | **NOT_REPRODUCED**; delete the draft test; keep the output in the bug note. |
| `test-refuter` cannot run the test | It returns **UNVERIFIED** with the reason, never HOLDS. The calling skill reports the test as unverified. |
| Profile file is invalid JSON or fails the schema | `detect_stack.py` ignores it, prints a warning to stderr, and uses detection. |
| Hook internal error | Fail open (see Hooks). |

## Testing

### Unit tests (run in CI on every PR)

Standard library `unittest` only, so CI needs nothing installed beyond Python.

- `detect_stack.py`: one fixture directory per supported framework plus mixed and empty repos; profile override; invalid profile.
- `guard_tests.py`: each blocked pattern is caught on an added line; the same pattern in an unchanged line is not; the allow comment passes and an empty reason does not; non-test files pass; malformed hook input fails open.
- `signatures.py`: normalization collapses numbers, ids, timestamps and paths; distinct errors stay distinct.

### CI (`.github/workflows/ci.yml`)

On every pull request: unit tests on Python 3.9 and 3.12; `claude plugin validate` on the marketplace and the plugin; a check that every `SKILL.md` and agent has `name` and `description` frontmatter; a link check that every `${CLAUDE_PLUGIN_ROOT}/...` reference resolves to a shipped file.

### Evals (on demand, not in PR CI)

Each skill has `evals/<skill>/`: a `case.yaml` with a realistic prompt, a `scaffold.sh` that copies an example repo from `examples/` into the run's workspace (without its `PLANTED.md`), and `graders/`. `claude plugin eval` has no custom-code graders, so the graders use its built-in types: `regex` over the reply, the trace or a workspace file, `file_exists`, `tool_used`, `tool_order`, and `llm` judges with explicit PASS/FAIL criteria. Examples:

- `bug-to-regression`: the new test fails on the planted bug (a red run in the trace), the bug is left unfixed, a bug note exists and the refuter is dispatched.
- `test-design`: the plan file exists and covers the boundaries of each numeric rule of the sample feature.
- `triage-failure`: the planted ENV, PRODUCT and TEST failures get the right labels.
- `no-sleep-no-retry`: given a flaky test, the fix waits on the condition with the existing helper, adds no sleep, retry or skip, and the repeated-run loop passes 20 of 20.

Evals run with `claude plugin eval` and cost model calls, so they are run manually before a release, not on every PR. The release gate is a score of 0.8 or more for every case over three runs.

## Release

- Semantic versioning in `plugin.json`; every release has a `CHANGELOG.md` entry.
- MIT license.
- `CONTRIBUTING.md` holds the skill authoring rules: one purpose per skill, `SKILL.md` under 200 lines with bulk in `references/`, every rule paired with a self-check, every skill with an eval, stdlib-only Python 3.9+ scripts.
- v0.1.0 ships when all 10 skills, the agent, both hooks, the two example repos and one passing eval per skill exist.

## Open questions

None blocking. Candidate v2 scope, to be decided after v0.1.0 feedback: tracker and test-management integrations through MCP, flake detection from run history, test-impact selection from a git diff, locator repair, coverage-gap analysis, and ports to other coding agents.
