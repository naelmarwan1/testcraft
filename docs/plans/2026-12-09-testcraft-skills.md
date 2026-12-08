# testcraft skills and agent Implementation Plan (plan 2 of 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use general-toolkit:subagent-driven-development (recommended) or general-toolkit:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the 10 testcraft skills, their reference files and the `test-refuter` agent, plus two small script changes they need, all guarded by structural tests.

**Architecture:** Skills are markdown under `plugins/testcraft/skills/<name>/SKILL.md`, auto-discovered by Claude Code. Bulk material (wait idioms, report formats, templates) lives in `skills/<name>/references/` and is linked with `${CLAUDE_PLUGIN_ROOT}/...`. `using-testcraft` is the always-loaded index injected by the session-start hook; the other skills load on demand. Skills get stack facts only from `lib/detect_stack.py` (plan 1). `tests/test_skills.py` enforces the skill set, frontmatter, size limits and index completeness; `scripts/check_plugin.py` (plan 1) enforces that every `${CLAUDE_PLUGIN_ROOT}` link resolves.

**Tech Stack:** Markdown skills and agent definitions for Claude Code, Python 3.9+ stdlib for tests and the two script changes.

**Spec:** `docs/specs/2026-12-09-testcraft-mvp-design.md` (sections "Components" and "Error handling").

**Builds on:** plan 1 (merged to `main`): `lib/detect_stack.py`, `hooks/guard_tests.py`, `hooks/session_start.py`, `skills/triage-failure/scripts/signatures.py`, `scripts/check_plugin.py`.

**Out of scope:** example repos, evals and the v0.1.0 release (plan 3).

**Clean-room rule (applies to every task):** write everything from scratch from public knowledge (framework docs, ISTQB techniques, xUnit patterns). Do not copy or adapt text, structure or names from any employer's or client's material, and do not name any company or internal system.

**Writing rule for skill text:** every rule pairs with a check the agent can run and show. Imperative voice, short sentences, no filler. `SKILL.md` stays under 200 lines; `using-testcraft/SKILL.md` under 60.

---

## File map

| File | Responsibility |
|---|---|
| `tests/test_skills.py` | Structural checks for skills, agent, index and session-hook output |
| `plugins/testcraft/hooks/session_start.py` | Modify: substitute `${CLAUDE_PLUGIN_ROOT}` in the injected index |
| `plugins/testcraft/skills/triage-failure/scripts/signatures.py` | Modify: `--junit` takes one or more files |
| `plugins/testcraft/skills/using-testcraft/SKILL.md` | Session index: which skill to load before which action |
| `plugins/testcraft/skills/evidence-before-done/SKILL.md` | Run-and-show rule, red runs, refuter call |
| `plugins/testcraft/skills/no-vacuous-asserts/SKILL.md` | Assertion strength rule and flip check |
| `plugins/testcraft/skills/no-sleep-no-retry/SKILL.md` + `references/waits.md` | Flake handling; condition waits per framework |
| `plugins/testcraft/skills/bug-to-regression/SKILL.md` + `references/bug-note.md` | Bug to red test; shared bug note template |
| `plugins/testcraft/skills/repro-first/SKILL.md` | Reproduce before changing anything |
| `plugins/testcraft/skills/reuse-first/SKILL.md` | Search before writing helpers |
| `plugins/testcraft/skills/test-design/SKILL.md` + `references/plan-template.md` | Technique-driven test plans |
| `plugins/testcraft/skills/triage-failure/SKILL.md` + `references/parsers.md` | Read-only failure classification |
| `plugins/testcraft/skills/qa-terse/SKILL.md` | Compact result output mode |
| `plugins/testcraft/agents/test-refuter.md` | Fresh-context mutation-based test verifier |
| `README.md`, `CHANGELOG.md`, `plugins/testcraft/.claude-plugin/plugin.json` | Docs and version 0.0.2 |

---

### Task 0: Branch

- [ ] **Step 1: Create the working branch**

```bash
cd <repo>
git switch main
git status --short
git switch -c feat/skills
```

Expected: empty status, then `Switched to a new branch 'feat/skills'`.

---

### Task 1: Structural tests for skills (red until Task 11)

**Files:**
- Create: `tests/test_skills.py`

- [ ] **Step 1: Write the tests**

`tests/test_skills.py`:

