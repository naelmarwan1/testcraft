import io
import json
import os
import subprocess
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


    def test_braces_match_either_alternative(self):
        rx = guard_tests.glob_to_regex("tests/**/*.{spec,test}.ts")
        self.assertTrue(rx.match("tests/a.spec.ts"))
        self.assertTrue(rx.match("tests/e2e/a.test.ts"))
        self.assertFalse(rx.match("tests/a.page.ts"))

    def test_braces_hold_globs(self):
        rx = guard_tests.glob_to_regex("{tests,e2e/**}/*_test.go")
        self.assertTrue(rx.match("tests/a_test.go"))
        self.assertTrue(rx.match("e2e/x/y/a_test.go"))
        self.assertFalse(rx.match("src/a_test.go"))

    def test_leading_dot_slash_is_ignored(self):
        rx = guard_tests.glob_to_regex("./tests/test_*.py")
        self.assertTrue(rx.match("tests/test_a.py"))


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
        self.assertEqual(guard_tests.added_lines("MultiEdit", edits, "one\ntwo\n"), [(2, "new1"), (3, "new2")])

    def test_edit_diffs_whole_lines_so_allow_comment_survives(self):
        current = "    time.sleep(2)  # testcraft: allow verifies debounce\n"
        edit = {"old_string": "time.sleep(2)", "new_string": "time.sleep(3)"}
        lines = guard_tests.added_lines("Edit", edit, current)
        self.assertEqual(lines, [(1, "    time.sleep(3)  # testcraft: allow verifies debounce")])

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
    ("pytestmark = pytest.mark.skip(reason='x')", "new skip"),
    ("    pytest.param(1, marks=pytest.mark.skip)", "new skip"),
    ("    pytest.skip('flaky')", "new skip"),
    ("@Disabled", "new skip"),
    ("@Ignore", "new skip"),
    ("test.skip('x', () => {})", "new skip"),
    ("xit('x', () => {})", "new skip"),
    ("xdescribe('x', () => {})", "new skip"),
    ("  xit('x', () => {})", "new skip"),
    ("test.only.each([[1]])('x', fn)", "focused test"),
    ("test.describe.serial.only('x', fn)", "focused test"),
    ("it.concurrent.only('x', fn)", "focused test"),
    ("test.skip.each([[1]])('x', fn)", "new skip"),
    ("Thread.sleep(500); /* testcraft: allow */", "fixed wait"),
    ("Thread.sleep(500); {/* testcraft: allow */}", "fixed wait"),
    ('    t.Skip("later")', "new skip"),
]
NOT_BLOCKED = [
    "cy.wait('@getUsers')",
    "await expect(page.getByRole('button')).toBeVisible()",
    "items.stream().skip(1)",
    "result.skipped",
    "model.fit(X, y)",
    "clf = est.fit(X)",
    "    def fit(self, X):",
    "function fit(a) {",
    "Thread.sleep(500); /* testcraft: allow verifies retry backoff */",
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

    def test_comment_closer_is_not_a_reason(self):
        found = guard_tests.violations([(1, "Thread.sleep(500); /* testcraft: allow */")], [], [])
        self.assertTrue(found[0].needs_reason)

    def test_profile_allow_pattern(self):
        self.assertEqual(self.kinds("time.sleep(0)", allow=[r"time\.sleep\(0\)"]), [])

    def test_profile_extra_block_pattern(self):
        self.assertEqual(self.kinds("print('debug')", extra=[r"\bprint\("]), ["blocked pattern"])


class RemovedCreditTest(unittest.TestCase):
    def test_removed_match_cancels_added_match(self):
        added = [(1, "it.skip('new title', fn)")]
        self.assertEqual(guard_tests.violations(added, [], [], removed=["it.skip('old title', fn)"]), [])

    def test_credit_consumed_once(self):
        added = [(1, "it.skip('a', fn)"), (2, "it.skip('b', fn)")]
        found = guard_tests.violations(added, [], [], removed=["it.skip('x', fn)"])
        self.assertEqual([v.lineno for v in found], [2])

    def test_other_rule_not_credited(self):
        found = guard_tests.violations([(1, "time.sleep(1)")], [], [], removed=["it.skip('x', fn)"])
        self.assertEqual(len(found), 1)


class CheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
        (self.root / "tests").mkdir()
        patcher = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.root)})
        patcher.start()
        self.addCleanup(patcher.stop)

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

    def test_edit_of_allowed_line_does_not_block(self):
        path = self.root / "tests" / "test_a.py"
        path.write_text("    time.sleep(2)  # testcraft: allow verifies debounce\n", encoding="utf-8")
        code, _ = self.run_check("Edit", {"file_path": str(path), "old_string": "time.sleep(2)", "new_string": "time.sleep(3)"})
        self.assertEqual(code, 0)

    def test_editing_part_of_existing_skip_line_is_allowed(self):
        path = self.root / "src" / "x.test.ts"
        (self.root / "pytest.ini").unlink()  # unknown stack: every common test glob applies
        path.parent.mkdir()
        path.write_text("it.skip('old title', () => {})\n", encoding="utf-8")
        code, _ = self.run_check("Edit", {"file_path": str(path), "old_string": "'old title'", "new_string": "'new title'"})
        self.assertEqual(code, 0)

    def test_new_skip_next_to_existing_skip_still_blocks(self):
        path = self.root / "src" / "x.test.ts"
        (self.root / "pytest.ini").unlink()  # unknown stack: every common test glob applies
        path.parent.mkdir()
        path.write_text("it.skip('old title', () => {})\n", encoding="utf-8")
        code, _ = self.run_check("Edit", {"file_path": str(path), "old_string": "it.skip('old title', () => {})\n",
                                          "new_string": "it.skip('old title', () => {})\nit.skip('b', () => {})\n"})
        self.assertEqual(code, 2)

    def test_changing_existing_sleep_argument_is_allowed(self):
        path = self.root / "tests" / "test_a.py"
        path.write_text("    time.sleep(2)\n", encoding="utf-8")
        code, _ = self.run_check("Edit", {"file_path": str(path), "old_string": "time.sleep(2)", "new_string": "time.sleep(3)"})
        self.assertEqual(code, 0)

    def test_file_outside_root_is_ignored(self):
        with tempfile.TemporaryDirectory(dir=str(self.root.parent)) as other:
            code, _ = self.run_check("Write", {"file_path": str(Path(other) / "test_z.py"), "content": "time.sleep(1)\n"})
        self.assertEqual(code, 0)

    def test_project_dir_env_beats_moved_cwd(self):
        (self.root / ".qa").mkdir()
        (self.root / ".qa" / "profile.json").write_text(json.dumps({"guard": {"enabled": False}}), encoding="utf-8")
        payload = {"tool_name": "Write", "cwd": str(self.root / "tests"),
                   "tool_input": {"file_path": str(self.root / "tests" / "test_a.py"), "content": "time.sleep(1)\n"}}
        self.assertEqual(guard_tests.check(payload, io.StringIO()), 0)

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


