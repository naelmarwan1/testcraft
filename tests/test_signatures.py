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