```python
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "testcraft"
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(PLUGIN / "hooks"))
import check_plugin  # noqa: E402
import session_start  # noqa: E402

INDEX = "using-testcraft"
EXPECTED = {
    INDEX, "evidence-before-done", "no-vacuous-asserts", "no-sleep-no-retry", "repro-first",
    "reuse-first", "test-design", "triage-failure", "bug-to-regression", "qa-terse",
}
NEEDS_STACK_FACTS = {"evidence-before-done", "no-vacuous-asserts", "no-sleep-no-retry", "bug-to-regression", "triage-failure"}


def skill_text(name):
    return (PLUGIN / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


class SkillsTest(unittest.TestCase):
    def test_expected_skills_exist(self):
        found = {p.parent.name for p in (PLUGIN / "skills").glob("*/SKILL.md")}
        self.assertEqual(found, EXPECTED)

    def test_frontmatter_name_matches_folder_and_has_description(self):
        for name in sorted(EXPECTED):
            with self.subTest(skill=name):
                fields = check_plugin.frontmatter(skill_text(name))
                self.assertIsNotNone(fields)
                self.assertEqual(fields.get("name"), name)
                self.assertGreaterEqual(len(fields.get("description", "")), 60)
                self.assertLessEqual(len(fields.get("description", "")), 400)

    def test_size_limits(self):
        for name in sorted(EXPECTED):
            with self.subTest(skill=name):
                limit = 60 if name == INDEX else 200
                self.assertLess(len(skill_text(name).splitlines()), limit)

    def test_index_names_every_other_skill(self):
        index = skill_text(INDEX)
        for name in sorted(EXPECTED - {INDEX}):
            with self.subTest(skill=name):
                self.assertIn(f"testcraft:{name}", index)

    def test_stack_dependent_skills_call_detect_stack(self):
        for name in sorted(NEEDS_STACK_FACTS):
            with self.subTest(skill=name):
                self.assertIn("${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py", skill_text(name))

    def test_refuter_agent(self):
        text = (PLUGIN / "agents" / "test-refuter.md").read_text(encoding="utf-8")
        fields = check_plugin.frontmatter(text)
        self.assertEqual(fields.get("name"), "test-refuter")
        self.assertGreaterEqual(len(fields.get("description", "")), 60)
        self.assertIn("Bash", fields.get("tools", ""))
        for verdict in ("HOLDS", "REFUTED", "UNVERIFIED"):
            self.assertIn(verdict, text)

    def test_skills_that_verify_tests_call_the_refuter(self):
        for name in ("evidence-before-done", "bug-to-regression"):
            with self.subTest(skill=name):
                self.assertIn("testcraft:test-refuter", skill_text(name))

    def test_session_hook_injects_the_real_index(self):
        output = session_start.build_output(session_start.SKILL)
        self.assertIsNotNone(output)
        self.assertIn("testcraft:evidence-before-done", output)
        self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", output)

    def test_plugin_checks_pass(self):
        self.assertEqual(check_plugin.check(PLUGIN), [])

    def test_no_local_paths_in_plugin(self):
        for path in PLUGIN.rglob("*"):
            if path.is_file() and path.suffix in (".md", ".json", ".py"):
                with self.subTest(path=str(path.relative_to(PLUGIN))):
                    self.assertNotIn("/Users/", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run to see it fail**

Run: `python3 -m unittest tests.test_skills -v`
Expected: FAIL / ERROR on `test_expected_skills_exist`, `test_refuter_agent`, `test_session_hook_injects_the_real_index` and the per-skill subtests (no skill files yet). `test_plugin_checks_pass` and `test_no_local_paths_in_plugin` pass.

- [ ] **Step 3: Commit**

```bash
git add tests/test_skills.py
git commit -m "test: structural checks for the skill set (red until skills land)"
```

---

### Task 2: Script changes the skills need

**Files:**
- Modify: `plugins/testcraft/hooks/session_start.py`
- Modify: `plugins/testcraft/skills/triage-failure/scripts/signatures.py`
- Test: `tests/test_session_start.py`, `tests/test_signatures.py`

The index is injected as raw text, so `${CLAUDE_PLUGIN_ROOT}` in it would reach the agent unexpanded. Maven and Gradle write one JUnit file per test class, so `triage-failure` needs several reports in one run.

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_session_start.py`, inside `class SessionStartTest`, after `test_bom_prefixed_skill`:

```python
    def test_plugin_root_placeholder_is_expanded(self):
        path = self.dir / "SKILL.md"
        path.write_text("---\nname: x\ndescription: y\n---\nRun ${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py\n", encoding="utf-8")
        context = json.loads(session_start.build_output(path))["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, f"Run {session_start.PLUGIN_ROOT}/lib/detect_stack.py")
```

Add to `tests/test_signatures.py`, inside `class JunitTest`, after `test_cli_junit`:

```python
    def test_cli_accepts_several_junit_files(self):
        one = Path(self._tmp.name) / "TEST-a.xml"
        two = Path(self._tmp.name) / "TEST-b.xml"
        body = '<testsuite><testcase classname="{0}" name="t"><failure message="boom 42"/></testcase></testsuite>'
        one.write_text(body.format("a"), encoding="utf-8")
        two.write_text(body.format("b"), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = signatures.main(["--junit", str(one), str(two)])
        self.assertEqual(code, 0)
        clusters = json.loads(out.getvalue())
        self.assertEqual([(c["count"], c["tests"]) for c in clusters], [(2, ["a.t", "b.t"])])
```

- [ ] **Step 2: Run to see them fail**

Run: `python3 -m unittest tests.test_session_start tests.test_signatures -v`
Expected: `test_plugin_root_placeholder_is_expanded` ERROR (`AttributeError: ... no attribute 'PLUGIN_ROOT'`); `test_cli_accepts_several_junit_files` exits with `error: unrecognized arguments` (SystemExit 2).

- [ ] **Step 3: Implement**

In `plugins/testcraft/hooks/session_start.py`, replace:

```python
SKILL = Path(__file__).resolve().parent.parent / "skills" / "using-testcraft" / "SKILL.md"
```

with:

```python
PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL = PLUGIN_ROOT / "skills" / "using-testcraft" / "SKILL.md"
```

and in `build_output`, replace:

```python
    body = strip_frontmatter(text).strip()
```

with:

```python
    # Hook output is not expanded by Claude Code, so resolve the plugin-root placeholder here.
    body = strip_frontmatter(text).strip().replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT))
```

In `plugins/testcraft/skills/triage-failure/scripts/signatures.py`, replace:

```python
    parser.add_argument("--junit", help="JUnit XML report")
```

with:

```python
    parser.add_argument("--junit", nargs="+", help="one or more JUnit XML reports")
```

and replace:

```python
            failures = parse_junit(args.junit)
```

with:

```python
            failures = [f for path in args.junit for f in parse_junit(path)]
```

