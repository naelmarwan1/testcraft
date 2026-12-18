import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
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


PLAYWRIGHT = """<testsuites><testsuite name="cart.spec.ts">
<testcase name="adds item" classname="cart.spec.ts"><failure message="cart.spec.ts:10:5 adds item" type="FAILURE"><![CDATA[  [chromium] \u203a cart.spec.ts:10:5 \u203a adds item \u2500\u2500\u2500\u2500

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:3000/cart
]]></failure></testcase>
<testcase name="removes item" classname="cart.spec.ts"><failure message="cart.spec.ts:22:5 removes item" type="FAILURE"><![CDATA[  [chromium] \u203a cart.spec.ts:22:5 \u203a removes item \u2500\u2500\u2500\u2500

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:3001/cart
]]></failure></testcase>
</testsuite></testsuites>"""

GO = """<testsuites><testsuite name="shop">
<testcase classname="shop" name="TestTotal"><failure message="Failed" type=""><![CDATA[    cart_test.go:42: expected 3, got 4]]></failure></testcase>
<testcase classname="shop" name="TestDB"><failure message="FAILURE" type=""><![CDATA[    db_test.go:12: dial tcp 127.0.0.1:5432: connect: connection refused]]></failure></testcase>
</testsuite></testsuites>"""


class NormalizeTest(unittest.TestCase):
    def test_ansi_codes_stripped(self):
        self.assertEqual(
            signatures.normalize("\x1b[31mAssertionError: expected 3, got 4\x1b[39m"),
            signatures.normalize("AssertionError: expected 3, got 4"),
        )
        a = signatures.normalize("\x1b[2mexpect(received).toBe(expected)\x1b[22m\n\nExpected: 3")
        b = signatures.normalize("\x1b[2mexpect(received).toBe(expected)\x1b[22m\n\nExpected: \"admin\"")
        self.assertNotEqual(a, b)

    def test_numbers_collapse(self):
        self.assertEqual(signatures.normalize("Timeout 5000ms exceeded"), "Timeout <N>ms exceeded")
        self.assertEqual(signatures.normalize("Timeout 5000ms exceeded"), signatures.normalize("Timeout 30000ms exceeded"))

    def test_uuid_and_timestamp(self):
        msg = "order 3f2b8c1e-1234-4abc-9def-0123456789ab failed at 2026-12-09T10:11:12.345Z"
        self.assertEqual(signatures.normalize(msg), "order <ID> failed at <TS>")

    def test_paths(self):
        self.assertEqual(signatures.normalize("FileNotFoundError: /tmp/run-1/data.json"), "FileNotFoundError: <PATH>")

    def test_paths_only_with_extension(self):
        n = signatures.normalize
        self.assertNotEqual(n("GET /api/users returned 500"), n("GET /api/orders returned 500"))
        self.assertNotEqual(n("expected application/json got text/html"), n("expected text/html got application/json"))
        self.assertNotEqual(n("toHaveURL(/dashboard/)"), n("toHaveURL(/login/)"))
        self.assertEqual(n("bad C:\\work\\a\\b.txt"), "bad <PATH>")
        self.assertEqual(n("bad tests/test_a.py"), "bad <PATH>")
        self.assertEqual(n("get http://localhost:3000/x"), "get http://localhost:<N>/x")

    def test_mixed_ids(self):
        n = signatures.normalize
        self.assertEqual(n("cus_Q8x7Lm2KpZ"), n("cus_A1b2C3d4E5"))
        self.assertEqual(n("req_8f3a2b1c"), n("req_ab12cd34"))
        self.assertEqual(n("user 12345678901"), n("user 123456789012"))
        self.assertIn("opentest4j", n("org.opentest4j.AssertionFailedError: x"))
        self.assertIn("Base64Encoder", n("Base64Encoder failed"))

    def test_counter_suffix_is_not_an_id(self):
        n = signatures.normalize
        self.assertEqual(n("fixture test_case_123 missing"), "fixture test_case_123 missing")
        self.assertNotEqual(n("fixture test_case_123 missing"), n("fixture test_case_456 missing"))
        self.assertEqual(n("order_12345678 not found"), n("order_87654321 not found"))

    def test_mime_type_with_plus_is_not_a_path(self):
        n = signatures.normalize
        self.assertIn("application/vnd.api+json", n("expected application/vnd.api+json got text/html"))
        self.assertNotEqual(n("expected application/vnd.api+json"), n("expected application/hal+json"))

    def test_junit_expected_but_was_keeps_status_codes(self):
        n = signatures.normalize
        self.assertNotEqual(n("expected:<200> but was:<500>"), n("expected:<200> but was:<404>"))
        self.assertEqual(n("expected:<3> but was:<4>"), n("expected:<5> but was:<9>"))

    def test_http_status_codes_kept(self):
        n = signatures.normalize
        self.assertNotEqual(n("AssertionError: assert 404 == 200"), n("AssertionError: assert 500 == 200"))
        self.assertNotEqual(n("expected status 401 but was 403"), n("expected status 401 but was 200"))
        self.assertEqual(n("Timeout 500ms exceeded"), "Timeout <N>ms exceeded")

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


