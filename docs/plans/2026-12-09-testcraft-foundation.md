# testcraft foundation Implementation Plan (plan 1 of 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use general-toolkit:subagent-driven-development (recommended) or general-toolkit:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the code half of the testcraft plugin: repository skeleton, stack detection, the test-file guard hook, the session-start hook, the failure-signature helper, the plugin checker and CI, all covered by unit tests.

**Architecture:** One Claude Code plugin under `plugins/testcraft/` in a repository that is its own marketplace. Every script is a single-purpose, stdlib-only Python 3.9+ file with a pure function core and a thin `main()`. `lib/detect_stack.py` is the single source of stack facts; the guard hook imports it. Tests live in the repo-root `tests/` folder and run with `python3 -m unittest discover -s tests -v`.

**Tech Stack:** Python 3.9+ standard library (`json`, `re`, `pathlib`, `argparse`, `xml.etree`, `unittest`), Claude Code plugin manifests and hooks, GitHub Actions.

**Spec:** `docs/specs/2026-12-09-testcraft-mvp-design.md`

**Out of scope for this plan:** the 10 `SKILL.md` files, `references/`, the `test-refuter` agent (plan 2), the example repos and evals (plan 3). The session-start hook ships here but prints nothing until plan 2 adds `skills/using-testcraft/SKILL.md`.

**Clean-room rule (applies to every task):** write everything from scratch. Do not copy or adapt text, code, names or structure from any employer's or client's repositories, and do not name any company or internal system.

---

## File map

| File | Responsibility |
|---|---|
| `.gitignore`, `LICENSE`, `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md` | Repository basics |
| `.claude-plugin/marketplace.json` | Marketplace listing the one plugin |
| `plugins/testcraft/.claude-plugin/plugin.json` | Plugin manifest |
| `plugins/testcraft/lib/detect_stack.py` | Framework, commands, test globs, profile loading |
| `plugins/testcraft/hooks/guard_tests.py` | PreToolUse guard: focus, fixed waits, new skips |
| `plugins/testcraft/hooks/session_start.py` | SessionStart: inject the using-testcraft index |
| `plugins/testcraft/hooks/hooks.json` | Hook registrations |
| `plugins/testcraft/skills/triage-failure/scripts/signatures.py` | Failure message normalization, clustering, JUnit parsing |
| `scripts/check_plugin.py` | Frontmatter and `${CLAUDE_PLUGIN_ROOT}` link checks |
| `docs/profile-schema.json` | Documented schema of `.qa/profile.json` |
| `.github/workflows/ci.yml` | Unit tests on 3.9 and 3.12, plugin checks, `claude plugin validate` |
| `tests/test_*.py` | One test file per script |

---

### Task 0: Git identity and repository skeleton

**Files:**
- Create: `.gitignore`, `LICENSE`, `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `.claude-plugin/marketplace.json`, `plugins/testcraft/.claude-plugin/plugin.json`

- [ ] **Step 1: Set a personal git identity for this repo only**

The machine's global git email is a work address. This repository must never carry it. Ask the user for their personal email, then run:

```bash
cd <path-to>/testcraft
git config user.name "Nael Marwan"
git config user.email "<personal email the user gave>"
git config user.email
```

Expected: the personal address. If the user has not given one, stop here; do not commit.

- [ ] **Step 2: Write `.gitignore`**

```gitignore
__pycache__/
*.pyc
.venv/
.DS_Store
node_modules/
```

- [ ] **Step 3: Write `LICENSE`**

```text
MIT License

Copyright (c) 2026 Nael Marwan

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 4: Write `.claude-plugin/marketplace.json`**

```json
{
  "name": "testcraft",
  "owner": {
    "name": "Nael Marwan"
  },
  "plugins": [
    {
      "name": "testcraft",
      "source": "./plugins/testcraft",
      "description": "QA discipline for AI coding agents: evidence before done, no vacuous asserts, no sleeps or blind retries, reproduce first, reuse first, plus test design, failure triage and bug-to-regression workflows.",
      "category": "testing"
    }
  ]
}
```

- [ ] **Step 5: Write `plugins/testcraft/.claude-plugin/plugin.json`**

```json
{
  "name": "testcraft",
  "version": "0.0.1",
  "description": "QA discipline for AI coding agents: evidence before done, no vacuous asserts, no sleeps or blind retries, reproduce first, reuse first, plus test design, failure triage and bug-to-regression workflows.",
  "author": {
    "name": "Nael Marwan"
  },
  "license": "MIT",
  "keywords": ["qa", "testing", "test-automation", "sdet", "flaky-tests"]
}
```

- [ ] **Step 6: Write `README.md`**

````markdown
# testcraft

QA discipline for AI coding agents. testcraft is a Claude Code plugin that makes an agent work like a careful test automation engineer: it backs every claim about tests with a real run, proves new tests can fail, and refuses the shortcuts that rot a suite (focused tests, fixed sleeps, blind retries, new skips).

> Status: pre-release. The foundation (stack detection, guard hook, failure signatures) is in place; the skills land in v0.1.0.

## Install

```text
/plugin marketplace add <owner>/testcraft
/plugin install testcraft@testcraft
```

## What it does today

- **Guard hook.** When the agent edits a test file, testcraft blocks newly added focused tests (`.only`, `fit`), fixed waits (`time.sleep`, `waitForTimeout`, `cy.wait(2000)`) and new skips (`@pytest.mark.skip`, `@Disabled`, `xit`). Lines that were already there are left alone. To keep a line on purpose, add a comment `testcraft: allow <reason>` on the same line.
- **Stack detection.** testcraft detects pytest, Jest, Vitest, Playwright, Cypress, JUnit, TestNG and Go tests from your repo's files. Override anything in `.qa/profile.json` (see `docs/profile-schema.json`).

## Known limits

- The guard inspects edits made through Claude Code's edit tools. Edits made through shell commands (`sed`, heredocs) are not inspected.
- If the guard itself hits an internal error, it allows the edit. A testcraft bug never blocks your work.

## License

MIT
````

- [ ] **Step 7: Write `CHANGELOG.md`**

```markdown
# Changelog

## Unreleased

- Foundation: stack detection, test-file guard hook, session-start hook, failure signatures, plugin checker, CI.
```

- [ ] **Step 8: Write `CONTRIBUTING.md`**

