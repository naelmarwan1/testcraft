---
name: no-sleep-no-retry
description: Use when a test is flaky or timing-dependent, or before adding a sleep, retry, longer timeout or skip to a test. Replaces fixed waits with waits on the real condition and fixes the cause of flakiness instead of hiding it.
---

# No sleep, no retry

A fixed wait, a retry wrapper, a rerun plugin, a raised timeout or a new skip is never the fix. Each one hides the cause and makes the suite slower or blind.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

Use `single_test_command`, with `{path}` and `{name}` filled in, for the loops below.

## Process

1. **Measure the flake.** Turn retries off for the measurement (Playwright `--retries=0`, Cypress `--config retries=0`, pytest `-p no:rerunfailures`, remove `jest.retryTimes`), and for Go add `-count=1` so results are not cached. Run with a Bash timeout of 600000 ms, or in the background:
   ```bash
   log="$(mktemp -d)"; pass=0
   for i in $(seq 20); do if <single test command> >"$log/run-$i.txt" 2>&1; then pass=$((pass+1)); fi; done
   echo "$pass/20 passed; logs in $log"
   ```
   Open `run-1.txt` and confirm the target test executed (for Cypress the whole spec runs). "0 tests", "no tests to run" or "skipped" means the name filter is wrong and the count means nothing. Read a failing run's log before step 2.
   Also run it alone and inside its file or suite. Passing alone but failing in the suite points to order dependence.
2. **Name the condition.** Write one sentence: what is the test really waiting for? An element visible or enabled, a request finished, a row written, a message consumed, a process listening on a port.
3. **Wait on that condition** with the framework's own mechanism. Read `${CLAUDE_PLUGIN_ROOT}/skills/no-sleep-no-retry/references/waits.md` for the idiom per framework.
4. **Check the other common causes** when there is nothing to wait for:
   - shared state between tests: globals, singletons, a reused database row, files
   - order dependence: the test relies on another test's side effects
   - real clock or timezone: freeze or inject time
   - unseeded randomness: seed it or inject it
   - real network or third-party services: stub at the boundary
   - parallel runs colliding on the same test data: make data unique per test
   - animations and transitions: wait for the final state, or disable animations in test config
5. **Prove it.** Rerun the loop at least 3 / (failure rate before) times, minimum 20, with retries still off. Report `n/n passed` with the command. Anything less means the cause is still there. Set `seq 20` and `/20` in the loop to n. If the before result was 20/20, the flake was not reproduced: say so instead of claiming a fix.

## Legitimate exceptions

- **The test is about timing** (debounce, timeout, retry backoff): prefer a fake clock. If real time is unavoidable, keep the wait and add `testcraft: allow <reason>` on the line.
- **Platform-specific skip** (feature absent on one OS): allowed with a reason in the skip and `testcraft: allow <reason>` on the line.
- **Quarantine** of a known-flaky test: only when the user decides it, with the reason and a tracking note, never silently.

Tell the user every time you use an allow comment.

## Self-check

Your report contains:
- the condition, in one sentence;
- the before loop result (for example `14/20 passed`) and the after result (`n/n passed`), with the command;
- `git diff` of the test showing no new sleep, retry, timeout increase or skip, unless an allow comment explains it.