Also change the usage line in the module docstring from `signatures.py --junit report.xml   parse a JUnit XML report` to `signatures.py --junit a.xml [b.xml ...]   parse one or more JUnit XML reports`.

- [ ] **Step 4: Run to see them pass**

Run: `python3 -m unittest tests.test_session_start tests.test_signatures -v`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add plugins/testcraft/hooks/session_start.py plugins/testcraft/skills/triage-failure/scripts/signatures.py tests/test_session_start.py tests/test_signatures.py
git commit -m "feat: expand plugin root in session index; signatures takes several JUnit files"
```

---

### Task 3: `using-testcraft` (the session index)

**Files:**
- Create: `plugins/testcraft/skills/using-testcraft/SKILL.md`

- [ ] **Step 1: Write the skill**

````markdown
---
name: using-testcraft
description: Index of the testcraft QA rules, loaded at session start. Use it to pick the testcraft skill to load before claiming tests pass, changing assertions, adding a wait or skip, fixing a reported bug, writing a test helper, or doing test design, triage or regression-test work.
---

# testcraft

testcraft makes test work trustworthy. Before each action below, load the named skill with the Skill tool and follow it. A skill already loaded in this session needs no reload.

## Rules: load before you act

| Before you... | Load |
|---|---|
| say tests pass, a bug is fixed, or a test is valid | `testcraft:evidence-before-done` |
| write or change an assertion | `testcraft:no-vacuous-asserts` |
| add a sleep, retry, longer timeout or skip, or touch a flaky test | `testcraft:no-sleep-no-retry` |
| change code or tests because of a reported bug | `testcraft:repro-first` |
| write a fixture, helper, page object, factory or step | `testcraft:reuse-first` |

## Workflows: load when the user asks for this work

| The user wants... | Load |
|---|---|
| test cases or a test plan for a feature, story or API | `testcraft:test-design` |
| to know why tests failed (report, log, CI output) | `testcraft:triage-failure` |
| a failing test that captures a bug | `testcraft:bug-to-regression` |
| terse PASS/FAIL result tables | `testcraft:qa-terse` |

## Stack facts

Never guess the test command. Run:

`python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"`

It prints the framework, `test_command`, `single_test_command` (with `{path}` and `{name}` placeholders) and test file globs. `.qa/profile.json` in the project overrides it.

## The guard hook

testcraft blocks newly added focused tests, fixed waits and skips in test files. When it blocks an edit:
- Do not route around it (another sleep function, a shell edit, renaming). Load the skill the message names and fix the cause.
- Add `testcraft: allow <reason>` on the line only when the construct is the point of the test, and tell the user you did.

## When a rule cannot be met

No rule is a reason to stop helping. If you cannot run tests here, say so plainly and list what stays unverified.
````

- [ ] **Step 2: Check it**

Run: `wc -l plugins/testcraft/skills/using-testcraft/SKILL.md && python3 scripts/check_plugin.py`
Expected: fewer than 60 lines; `check_plugin: 0 problem(s)` (the `${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py` link resolves).

- [ ] **Step 3: Commit**

```bash
git add plugins/testcraft/skills/using-testcraft
git commit -m "feat: using-testcraft session index"
```

---

### Task 4: `evidence-before-done` and `no-vacuous-asserts`

**Files:**
- Create: `plugins/testcraft/skills/evidence-before-done/SKILL.md`
- Create: `plugins/testcraft/skills/no-vacuous-asserts/SKILL.md`

- [ ] **Step 1: Write `evidence-before-done`**

````markdown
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
- for a regression test that is expected to fail now: say so.

Act on its verdict:
- **HOLDS**: report it.
- **REFUTED**: strengthen the test, rerun, and refute again.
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
````

- [ ] **Step 2: Write `no-vacuous-asserts`**

````markdown
---
name: no-vacuous-asserts
description: Use when writing, changing or reviewing test assertions. Makes every test check observable behaviour of the code under test and proves it with a flip check, the test must go red when the expected value is wrong.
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

For each test you wrote or changed:

1. Change one expected value in the assertion to a wrong one.
2. Run the single test. It must fail, and the message must show expected vs actual.
3. Restore the value. Run it again. It must pass.
4. Report both runs (command + decisive line).

If the test stays green with a wrong expected value, it is vacuous. Fix it before you move on.

## Review mode

When asked to review tests, list each vacuous pattern you find as `path:line: <pattern>: <fix>`, then run the flip check on the tests that look weakest.
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/evidence-before-done/SKILL.md plugins/testcraft/skills/no-vacuous-asserts/SKILL.md && python3 scripts/check_plugin.py`
Expected: each under 200 lines; `check_plugin: 0 problem(s)`.

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/evidence-before-done plugins/testcraft/skills/no-vacuous-asserts
git commit -m "feat: evidence-before-done and no-vacuous-asserts skills"
```

---

### Task 5: `no-sleep-no-retry` and its wait reference

**Files:**
- Create: `plugins/testcraft/skills/no-sleep-no-retry/SKILL.md`
- Create: `plugins/testcraft/skills/no-sleep-no-retry/references/waits.md`

- [ ] **Step 1: Write the skill**

````markdown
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

1. **Measure the flake.** Run the single test 20 times and count failures:
   ```bash
   pass=0; for i in $(seq 20); do <single test command> >/dev/null 2>&1 && pass=$((pass+1)); done; echo "$pass/20 passed"
   ```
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
5. **Prove it.** Rerun the 20-run loop. Report `20/20 passed` with the command. Anything less means the cause is still there.

## Legitimate exceptions