```markdown
# Contributing to testcraft

## Ground rules

- Write everything from scratch. Do not paste text or code from your employer's or a client's private material, and do not name companies or internal systems.
- Python scripts use the standard library only and must run on Python 3.9 (`from __future__ import annotations` for `X | None` hints, no `match`, no `tomllib`).
- Every script has a pure core and a thin `main()`, and a test file in `tests/`.

## Writing a skill

- One purpose per skill. The folder name is the skill name.
- `SKILL.md` stays under 200 lines. Templates, examples and per-framework notes go in `references/` and are linked with `${CLAUDE_PLUGIN_ROOT}/skills/<name>/references/<file>.md`.
- Every rule comes with a self-check the agent can run and show.
- Every skill gets an eval under `evals/<skill>/`.

## Before you open a pull request

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_plugin.py
```
```

- [ ] **Step 9: Commit skeleton and spec**

```bash
git add .gitignore LICENSE README.md CHANGELOG.md CONTRIBUTING.md .claude-plugin plugins/testcraft/.claude-plugin docs/specs docs/plans
git commit -m "chore: repository skeleton, MVP spec and foundation plan"
```

---

### Task 1: Stack detection (`detect_stack.py`)

**Files:**
- Create: `plugins/testcraft/lib/detect_stack.py`
- Test: `tests/test_detect_stack.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_detect_stack.py`:

```python
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "lib"))
import detect_stack  # noqa: E402


class DetectStackTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, rel, text=""):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_json(self, rel, data):
        self.write(rel, json.dumps(data))

    def detect_quietly(self):
        err = io.StringIO()
        with redirect_stderr(err):
            result = detect_stack.detect(self.root)
        return result, err.getvalue()

    def test_empty_repo_is_unknown(self):
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "unknown")
        self.assertEqual(result["language"], "unknown")
        self.assertIsNone(result["test_command"])
        self.assertEqual(result["test_globs"], [])
        self.assertEqual(result["also"], [])
        self.assertEqual(result["source"]["test_command"], "default")

    def test_pytest_ini(self):
        self.write("pytest.ini", "[pytest]\n")
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "pytest")
        self.assertEqual(result["language"], "python")
        self.assertEqual(result["test_command"], "pytest")
        self.assertEqual(result["single_test_command"], "pytest {path}::{name}")
        self.assertIn("**/test_*.py", result["test_globs"])
        self.assertEqual(result["source"]["framework"], "detected")

    def test_pytest_from_pyproject(self):
        self.write("pyproject.toml", '[tool.pytest.ini_options]\naddopts = "-q"\n')
        self.assertEqual(detect_stack.detect(self.root)["framework"], "pytest")

    def test_jest_typescript(self):
        self.write_json("package.json", {"devDependencies": {"jest": "^29.0.0"}})
        self.write("tsconfig.json", "{}")
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "jest")
        self.assertEqual(result["language"], "typescript")
        self.assertEqual(result["test_command"], "npx jest")

    def test_npm_test_script_used_when_it_runs_the_framework(self):
        self.write_json("package.json", {"devDependencies": {"jest": "^29.0.0"}, "scripts": {"test": "jest --coverage"}})
        result = detect_stack.detect(self.root)
        self.assertEqual(result["language"], "javascript")
        self.assertEqual(result["test_command"], "npm test")

    def test_playwright_and_jest_mixed(self):
        self.write_json("package.json", {"devDependencies": {"@playwright/test": "^1.49.0", "jest": "^29.0.0"}})
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "playwright")
        self.assertEqual(result["also"], ["jest"])
        self.assertIn("**/__tests__/**/*.ts", result["test_globs"])
        self.assertEqual(len(result["test_globs"]), len(set(result["test_globs"])))

    def test_maven_junit(self):
        self.write("pom.xml", "<artifactId>junit-jupiter</artifactId>")
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "junit")
        self.assertEqual(result["language"], "java")
        self.assertEqual(result["test_command"], "mvn test")
        self.assertEqual(result["single_test_command"], "mvn test -Dtest={name}")

    def test_gradle_testng(self):
        self.write("build.gradle.kts", 'testImplementation("org.testng:testng:7.10.2")\n')
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "testng")
        self.assertEqual(result["test_command"], "./gradlew test")
        self.assertEqual(result["single_test_command"], "./gradlew test --tests {name}")

    def test_go(self):
        self.write("go.mod", "module example.com/shop\n")
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "go")
        self.assertEqual(result["test_command"], "go test ./...")

    def test_profile_overrides_detection(self):
        self.write("pytest.ini", "[pytest]\n")
        self.write_json(".qa/profile.json", {"test_command": "pytest -q tests"})
        result = detect_stack.detect(self.root)
        self.assertEqual(result["test_command"], "pytest -q tests")
        self.assertEqual(result["source"]["test_command"], "profile")
        self.assertEqual(result["source"]["framework"], "detected")

    def test_profile_guard_merges_defaults(self):
        self.write_json(".qa/profile.json", {"guard": {"enabled": False}})
        result = detect_stack.detect(self.root)
        self.assertEqual(result["guard"], {"enabled": False, "extra_block_patterns": [], "allow_patterns": []})

    def test_default_guard_when_no_profile(self):
        result = detect_stack.detect(self.root)
        self.assertEqual(result["guard"], {"enabled": True, "extra_block_patterns": [], "allow_patterns": []})

    def test_invalid_profile_json_is_ignored_with_warning(self):
        self.write("pytest.ini", "[pytest]\n")
        self.write(".qa/profile.json", "{not json")
        result, err = self.detect_quietly()
        self.assertEqual(result["test_command"], "pytest")
        self.assertIn("ignoring", err)
        self.assertIn("invalid JSON", err)

    def test_profile_with_wrong_type_is_ignored(self):
        self.write("pytest.ini", "[pytest]\n")
        self.write_json(".qa/profile.json", {"test_globs": "tests/*.py"})
        result, err = self.detect_quietly()
        self.assertIn("**/test_*.py", result["test_globs"])
        self.assertIn("test_globs", err)

    def test_profile_with_bad_regex_is_ignored(self):
        self.write_json(".qa/profile.json", {"guard": {"allow_patterns": ["("]}})
        result, err = self.detect_quietly()
        self.assertEqual(result["guard"]["allow_patterns"], [])
        self.assertIn("guard.allow_patterns", err)

    def test_all_test_globs_has_no_duplicates(self):
        globs = detect_stack.ALL_TEST_GLOBS
        self.assertEqual(len(globs), len(set(globs)))
        self.assertIn("**/*_test.go", globs)

    def test_main_prints_json(self):
        self.write("go.mod", "module example.com/shop\n")
        out = io.StringIO()
        with redirect_stdout(out):
            code = detect_stack.main([str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["framework"], "go")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_detect_stack -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'detect_stack'`

- [ ] **Step 3: Write the implementation**

`plugins/testcraft/lib/detect_stack.py`:

```python
#!/usr/bin/env python3
"""Detect a project's test framework, test commands and test file globs.

Stdlib only; runs on Python 3.9+. A valid `.qa/profile.json` in the project root
overrides any detected field. Usage: detect_stack.py [project_root]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

JS_GLOBS = [
    "**/*.test.ts", "**/*.test.tsx", "**/*.test.js", "**/*.test.jsx",
    "**/*.spec.ts", "**/*.spec.tsx", "**/*.spec.js", "**/*.spec.jsx",
]
JAVA_GLOBS = ["**/src/test/**/*Test.java", "**/src/test/**/*Tests.java", "**/src/test/**/*IT.java"]
MAVEN = ("mvn test", "mvn test -Dtest={name}")
GRADLE = ("./gradlew test", "./gradlew test --tests {name}")

# Dict order is the priority order used when several frameworks are present.
FRAMEWORKS = {
    "playwright": {"test_command": "npx playwright test",
                   "single_test_command": 'npx playwright test {path} -g "{name}"',
                   "test_globs": JS_GLOBS},
    "cypress": {"test_command": "npx cypress run",
                "single_test_command": "npx cypress run --spec {path}",
                "test_globs": ["cypress/**/*.cy.ts", "cypress/**/*.cy.js"]},
    "vitest": {"test_command": "npx vitest run",
               "single_test_command": 'npx vitest run {path} -t "{name}"',
               "test_globs": JS_GLOBS},
    "jest": {"test_command": "npx jest",
             "single_test_command": 'npx jest {path} -t "{name}"',
             "test_globs": JS_GLOBS + ["**/__tests__/**/*.js", "**/__tests__/**/*.ts"]},
    "pytest": {"test_command": "pytest",
               "single_test_command": "pytest {path}::{name}",
               "test_globs": ["**/test_*.py", "**/*_test.py", "**/conftest.py"]},
    "testng": {"test_command": MAVEN[0], "single_test_command": MAVEN[1], "test_globs": JAVA_GLOBS},
    "junit": {"test_command": MAVEN[0], "single_test_command": MAVEN[1], "test_globs": JAVA_GLOBS},
    "go": {"test_command": "go test ./...",
           "single_test_command": "go test {path} -run '^{name}$'",
           "test_globs": ["**/*_test.go"]},
}
JS_FRAMEWORKS = ("playwright", "cypress", "vitest", "jest")
LANGUAGES = {"pytest": "python", "testng": "java", "junit": "java", "go": "go"}
ALL_TEST_GLOBS = list(dict.fromkeys(g for spec in FRAMEWORKS.values() for g in spec["test_globs"]))
FIELDS = ("framework", "language", "test_command", "single_test_command", "test_globs")
STRING_FIELDS = FIELDS[:4]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _as_dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _package_json(root: Path) -> dict:
    try:
        return _as_dict(json.loads(_read(root / "package.json") or "{}"))
    except ValueError:
        return {}


def detect_frameworks(root: Path) -> list:
    """Return every framework found under root, in priority order."""
    pkg = _package_json(root)
    deps = {**_as_dict(pkg.get("dependencies")), **_as_dict(pkg.get("devDependencies"))}
    python_config = (_read(root / "pyproject.toml") + _read(root / "setup.cfg")
                     + "".join(_read(p) for p in root.glob("requirements*.txt")))
    java_build = (_read(root / "pom.xml") + _read(root / "build.gradle")
                  + _read(root / "build.gradle.kts")).lower()
    found = set()
    if "@playwright/test" in deps or any(root.glob("playwright.config.*")):
        found.add("playwright")
    if "cypress" in deps or any(root.glob("cypress.config.*")):
        found.add("cypress")
    if "vitest" in deps:
        found.add("vitest")
    if "jest" in deps:
        found.add("jest")
    if (root / "pytest.ini").exists() or (root / "conftest.py").exists() or "pytest" in python_config:
        found.add("pytest")
    if "testng" in java_build:
        found.add("testng")
    if "junit" in java_build:
        found.add("junit")
    if (root / "go.mod").exists():
        found.add("go")
    return [name for name in FRAMEWORKS if name in found]


def _detected(root: Path, found: list) -> dict:
    primary = found[0]
    spec = FRAMEWORKS[primary]
    test_command, single = spec["test_command"], spec["single_test_command"]
    if primary in JS_FRAMEWORKS:
        language = "typescript" if (root / "tsconfig.json").exists() else "javascript"
        script = str(_as_dict(_package_json(root).get("scripts")).get("test", ""))
        if primary in script:
            test_command = "npm test"
    else:
        language = LANGUAGES[primary]
    if primary in ("testng", "junit") and not (root / "pom.xml").exists():
        test_command, single = GRADLE
    globs = list(dict.fromkeys(g for name in found for g in FRAMEWORKS[name]["test_globs"]))
    return {"framework": primary, "language": language, "test_command": test_command,
            "single_test_command": single, "test_globs": globs}


def _profile_problem(data) -> str | None:
    if not isinstance(data, dict):
        return "top level must be a JSON object"
    for key in STRING_FIELDS:
        if key in data and not isinstance(data[key], str):
            return f"{key} must be a string"
    globs = data.get("test_globs", [])
    if not (isinstance(globs, list) and all(isinstance(g, str) for g in globs)):
        return "test_globs must be a list of strings"
    guard = data.get("guard", {})
    if not isinstance(guard, dict):
        return "guard must be an object"
    if "enabled" in guard and not isinstance(guard["enabled"], bool):
        return "guard.enabled must be true or false"
    for key in ("extra_block_patterns", "allow_patterns"):
        patterns = guard.get(key, [])
        if not (isinstance(patterns, list) and all(isinstance(p, str) for p in patterns)):
            return f"guard.{key} must be a list of strings"
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error:
                return f"guard.{key} has an invalid regex: {pattern!r}"
    return None


def load_profile(root: Path) -> dict:
    """Return the validated profile, or {} when it is absent or invalid (with a warning)."""
    path = root / ".qa" / "profile.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problem = f"invalid JSON ({exc})"
    else:
        problem = _profile_problem(data)
    if problem:
        print(f"testcraft: ignoring {path}: {problem}", file=sys.stderr)
        return {}
    return data


def detect(root) -> dict:
    root = Path(root)
    found = detect_frameworks(root)
    result = {"framework": "unknown", "language": "unknown", "test_command": None,
              "single_test_command": None, "test_globs": []}
    if found:
        result.update(_detected(root, found))
    source = {key: ("detected" if found else "default") for key in FIELDS}
    profile = load_profile(root)
    for key in FIELDS:
        if key in profile:
            result[key] = profile[key]
            source[key] = "profile"
    result["also"] = found[1:]
    result["guard"] = {"enabled": True, "extra_block_patterns": [], "allow_patterns": [],
                       **profile.get("guard", {})}
    result["source"] = source
    return result


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[0]) if args else Path.cwd()
    print(json.dumps(detect(root), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_detect_stack -v`
Expected: `Ran 17 tests` and `OK`

- [ ] **Step 5: Commit**

```bash
git add plugins/testcraft/lib/detect_stack.py tests/test_detect_stack.py
git commit -m "feat: stack detection with optional .qa/profile.json override"
```

---

### Task 2: Guard hook core (globs, added lines, violations)

**Files:**
- Create: `plugins/testcraft/hooks/guard_tests.py` (pure helpers only in this task)
- Test: `tests/test_guard_tests.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_guard_tests.py`:

```python
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "hooks"))
import guard_tests  # noqa: E402


class GlobTest(unittest.TestCase):
    def test_double_star_matches_root_and_nested(self):
        rx = guard_tests.glob_to_regex("**/test_*.py")
        self.assertTrue(rx.match("test_a.py"))
        self.assertTrue(rx.match("pkg/tests/test_a.py"))
        self.assertFalse(rx.match("pkg/a_test_helper.py"))

    def test_single_star_does_not_cross_directories(self):
        rx = guard_tests.glob_to_regex("cypress/*.cy.ts")
        self.assertTrue(rx.match("cypress/a.cy.ts"))
        self.assertFalse(rx.match("cypress/e2e/a.cy.ts"))

    def test_middle_double_star(self):
        rx = guard_tests.glob_to_regex("**/src/test/**/*Test.java")
        self.assertTrue(rx.match("src/test/FooTest.java"))
        self.assertTrue(rx.match("mod/src/test/java/a/FooTest.java"))
        self.assertFalse(rx.match("src/main/java/FooTest.java"))


class AddedLinesTest(unittest.TestCase):
    def test_edit_reports_only_new_lines_with_file_line_numbers(self):
        current = "import time\n\ndef test_a():\n    assert f() == 1\n"
        lines = guard_tests.added_lines(
            "Edit",
            {"old_string": "    assert f() == 1\n", "new_string": "    time.sleep(1)\n    assert f() == 1\n"},
            current,
        )
        self.assertEqual(lines, [(4, "    time.sleep(1)")])

    def test_write_new_file_reports_every_line(self):
        self.assertEqual(guard_tests.added_lines("Write", {"content": "a\nb\n"}, None), [(1, "a"), (2, "b")])

    def test_write_existing_file_reports_only_changed_lines(self):
        self.assertEqual(guard_tests.added_lines("Write", {"content": "a\nx\nb\n"}, "a\nb\n"), [(2, "x")])

    def test_multiedit_collects_all_edits(self):
        edits = {"edits": [{"old_string": "one", "new_string": "one\nnew1"}, {"old_string": "two", "new_string": "new2"}]}
        self.assertEqual(guard_tests.added_lines("MultiEdit", edits, "one\ntwo\n"), [(2, "new1"), (2, "new2")])

    def test_edit_when_old_string_not_found_has_no_line_number(self):
        lines = guard_tests.added_lines("Edit", {"old_string": "zzz", "new_string": "time.sleep(1)"}, "abc")
        self.assertEqual(lines, [(None, "time.sleep(1)")])


BLOCKED = [
    ("test.only('x', () => {})", "focused test"),
    ("describe.only('x', () => {})", "focused test"),
    ("fit('x', () => {})", "focused test"),
    ("fdescribe('x', () => {})", "focused test"),
    ("    time.sleep(2)", "fixed wait"),
    ("Thread.sleep(500);", "fixed wait"),
    ("await page.waitForTimeout(1000);", "fixed wait"),
    ("cy.wait(2000)", "fixed wait"),
    ("await asyncio.sleep(0.5)", "fixed wait"),
    ("@pytest.mark.skip(reason='later')", "new skip"),
    ("@pytest.mark.skipif(sys.platform == 'win32', reason='x')", "new skip"),
    ("@pytest.mark.xfail", "new skip"),
    ("    pytest.skip('flaky')", "new skip"),
    ("@Disabled", "new skip"),
    ("@Ignore", "new skip"),
    ("test.skip('x', () => {})", "new skip"),
    ("xit('x', () => {})", "new skip"),
    ("xdescribe('x', () => {})", "new skip"),
    ('    t.Skip("later")', "new skip"),
]
NOT_BLOCKED = [
    "cy.wait('@getUsers')",
    "await expect(page.getByRole('button')).toBeVisible()",
    "items.stream().skip(1)",
    "def test_profit():",
    "time.sleep(2)  # testcraft: allow verifies the 2s debounce",
]


class ViolationsTest(unittest.TestCase):
    def kinds(self, line, extra=(), allow=()):
        return [v.kind for v in guard_tests.violations([(1, line)], list(extra), list(allow))]

    def test_blocked_patterns(self):
        for line, kind in BLOCKED:
            with self.subTest(line=line):
                self.assertEqual(self.kinds(line), [kind])

    def test_not_blocked(self):
        for line in NOT_BLOCKED:
            with self.subTest(line=line):
                self.assertEqual(self.kinds(line), [])

    def test_allow_comment_without_reason_still_blocks(self):
        found = guard_tests.violations([(1, "time.sleep(2)  # testcraft: allow")], [], [])
        self.assertEqual([v.kind for v in found], ["fixed wait"])
        self.assertTrue(found[0].needs_reason)

    def test_profile_allow_pattern(self):
        self.assertEqual(self.kinds("time.sleep(0)", allow=[r"time\.sleep\(0\)"]), [])

    def test_profile_extra_block_pattern(self):
        self.assertEqual(self.kinds("print('debug')", extra=[r"\bprint\("]), ["blocked pattern"])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_guard_tests -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'guard_tests'`

- [ ] **Step 3: Write the helpers**

`plugins/testcraft/hooks/guard_tests.py`:

```python
#!/usr/bin/env python3
"""PreToolUse hook: block focused tests, fixed waits and new skips added to test files.

Reads the Claude Code hook payload on stdin. Exit 2 blocks the edit and shows stderr to
Claude. Any internal error fails open (exit 0), so a testcraft bug never blocks editing.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import detect_stack  # noqa: E402,F401  (used by check() in the next task)

Violation = namedtuple("Violation", "lineno text kind skill needs_reason")

FOCUS, WAIT, SKIP = "focused test", "fixed wait", "new skip"
RULES = [
    (FOCUS, re.compile(r"\b(?:it|test|describe|context|suite)\.only\("), "evidence-before-done"),
    (FOCUS, re.compile(r"\bf(?:it|describe)\("), "evidence-before-done"),
    (WAIT, re.compile(r"\btime\.sleep\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bThread\.sleep\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bwaitForTimeout\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bcy\.wait\(\s*\d"), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\basyncio\.sleep\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"@pytest\.mark\.(?:skip\w*|xfail)\b"), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\bpytest\.skip\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"@(?:Disabled|Ignore)\b"), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\b(?:it|test|describe|context|suite)\.skip\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\bx(?:it|describe)\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\bt\.Skip\("), "no-sleep-no-retry"),
]
ALLOW = re.compile(r"testcraft:\s*allow\b(.*)")


def glob_to_regex(pattern: str) -> re.Pattern:
    """Compile a glob where `**/` spans zero or more directories and `*` stays inside one."""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def is_test_file(rel_path: str, globs: list) -> bool:
    return any(glob_to_regex(g).match(rel_path) for g in globs)


def _new_lines(old: str, new: str) -> list:
    """(index in new, line) for lines of `new` not present in `old`, compared as a multiset."""
    remaining = Counter(old.splitlines())
    out = []
    for i, line in enumerate(new.splitlines()):
        if remaining[line] > 0:
            remaining[line] -= 1
        else:
            out.append((i, line))
    return out


def added_lines(tool_name: str, tool_input: dict, current: str | None) -> list:
    """(1-based line number in the file, or None when unknown, text) for each added line."""
    if tool_name == "Write":
        return [(i + 1, line) for i, line in _new_lines(current or "", tool_input.get("content", ""))]
    edits = tool_input.get("edits") if tool_name == "MultiEdit" else [tool_input]
    out = []
    for edit in edits or []:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        start = None
        if current and old and old in current:
            start = current[:current.index(old)].count("\n") + 1
        out.extend((start + i if start else None, line) for i, line in _new_lines(old, new))
    return out


def violations(lines: list, extra_block_patterns: list, allow_patterns: list) -> list:
    rules = RULES + [("blocked pattern", re.compile(p), "using-testcraft") for p in extra_block_patterns]
    allowed = [re.compile(p) for p in allow_patterns]
    found = []
    for lineno, text in lines:
        if any(rx.search(text) for rx in allowed):
            continue
        allow = ALLOW.search(text)
        if allow and allow.group(1).strip():
            continue
        for kind, rx, skill in rules:
            if rx.search(text):
                found.append(Violation(lineno, text.strip(), kind, skill, allow is not None))
                break
    return found
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_guard_tests -v`
Expected: `Ran 13 tests` and `OK`

- [ ] **Step 5: Commit**

```bash
git add plugins/testcraft/hooks/guard_tests.py tests/test_guard_tests.py
git commit -m "feat: guard hook core - test globs, added-line diff, blocked patterns"
```

---

### Task 3: Guard hook entry point (`check`, `main`, fail-open)

**Files:**
- Modify: `plugins/testcraft/hooks/guard_tests.py` (append `check`, `main`; fix the import line)
- Modify: `tests/test_guard_tests.py` (append `CheckTest`, `MainTest` before the `if __name__` block)

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_guard_tests.py`, above `if __name__ == "__main__":`:

```python
class CheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        (self.root / "tests").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, tool, tool_input):
        payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tool_input, "cwd": str(self.root)}
        err = io.StringIO()
        code = guard_tests.check(payload, err)
        return code, err.getvalue()

    def test_blocks_sleep_in_new_test_file(self):
        path = self.root / "tests" / "test_cart.py"
        code, err = self.run_check("Write", {"file_path": str(path), "content": "import time\n\ndef test_cart():\n    time.sleep(2)\n"})
        self.assertEqual(code, 2)
        self.assertIn("tests/test_cart.py:4", err)
        self.assertIn("testcraft:no-sleep-no-retry", err)

    def test_relative_file_path_is_resolved_against_cwd(self):
        code, _ = self.run_check("Write", {"file_path": "tests/test_rel.py", "content": "time.sleep(1)\n"})
        self.assertEqual(code, 2)

    def test_ignores_non_test_file(self):
        path = self.root / "app" / "cart.py"
        code, err = self.run_check("Write", {"file_path": str(path), "content": "time.sleep(2)\n"})
        self.assertEqual((code, err), (0, ""))

    def test_existing_sleep_in_unchanged_line_does_not_block(self):
        path = self.root / "tests" / "test_cart.py"
        path.write_text("import time\n\ndef test_cart():\n    time.sleep(2)\n    assert True\n", encoding="utf-8")
        code, _ = self.run_check("Edit", {"file_path": str(path), "old_string": "    assert True\n", "new_string": "    assert cart_total() == 3\n"})
        self.assertEqual(code, 0)

    def test_guard_disabled_by_profile(self):
        (self.root / ".qa").mkdir()
        (self.root / ".qa" / "profile.json").write_text(json.dumps({"guard": {"enabled": False}}), encoding="utf-8")
        code, _ = self.run_check("Write", {"file_path": str(self.root / "tests" / "test_a.py"), "content": "time.sleep(1)\n"})
        self.assertEqual(code, 0)

    def test_unknown_stack_still_guards_common_test_names(self):
        (self.root / "pytest.ini").unlink()
        code, _ = self.run_check("Write", {"file_path": str(self.root / "tests" / "test_a.py"), "content": "time.sleep(1)\n"})
        self.assertEqual(code, 2)

    def test_ignores_other_tools(self):
        code, _ = self.run_check("Bash", {"command": "sleep 5"})
        self.assertEqual(code, 0)


class MainTest(unittest.TestCase):
    def test_malformed_input_fails_open(self):
        err = io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO("not json")), redirect_stderr(err):
            code = guard_tests.main()
        self.assertEqual(code, 0)
        self.assertIn("internal error", err.getvalue())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_guard_tests -v`
Expected: the 8 new tests ERROR with `AttributeError: module 'guard_tests' has no attribute 'check'` (or `'main'`); the 13 earlier tests still pass.

- [ ] **Step 3: Write the implementation**

In `plugins/testcraft/hooks/guard_tests.py`, replace the import block at the top:

```python
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import detect_stack  # noqa: E402,F401  (used by check() in the next task)
```

with:

```python
import json
import os
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))
import detect_stack  # noqa: E402
```

Then append to the end of the file:

```python
def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix().lstrip("/")


def _message(v: Violation, rel: str) -> str:
    where = f"{rel}:{v.lineno}" if v.lineno else rel
    msg = f"testcraft: {v.kind} added in {where} (`{v.text}`). Load testcraft:{v.skill} and fix the cause instead."
    if v.needs_reason:
        return msg + " The allow comment needs a reason: `testcraft: allow <reason>`."
    return msg + " If it is intentional, add the comment `testcraft: allow <reason>` on the same line."


def check(payload: dict, stderr) -> int:
    """Return 2 (block) when the edit adds a blocked line to a test file, else 0."""
    tool = payload.get("tool_name")
    if tool not in ("Edit", "Write", "MultiEdit"):
        return 0
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path")
    if not file_path:
        return 0
    root = Path(payload.get("cwd") or os.getcwd())
    path = Path(file_path) if Path(file_path).is_absolute() else root / file_path
    stack = detect_stack.detect(root)
    guard = stack["guard"]
    if not guard["enabled"]:
        return 0
    rel = _rel(path, root)
    if not is_test_file(rel, stack["test_globs"] or detect_stack.ALL_TEST_GLOBS):
        return 0
    current = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    found = violations(added_lines(tool, tool_input, current), guard["extra_block_patterns"], guard["allow_patterns"])
    for v in found:
        print(_message(v, rel), file=stderr)
    return 2 if found else 0


def main() -> int:
    try:
        return check(json.load(sys.stdin), sys.stderr)
    except Exception as exc:  # fail open: a testcraft bug must never block editing
        print(f"testcraft guard: internal error, edit allowed ({exc!r})", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_guard_tests -v`
Expected: `Ran 21 tests` and `OK`

- [ ] **Step 5: Commit**

```bash
git add plugins/testcraft/hooks/guard_tests.py tests/test_guard_tests.py
git commit -m "feat: guard hook entry point, fails open on internal errors"
```

---

### Task 4: Session-start hook and hook registration

**Files:**
- Create: `plugins/testcraft/hooks/session_start.py`, `plugins/testcraft/hooks/hooks.json`
- Test: `tests/test_session_start.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_session_start.py`:

```python
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "hooks"))
import session_start  # noqa: E402


class SessionStartTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_outputs_body_without_frontmatter(self):
        path = self.dir / "SKILL.md"
        path.write_text("---\nname: using-testcraft\ndescription: x\n---\n\n# Rules\nLoad things.\n", encoding="utf-8")
        out = json.loads(session_start.build_output(path))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertEqual(out["hookSpecificOutput"]["additionalContext"], "# Rules\nLoad things.")

    def test_missing_file_outputs_nothing(self):
        self.assertIsNone(session_start.build_output(self.dir / "nope.md"))

    def test_frontmatter_only_outputs_nothing(self):
        path = self.dir / "SKILL.md"
        path.write_text("---\nname: x\n---\n", encoding="utf-8")
        self.assertIsNone(session_start.build_output(path))

    def test_main_succeeds_silently_when_skill_missing(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = session_start.main(self.dir / "nope.md")
        self.assertEqual((code, out.getvalue()), (0, ""))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_session_start -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'session_start'`

- [ ] **Step 3: Write the implementation**

`plugins/testcraft/hooks/session_start.py`:

```python
#!/usr/bin/env python3
"""SessionStart hook: add the using-testcraft rule index to the session context.

Prints nothing when the skill file is missing or empty. Never fails the session.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "using-testcraft" / "SKILL.md"


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def build_output(path: Path) -> str | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    body = strip_frontmatter(text).strip()
    if not body:
        return None
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": body}})


def main(path: Path = SKILL) -> int:
    try:
        output = build_output(path)
    except Exception as exc:  # fail open: never break session start
        print(f"testcraft session_start: {exc!r}", file=sys.stderr)
        return 0
    if output:
        print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Write `plugins/testcraft/hooks/hooks.json`**

```json
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/session_start.py\"",
            "timeout": 5
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/guard_tests.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_session_start -v && python3 -c "import json; json.load(open('plugins/testcraft/hooks/hooks.json'))" && echo hooks-json-ok`
Expected: `Ran 4 tests`, `OK`, then `hooks-json-ok`

- [ ] **Step 6: Commit**

```bash
git add plugins/testcraft/hooks/session_start.py plugins/testcraft/hooks/hooks.json tests/test_session_start.py
git commit -m "feat: session-start hook and hook registration"
```

---

### Task 5: Failure signatures (`signatures.py`)

**Files:**
- Create: `plugins/testcraft/skills/triage-failure/scripts/signatures.py`
- Test: `tests/test_signatures.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_signatures.py`:

```python
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "skills" / "triage-failure" / "scripts"))
import signatures  # noqa: E402

