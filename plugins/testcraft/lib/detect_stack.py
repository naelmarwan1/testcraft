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
JAVA_GLOBS = ["**/src/test/**/*Test.java", "**/src/test/**/*Tests.java", "**/src/test/**/*IT.java",
             "**/src/test/**/*Test.kt", "**/src/test/**/*Tests.kt"]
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
GUARD_KEYS = ("enabled", "extra_block_patterns", "allow_patterns")
INTEGRATION_KEYS = ("issues", "issues_project", "test_management", "test_project", "ci", "labels")


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _as_dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _package_json(root: Path) -> dict:
    try:
        return _as_dict(json.loads(_read(root / "package.json") or "{}"))
    except ValueError:
        return {}


def _java_build(root: Path) -> str:
    return (_read(root / "pom.xml") + _read(root / "build.gradle") + _read(root / "build.gradle.kts")).lower()


def detect_frameworks(root: Path) -> list:
    """Return every framework found under root, in priority order."""
    pkg = _package_json(root)
    deps = {**_as_dict(pkg.get("dependencies")), **_as_dict(pkg.get("devDependencies"))}
    python_config = (_read(root / "pyproject.toml") + _read(root / "setup.cfg")
                     + "".join(_read(p) for p in root.glob("requirements*.txt")))
    java_build = _java_build(root)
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
    elif primary in ("testng", "junit") and "kotlin" in _java_build(root):
        language = "kotlin"  # the Kotlin Gradle/Maven plugin is named in the build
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
    for key in guard:
        if key not in GUARD_KEYS:
            return f"guard has unknown key {key!r}"
    for key in ("extra_block_patterns", "allow_patterns"):
        patterns = guard.get(key, [])
        if not (isinstance(patterns, list) and all(isinstance(p, str) for p in patterns)):
            return f"guard.{key} must be a list of strings"
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error:
                return f"guard.{key} has an invalid regex: {pattern!r}"
    integrations = data.get("integrations", {})
    if not isinstance(integrations, dict):
        return "integrations must be an object"
    for key, value in integrations.items():
        if key not in INTEGRATION_KEYS:
            return f"integrations has unknown key {key!r}"
        if key == "labels":
            if not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
                return "integrations.labels must be a list of strings"
        elif not isinstance(value, str):
            return f"integrations.{key} must be a string"
    return None


def load_profile(root: Path) -> dict:
    """Return the validated profile, or {} when it is absent or invalid (with a warning)."""
    path = root / ".qa" / "profile.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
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
    result["integrations"] = profile.get("integrations", {})
    result["source"] = source
    return result


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[0]) if args else Path.cwd()
    print(json.dumps(detect(root), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
