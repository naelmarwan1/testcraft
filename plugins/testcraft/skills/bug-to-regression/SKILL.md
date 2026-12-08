---
name: bug-to-regression
description: Use when the user wants a failing test that captures a reported bug before it is fixed, or says "write a regression test for this bug". Reproduces the bug, writes the smallest test at the lowest level, proves it fails for the bug's reason and records a bug note. Does not fix the bug.
---

# Bug to regression test

Output: a test that fails today because of the bug and will pass once it is fixed, plus `.qa/bugs/<slug>.md`.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

## Process

1. **Reproduce.** Load `testcraft:repro-first` and follow it. If the bug is not reproduced, stop with **NOT_REPRODUCED** (see Outcomes).
2. **Pick the lowest level that can see the bug:** unit, then API or integration, then UI. State the level and why in one line.
3. **Find the neighbours.** Load `testcraft:reuse-first`. Put the test where similar tests live and follow their style, fixtures and naming.
4. **Write the smallest test** that asserts the **correct** behaviour, the value the code should return or the state it should reach. Name the test after that behaviour. Add a one-line comment pointing to the bug note.
5. **Run the single test.** It must fail, and the failure must show the bug: the actual value is the buggy one.
   - Fails for another reason (import error, fixture crash, wrong selector): that is **RED_WRONG_REASON**. Fix the test and rerun. If you cannot, report why.
6. **Refute.** Dispatch the agent with the Agent tool, `subagent_type: "testcraft:test-refuter"`. Give it the test path and name, the behaviour, the single-test command, and say the test is **expected to fail now because of the bug**. A REFUTED verdict means the assertion is too loose (for example `!= 500` where `== 200` is right): tighten it and repeat from step 5.
7. **Do not fix the bug.** Fixing is the user's next step.
8. **Write the bug note** at `.qa/bugs/<slug>.md` from the template `${CLAUDE_PLUGIN_ROOT}/skills/bug-to-regression/references/bug-note.md`. The slug is the bug title in lowercase words joined by hyphens, at most 50 characters.

## Outcomes

| Outcome | Meaning | What you leave behind |
|---|---|---|
| **RED_CONFIRMED** | Fails for the bug's reason; refuter HOLDS | the test, the bug note |
| **RED_WRONG_REASON** | Fails for another reason and you could not fix it | the test, marked as not yet valid in the note |
| **NOT_REPRODUCED** | Could not reproduce | no test (delete any draft); the note with every attempt and its output |

## Report

```text
Outcome:  RED_CONFIRMED | RED_WRONG_REASON | NOT_REPRODUCED
Test:     <path>::<name>  (level: unit | API | UI, because ...)
Red run:  <command> -> <quoted failing line>
Refuter:  <verdict + one-line reason>
Note:     .qa/bugs/<slug>.md
Next:     fix the bug, then testcraft:evidence-before-done applies (this test green, suite green)
```
