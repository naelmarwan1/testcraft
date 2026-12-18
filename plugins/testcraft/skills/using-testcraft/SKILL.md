---
name: using-testcraft
description: Index of the testcraft QA rules, loaded at session start. Use it to pick the testcraft skill to load before claiming tests pass, changing assertions, adding a wait or skip, fixing a reported bug, writing a test helper, or doing test design, triage or regression-test work.
---

# testcraft

testcraft makes test work trustworthy. Before each action below, load the named skill with the Skill tool and follow it. A skill already loaded in this session needs no reload.

## Rules: load before you act

| Before you... | Load |
|---|---|
| say tests pass, a bug is fixed or a test is valid, or report back on any task that added or changed tests | `testcraft:evidence-before-done` |
| write a new test, or write or change an assertion | `testcraft:no-vacuous-asserts` |
| add a sleep, retry, longer timeout or skip, or touch a flaky test | `testcraft:no-sleep-no-retry` |
| change code or tests because of a reported bug | `testcraft:repro-first` |
| write a fixture, helper, page object, factory or step | `testcraft:reuse-first` |

Writing a new test usually takes three: `reuse-first` before the code, `no-vacuous-asserts` while writing it, `evidence-before-done` before you report.

## Workflows: load when the user asks for this work

| The user wants... | Load |
|---|---|
| test cases or a test plan for a feature, story or API | `testcraft:test-design` |
| to know why tests failed (report, log, CI output) | `testcraft:triage-failure` |
| to know which tests are flaky, or why one fails now and then | `testcraft:detect-flake` |
| a UI test fixed that cannot find an element | `testcraft:locator-repair` |
| to know what is untested or how well something is covered | `testcraft:coverage-gap` |
| a plan or a whole feature turned into tests | `testcraft:plan-to-tests` |
| a failing test that captures a bug | `testcraft:bug-to-regression` |
| a bug, plan or result filed to GitHub, Jira or a test-management tool | `testcraft:qa-sync` |
| terse PASS/FAIL result tables | `testcraft:qa-terse` |

## Stack facts

Never guess the test command. Run:

`python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"`

It prints the framework, `test_command`, `single_test_command` (with `{path}` and `{name}` placeholders) and test file globs. `.qa/profile.json` in the project overrides it.

If `framework` is `unknown` or `test_command` is null, ask the user once for the suite and single-test commands and offer to save them to `.qa/profile.json`. If a test command fails to start (missing dependency, config error, service down), report **ENV** with the output and stop; do not edit code to work around it.

## The guard hook

testcraft blocks newly added focused tests, fixed waits and skips in test files, and reports the ones a shell command adds. When it does:
- Do not route around it (another sleep function, a shell edit, renaming). Load the skill the message names and fix the cause.
- Add `testcraft: allow <reason>` on the line only when the construct is the point of the test or a testcraft reference prescribes it (the waits.md polling helper), and tell the user you did.

## When a rule cannot be met

No rule is a reason to stop helping. If you cannot run tests here, say so plainly and list what stays unverified.
