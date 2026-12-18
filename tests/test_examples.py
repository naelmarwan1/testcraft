"""The example repositories keep their planted problems (the evals depend on them)."""
import importlib
import sys
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHOP = ROOT / "examples" / "pytest-shop"
TODO = ROOT / "examples" / "playwright-todo"
sys.path.insert(0, str(ROOT / "plugins" / "testcraft" / "skills" / "triage-failure" / "scripts"))

import signatures  # noqa: E402


def read(path):
    return path.read_text(encoding="utf-8")


class PytestShopTest(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(SHOP))
        for name in [m for m in sys.modules if m == "shop" or m.startswith("shop.")]:
            del sys.modules[name]
        self.cart_module = importlib.import_module("shop.cart")

    def tearDown(self):
        sys.path.remove(str(SHOP))

    def total_for(self, quantity):
        cart = self.cart_module.Cart()
        cart.add_item("notebook", "4.00", quantity)
        return cart.total()

    def test_bulk_discount_bug_is_planted(self):
        self.assertEqual(self.total_for(10), Decimal("40.00"))
        self.assertEqual(self.total_for(11), Decimal("39.60"))

    def test_flaky_test_waits_a_fixed_time(self):
        self.assertIn("time.sleep(0.09)", read(SHOP / "tests" / "test_orders.py"))
        self.assertIn("random.uniform(0.02, 0.12)", read(SHOP / "shop" / "orders.py"))

    def test_polling_helper_exists_and_is_allowed(self):
        helper = read(SHOP / "tests" / "support" / "waiting.py")
        self.assertIn("def wait_until(", helper)
        self.assertIn("testcraft: allow", helper)

    def test_remove_item_has_no_tests(self):
        for test_file in (SHOP / "tests").glob("test_*.py"):
            self.assertNotIn("remove_item", read(test_file))

    def test_nightly_history_is_planted(self):
        reports = sorted((SHOP / "reports" / "nightly").glob("run-*.xml"))
        self.assertEqual([p.name for p in reports], [f"run-{i:02d}.xml" for i in range(1, 9)])

    def test_conftest_has_three_fixtures(self):
        self.assertEqual(read(SHOP / "tests" / "conftest.py").count("@pytest.fixture"), 3)


class PlaywrightTodoTest(unittest.TestCase):
    def test_counter_bug_is_planted(self):
        self.assertIn("const left = todos.length;", read(TODO / "app" / "app.js"))

    def test_stale_locator_is_planted(self):
        self.assertIn("getByTestId('clear-done')", read(TODO / "tests" / "todo.spec.ts"))
        self.assertIn('data-testid="clear-completed"', read(TODO / "app" / "index.html"))

    def test_flaky_test_waits_a_fixed_time(self):
        self.assertIn("waitForTimeout(200)", read(TODO / "tests" / "save.spec.ts"))

    def test_ci_report_clusters(self):
        failures = signatures.parse_junit(str(TODO / "reports" / "ci-junit.xml"))
        counts = sorted((c["count"] for c in signatures.cluster(failures)), reverse=True)
        self.assertEqual(counts, [5, 1, 1])


class PlantedDocsTest(unittest.TestCase):
    def test_each_example_documents_its_planted_problems(self):
        for example in (SHOP, TODO):
            with self.subTest(example=example.name):
                self.assertTrue((example / "PLANTED.md").is_file())
                self.assertIn("PLANTED.md", read(example / "README.md"))


if __name__ == "__main__":
    unittest.main()