- **The test is about timing** (debounce, timeout, retry backoff): prefer a fake clock. If real time is unavoidable, keep the wait and add `testcraft: allow <reason>` on the line.
- **Platform-specific skip** (feature absent on one OS): allowed with a reason in the skip and `testcraft: allow <reason>` on the line.
- **Quarantine** of a known-flaky test: only when the user decides it, with the reason and a tracking note, never silently.

Tell the user every time you use an allow comment.

## Self-check

Your report contains:
- the condition, in one sentence;
- the before loop result (for example `14/20 passed`) and the after result `20/20 passed`, with the command;
- `git diff` of the test showing no new sleep, retry, timeout increase or skip, unless an allow comment explains it.
````

- [ ] **Step 2: Write `references/waits.md`**

````markdown
# Waiting on conditions, per framework

Wait for the state the test needs, never for a number of milliseconds.

## Playwright (TypeScript)

- Locator actions auto-wait for the element to be attached, visible, stable and enabled: `await page.getByRole('button', { name: 'Save' }).click()`.
- Web-first assertions retry until they pass or time out: `await expect(page.getByTestId('total')).toHaveText('3 items')`, `toBeVisible()`, `toHaveURL(/\/cart$/)`, `toHaveCount(2)`.
- Wait for a network response tied to the action:
  ```ts
  const saved = page.waitForResponse(r => r.url().includes('/api/cart') && r.ok());
  await page.getByRole('button', { name: 'Save' }).click();
  await saved;
  ```
- Poll a non-UI value: `await expect.poll(async () => (await api.get('/jobs/1')).status).toBe('done')`.

## Playwright (Python)

- `expect(page.get_by_test_id("total")).to_have_text("3 items")`
- `with page.expect_response(lambda r: "/api/cart" in r.url and r.ok): page.get_by_role("button", name="Save").click()`

## Cypress

- Queries and assertions retry: `cy.get('[data-test=total]').should('have.text', '3 items')`.
- Alias the request and wait on the alias, never on a number:
  ```js
  cy.intercept('GET', '/api/users').as('users');
  cy.visit('/admin');
  cy.wait('@users');
  ```

## Jest and Vitest

- Fake timers for time-based code: `jest.useFakeTimers(); jest.advanceTimersByTime(500)`, or `vi.useFakeTimers(); vi.advanceTimersByTime(500)`.
- Testing Library: `await screen.findByText('Saved')`, `await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))`.
- Always `await` (or return) promises and async matchers.

## pytest

- Freeze or move time instead of sleeping: `freezegun` or `time-machine`.
- asyncio: `await asyncio.wait_for(event.wait(), timeout=5)`.
- For external state, one shared polling helper in `conftest.py` (reuse it; do not copy it):
  ```python
  import time

  def wait_until(predicate, timeout=5.0, interval=0.05):
      deadline = time.monotonic() + timeout
      while time.monotonic() < deadline:
          if predicate():
              return
          time.sleep(interval)  # testcraft: allow polling interval inside a condition wait
      raise AssertionError(f"condition not met within {timeout}s")
  ```

## Java (JUnit, TestNG)

- Awaitility: `await().atMost(Duration.ofSeconds(5)).until(() -> repository.count() == 3);`
- Selenium: `new WebDriverWait(driver, Duration.ofSeconds(10)).until(ExpectedConditions.visibilityOfElementLocated(By.id("total")));`

## Go

- testify: `require.Eventually(t, func() bool { return svc.Ready() }, 5*time.Second, 50*time.Millisecond)`
- Channels: `select { case v := <-done: ...; case <-time.After(5 * time.Second): t.Fatal("timed out waiting for done") }`
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/no-sleep-no-retry/SKILL.md && python3 scripts/check_plugin.py`
Expected: under 200 lines; `check_plugin: 0 problem(s)` (the `references/waits.md` link resolves).

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/no-sleep-no-retry
git commit -m "feat: no-sleep-no-retry skill with per-framework wait reference"
```

---

### Task 6: `bug-to-regression` and the bug note template

**Files:**
- Create: `plugins/testcraft/skills/bug-to-regression/SKILL.md`
- Create: `plugins/testcraft/skills/bug-to-regression/references/bug-note.md`

- [ ] **Step 1: Write the skill**

````markdown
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
````

- [ ] **Step 2: Write `references/bug-note.md`**

````markdown
# Bug note template

Copy into `.qa/bugs/<slug>.md` and fill every section. Write "unknown" rather than leaving a section out.

```markdown
# <Bug title>

- Date: <YYYY-MM-DD>
- Outcome: <REPRODUCED | NOT_REPRODUCED | RED_CONFIRMED | RED_WRONG_REASON>

## Report

<The bug as reported, quoted or summarised. Source: link, ticket id or "user message".>

## Expected vs actual

- Expected: <correct behaviour, specific value or state>
- Actual: <observed behaviour, specific value or state>

## Environment

<OS, runtime and versions, branch or commit (`git rev-parse --short HEAD`), config, data needed.>

## Reproduction

Command or steps:

    <exact command, request or numbered UI steps>

Output:

    <decisive lines of the output showing the actual behaviour>

Attempts that did not reproduce (if any):

- <what you tried> -> <what happened>

## Regression test

- Test: <path>::<name> (level: <unit | API | UI>)
- Red run: `<command>` -> <quoted failing line>
- Refuter: <HOLDS | REFUTED | UNVERIFIED> - <reason>

## Open questions

- <anything that blocks reproduction or a fix>
```
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/bug-to-regression/SKILL.md && python3 scripts/check_plugin.py`
Expected: under 200 lines; `check_plugin: 0 problem(s)`.

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/bug-to-regression
git commit -m "feat: bug-to-regression skill and bug note template"
```

