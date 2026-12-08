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

    def test_trailing_markdown_punctuation_is_stripped(self):
        for wrapped in ("**${CLAUDE_PLUGIN_ROOT}/gone.md**", "<${CLAUDE_PLUGIN_ROOT}/gone.md>"):
            self.write_skill(GOOD.replace("${CLAUDE_PLUGIN_ROOT}/skills/demo/references/notes.md", "") + wrapped + "\n")
            problems = check_plugin.check(self.plugin)
            self.assertEqual(len(problems), 1, wrapped)
            self.assertIn("gone.md", problems[0])
        self.write_skill(GOOD + "[${CLAUDE_PLUGIN_ROOT}/skills/demo/references/notes.md]\n")
        self.assertEqual(check_plugin.check(self.plugin), [])

    def test_folded_description(self):
        self.write_skill("---\nname: demo\ndescription: >\n  Does a thing.\n  More.\n---\nbody\n")
        self.assertEqual(check_plugin.check(self.plugin), [])
        self.write_skill("---\nname: demo\ndescription: >\n---\nbody\n")
        self.assertIn("missing description", check_plugin.check(self.plugin)[0])

    def test_bom_frontmatter(self):
        (self.skill / "SKILL.md").write_bytes(b"\xef\xbb\xbf" + GOOD.encode("utf-8"))
        self.assertEqual(check_plugin.check(self.plugin), [])

    def test_main_exit_code(self):
        self.write_skill("---\nname: demo\n---\n")
        out = io.StringIO()
        with redirect_stdout(out):
            code = check_plugin.main([str(self.repo)])
        self.assertEqual(code, 1)
        self.assertIn("1 problem(s)", out.getvalue())


if __name__ == "__main__":
    unittest.main()
