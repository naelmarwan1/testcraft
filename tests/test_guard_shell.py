import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "plugins" / "testcraft" / "hooks"
sys.path.insert(0, str(HOOKS))
import guard_shell  # noqa: E402

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false",
       "-c", "core.hooksPath=/dev/null"]


class DiffParseTest(unittest.TestCase):
    def test_added_lines_with_new_line_numbers(self):
        diff = ("diff --git a/tests/test_a.py b/tests/test_a.py\n--- a/tests/test_a.py\n+++ b/tests/test_a.py\n"
                "@@ -3,0 +4,2 @@ def test_a():\n+    time.sleep(1)\n+++ not a header\n")
        self.assertEqual(guard_shell._diff_added(diff),
                         {"tests/test_a.py": [(4, "    time.sleep(1)"), (5, "++ not a header")]})

    def test_deleted_file_has_no_added_lines(self):
        diff = "diff --git a/t.py b/t.py\n--- a/t.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-x\n"
        self.assertEqual(guard_shell._diff_added(diff), {})

    def test_new_since_counts_duplicates(self):
        before = {"a.py": [(1, "x"), (2, "y")]}
        after = {"a.py": [(1, "x"), (2, "x"), (3, "y")], "b.py": [(1, "z")]}
        self.assertEqual(guard_shell.new_since(before, after), {"a.py": ([(2, "x")], []), "b.py": ([(1, "z")], [])})


class ShellGuardTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.tmpdir = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(guard_shell.tempfile, "gettempdir", return_value=self.tmpdir.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.write("pytest.ini", "[pytest]\n")
        self.write("tests/test_a.py", "def test_a():\n    assert 1 + 1 == 2\n")
        self.write("app.py", "x = 1\n")
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        self.payload = {"session_id": "s1", "tool_use_id": "t1", "tool_name": "Bash", "cwd": str(self.root),
                        "tool_input": {"command": "sed ..."}}

    def tearDown(self):
        self._tmp.cleanup()
        self.tmpdir.cleanup()

    def git(self, *args):
        subprocess.run(GIT + ["-C", str(self.root), *args], check=True, capture_output=True)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_around(self, change):
        """Run pre, apply change(), run post; return the parsed post decision or None."""
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.root)}):
            guard_shell.pre(self.payload)
            change()
            out = io.StringIO()
            guard_shell.post(self.payload, out)
        return json.loads(out.getvalue()) if out.getvalue() else None

    def test_sleep_added_by_shell_is_reported(self):
        decision = self.run_around(lambda: self.write(
            "tests/test_a.py", "import time\ndef test_a():\n    time.sleep(2)\n    assert 1 + 1 == 2\n"))
        self.assertEqual(decision["decision"], "block")
        self.assertIn("tests/test_a.py:3", decision["reason"])
        self.assertIn("testcraft:no-sleep-no-retry", decision["reason"])

    def test_new_untracked_test_file_is_checked(self):
        decision = self.run_around(lambda: self.write("tests/test_b.py", "import pytest\n@pytest.mark.skip\ndef test_b(): pass\n"))
        self.assertIn("tests/test_b.py:2", decision["reason"])

    def test_uncommitted_sleep_from_before_the_command_is_not_reported(self):
        self.write("tests/test_a.py", "import time\ndef test_a():\n    time.sleep(2)\n")
        decision = self.run_around(lambda: self.write("app.py", "x = 2\n"))
        self.assertIsNone(decision)

    def test_non_test_file_is_ignored(self):
        self.assertIsNone(self.run_around(lambda: self.write("app.py", "import time\ntime.sleep(2)\n")))

    def test_allow_comment_passes(self):
        decision = self.run_around(lambda: self.write(
            "tests/test_a.py", "import time\ndef test_a():\n    time.sleep(2)  # testcraft: allow verifies debounce\n"))
        self.assertIsNone(decision)

    def test_head_moved_is_skipped(self):
        # A committed sleep becomes an uncommitted added line after the reset: a git operation, not an edit.
        self.write("tests/test_a.py", "import time\ndef test_a():\n    time.sleep(2)  # testcraft: allow old\n")
        self.git("commit", "-qam", "allowed")
        self.write("tests/test_a.py", "import time\ndef test_a():\n    time.sleep(2)\n")
        self.git("commit", "-qam", "sleep")
        self.assertIsNone(self.run_around(lambda: self.git("reset", "-q", "--soft", "HEAD~1")))

    def test_snapshot_is_removed_after_post(self):
        self.run_around(lambda: None)
        self.assertEqual(list(Path(self.tmpdir.name).iterdir()), [])

    def test_guard_disabled_in_profile(self):
        self.write(".qa/profile.json", '{"guard": {"enabled": false}}')
        self.assertIsNone(self.run_around(lambda: self.write("tests/test_a.py", "import time\ntime.sleep(2)\n")))

    def test_not_a_git_repo_fails_open(self):
        with tempfile.TemporaryDirectory() as plain:
            payload = dict(self.payload, cwd=plain)
            with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": plain}):
                guard_shell.pre(payload)
                out = io.StringIO()
                guard_shell.post(payload, out)
        self.assertEqual(out.getvalue(), "")


class MainTest(unittest.TestCase):
    def run_main(self, stdin, argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdin", io.StringIO(stdin)), redirect_stdout(out), redirect_stderr(err):
            code = guard_shell.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_malformed_payload_fails_open(self):
        code, out, err = self.run_main("not json", ["post"])
        self.assertEqual((code, out), (0, ""))
        self.assertIn("internal error", err)

    def test_other_tools_are_ignored(self):
        self.assertEqual(self.run_main('{"tool_name": "Edit"}', ["pre"]), (0, "", ""))

    def test_hooks_json_registers_pre_and_post(self):
        hooks = json.loads((HOOKS / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        commands = {event: [h["command"] for entry in hooks[event] if entry.get("matcher") == "Bash"
                            for h in entry["hooks"]] for event in ("PreToolUse", "PostToolUse")}
        self.assertTrue(any("guard_shell.py\" pre || true" in c for c in commands["PreToolUse"]))
        self.assertTrue(any("guard_shell.py\" post || true" in c for c in commands["PostToolUse"]))


if __name__ == "__main__":
    unittest.main()
