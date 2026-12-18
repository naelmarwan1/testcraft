import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "skills" / "detect-flake" / "scripts"))
import flake_history  # noqa: E402

NIGHTLY = ROOT / "examples" / "pytest-shop" / "reports" / "nightly"


class ClassifyTest(unittest.TestCase):
    def check(self, seq, expected):
        outcomes = [(i, "fail" if c == "F" else "pass") for i, c in enumerate(seq, start=1)]
        self.assertEqual(flake_history.classify(outcomes), expected)

    def test_classes(self):
        self.check("PPPP", ("STABLE", None))
        self.check("FFFF", ("ALWAYS_FAILS", None))
        self.check("PFPP", ("FLAKY", None))
        self.check("FPPP", ("FLAKY", None))
        self.check("PPFF", ("BROKEN_SINCE", 3))
        self.check("PPPF", ("NEW_FAILURE", 4))

    def test_retry_inside_one_run_counts_as_flaky(self):
        self.assertEqual(flake_history.classify([(1, "pass"), (2, "fail"), (2, "pass")]), ("FLAKY", None))


class JunitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def report(self, name, cases):
        path = self.dir / name
        path.write_text("<testsuite>" + "".join(cases) + "</testsuite>", encoding="utf-8")
        return str(path)

    def test_skips_are_counted_not_classified(self):
        a = self.report("a.xml", ['<testcase classname="c" name="t"><skipped/></testcase>'])
        b = self.report("b.xml", ['<testcase classname="c" name="t"><failure message="boom 1"/></testcase>'])
        c = self.report("c.xml", ['<testcase classname="c" name="t"/>'])
        row = flake_history.history([flake_history.read_run(p) for p in (a, b, c)])["tests"][0]
        self.assertEqual((row["verdict"], row["skipped"], row["runs"], row["fail_runs"]), ("FLAKY", 1, 2, [2]))

    def test_signatures_are_normalized_and_counted(self):
        runs = [self.report(f"{i}.xml", [f'<testcase classname="c" name="t"><failure message="Timeout {ms}ms"/></testcase>'])
                for i, ms in enumerate((500, 900))]
        row = flake_history.history([flake_history.read_run(p) for p in runs])["tests"][0]
        self.assertEqual(row["signatures"], [{"signature": "Timeout <N>ms", "count": 2}])

    def test_test_added_later_has_fewer_runs(self):
        a = self.report("a.xml", ['<testcase classname="c" name="old"/>'])
        b = self.report("b.xml", ['<testcase classname="c" name="old"/>', '<testcase classname="c" name="new"/>'])
        rows = {r["test"]: r for r in flake_history.history([flake_history.read_run(p) for p in (a, b)])["tests"]}
        self.assertEqual((rows["c.old"]["runs"], rows["c.new"]["runs"]), (2, 1))

    def test_main_hides_stable_unless_all(self):
        a = self.report("a.xml", ['<testcase classname="c" name="ok"/>', '<testcase classname="c" name="bad"><error/></testcase>'])
        for argv, expected in ((["--junit", a], ["c.bad"]), (["--junit", a, "--all"], ["c.bad", "c.ok"])):
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(flake_history.main(argv), 0)
            data = json.loads(out.getvalue())
            self.assertEqual([r["test"] for r in data["tests"]], expected)
            self.assertEqual(data["stable"], 1)

    def test_main_bad_xml_returns_1(self):
        bad = self.dir / "bad.xml"
        bad.write_text("<nope", encoding="utf-8")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(flake_history.main(["--junit", str(bad)]), 1)


class NightlyExampleTest(unittest.TestCase):
    def test_planted_history(self):
        reports = sorted(str(p) for p in NIGHTLY.glob("run-*.xml"))
        self.assertEqual(len(reports), 8)
        rows = {r["test"]: r for r in flake_history.history([flake_history.read_run(p) for p in reports])["tests"]}
        flaky = rows["tests.test_orders.test_order_completes"]
        broken = rows["tests.test_cart.test_rejects_zero_quantity"]
        self.assertEqual((flaky["verdict"], flaky["fail_runs"]), ("FLAKY", [2, 5, 7]))
        self.assertEqual((broken["verdict"], broken["since_run"]), ("BROKEN_SINCE", 6))
        self.assertEqual(sum(r["verdict"] == "STABLE" for r in rows.values()), 5)


if __name__ == "__main__":
    unittest.main()