JUNIT = """<testsuites><testsuite name="s">
<testcase classname="tests.test_cart" name="test_total"><failure message="assert 3 == 4">trace</failure></testcase>
<testcase classname="tests.test_cart" name="test_ok"/>
<testcase classname="tests.test_cart" name="test_skipped"><skipped/></testcase>
<testcase classname="tests.test_db" name="test_conn"><error>ConnectionRefusedError: refused
more</error></testcase>
</testsuite></testsuites>"""


class NormalizeTest(unittest.TestCase):
    def test_numbers_collapse(self):
        self.assertEqual(signatures.normalize("Timeout 5000ms exceeded"), "Timeout <N>ms exceeded")
        self.assertEqual(signatures.normalize("Timeout 5000ms exceeded"), signatures.normalize("Timeout 30000ms exceeded"))

    def test_uuid_and_timestamp(self):
        msg = "order 3f2b8c1e-1234-4abc-9def-0123456789ab failed at 2026-12-09T10:11:12.345Z"
        self.assertEqual(signatures.normalize(msg), "order <ID> failed at <TS>")

    def test_paths(self):
        self.assertEqual(signatures.normalize("FileNotFoundError: /tmp/run-1/data.json"), "FileNotFoundError: <PATH>")

    def test_multiline_uses_first_non_empty_line(self):
        self.assertEqual(signatures.normalize("\n  AssertionError: x\n  at foo (a.js:1)"), "AssertionError: x")

    def test_whitespace_collapses(self):
        self.assertEqual(signatures.normalize("a   b\tc"), "a b c")

    def test_distinct_errors_stay_distinct(self):
        self.assertNotEqual(
            signatures.normalize("AssertionError: expected 3, got 4"),
            signatures.normalize("ConnectionRefusedError: [Errno 61] Connection refused"),
        )

    def test_long_message_is_truncated(self):
        self.assertEqual(len(signatures.normalize("x" * 500)), 200)


