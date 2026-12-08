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
   - Passes: the test does not reach the bug. Try the next level up (step 2). If no level goes red, the outcome is **NOT_REPRODUCED**: delete the draft test.
   - The command does not start (missing dependency, service down): report **ENV** with the output and stop.
6. **Refute.** Dispatch the agent with the Agent tool, `subagent_type: "testcraft:test-refuter"`. Give it the test path and name, the behaviour, the single-test command, and give mode: regression. A REFUTED verdict means the assertion is too loose (for example `!= 500` where `== 200` is right): tighten it and repeat from step 5. At most two rounds; then report REFUTED with the refuter's reason.
   Wait for its verdict before editing any file, and run one refuter at a time. Before dispatch, create a backup directory with `mktemp -d`, pass it to the agent as `backup-dir`, and record `git diff --stat`. When it returns, run `git diff --stat` again. If it differs, or `backup-dir` still holds files, copy each file under `backup-dir` back to the same relative path in the project (never `git checkout`), report it, then delete `backup-dir`.
7. **Do not fix the bug in this workflow.** If the user also asked for the fix, make it after the report, then apply `testcraft:evidence-before-done`.
8. **Complete the bug note** repro-first started at `.qa/bugs/<slug>.md` (same file; never recreate it): fill the Regression test section and set the Outcome. The template is `${CLAUDE_PLUGIN_ROOT}/skills/bug-to-regression/references/bug-note.md`.

## Outcomes

| Outcome | Meaning | What you leave behind |
|---|---|---|
| **RED_CONFIRMED** | Fails for the bug's reason; refuter HOLDS (or UNVERIFIED, stated in the report and the note) | the test, the bug note |
| **RED_WRONG_REASON** | Fails for another reason and you could not fix it | the test, marked as not yet valid in the note |
| **NOT_REPRODUCED** | Could not reproduce | no test (delete any draft); the note with every attempt and its output |
| **ENV** | The test command could not start (missing dependency, service down); output attached | the output in the bug note |
| **REFUTED** | The refuter still found the test passing a wrong implementation after two rounds | the test, the refuter's reason in the bug note |

## Report

```text
Outcome:  RED_CONFIRMED | RED_WRONG_REASON | NOT_REPRODUCED | ENV | REFUTED
Test:     <path>::<name>  (level: unit | API | UI, because ...)
Red run:  <command> -> <quoted failing line>
Refuter:  <verdict + one-line reason>
Note:     .qa/bugs/<slug>.md
Next:     fix the bug, then testcraft:evidence-before-done applies (this test green, suite green); the test is red by design, so do not commit it before the fix
```