class MainBlockTest(unittest.TestCase):
    def test_main_prints_deny_json_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as d:
            payload = {"tool_name": "Write", "tool_input": {"file_path": str(Path(d) / "test_a.py"), "content": "time.sleep(1)\n"}}
            out = io.StringIO()
            with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": d}), mock.patch.object(sys, "stdin", io.StringIO(json.dumps(payload))), \
                    mock.patch.object(sys, "stdout", out):
                code = guard_tests.main()
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["hookSpecificOutput"]["permissionDecision"], "deny")


class SubprocessTest(unittest.TestCase):
    def run_hook(self, stdin, tmp, cwd):
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp)}
        return subprocess.run([sys.executable, str(ROOT / "plugins/testcraft/hooks/guard_tests.py")],
                              input=stdin, capture_output=True, text=True, cwd=cwd, env=env)

    def test_blocks_from_other_cwd(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            (tmp / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
            (tmp / "tests").mkdir()
            payload = {"tool_name": "Write", "cwd": str(tmp / "tests"),
                       "tool_input": {"file_path": str(tmp / "tests" / "test_x.py"), "content": "time.sleep(1)\n"}}
            r = self.run_hook(json.dumps(payload), tmp, tmp / "tests")
        self.assertEqual(r.returncode, 0)
        decision = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertIn("fixed wait", decision["permissionDecisionReason"])

    def test_bad_json_fails_open(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.run_hook("not json", Path(d), d)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