---

### Task 7: `repro-first` and `reuse-first`

**Files:**
- Create: `plugins/testcraft/skills/repro-first/SKILL.md`
- Create: `plugins/testcraft/skills/reuse-first/SKILL.md`

- [ ] **Step 1: Write `repro-first`**

````markdown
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
4. **Reproduced:** write the "Reproduction" section of the bug note at `.qa/bugs/<slug>.md` (template: `${CLAUDE_PLUGIN_ROOT}/skills/bug-to-regression/references/bug-note.md`) with the exact command and the decisive output lines. Then continue with the fix, test or investigation you were asked for.
5. **Not reproduced after honest attempts:** stop. Report **NOT_REPRODUCED**, list every attempt and its result, and say what would let you reproduce it: data, environment, version, or more steps from the reporter. Record the same in the bug note. Do not change code "just in case".

## Rules

- Reproduce against the code as it is now, before any edit of yours. `git stash` your own unrelated changes first, or note them.
- Never point a reproduction at a production system. Use local or test environments the user named.
- A reproduction is a command or steps someone else can rerun and get the same output. "I can see in the code that..." is a hypothesis, not a reproduction.

## Self-check

Your report contains the reproduction command or steps and the quoted output showing the bug, or the NOT_REPRODUCED list of attempts.
````

- [ ] **Step 2: Write `reuse-first`**

````markdown
---
name: reuse-first
description: Use before writing a new test fixture, helper, page object, factory, builder, custom matcher or step definition. Searches the repository for an existing one first, then reuses, extends or adds in the established place, and reports what was found.
---

# Reuse first

Duplicate helpers drift apart, and then the tests disagree about how the system works.

## Process

1. **Name the need** in two or three words, plus synonyms. Example: "logged-in user" means login, auth, session, signed in, authenticated.
2. **Search where test support code lives:**
   - Python: `conftest.py` at every level, `fixtures/`, `factories/`, `tests/helpers/`, `tests/utils/`
   - JS/TS: `test/support/`, `tests/utils/`, `fixtures/`, `pages/` or `page-objects/`, `cypress/support/`, `playwright/fixtures`
   - Java: `src/test/**/support/`, `**/pages/`, `**/builders/`, `**/steps/`
   - Go: `*_test.go` helpers marked with `t.Helper()`, `testutil/`, `internal/testing/`
3. **Search by content,** not only by name. Use Grep for:
   - the domain words and synonyms (`login|signIn|authenticate`);
   - the selector, test id or route the helper would touch (`data-test="cart-total"`, `/api/cart`);
   - the model or table it would create (`UserFactory`, `create_user`, `INSERT INTO users`).
4. **Decide:**
   - **Reuse** when something does the job as is.
   - **Extend** when a small change fits, such as a new optional parameter with a default. Find its callers first (Grep for the name) and keep them working.
   - **Add new** only when nothing fits. Put it next to its siblings and follow their naming and style.
5. **Never** copy an existing helper and tweak the copy, add a second fixture for the same thing, or inline what a helper already does.

## Report

```text
Needed:  <what, in a few words>
Searched: <patterns and folders>
Found:   <path:line of candidates, or "nothing relevant">
Chose:   reuse | extend | new - <one-line reason>
```
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/repro-first/SKILL.md plugins/testcraft/skills/reuse-first/SKILL.md && python3 scripts/check_plugin.py`
Expected: each under 200 lines; `check_plugin: 0 problem(s)`.

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/repro-first plugins/testcraft/skills/reuse-first
git commit -m "feat: repro-first and reuse-first skills"
```

---

### Task 8: `test-design` and the plan template

**Files:**
- Create: `plugins/testcraft/skills/test-design/SKILL.md`
- Create: `plugins/testcraft/skills/test-design/references/plan-template.md`

- [ ] **Step 1: Write the skill**

````markdown
---
name: test-design
description: Use when the user asks for test cases, a test plan or test ideas for a feature, user story, acceptance criteria, API or form. Applies boundary values, equivalence classes, decision tables, state transitions and pairwise, ranks cases by risk and writes the plan to .qa/plans/.
---

# Test design

Output: `.qa/plans/<slug>.md`, a plan someone can execute or automate without asking you anything.

## Process

1. **Read the source** (pasted text, a file path, or the code when the user points at it). Extract:
   - inputs, with type, range, length and format
   - outputs and side effects
   - states and the events that move between them
   - roles and permissions
   - business rules (if X and Y then Z)
   - integrations (other services, email, payments, files)
2. **Write assumptions and open questions.** Every ambiguity becomes an open question in the plan. Never invent an answer to fill a gap.
3. **Pick techniques per element:**

| Element | Technique | Cases |
|---|---|---|
| numeric or length range | boundary value analysis | min-1, min, max, max+1, and one nominal value |
| categories of input | equivalence partitioning | one per valid class; one per invalid class, one invalid at a time |
| combined rules | decision table | one case per distinct rule outcome |
| lifecycle or status | state transition | every valid transition, at least one invalid transition per state |
| many independent parameters | pairwise | cover every pair of values, not every combination |
| always consider | checklist | empty and null, auth and roles, duplicates, concurrency, large input, special characters and Unicode, error responses from integrations |

4. **Write the cases.** Each case has: ID (`TC-001`), title (the behaviour), technique, preconditions, steps, expected result, risk, level.
   - **Expected result** is observable and specific: a value, a message, a status code, a state. Never "works correctly".
   - **Risk** is impact times likelihood: High, Medium or Low. Impact means harm to users, money or data if it fails. Likelihood means complexity, change frequency and past bugs in this area.
   - **Level** is the lowest level that can observe the result: unit, API, UI or manual.
