---
name: no-vacuous-asserts
description: Use when writing a new test, or writing, changing or reviewing test assertions. Makes every test check observable behaviour of the code under test and proves it with a flip check, the test must go red when the expected value is wrong.
---

# No vacuous asserts

A test that cannot fail is noise that looks like safety.

## What a good assertion checks

- A value, state change or side effect that a caller or user would notice.
- The specific expected value, not just "something came back".
- One behaviour per test, so a failure points at one cause.

## Vacuous patterns: fix on sight

| Pattern | Example | Fix |
|---|---|---|
| No assertion | test calls code, checks nothing | assert the outcome |
| Constant assertion | `assert True`, `expect(1).toBe(1)` | assert on the result |
| Asserting your own mock | mock returns 5, test asserts 5 came back | assert what the unit did with it |
| Assertion that may not run | `for x in []: assert ...`, assert inside an `if` | assert the collection size first, or remove the branch |
| Swallowed failure | `try: ... except AssertionError: pass` | delete the try |
| Too-broad raise check | `pytest.raises(Exception)`, `toThrow()` with no type | name the exception type and message |
| Existence only | `assert result is not None`, `toBeTruthy()` on an object | assert the fields that matter |
| Unawaited async check | `expect(locator).toBeVisible()` without `await`; a returned promise not awaited in Jest | `await` it |
| Blind snapshot | snapshot of computed logic, updated with `-u` without reading the diff | assert explicit values; keep snapshots for markup |

## Mocks

Mock the boundaries: network, clock, randomness, file system, external services. Do not mock the unit under test or its own helpers. Assert on the unit's output, or on the exact arguments it sent to a boundary.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

Use `single_test_command` with `{path}` and `{name}` filled in.

## Self-check: the flip

For a regression test that is expected to fail now, skip the flip: the refuter's regression mode checks it.

For each test you wrote or changed:

1. Change one expected value in the assertion to a wrong one.
2. Run the single test. It must fail, and the message must show expected vs actual.
3. Restore the value. Run it again. It must pass.
4. Report both runs (command + decisive line).

If the test stays green with a wrong expected value, it is vacuous. Fix it before you move on.

Before you report the work, load `testcraft:evidence-before-done` and follow it: it adds the refuter check and the report format.

## Review mode

When asked to review tests, list each vacuous pattern you find as `path:line: <pattern>: <fix>`, then run the flip check on the tests that look weakest.
