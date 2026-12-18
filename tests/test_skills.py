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
    "detect-flake", "locator-repair", "coverage-gap", "plan-to-tests", "qa-sync",
}
NEEDS_STACK_FACTS = {"evidence-before-done", "no-vacuous-asserts", "no-sleep-no-retry", "bug-to-regression", "triage-failure",
                     "detect-flake", "locator-repair", "coverage-gap", "plan-to-tests", "qa-sync"}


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
        for name in ("evidence-before-done", "bug-to-regression", "plan-to-tests"):
            with self.subTest(skill=name):
                self.assertIn("testcraft:test-refuter", skill_text(name))

    def test_integration_skills_never_handle_credentials(self):
        text = skill_text("qa-sync") + (PLUGIN / "skills" / "triage-failure" / "references" / "ci-sources.md").read_text(encoding="utf-8")
        self.assertIn("Never ask for", text)
        self.assertIn("NOT_CONNECTED", skill_text("qa-sync"))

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