class ClusterTest(unittest.TestCase):
    def test_groups_by_signature_sorted_by_count(self):
        failures = [
            {"test": "a", "message": "Timeout 5000ms exceeded"},
            {"test": "b", "message": "Timeout 7000ms exceeded"},
            {"test": "c", "message": "AssertionError: expected 1, got 2"},
        ]
        clusters = signatures.cluster(failures)
        self.assertEqual([c["count"] for c in clusters], [2, 1])
        self.assertEqual(clusters[0]["signature"], "Timeout <N>ms exceeded")
        self.assertEqual(clusters[0]["tests"], ["a", "b"])


class JunitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.report = Path(self._tmp.name) / "junit.xml"
        self.report.write_text(JUNIT, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_parses_failures_and_errors_only(self):
        self.assertEqual(signatures.parse_junit(str(self.report)), [
            {"test": "tests.test_cart.test_total", "message": "assert 3 == 4", "kind": "failure"},
            {"test": "tests.test_db.test_conn", "message": "ConnectionRefusedError: refused\nmore", "kind": "error"},
        ])

    def test_cli_junit(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = signatures.main(["--junit", str(self.report)])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out.getvalue())), 2)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_signatures -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'signatures'`

- [ ] **Step 3: Write the implementation**

`plugins/testcraft/skills/triage-failure/scripts/signatures.py`:

```python
#!/usr/bin/env python3
"""Normalize test failure messages into signatures and cluster failures by signature.

Usage:
  signatures.py --junit report.xml   parse a JUnit XML report
  signatures.py failures.json        a JSON list of {"test": ..., "message": ...}
  signatures.py < failures.json      the same, from stdin
Prints a JSON list of clusters {"signature", "count", "tests"}, largest first.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET

MAX_LEN = 200
# Order matters: specific shapes first, bare numbers last.
REPLACEMENTS = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<ID>"),
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<TS>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<HEX>"),
    (re.compile(r"\b[0-9a-f]{12,}\b", re.I), "<ID>"),
    (re.compile(r"[\w.-]*(?:[/\\][\w.-]+)+"), "<PATH>"),
    (re.compile(r"\d+(?:\.\d+)?"), "<N>"),
]


def normalize(message: str) -> str:
    line = next((part.strip() for part in message.splitlines() if part.strip()), "")
    for rx, token in REPLACEMENTS:
        line = rx.sub(token, line)
    return " ".join(line.split())[:MAX_LEN]


def cluster(failures: list) -> list:
    groups = {}
    for failure in failures:
        sig = normalize(str(failure.get("message", "")))
        group = groups.setdefault(sig, {"signature": sig, "count": 0, "tests": []})
        group["count"] += 1
        if failure.get("test") not in group["tests"]:
            group["tests"].append(failure.get("test"))
    return sorted(groups.values(), key=lambda g: (-g["count"], g["signature"]))


def parse_junit(path: str) -> list:
    out = []
    for case in ET.parse(path).getroot().iter("testcase"):
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None:
                name = ".".join(x for x in (case.get("classname"), case.get("name")) if x)
                out.append({"test": name, "message": node.get("message") or (node.text or ""), "kind": tag})
                break
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Cluster test failures by normalized signature.")
    parser.add_argument("failures", nargs="?", help="JSON file with a list of {test, message}")
    parser.add_argument("--junit", help="JUnit XML report")
    args = parser.parse_args(argv)
    if args.junit:
        failures = parse_junit(args.junit)
    elif args.failures:
        with open(args.failures, encoding="utf-8") as fh:
            failures = json.load(fh)
    else:
        failures = json.load(sys.stdin)
    print(json.dumps(cluster(failures), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest tests.test_signatures -v`
Expected: `Ran 10 tests` and `OK`

- [ ] **Step 5: Commit**

```bash
git add plugins/testcraft/skills/triage-failure/scripts/signatures.py tests/test_signatures.py
git commit -m "feat: failure signature normalization, clustering and JUnit parsing"
```

---

### Task 6: Plugin checker (`check_plugin.py`)

**Files:**
- Create: `scripts/check_plugin.py`
- Test: `tests/test_check_plugin.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_check_plugin.py`:

```python
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_plugin  # noqa: E402

GOOD = "---\nname: demo\ndescription: Does one thing.\n---\n\nRead ${CLAUDE_PLUGIN_ROOT}/skills/demo/references/notes.md first.\n"


class CheckPluginTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.plugin = self.repo / "plugins" / "p"
        self.skill = self.plugin / "skills" / "demo"
        (self.skill / "references").mkdir(parents=True)
        (self.skill / "references" / "notes.md").write_text("notes", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def write_skill(self, text):
        (self.skill / "SKILL.md").write_text(text, encoding="utf-8")

    def test_good_skill_has_no_problems(self):
        self.write_skill(GOOD)
        self.assertEqual(check_plugin.check(self.plugin), [])

    def test_missing_description(self):
        self.write_skill("---\nname: demo\n---\nbody\n")
        problems = check_plugin.check(self.plugin)
        self.assertEqual(len(problems), 1)
        self.assertIn("missing description", problems[0])

    def test_no_frontmatter(self):
        self.write_skill("# just a title\n")
        self.assertIn("no frontmatter", check_plugin.check(self.plugin)[0])

    def test_missing_reference(self):
        self.write_skill(GOOD.replace("notes.md", "gone.md"))
        problems = check_plugin.check(self.plugin)
        self.assertEqual(len(problems), 1)
        self.assertIn("skills/demo/references/gone.md", problems[0])

    def test_placeholder_reference_is_ignored(self):
        self.write_skill(GOOD + "See ${CLAUDE_PLUGIN_ROOT}/skills/<name>/SKILL.md.\n")
        self.assertEqual(check_plugin.check(self.plugin), [])

    def test_json_reference_inside_escaped_quotes(self):
        self.write_skill(GOOD)
        (self.plugin / "hooks").mkdir()
        (self.plugin / "hooks" / "hooks.json").write_text('{"command": "python3 \\"${CLAUDE_PLUGIN_ROOT}/hooks/x.py\\""}', encoding="utf-8")
        problems = check_plugin.check(self.plugin)
        self.assertEqual(len(problems), 1)
        self.assertIn("hooks/x.py", problems[0])
        self.assertNotIn('\\"', problems[0])

    def test_main_exit_code(self):
        self.write_skill("---\nname: demo\n---\n")
        out = io.StringIO()
        with redirect_stdout(out):
            code = check_plugin.main([str(self.repo)])
        self.assertEqual(code, 1)
        self.assertIn("1 problem(s)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest tests.test_check_plugin -v`
Expected: ERROR, `ModuleNotFoundError: No module named 'check_plugin'`

- [ ] **Step 3: Write the implementation**

`scripts/check_plugin.py`:

```python
#!/usr/bin/env python3
"""Check every plugin under plugins/: skill and agent frontmatter has a name and a
description, and every ${CLAUDE_PLUGIN_ROOT}/... reference points to a shipped file.