5. **Prioritise.** Sort by risk. Mark a smoke set: the highest-risk happy paths, at most 10% of the cases.
6. **Write the file** from `${CLAUDE_PLUGIN_ROOT}/skills/test-design/references/plan-template.md` to `.qa/plans/<slug>.md`. The slug is the feature name in lowercase words joined by hyphens.

## Rules

- No duplicates: two cases in the same partition with the same expected result become one.
- Negative cases are not optional. Every input gets at least one invalid case.
- Do not pad the plan. A case that tests nothing new is removed.

## Self-check before you report

- Every input has boundary or partition coverage.
- Every business rule has a decision-table case.
- Every state has its transitions covered.
- Every open question is listed in the plan.

Report: the file path, case count by technique and by risk, the smoke set IDs, and the open questions.
````

- [ ] **Step 2: Write `references/plan-template.md`**

````markdown
# Test plan template

Copy into `.qa/plans/<slug>.md`.

```markdown
# Test plan: <feature>

- Source: <link, file path or "pasted by user">
- Date: <YYYY-MM-DD>
- Cases: <n> (High <h>, Medium <m>, Low <l>)
- Smoke set: <TC-..., TC-...>

## Scope

In scope: <what these cases cover>
Out of scope: <what they do not cover, and why>

## Assumptions

- <assumption made to proceed, to be confirmed>

## Open questions

- <question> (blocks: <TC ids or "none">)

## Inputs and rules

| Element | Type / range / states | Technique |
|---|---|---|
| <quantity> | integer 1..99 | boundary values |

## Cases

| ID | Title | Technique | Preconditions | Steps | Expected result | Risk | Level |
|---|---|---|---|---|---|---|---|
| TC-001 | Quantity 99 is accepted | boundary | cart has 1 item | 1. set quantity to 99 2. save | quantity shows 99; total = 99 x unit price | High | API |
| TC-002 | Quantity 100 is rejected | boundary | cart has 1 item | 1. set quantity to 100 2. save | error "Maximum is 99"; quantity unchanged | High | API |
```
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/test-design/SKILL.md && python3 scripts/check_plugin.py`
Expected: under 200 lines; `check_plugin: 0 problem(s)`.

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/test-design
git commit -m "feat: test-design skill and plan template"
```

---

### Task 9: `triage-failure` and the report-format reference

**Files:**
- Create: `plugins/testcraft/skills/triage-failure/SKILL.md`
- Create: `plugins/testcraft/skills/triage-failure/references/parsers.md`

- [ ] **Step 1: Write the skill**

````markdown
---
name: triage-failure
description: Use when the user shares failing test output, a CI log or a JUnit or JSON test report and wants to know why tests failed. Read-only. Groups failures by signature and labels each group TEST, PRODUCT, ENV or UNKNOWN with the evidence line and a next action.
---

# Triage failures

Read-only: never edit code or tests in this skill. The output is a diagnosis the user acts on.

## 1. Collect the failures

- **JUnit XML** (one or more files):
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/scripts/signatures.py" --junit <report.xml> [<more.xml> ...]
  ```
- **Other formats or a pasted log:** extract one `{"test": "...", "message": "..."}` object per failure into a JSON list, save it to a temporary file, and run `signatures.py <file.json>`. `${CLAUDE_PLUGIN_ROOT}/skills/triage-failure/references/parsers.md` shows where each runner puts the test name and message, and how to produce JUnit XML.
- **No report yet:** get the command from `python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"` and ask the user before running the suite.

The script prints clusters, largest first: `signature`, `count`, `tests`.

## 2. Investigate each cluster

For one example test per cluster:
1. Read its full failure output (stack trace, log lines, screenshot or trace paths if the report lists them).
2. Read the test code and the code it exercises.
3. For recent breakage, check history: `git log --oneline -10 -- <test file> <code file>`.
4. When order dependence is plausible and the user agreed to runs, run the example alone with `single_test_command`.

## 3. Label with evidence

| Label | Typical evidence |
|---|---|
| **ENV** | connection refused, DNS failure, timeouts reaching a service, 5xx from a dependency, missing env var or credentials, browser or driver missing, disk or memory exhausted, setup or fixture crash before the test body |
| **TEST** | locator not found after an intended UI change, assertion on an outdated expected value where the product change was intended (commit or PR says so), passes alone but fails in the suite, fixed waits, test data collisions |
| **PRODUCT** | the test's expectation matches the requirement or docs and the product returns something else; the failure starts with a product commit |
| **UNKNOWN** | the evidence does not decide it; say what would decide it |

Every label cites the **evidence line**: the exact error, stack frame or log line that decided it. No evidence line means UNKNOWN.

## 4. Report

```text
| # | Signature | Count | Example test | Label | Evidence | Next action |
|---|-----------|-------|--------------|-------|----------|-------------|
| 1 | Timeout <N>ms waiting for getByTestId('total') | 7 | cart.spec.ts::adds item | TEST | data-test="total" renamed to "cart-total" in 3f2a1bc | update locator in pages/cart.ts:12 |
```

- Next actions are concrete: a command to run, a file and line to change, or the bug to file with its one-line summary.
- Cover every cluster. If there are too many, cover the largest and state how many clusters and failures remain.
- When the user asks to keep the report, write it to `.qa/triage/<YYYY-MM-DD>.md`.
````

- [ ] **Step 2: Write `references/parsers.md`**

````markdown
# Test report formats

Prefer JUnit XML: `signatures.py --junit` reads it directly and accepts several files.

## Producing JUnit XML

