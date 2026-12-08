---
name: evidence-before-done
description: Use before saying tests pass, a bug is fixed, a change works or a new test is valid. Requires the exact command and its output from this session, a red run for every new or changed test, and a refuter check when assertions change.
---

# Evidence before done

A claim about tests is worth exactly the run behind it.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

Use `test_command` for the suite and `single_test_command` for one test (replace `{path}` and `{name}`). If `framework` is `unknown` or `test_command` is null, ask the user once for the command and offer to save it to `.qa/profile.json` as `{"test_command": "..."}`.

## The rule

1. **Run it now.** A claim needs a run in this session, after your last code change. Earlier runs, CI runs you did not see and "should pass" do not count.
2. **Show it.** Quote the command and the decisive output: the summary line with counts, and every failure line. Never paraphrase a result as "all green".
3. **Claim only what you ran.** "The suite passes" needs the whole suite. If you ran one file or one test, say exactly that.
4. **See every new or changed test fail once.** A test never seen red proves nothing. See "Seeing red".
5. **Refute changed assertions.** When your change adds or rewrites assertions, run the `testcraft:test-refuter` agent. See "Refuter".

## When the command does not start

A missing dependency, config error, absent browser or a service that is down is not a test result. Report **ENV** with the output and stop. Do not edit code or tests to get around the environment.

## Seeing red

In order of preference:

1. Write the test before the fix (`testcraft:bug-to-regression` works this way).
2. Break the behaviour on purpose: invert a condition, return a wrong constant, or skip the line under test. Run the single test, see it fail, revert, run it again green. Then run `git diff` and confirm only your intended changes remain.
3. If neither is possible, write "not seen red" and why in your report.

The test must fail **for the right reason**: the failure message is about the behaviour, not an import error, a typo or a fixture crash.

## Refuter

Dispatch the agent with the Agent tool, `subagent_type: "testcraft:test-refuter"`, and give it:
- the test file path and test name,
- the behaviour the test guards, in one sentence,
- the single-test command,
- mode: `normal`, or `regression` for a test that is expected to fail now because of a known bug.
- backup-dir: the directory from `mktemp -d` (see below).

Wait for its verdict before editing any file, and run one refuter at a time. Before dispatch, create a backup directory with `mktemp -d`, pass it to the agent as `backup-dir`, and record `git diff --stat`. When it returns, run `git diff --stat` again. If it differs, or `backup-dir` still holds files, copy each file under `backup-dir` back to the same relative path in the project (never `git checkout`), report it, then delete `backup-dir`.

Act on its verdict:
- **HOLDS**: report it.
- **REFUTED**: strengthen the test, rerun, and refute again. At most two rounds; then report REFUTED with the refuter's reason.
- **UNVERIFIED**: report the test as unverified, with the agent's reason.

## Report format

Your message about the result contains:

```text
Command:  <exact command>
Result:   <quoted summary line>
Failures: <quoted failure lines, or "none">
Red run:  <command + quoted failing line, or "not seen red: <why>">
Refuter:  <HOLDS | REFUTED | UNVERIFIED, when assertions changed>
```

## Stop signs

If you are about to write any of these, run the tests instead:
- "should pass now", "this will fix it", "tests were passing before"
- "trivial change, no need to run"
- a success claim based on a run from before your last edit