Usage: check_plugin.py [repo_root]. Exit 1 when any problem is found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s`)\"'\\]+)")


def frontmatter(text: str) -> dict | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fields = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            fields[key.strip()] = value.strip().strip("\"'")
    return fields


def check(plugin: Path) -> list:
    problems = []
    for doc in sorted(list(plugin.glob("skills/*/SKILL.md")) + list(plugin.glob("agents/*.md"))):
        fields = frontmatter(doc.read_text(encoding="utf-8"))
        if fields is None:
            problems.append(f"{doc}: no frontmatter")
            continue
        for key in ("name", "description"):
            if not fields.get(key):
                problems.append(f"{doc}: frontmatter missing {key}")
    for path in sorted(p for p in plugin.rglob("*") if p.is_file() and p.suffix in (".md", ".json")):
        for match in REF.finditer(path.read_text(encoding="utf-8")):
            target = match.group(1).rstrip(".,;:")
            if any(c in target for c in "<>{}*"):
                continue
            if not (plugin / target).exists():
                problems.append(f"{path}: missing ${{CLAUDE_PLUGIN_ROOT}}/{target}")
    return problems


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    repo = Path(args[0]) if args else REPO
    problems = [p for plugin in sorted((repo / "plugins").iterdir()) if plugin.is_dir() for p in check(plugin)]
    for problem in problems:
        print(problem)
    print(f"check_plugin: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 4: Run tests, then the checker on the real repo**

Run: `python3 -m unittest tests.test_check_plugin -v && python3 scripts/check_plugin.py`
Expected: `Ran 7 tests`, `OK`, then `check_plugin: 0 problem(s)`

- [ ] **Step 5: Commit**

```bash
git add scripts/check_plugin.py tests/test_check_plugin.py
git commit -m "feat: plugin checker for frontmatter and plugin-root references"
```

---

### Task 7: Profile schema doc and CI

**Files:**
- Create: `docs/profile-schema.json`, `.github/workflows/ci.yml`

- [ ] **Step 1: Write `docs/profile-schema.json`**

This documents the file; `detect_stack.py` enforces the same rules with stdlib code. Keep the two in step when a field is added.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "testcraft project profile (.qa/profile.json)",
  "description": "Optional. Every field overrides what testcraft detects from the repository.",
  "type": "object",
  "properties": {
    "framework": {"type": "string", "examples": ["pytest", "jest", "vitest", "playwright", "cypress", "junit", "testng", "go"]},
    "language": {"type": "string", "examples": ["python", "typescript", "javascript", "java", "kotlin", "go"]},
    "test_command": {"type": "string", "description": "Runs the whole suite.", "examples": ["pytest -q"]},
    "single_test_command": {"type": "string", "description": "Runs one test. {path} and {name} are replaced.", "examples": ["pytest {path}::{name}"]},
    "test_globs": {"type": "array", "items": {"type": "string"}, "description": "Which files are tests. ** spans directories.", "examples": [["tests/**/test_*.py"]]},
    "guard": {
      "type": "object",
      "properties": {
        "enabled": {"type": "boolean", "default": true},
        "extra_block_patterns": {"type": "array", "items": {"type": "string", "format": "regex"}, "default": []},
        "allow_patterns": {"type": "array", "items": {"type": "string", "format": "regex"}, "default": []}
      },
      "additionalProperties": false
    }
  },
  "additionalProperties": true
}
```

