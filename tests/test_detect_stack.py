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
        self.assertIn("**/src/test/**/*Test.kt", result["test_globs"])
        self.assertEqual(result["test_command"], "mvn test")
        self.assertEqual(result["single_test_command"], "mvn test -Dtest={name}")

    def test_gradle_testng(self):
        self.write("build.gradle.kts", 'testImplementation("org.testng:testng:7.10.2")\n')
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "testng")
        self.assertEqual(result["test_command"], "./gradlew test")
        self.assertEqual(result["single_test_command"], "./gradlew test --tests {name}")

    def test_gradle_kotlin(self):
        self.write("build.gradle.kts", 'plugins { kotlin("jvm") version "2.1.0" }\n'
                   'testImplementation("org.junit.jupiter:junit-jupiter:5.11.0")\n')
        result = detect_stack.detect(self.root)
        self.assertEqual(result["framework"], "junit")
        self.assertEqual(result["language"], "kotlin")

    def test_maven_kotlin(self):
        self.write("pom.xml", "<artifactId>kotlin-maven-plugin</artifactId><artifactId>junit-jupiter</artifactId>")
        self.assertEqual(detect_stack.detect(self.root)["language"], "kotlin")

    def test_gradle_kts_java_stays_java(self):
        self.write("build.gradle.kts", 'plugins { java }\ntestImplementation("org.junit.jupiter:junit-jupiter:5.11.0")\n')
        self.assertEqual(detect_stack.detect(self.root)["language"], "java")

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

    def test_unknown_guard_key_is_ignored_with_warning(self):
        self.write_json(".qa/profile.json", {"guard": {"enable": False}})
        result, err = self.detect_quietly()
        self.assertTrue(result["guard"]["enabled"])
        self.assertIn("enable", err)

    def test_bom_profile_is_read(self):
        self.write(".qa/profile.json", "\ufeff" + json.dumps({"guard": {"enabled": False}}))
        self.assertFalse(detect_stack.detect(self.root)["guard"]["enabled"])

    def test_bom_package_json_is_read(self):
        self.write("package.json", "\ufeff" + json.dumps({"devDependencies": {"jest": "1"}}))
        self.assertEqual(detect_stack.detect(self.root)["framework"], "jest")

    def test_profile_with_bad_regex_is_ignored(self):
        self.write_json(".qa/profile.json", {"guard": {"allow_patterns": ["("]}})
        result, err = self.detect_quietly()
        self.assertEqual(result["guard"]["allow_patterns"], [])
        self.assertIn("guard.allow_patterns", err)

    def test_profile_integrations_pass_through(self):
        block = {"issues": "github", "issues_project": "acme/shop", "ci": "gitlab", "labels": ["qa", "flaky"]}
        self.write_json(".qa/profile.json", {"integrations": block})
        self.assertEqual(detect_stack.detect(self.root)["integrations"], block)

    def test_integrations_default_empty(self):
        self.assertEqual(detect_stack.detect(self.root)["integrations"], {})

    def test_bad_integrations_are_ignored_with_warning(self):
        for block, problem in (({"tracker": "jira"}, "unknown key"), ({"labels": "qa"}, "labels must be"),
                               ({"issues": 1}, "issues must be a string"), ([], "must be an object")):
            with self.subTest(block=block):
                self.write_json(".qa/profile.json", {"test_command": "x", "integrations": block})
                result, err = self.detect_quietly()
                self.assertIn(problem, err)
                self.assertEqual(result["integrations"], {})
                self.assertNotEqual(result["test_command"], "x")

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