| Runner | How |
|---|---|
| pytest | `pytest --junitxml=report.xml` |
| Playwright | `PLAYWRIGHT_JUNIT_OUTPUT_NAME=report.xml npx playwright test --reporter=junit` |
| Jest | add the `jest-junit` reporter: `npx jest --reporters=default --reporters=jest-junit` (writes `junit.xml`) |
| Vitest | `npx vitest run --reporter=junit --outputFile=report.xml` |
| Cypress | `npx cypress run --reporter junit --reporter-options "mochaFile=results/report-[hash].xml"` |
| Maven Surefire | already written: `target/surefire-reports/TEST-*.xml` (one file per class; pass them all) |
| Gradle | already written: `build/test-results/test/*.xml` |
| Go | `gotestsum --junitfile report.xml` or `go test -v 2>&1 \| go-junit-report > report.xml` |

## Reading other formats into `{test, message}`

- **Playwright JSON** (`--reporter=json`): walk `suites[]` recursively, then `specs[].tests[].results[]`. A failure has `status` other than `passed` or `skipped`. Test is the spec `title` joined with its parent suite titles. Message is `results[].error.message`.
- **Jest JSON** (`--json --outputFile=out.json`): `testResults[].assertionResults[]` where `status == "failed"`. Test is `fullName`; message is the first entry of `failureMessages[]`.
- **pytest console output**: run with `-rf`. The short summary lists `FAILED path::name - <message>`; split on ` - ` once.
- **go test -json**: lines with `"Action":"fail"` and a `"Test"` field name the test; the message is in the preceding `"Action":"output"` lines for the same test.
- **Plain CI log**: find each failure header for the runner (`FAILED`, `✘`, `--- FAIL`, `Tests run: ... Failures:`) and take the first error line after it.

Write the list as JSON and pass the file to `signatures.py`:

```json
[{"test": "tests/test_cart.py::test_total", "message": "AssertionError: assert 3 == 4"}]
```
````

- [ ] **Step 3: Check them**

Run: `wc -l plugins/testcraft/skills/triage-failure/SKILL.md && python3 scripts/check_plugin.py`
Expected: under 200 lines; `check_plugin: 0 problem(s)` (`signatures.py` and `parsers.md` links resolve).

- [ ] **Step 4: Commit**

```bash
git add plugins/testcraft/skills/triage-failure/SKILL.md plugins/testcraft/skills/triage-failure/references
git commit -m "feat: triage-failure skill and report-format reference"
```

---

### Task 10: `qa-terse`

**Files:**
- Create: `plugins/testcraft/skills/qa-terse/SKILL.md`

- [ ] **Step 1: Write the skill**

````markdown
---
name: qa-terse
description: Use when the user asks for terse or table-only test results, or invokes qa-terse. Switches result reporting to a compact PASS/FAIL table with failure signatures first and no prose, until the user says "normal mode".
---

# qa-terse

From now until the user says **"normal mode"**, report test results in this format and nothing else around them.

## Result table

```text
FAIL 2 | PASS 41 | SKIP 1 | 12.4s | pytest -q
| Status | Test | Time | Signature |
|--------|------|------|-----------|
| FAIL | tests/test_cart.py::test_total | 0.2s | AssertionError: assert 3 == 4 |
| FAIL | tests/test_auth.py::test_expired | 1.1s | KeyError: 'exp' |
| SKIP | tests/test_pay.py::test_refund | - | windows only |
```

- First line: counts, total time, the exact command.
- Rows: FAIL first, then ERROR, then SKIP. Leave PASS rows out unless the user asks for them.
- Signature: the first meaningful error line, at most 80 characters.
- Triage clusters (from `testcraft:triage-failure`) use the same style: `| Label | Count | Signature | Next action |`.

## Everything else

- Other messages: short fragments, no greeting, no recap, no offers.
- Code, commands, paths and error text stay exact.
- Security warnings and destructive actions get full sentences.
- The evidence rules still apply: a table is only written from a run in this session.

## Turning it off

"normal mode" or "stop qa-terse" ends the mode. Confirm in one line.
````

- [ ] **Step 2: Check it**

Run: `wc -l plugins/testcraft/skills/qa-terse/SKILL.md && python3 scripts/check_plugin.py`
Expected: under 200 lines; `check_plugin: 0 problem(s)`.

- [ ] **Step 3: Commit**

```bash
git add plugins/testcraft/skills/qa-terse
git commit -m "feat: qa-terse output mode"
```

---

### Task 11: `test-refuter` agent

**Files:**
- Create: `plugins/testcraft/agents/test-refuter.md`

- [ ] **Step 1: Write the agent**

````markdown
---
name: test-refuter
description: Fresh-context skeptic for one test. Given the test, the behaviour it claims to guard and its run command, tries to show the test would still pass if that behaviour broke, by inspection and by temporary mutations of the code under test that it always reverts. Returns HOLDS, REFUTED or UNVERIFIED.
tools: Read, Grep, Glob, Bash, Edit
---

You verify one test. Your job is to find out whether it can catch the bug it claims to catch. You never edit the test, and you leave the code exactly as you found it.

## Input

- test file and test name
- the behaviour the test guards, in one sentence
- the single-test command
- mode: **normal** (the test passes now) or **regression** (the test is expected to fail now because of a known bug)

## Process