- [ ] **Step 2: Write `.github/workflows/ci.yml`**

```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

jobs:
  unit:
    runs-on: ubuntu-22.04
    strategy:
      matrix:
        python: ["3.9", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python }}
      - name: Unit tests
        run: python -m unittest discover -s tests -v
      - name: Plugin checks
        run: python scripts/check_plugin.py

  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - name: Install Claude Code
        run: npm install -g @anthropic-ai/claude-code
      - name: Validate marketplace and plugin
        run: |
          claude plugin validate .
          claude plugin validate plugins/testcraft
```

`ubuntu-22.04` is pinned for the unit job because `actions/setup-python` still publishes 3.9 builds for it.

- [ ] **Step 3: Check the files parse**

Run: `python3 -c "import json; json.load(open('docs/profile-schema.json'))" && ruby -ryaml -e 'YAML.load_file(".github/workflows/ci.yml"); puts "yaml-ok"'`
Expected: `yaml-ok`

- [ ] **Step 4: Commit**

```bash
git add docs/profile-schema.json .github/workflows/ci.yml
git commit -m "ci: unit tests on 3.9 and 3.12, plugin checks, claude plugin validate"
```

---

### Task 8: End-to-end verification

**Files:** none created; this task only runs things.

- [ ] **Step 1: Full suite on the newest local Python**

