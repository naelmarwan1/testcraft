---
name: detect-flake
description: Use when the user asks whether a test is flaky, which tests are flaky, or why a test "fails now and then", or shares several CI runs or reports of the same suite. Read-only. Classifies each test across runs as FLAKY, BROKEN_SINCE, NEW_FAILURE or ALWAYS_FAILS, names the cause of each flaky test with evidence and a next action.
---

# Detect flaky tests

Read-only: never edit code or tests in this skill. A flaky test passes and fails on the same code. A test that started failing and kept failing is a regression, not a flake: keep them apart.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

## 1. Get the history

- **Several JUnit reports** (one per run): sort them oldest first, by run date, not by file name alone when names do not sort by date.
- **Reports in CI:** fetch them with `${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/references/ci-sources.md`. Fetch at least 5 runs of the same branch and workflow.
- **One test, no history:** ask the user before running anything, then rerun it alone N times (default 20) with `single_test_command` and count:
  ```bash
  pass=0; for i in $(seq 20); do <single test command> >/dev/null 2>&1 && pass=$((pass+1)); done; echo "$pass/20 passed"
  ```
  Then run it inside its file or suite the same way. Fails only in the suite: suspect order dependence.

## 2. Classify

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/detect-flake/scripts/flake_history.py" --junit <run1.xml> <run2.xml> ...
```

It lists every test that failed at least once, most suspicious first, with `verdict`, `fail_runs`, `flips`, `since_run` and normalized failure `signatures`.

| Verdict | Meaning | Next step |
|---|---|---|
| **FLAKY** | a failure later followed by a pass | find the cause (step 3) |
| **BROKEN_SINCE** run k | passed, then failed in every run from run k | a regression: diff what changed between run k-1 and k; hand it to `testcraft:triage-failure` |
| **NEW_FAILURE** | only the latest run failed | undecided: rerun it (with the user's OK) |
| **ALWAYS_FAILS** | failed in every run it ran | broken, not flaky: `testcraft:triage-failure` |

A test with two or more different signatures across its failures may have two problems: say so.

## 3. Find the cause of each FLAKY test

Read the failing test, the code it exercises and one full failure body. Name one cause class and quote the **evidence line** that decided it:

| Cause | Typical evidence |
|---|---|
| **Timing / async** | a fixed sleep or wait shorter than the work it waits for; an assertion right after an async call; a timeout in the message |
| **Order / shared state** | passes alone, fails in the suite; module-level or class-level state; a fixture with a wide scope that tests mutate |
| **Test data collision** | fixed ids, emails or names reused across tests or parallel workers; unique-constraint errors |
| **Randomness / clock** | `random`, `uuid`, `now()`, time zones or dates near midnight or month end without a seed or a fixed clock |
| **Resource / environment** | ports in use, connection resets, slow CI machines, rate limits; failures cluster on one runner or time |
| **UNKNOWN** | the evidence does not decide it; say what would (a rerun count, a run log, a trace) |

Every cause cites its evidence line. No evidence line means UNKNOWN.

## 4. Report

```text
Runs: 8 (run-01 ... run-08), oldest first
| Test | Verdict | Fails/runs | Flips | Cause | Evidence | Next action |
|------|---------|-----------|-------|-------|----------|-------------|
| tests/test_x.py::test_y | FLAKY | 3/8 (2,5,7) | 6 | Timing / async | tests/test_x.py:12 `time.sleep(0.09)`; the work takes up to 0.12 s | wait on the state with tests/support/waiting.py |
| tests/test_z.py::test_w | BROKEN_SINCE 6 | 3/8 | 1 | regression | `DID NOT RAISE` in runs 6-8 | compare runs 5 and 6; testcraft:triage-failure |
```

- Next actions are concrete: a helper to reuse, a fixture scope to change, a seed to set, a command to run.
- Fixing a flaky test is a separate step that follows `testcraft:no-sleep-no-retry`. Never suggest a retry, a longer timeout or a skip as the fix.
- When the user asks to keep the report, write it to `.qa/flake/<YYYY-MM-DD>.md`. `testcraft:qa-sync` can file FLAKY rows to a tracker.