class MatcherHeaderTest(unittest.TestCase):
    HEAD = "expect(received).toBe(expected) // Object.is equality\n\n"

    def test_values_differ_gives_different_signatures(self):
        a = signatures.normalize(self.HEAD + 'Expected: "admin"\nReceived: "user"')
        b = signatures.normalize(self.HEAD + 'Expected: "guest"\nReceived: "user"')
        self.assertNotEqual(a, b)

    def test_numbers_only_same_signature(self):
        a = signatures.normalize(self.HEAD + "Expected: 3\nReceived: 4")
        b = signatures.normalize(self.HEAD + "Expected: 5\nReceived: 9")
        self.assertEqual(a, b)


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


class RobustnessTest(unittest.TestCase):
    def test_cluster_skips_non_dicts(self):
        clusters = signatures.cluster([1, {"test": "a", "message": "x"}])
        self.assertEqual([c["count"] for c in clusters], [1])

    def test_main_invalid_xml_returns_1(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.xml"
            bad.write_text("<not xml", encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                code = signatures.main(["--junit", str(bad)])
        self.assertEqual(code, 1)
        self.assertTrue(err.getvalue().startswith("signatures: "))

    def test_main_non_list_json_returns_1(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "f.json"
            f.write_text('{"a": 1}', encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(signatures.main([str(f)]), 1)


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
            {"test": "tests.test_db.test_conn", "message": "ConnectionRefusedError: refused", "kind": "error"},
        ])

    def _clusters(self, xml):
        self.report.write_text(xml, encoding="utf-8")
        return signatures.cluster(signatures.parse_junit(str(self.report)))

    def test_playwright_same_error_one_cluster(self):
        clusters = self._clusters(PLAYWRIGHT)
        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["count"], 2)

    def test_go_two_clusters(self):
        clusters = self._clusters(GO)
        self.assertEqual(len(clusters), 2)

    def test_gotestsum_body_skips_run_and_fail_lines(self):
        xml = ('<testsuites><testsuite><testcase classname="cart" name="TestTotal"><failure message="Failed">'
               '=== RUN   TestTotal\n    cart_test.go:42: expected 3, got 4\n--- FAIL: TestTotal (0.00s)'
               '</failure></testcase></testsuite></testsuites>')
        self.report.write_text(xml, encoding="utf-8")
        self.assertEqual(signatures.parse_junit(str(self.report))[0]["message"], "cart_test.go:42: expected 3, got 4")

    def test_cli_junit(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = signatures.main(["--junit", str(self.report)])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out.getvalue())), 2)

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


if __name__ == "__main__":
    unittest.main()