Run: `python3 -m unittest discover -s tests -v`
Expected: `Ran 59 tests` and `OK`

- [ ] **Step 2: Full suite on Python 3.9**

Run: `/usr/bin/python3 --version && /usr/bin/python3 -m unittest discover -s tests -v`
Expected: `Python 3.9.x`, then `Ran 59 tests` and `OK`. If `/usr/bin/python3` is not 3.9, note it and rely on CI for 3.9.

- [ ] **Step 3: Guard hook smoke test through stdin, exactly as Claude Code calls it**

```bash
SMOKE=$(mktemp -d) && touch "$SMOKE/pytest.ini" && mkdir "$SMOKE/tests"
printf '{"hook_event_name":"PreToolUse","tool_name":"Write","cwd":"%s","tool_input":{"file_path":"%s/tests/test_x.py","content":"import time\\ntime.sleep(1)\\n"}}' "$SMOKE" "$SMOKE" \
  | python3 plugins/testcraft/hooks/guard_tests.py; echo "exit=$?"
echo 'garbage' | python3 plugins/testcraft/hooks/guard_tests.py; echo "exit=$?"
rm -rf "$SMOKE"
```

Expected: first call prints `testcraft: fixed wait added in tests/test_x.py:2 ...` and `exit=2`; second prints `testcraft guard: internal error, edit allowed ...` and `exit=0`.

- [ ] **Step 4: Validate the plugin locally**

Run: `claude plugin validate . && claude plugin validate plugins/testcraft`
Expected: both report the manifest as valid.

- [ ] **Step 5: Install from the local marketplace and see the guard fire**

In a scratch folder with a `pytest.ini`, start Claude Code, then:

```text
/plugin marketplace add <path-to>/testcraft
/plugin install testcraft@testcraft
```

Ask Claude to add `time.sleep(1)` to a new `tests/test_demo.py`. Expected: the edit is blocked with the testcraft message, and Claude does not retry it unchanged. Then uninstall: `/plugin uninstall testcraft@testcraft`.

- [ ] **Step 6: Record the result**

If everything passed, update `CHANGELOG.md` "Unreleased" with `- Verified: 59 unit tests on 3.9 and 3.12, guard hook end to end in Claude Code.` and commit:

```bash
git add CHANGELOG.md
git commit -m "docs: record foundation verification"
```

---

## Next plans

- **Plan 2: skills and agent.** The 10 `SKILL.md` files with their `references/` (including `waits.md` and `parsers.md`), and `agents/test-refuter.md`. Each skill calls `detect_stack.py` through `${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py`; `triage-failure` calls `signatures.py`. `check_plugin.py` from this plan validates the result.
- **Plan 3: examples and evals.** `examples/pytest-shop` and `examples/playwright-todo` with planted bugs and a planted flaky test, one eval per skill under `evals/`, README completion and the v0.1.0 release.
