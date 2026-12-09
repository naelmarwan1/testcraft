---
name: repro-first
description: Use when asked to fix, investigate or test a reported bug, before changing any code or test. Reproduces the bug with an exact command or steps and records the output, or stops with NOT_REPRODUCED and what is missing.
---

# Reproduce first

A fix for a bug you have not seen is a guess.

## Process

1. **Restate the bug** in four lines: expected, actual, where (screen, endpoint, function), and the inputs or data. Fill gaps from the code and the repo. If a gap has no reasonable default, ask the user one question, listing all gaps at once.
2. **Choose the smallest way to trigger it**, in this order:
   - an existing test that already covers the path (run it);
   - a short script or REPL call against the function;
   - an HTTP request (`curl`) against a local or test environment the user named;
   - UI steps, scripted or manual.
3. **Run it** and capture the output that shows the actual behaviour.
4. **Reproduced:** create the bug note at `.qa/bugs/<slug>.md` from `${CLAUDE_PLUGIN_ROOT}/skills/bug-to-regression/references/bug-note.md`. The slug is the bug title in lowercase words joined by hyphens, at most 50 characters. Fill Report, Expected vs actual, Environment and Reproduction (exact command and decisive output lines); write "unknown" in sections you cannot fill yet. Set Outcome to REPRODUCED. Then continue with the fix, test or investigation you were asked for.
5. **Not reproduced after honest attempts:** stop. Report **NOT_REPRODUCED**, list every attempt and its result, and say what would let you reproduce it: data, environment, version, or more steps from the reporter. Record the same in the bug note (create it as in step 4). Do not change code "just in case".

## Rules

- Reproduce against the code as it is now, before any edit of yours. Do not stash or revert anything; record `git status --short` in the bug note's Environment section.
- Never point a reproduction at a production system. Use local or test environments the user named.
- A reproduction is a command or steps someone else can rerun and get the same output. "I can see in the code that..." is a hypothesis, not a reproduction.

## Self-check

Your report contains the reproduction command or steps and the quoted output showing the bug, or the NOT_REPRODUCED list of attempts.

If you go on to fix the bug, load `testcraft:evidence-before-done` before you report the fix: the same command must now show the expected result.