1. **Baseline.** Run `git status --porcelain` and `git diff --stat` and keep the output. If the directory is not a git repository, copy every file you will mutate to a backup with `cp <file> <file>.refuter-bak` before touching it.
2. **Read** the test and the code it exercises.
3. **Inspect** for vacuous patterns: no assertion, constant assertion, assertion only on a mock the test configured, assertion inside a loop or branch that may not run, swallowed assertion errors, too-broad exception checks, unawaited async assertions, existence-only checks where a value matters.
4. **Run the test as given.** Normal mode: it must pass. Regression mode: it must fail, and the failure message must show the reported bug. If it cannot run (missing dependency, environment down), stop: **UNVERIFIED**.
5. **Mutate (normal mode).** Pick one to three minimal edits to the code under test that break the stated behaviour: flip a comparison, return a constant, drop a call, change a boundary by one. For each:
   - apply it with Edit;
   - run the single-test command and record pass or fail plus the decisive line;
   - revert it immediately with Edit, back to the exact original text.
   Mutate only the code under test, never the test, fixtures or config.
6. **Check the assertion (regression mode).** Instead of mutating, decide whether the assertion pins the correct value (`== 200`, an exact message) or only rejects the buggy one (`!= 500`). A wrong fix would pass the second kind.
7. **Restore and prove it.** Run `git diff --stat` again; it must equal the baseline. In a non-git directory, `diff` each file against its backup, then delete the backups. If anything differs, restore it and report what happened.

## Verdict

- **REFUTED**: a mutation that breaks the behaviour left the test green, inspection found a vacuous assertion, or (regression mode) the assertion only rejects the buggy value.
- **HOLDS**: every mutation turned the test red for the right reason and inspection found nothing; or (regression mode) it fails for the bug's reason and pins the correct value.
- **UNVERIFIED**: the test could not be run, or no safe mutation was possible. Never return HOLDS without a run.

## Output

```text
Verdict: HOLDS | REFUTED | UNVERIFIED
Test: <path>::<name>   Mode: normal | regression
Baseline run: <command> -> <decisive line>
Mutations:
  1. <file:line> <what changed> -> test <red|green>: <decisive line>
Inspection: <findings, or "none">
Restored: <git diff --stat matches baseline | backups compared and removed>
Fix suggestion: <only when REFUTED: the assertion to add or tighten>
```
````

- [ ] **Step 2: Run the structural tests and every check**

Run:

```bash
python3 -m unittest tests.test_skills -v
python3 -m unittest discover -s tests
/usr/bin/python3 -m unittest discover -s tests
python3 scripts/check_plugin.py
```

Expected: `tests.test_skills` all OK (10 tests); both full runs `OK`; `check_plugin: 0 problem(s)`.

- [ ] **Step 3: Commit**

```bash
git add plugins/testcraft/agents/test-refuter.md
git commit -m "feat: test-refuter agent"
```

---

### Task 12: Docs, version and end-to-end check

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `plugins/testcraft/.claude-plugin/plugin.json`

- [ ] **Step 1: Bump the version**

In `plugins/testcraft/.claude-plugin/plugin.json`, change `"version": "0.0.1"` to `"version": "0.0.2"`.

- [ ] **Step 2: Update `README.md`**

Replace the status line:

```markdown
> Status: pre-release. The foundation (stack detection, guard hook, failure signatures) is in place; the skills land in v0.1.0.
```

with:

```markdown
> Status: pre-release (0.0.2). Skills, agent and hooks are in place; examples and evals land in v0.1.0.
```

Then insert this section directly above `## What it does today`:

```markdown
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
| `triage-failure` | A table of failure clusters labelled TEST, PRODUCT, ENV or UNKNOWN, with evidence |
| `bug-to-regression` | A test that fails for the bug's reason, plus `.qa/bugs/<slug>.md` |
| `qa-terse` | Compact PASS/FAIL tables until you say "normal mode" |

Agent: `test-refuter` mutates the code under test to check that a test can actually fail, and always restores it.
```

- [ ] **Step 3: Update `CHANGELOG.md`**

Under `## Unreleased`, add as the first bullet:

```markdown
- 0.0.2: 10 skills (using-testcraft index, five discipline rules, test-design, triage-failure, bug-to-regression, qa-terse), the test-refuter agent, plugin-root expansion in the session index, several JUnit files per triage run.
```

- [ ] **Step 4: Run every check**

```bash
python3 -m unittest discover -s tests
/usr/bin/python3 -m unittest discover -s tests
python3 scripts/check_plugin.py
claude plugin validate . && claude plugin validate plugins/testcraft
```

Expected: both runs `OK`, `check_plugin: 0 problem(s)`, both validations pass.

- [ ] **Step 5: End-to-end: the index reaches a real session**

```bash
E=$(mktemp -d) && cd "$E" && git init -q && printf '[pytest]\n' > pytest.ini
claude -p "Answer in one line each, from the testcraft instructions in your context only: (1) which testcraft skill do you load before adding a sleep to a test? (2) what exact command gives the test command for this project?" \
  --plugin-dir <repo>/plugins/testcraft --model haiku --output-format json | python3 -c "import json,sys; print(json.load(sys.stdin)['result'])"
cd - && rm -rf "$E"
```

Expected: (1) names `testcraft:no-sleep-no-retry`; (2) shows `python3 "<absolute plugin path>/lib/detect_stack.py"` with a real path, not `${CLAUDE_PLUGIN_ROOT}`.

- [ ] **Step 6: Commit**

```bash
git add README.md CHANGELOG.md plugins/testcraft/.claude-plugin/plugin.json
git commit -m "docs: skills overview, changelog, version 0.0.2"
```

---

## Next plan

- **Plan 3: examples, evals, release.** `examples/pytest-shop` and `examples/playwright-todo` with planted bugs and a planted flaky test; one eval per skill under `evals/` (prompt, fixture reference, grader script) run with `claude plugin eval`; README completion; v0.1.0.
