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

    def test_bom_prefixed_skill(self):
        path = self.dir / "SKILL.md"
        path.write_bytes(b"\xef\xbb\xbf---\nname: x\ndescription: y\n---\n\n# Rules\n")
        out = json.loads(session_start.build_output(path))
        self.assertEqual(out["hookSpecificOutput"]["additionalContext"], "# Rules")

    def test_plugin_root_placeholder_is_expanded(self):
        path = self.dir / "SKILL.md"
        path.write_text("---\nname: x\ndescription: y\n---\nRun ${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py\n", encoding="utf-8")
        context = json.loads(session_start.build_output(path))["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, f"Run {session_start.PLUGIN_ROOT}/lib/detect_stack.py")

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
