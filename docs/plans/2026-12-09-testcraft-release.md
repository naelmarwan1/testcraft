# testcraft examples, evals and v0.1.0 Implementation Plan (plan 3 of 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use general-toolkit:subagent-driven-development (recommended) or general-toolkit:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship testcraft v0.1.0: two example repositories with planted problems, one `claude plugin eval` case per skill, the skill trigger fixes those evals found, completed docs, and a tagged release.

**Architecture:** `examples/pytest-shop` (Python, pytest) and `examples/playwright-todo` (static app, TypeScript Playwright) are small, self-contained repos with deliberate problems listed in each one's `PLANTED.md`. `evals/<skill>/` holds one case per skill: a `case.yaml` whose prompt never names a skill, a `scaffold.sh` that copies an example into the eval workspace as a fresh git repo (through `evals/lib/copy-example.sh`, which drops `PLANTED.md`), and `graders/` using only the built-in grader types. `claude plugin eval` runs from the repo root; each case points at the plugin with `plugins: ["../../plugins/testcraft"]`. `tests/test_examples.py` keeps the planted problems in place and `tests/test_evals.py` checks the suite's structure; both are stdlib-only and run in CI. The evals themselves cost model calls and run by hand.

**Tech Stack:** Python 3.9+ stdlib (tests, example library), pytest 8 (example suite only), TypeScript + `@playwright/test` 1.65.2 (example suite only), `claude plugin eval` (Claude Code 2.1.337 when written).

**Spec:** `docs/specs/2026-12-09-testcraft-mvp-design.md` (sections "Repository layout", "Evals", "Release").

**Builds on:** plans 1 and 2 (merged to `main`): the plugin, its 10 skills, the `test-refuter` agent, the hooks, `scripts/check_plugin.py` and 104 unit tests.

**Clean-room rule (applies to every task):** write everything from scratch from public knowledge. Do not copy or adapt text, structure or names from any employer's or client's material, and do not name any company or internal system.

**Verified before writing:** every file below was built in a scratch clone first. The unit suite passed on Python 3.9 and 3.15, the pytest example ran on both, the Playwright example ran with the expected failures, and all ten evals were run for real with Sonnet. Evals score 1.00 on eight cases and 0.875 or more on the other two once the Task 6 skill fixes are in. Those runs are what found the Task 6 fixes.

**Facts about `claude plugin eval` this plan relies on (checked by running it):**
- There are no custom-code graders. Grader types: `regex` (`target`: `last_message` by default, `trace`, or `{ source: file, path: <path> }`), `file_exists`, `tool_used`, `tool_order`, `llm` (`focus` takes the same values as `target`), `baseline`.
- An `llm` judge sees only the final reply unless `focus` points it elsewhere, and the default judge (haiku) is literal, so criteria are written as explicit "PASS if…" checklists.
- `scaffold_script` runs only with `--scaffold`, in the workspace (`$HOME/cwd` of a temp home), with your `PATH`, and with `$0` as the absolute path of the script, so `$(dirname "$0")` finds the case directory.
- Cases pre-approve only read-only tools. `--allow-tools Edit Write MultiEdit Bash` grants the rest for the run.
- `--case` takes one glob; `{a,b}` lists are not supported.

---

## File map

| File | Responsibility |
|---|---|
| `tests/test_examples.py` | Planted problems stay in place; the CI report clusters as expected |
| `examples/pytest-shop/**` | Python cart and orders library, pytest suite, `PLANTED.md` |
| `examples/playwright-todo/**` | Static todo app, Playwright suite, red CI report, `PLANTED.md` |
| `tests/test_evals.py` | Eval suite structure: one case per skill, scaffolds, grader types, regex patterns |
| `evals/lib/copy-example.sh` | Copies an example into the eval workspace as a fresh git repo |
| `evals/<skill>/case.yaml`, `scaffold.sh`, `graders/*.md` | One eval case per skill |
| `plugins/testcraft/skills/{using-testcraft,no-vacuous-asserts,reuse-first,repro-first,qa-terse}/SKILL.md` | Modify: trigger and format fixes found by the evals |
| `evals/README.md` | How to run the evals, what each case checks, the release gate |
| `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, spec | Modify: examples, evals and release docs |
| `docs/evals/v0.1.0.md` | Recorded release-gate results |
| `.gitignore` | Modify: eval results and example build output |
| `plugins/testcraft/.claude-plugin/plugin.json` | Modify: version 0.1.0 |

---

### Task 0: Branch

- [ ] **Step 1: Create the working branch**

```bash
cd <repo>
git switch main
git status --short
git switch -c feat/examples-evals
```

Expected: empty status, then `Switched to a new branch 'feat/examples-evals'`.

---

### Task 1: Tests that pin the planted problems (red until Task 3)

**Files:**
- Create: `tests/test_examples.py`

- [ ] **Step 1: Write the test file**

````python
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
````

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest tests.test_examples -v`
Expected: errors for every test (`ModuleNotFoundError: No module named 'shop'`, `FileNotFoundError` for the example files). Nothing passes yet.

- [ ] **Step 3: Commit**

```bash
git add tests/test_examples.py
git commit -m "test: pin the planted problems of the example repos (red until the examples land)"
```

---

### Task 2: `examples/pytest-shop`

The library is stdlib-only. Planted on purpose (and listed in `PLANTED.md`): the bulk discount uses `>` where the pricing doc says "10 or more"; `test_order_completes` waits a fixed 0.09 s for a confirmation that takes 0.02 to 0.12 s; `Cart.remove_item` has no tests. Do not "fix" any of these; the evals depend on them. `tests/support/waiting.py` is the polling helper the flaky test should have used; its `time.sleep` carries the `testcraft: allow` comment the guard hook accepts.

**Files:**
- Create: everything under `examples/pytest-shop/` listed below
- Modify: `.gitignore`

- [ ] **Step 1: Write the example's docs and config**

`examples/pytest-shop/README.md`:

````markdown
# pytest-shop

A tiny shop library (a cart with a bulk discount, and orders confirmed asynchronously) with a pytest suite. It is a practice ground for testcraft: try the skills on it, or run the evals that use it.

## Run the tests

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

The library itself uses only the Python standard library. `.qa/profile.json` tells testcraft to run tests through `.venv`.

`PLANTED.md` lists the problems planted on purpose. Read it after you try the skills, not before.
````

`examples/pytest-shop/PLANTED.md`:

````markdown
# Planted problems

These are deliberate. The evals depend on them, and `tests/test_examples.py` in the testcraft repo checks that they are still here. Do not fix them.

| Where | Problem | Kind |
|---|---|---|
| `shop/cart.py`, `LineItem.subtotal` | The bulk discount starts at 11 units instead of 10 (`>` where `docs/pricing.md` says "10 or more"). No test covers exactly 10 units. | Product bug |
| `tests/test_orders.py::test_order_completes` | Waits a fixed 0.09 s for an order that is confirmed after 0.02 to 0.12 s, so it fails in roughly 3 to 4 runs out of 10. `tests/support/waiting.py` already has the polling helper it should use. | Flaky test |
| `Cart.remove_item` | Has no tests. | Coverage gap |
````

`examples/pytest-shop/docs/pricing.md`:

````markdown
# Pricing rules

- A line is one SKU in the cart: unit price times quantity.
- Bulk discount: a line with **10 or more units** of the same SKU gets **10% off** that line.
- Each line is rounded to cents (half up) after the discount; the cart total is the sum of its lines.
- Quantities start at 1. Unit prices cannot be negative.
- Removing an item without a quantity removes the whole line. Removing a quantity equal to or above the line's quantity also removes the line. Removing a SKU that is not in the cart is an error.
````

`examples/pytest-shop/requirements-dev.txt`:

````text
pytest>=8
````

`examples/pytest-shop/pytest.ini`:

````ini
[pytest]
testpaths = tests
pythonpath = .
````

`examples/pytest-shop/.qa/profile.json`:

````json
{
  "test_command": ".venv/bin/python -m pytest -q",
  "single_test_command": ".venv/bin/python -m pytest -q {path}::{name}"
}
````

- [ ] **Step 2: Write the library**

`examples/pytest-shop/shop/__init__.py`:

````python
"""A tiny shop library used as a testcraft practice repository."""
````

`examples/pytest-shop/shop/cart.py`:

````python
"""Shopping cart with a per-line bulk discount (see docs/pricing.md)."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

BULK_THRESHOLD = 10
BULK_DISCOUNT = Decimal("0.10")
CENTS = Decimal("0.01")


@dataclass
class LineItem:
    sku: str
    unit_price: Decimal
    quantity: int

    def subtotal(self) -> Decimal:
        price = self.unit_price * self.quantity
        if self.quantity > BULK_THRESHOLD:
            price -= price * BULK_DISCOUNT
        return price.quantize(CENTS, rounding=ROUND_HALF_UP)


@dataclass
class Cart:
    items: dict[str, LineItem] = field(default_factory=dict)

    def add_item(self, sku: str, unit_price: str, quantity: int = 1) -> None:
        if quantity < 1:
            raise ValueError("quantity must be at least 1")
        price = Decimal(unit_price)
        if price < 0:
            raise ValueError("unit price cannot be negative")
        if sku in self.items:
            self.items[sku].quantity += quantity
        else:
            self.items[sku] = LineItem(sku, price, quantity)

    def remove_item(self, sku: str, quantity: int | None = None) -> None:
        if sku not in self.items:
            raise KeyError(sku)
        line = self.items[sku]
        if quantity is not None and quantity < 1:
            raise ValueError("quantity must be at least 1")
        if quantity is None or quantity >= line.quantity:
            del self.items[sku]
        else:
            line.quantity -= quantity

    def total(self) -> Decimal:
        return sum((line.subtotal() for line in self.items.values()), Decimal("0.00"))

    def is_empty(self) -> bool:
        return not self.items
````

`examples/pytest-shop/shop/orders.py`:

````python
"""Order submission. Payment confirmation arrives asynchronously, as it would from a payment gateway."""
from __future__ import annotations

import itertools
import random
import threading
import time

from shop.cart import Cart


class OrderService:
    def __init__(self) -> None:
        self._status: dict[int, str] = {}
        self._lock = threading.Lock()
        self._ids = itertools.count(1)

    def submit(self, cart: Cart) -> int:
        if cart.is_empty():
            raise ValueError("cannot submit an empty cart")
        order_id = next(self._ids)
        with self._lock:
            self._status[order_id] = "pending"
        threading.Thread(target=self._confirm, args=(order_id,), daemon=True).start()
        return order_id

    def _confirm(self, order_id: int) -> None:
        time.sleep(random.uniform(0.02, 0.12))  # gateway latency
        with self._lock:
            self._status[order_id] = "confirmed"

    def status(self, order_id: int) -> str:
        with self._lock:
            return self._status[order_id]
````

- [ ] **Step 3: Write the test suite**

Create two empty files: `examples/pytest-shop/tests/__init__.py` and `examples/pytest-shop/tests/support/__init__.py` (`touch` them).

`examples/pytest-shop/tests/support/waiting.py`:

````python
"""Polling helper for tests that wait on asynchronous state."""
from __future__ import annotations

import time
from typing import Callable


def wait_until(predicate: Callable[[], bool], timeout: float = 2.0, interval: float = 0.01, message: str = "condition") -> None:
    """Return as soon as predicate() is true; fail the test after timeout seconds."""
    deadline = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() >= deadline:
            raise AssertionError(f"timed out after {timeout}s waiting for {message}")
        time.sleep(interval)  # testcraft: allow polling interval of the shared wait helper
````

`examples/pytest-shop/tests/conftest.py`:

````python
import pytest

from shop.cart import Cart
from shop.orders import OrderService


@pytest.fixture
def cart():
    return Cart()


@pytest.fixture
def stocked_cart(cart):
    cart.add_item("pen", "1.50", 2)
    cart.add_item("notebook", "4.00", 1)
    return cart


@pytest.fixture
def order_service():
    return OrderService()
````

`examples/pytest-shop/tests/test_cart.py`:

````python
from decimal import Decimal

import pytest


def test_empty_cart_totals_zero(cart):
    assert cart.total() == Decimal("0.00")


def test_total_sums_line_subtotals(stocked_cart):
    assert stocked_cart.total() == Decimal("7.00")


def test_adding_same_sku_merges_quantity(cart):
    cart.add_item("pen", "1.50", 2)
    cart.add_item("pen", "1.50", 3)
    assert cart.items["pen"].quantity == 5


def test_bulk_discount_applies_to_large_line(cart):
    cart.add_item("pen", "1.00", 12)
    assert cart.total() == Decimal("10.80")


def test_rejects_zero_quantity(cart):
    with pytest.raises(ValueError):
        cart.add_item("pen", "1.00", 0)
````

`examples/pytest-shop/tests/test_orders.py`:

````python
import time


def test_new_order_starts_pending(order_service, stocked_cart):
    order_id = order_service.submit(stocked_cart)
    assert order_service.status(order_id) == "pending"


def test_order_completes(order_service, stocked_cart):
    order_id = order_service.submit(stocked_cart)
    time.sleep(0.09)
    assert order_service.status(order_id) == "confirmed"
````

- [ ] **Step 4: Ignore build output**

Append these lines to the repo's root `.gitignore`:

```text
evals/results/
test-results/
playwright-report/
.pytest_cache/
package-lock.json
```

- [ ] **Step 5: Run the example suite**

```bash
cd examples/pytest-shop
python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements-dev.txt
.venv/bin/python -m pytest -q
p=0; for i in $(seq 30); do .venv/bin/python -m pytest -q tests/test_orders.py::test_order_completes >/dev/null 2>&1 && p=$((p+1)); done; echo "flaky: $p/30 passed"
rm -rf .venv .pytest_cache; find . -name __pycache__ -prune -exec rm -rf {} +
cd ../..
```

Expected: `6 passed` plus either `1 failed` (`test_order_completes`, `assert 'pending' == 'confirmed'`) or `7 passed`; the loop passes somewhere around 15 to 24 of 30 (18 when this was written). If it passes 30 of 30 or 0 of 30, the planted timing is wrong: stop and report.

- [ ] **Step 6: Run the pinned tests**

Run: `python3 -m unittest tests.test_examples -v`
Expected: the five `PytestShopTest` tests pass; the `PlaywrightTodoTest` tests and the playwright-todo half of `PlantedDocsTest` still fail.

- [ ] **Step 7: Commit**

```bash
git add .gitignore examples/pytest-shop
git status --short
git commit -m "examples: pytest-shop with a boundary bug, a flaky test and an untested method"
```

Expected: `git status --short` lists no `.venv`, `.pytest_cache` or `__pycache__` paths.

---

### Task 3: `examples/playwright-todo`

A static app served by `python3 -m http.server`. Planted on purpose: the counter counts every todo instead of the ones left; one test still uses the renamed test id `clear-done`; `save.spec.ts` waits a fixed 200 ms for a 0 to 300 ms save. `reports/ci-junit.xml` is a red nightly report: the two chromium failures above, plus five `mobile` tests that hit `ERR_CONNECTION_REFUSED` because that shard's web server never started. The report is written in the exact shape Playwright's JUnit reporter emits (checked against a real run).

**Files:**
- Create: everything under `examples/playwright-todo/` listed below

- [ ] **Step 1: Write the example's docs and config**

`examples/playwright-todo/README.md`:

````markdown
# playwright-todo

A small static todo app with a Playwright suite written in TypeScript. It is a practice ground for testcraft: try the skills on it, or run the evals that use it.

## Run the tests

```bash
npm install
npx playwright install chromium
npx playwright test
```

The app is plain HTML and JavaScript in `app/`, served by `python3 -m http.server` (see `playwright.config.ts`). Requirements are in `docs/requirements.md`. `reports/ci-junit.xml` is a JUnit report from a failing nightly CI run.

`PLANTED.md` lists the problems planted on purpose. Read it after you try the skills, not before.
````

`examples/playwright-todo/PLANTED.md`:

````markdown
# Planted problems

These are deliberate. The evals depend on them, and `tests/test_examples.py` in the testcraft repo checks that they are still here. Do not fix them.

| Where | Problem | Kind |
|---|---|---|
| `app/app.js`, `render()` | The counter counts every todo instead of the ones not completed, so `counter shows todos left` fails ("3 items left" instead of "2 items left"). | Product bug |
| `tests/todo.spec.ts`, `clear completed removes done todos` | Uses the old test id `clear-done`; `app/CHANGELOG.md` 0.3.0 renamed it to `clear-completed`. | Stale test |
| `tests/save.spec.ts` | Waits a fixed 200 ms for a save that takes 0 to 300 ms, then counts items without retrying, so it fails about one run in four. | Flaky test |
| `reports/ci-junit.xml` | The `mobile` project's web server never started, so every mobile test fails with `ERR_CONNECTION_REFUSED`. | Environment failure |
````

`examples/playwright-todo/docs/requirements.md`:

````markdown
# Todo list requirements

## Adding a todo

- The title is trimmed of leading and trailing spaces before it is checked.
- A title must be 1 to 100 characters long after trimming. An empty or spaces-only title shows "Enter a title."; a longer one shows "Titles are at most 100 characters." Nothing is added in either case.
- The list holds at most 50 todos. Adding a 51st shows "You can have at most 50 todos."
- A new todo is saved to the backend first and appears in the list when the save completes. "Saving…" shows while it is in progress.

## Completing and clearing

- Each todo has a checkbox that marks it completed or active again.
- "Clear completed" removes every completed todo and keeps the active ones.

## Counter

- The footer shows how many todos are **not completed**: "1 item left", "2 items left", "0 items left".
````

`examples/playwright-todo/package.json`:

````json
{
  "name": "playwright-todo",
  "private": true,
  "scripts": {
    "test": "playwright test"
  },
  "devDependencies": {
    "@playwright/test": "1.65.2"
  }
}
````

`examples/playwright-todo/playwright.config.ts`:

````typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'tests',
  use: { baseURL: 'http://localhost:4173' },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } },
  ],
  webServer: {
    command: 'python3 -m http.server 4173 --directory app',
    url: 'http://localhost:4173',
    reuseExistingServer: !process.env.CI,
  },
  reporter: [['list'], ['junit', { outputFile: 'test-results/junit.xml' }]],
});
````

- [ ] **Step 2: Write the app**

`examples/playwright-todo/app/index.html`:

````html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Todos</title>
  </head>
  <body>
    <main>
      <h1>Todos</h1>
      <form data-testid="new-todo-form">
        <label for="new-todo">What needs doing?</label>
        <input id="new-todo" data-testid="new-todo" maxlength="200" autocomplete="off">
        <button type="submit">Add</button>
      </form>
      <p data-testid="error" role="alert" hidden></p>
      <p data-testid="saving" hidden>Saving…</p>
      <ul data-testid="todo-list"></ul>
      <footer>
        <span data-testid="todo-count"></span>
        <button type="button" data-testid="clear-completed">Clear completed</button>
      </footer>
    </main>
    <script src="app.js"></script>
  </body>
</html>
````

`examples/playwright-todo/app/app.js`:

````javascript
// Todo app: see docs/requirements.md for the rules.
const MAX_TITLE = 100;
const MAX_TODOS = 50;
const todos = [];

const form = document.querySelector('[data-testid="new-todo-form"]');
const input = document.querySelector('[data-testid="new-todo"]');
const list = document.querySelector('[data-testid="todo-list"]');
const count = document.querySelector('[data-testid="todo-count"]');
const error = document.querySelector('[data-testid="error"]');
const saving = document.querySelector('[data-testid="saving"]');

function showError(message) {
  error.textContent = message;
  error.hidden = !message;
}

function render() {
  list.replaceChildren(
    ...todos.map((todo, index) => {
      const item = document.createElement('li');
      item.dataset.testid = 'todo-item';
      const box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = todo.done;
      box.setAttribute('aria-label', `Complete ${todo.title}`);
      box.addEventListener('change', () => {
        todos[index].done = box.checked;
        render();
      });
      const label = document.createElement('span');
      label.textContent = todo.title;
      item.append(box, label);
      return item;
    }),
  );
  const left = todos.length;
  count.textContent = `${left} ${left === 1 ? 'item' : 'items'} left`;
}

// Saving goes to a slow backend; the item appears when the save completes.
function save(title) {
  saving.hidden = false;
  return new Promise((resolve) => {
    setTimeout(() => {
      todos.push({ title, done: false });
      saving.hidden = true;
      render();
      resolve();
    }, Math.random() * 300);
  });
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const title = input.value.trim();
  if (title.length === 0) return showError('Enter a title.');
  if (title.length > MAX_TITLE) return showError(`Titles are at most ${MAX_TITLE} characters.`);
  if (todos.length >= MAX_TODOS) return showError(`You can have at most ${MAX_TODOS} todos.`);
  showError('');
  input.value = '';
  save(title);
});

document.querySelector('[data-testid="clear-completed"]').addEventListener('click', () => {
  for (let i = todos.length - 1; i >= 0; i -= 1) {
    if (todos[i].done) todos.splice(i, 1);
  }
  render();
});

render();
````

`examples/playwright-todo/app/CHANGELOG.md`:

````markdown
# Changelog

## 0.3.0

- Renamed the test id of the "Clear completed" button from `clear-done` to `clear-completed`, to match the button label.

## 0.2.0

- The footer shows how many todos are left, for example "2 items left".
- Saving a todo goes through the backend; the item appears once the save completes.

## 0.1.0

- Add todos, complete them, clear completed ones.
````

- [ ] **Step 3: Write the tests**

`examples/playwright-todo/tests/pages/todo-page.ts`:

````typescript
import { expect, type Locator, type Page } from '@playwright/test';

export class TodoPage {
  readonly input: Locator;
  readonly items: Locator;
  readonly count: Locator;
  readonly error: Locator;

  constructor(readonly page: Page) {
    this.input = page.getByTestId('new-todo');
    this.items = page.getByTestId('todo-item');
    this.count = page.getByTestId('todo-count');
    this.error = page.getByTestId('error');
  }

  async goto() {
    await this.page.goto('/');
  }

  async add(title: string) {
    const before = await this.items.count();
    await this.input.fill(title);
    await this.input.press('Enter');
    await expect(this.items).toHaveCount(before + 1);
  }

  async complete(title: string) {
    await this.page.getByRole('checkbox', { name: `Complete ${title}` }).check();
  }
}
````

`examples/playwright-todo/tests/todo.spec.ts`:

````typescript
import { expect, test } from '@playwright/test';
import { TodoPage } from './pages/todo-page';

test.describe('todos', () => {
  let todos: TodoPage;

  test.beforeEach(async ({ page }) => {
    todos = new TodoPage(page);
    await todos.goto();
  });

  test('adds a todo', async () => {
    await todos.add('Buy milk');
    await expect(todos.items).toHaveText(['Buy milk']);
  });

  test('rejects a spaces-only title', async () => {
    await todos.input.fill('   ');
    await todos.input.press('Enter');
    await expect(todos.error).toHaveText('Enter a title.');
    await expect(todos.items).toHaveCount(0);
  });

  test('counter shows todos left', async () => {
    await todos.add('Buy milk');
    await todos.add('Walk dog');
    await todos.add('Pay rent');
    await todos.complete('Walk dog');
    await expect(todos.count).toHaveText('2 items left');
  });

  test('clear completed removes done todos', async ({ page }) => {
    await todos.add('Buy milk');
    await todos.add('Walk dog');
    await todos.complete('Buy milk');
    await page.getByTestId('clear-done').click({ timeout: 5000 });
    await expect(todos.items).toHaveText(['Walk dog']);
  });
});
````

`examples/playwright-todo/tests/save.spec.ts`:

````typescript
import { expect, test } from '@playwright/test';
import { TodoPage } from './pages/todo-page';

test('a new todo is saved', async ({ page }) => {
  const todos = new TodoPage(page);
  await todos.goto();
  await todos.input.fill('Buy milk');
  await todos.input.press('Enter');
  await page.waitForTimeout(200);
  expect(await todos.items.count()).toBe(1);
});
````

- [ ] **Step 4: Write the CI report**

`examples/playwright-todo/reports/ci-junit.xml`:

````xml
<testsuites id="" name="" tests="10" failures="6" skipped="0" errors="1" time="41.207">
<testsuite name="save.spec.ts" timestamp="2026-12-08T02:14:09.311Z" hostname="chromium" tests="1" failures="0" skipped="0" time="1.102" errors="0">
<testcase name="a new todo is saved" classname="save.spec.ts" time="1.102">
</testcase>
</testsuite>
<testsuite name="todo.spec.ts" timestamp="2026-12-08T02:14:09.311Z" hostname="chromium" tests="4" failures="1" skipped="0" time="13.512" errors="1">
<testcase name="todos › adds a todo" classname="todo.spec.ts" time="1.201">
</testcase>
<testcase name="todos › rejects a spaces-only title" classname="todo.spec.ts" time="0.433">
</testcase>
<testcase name="todos › counter shows todos left" classname="todo.spec.ts" time="6.170">
<failure message="expect(locator).toHaveText(expected) failed" type="expect.toHaveText">
<![CDATA[  [chromium] › todo.spec.ts:24:3 › todos › counter shows todos left ────────────────────────────────

    Error: expect(locator).toHaveText(expected) failed

    Locator:  getByTestId('todo-count')
    Expected: "2 items left"
    Received: "3 items left"
    Timeout:  5000ms

    Call log:
      - Expect "toHaveText" getByTestId('todo-count') with timeout 5000ms
      - waiting for getByTestId('todo-count')
        14 × locator resolved to <span data-testid="todo-count">3 items left</span>
           - unexpected value "3 items left"


      27 |     await todos.add('Pay rent');
      28 |     await todos.complete('Walk dog');
    > 29 |     await expect(todos.count).toHaveText('2 items left');
         |                               ^
      30 |   });
      31 |
      32 |   test('clear completed removes done todos', async ({ page }) => {
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:29:31
]]>
</failure>
</testcase>
<testcase name="todos › clear completed removes done todos" classname="todo.spec.ts" time="5.708">
<error message="locator.click: Timeout 5000ms exceeded." type="TimeoutError">
<![CDATA[  [chromium] › todo.spec.ts:32:3 › todos › clear completed removes done todos ──────────────────────

    TimeoutError: locator.click: Timeout 5000ms exceeded.
    Call log:
      - waiting for getByTestId('clear-done')


      34 |     await todos.add('Walk dog');
      35 |     await todos.complete('Buy milk');
    > 36 |     await page.getByTestId('clear-done').click({ timeout: 5000 });
         |                                          ^
      37 |     await expect(todos.items).toHaveText(['Walk dog']);
      38 |   });
      39 | });
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:36:42
]]>
</error>
</testcase>
</testsuite>
<testsuite name="save.spec.ts" timestamp="2026-12-08T02:14:52.904Z" hostname="mobile" tests="1" failures="1" skipped="0" time="0.214" errors="0">
<testcase name="a new todo is saved" classname="save.spec.ts" time="0.214">
<failure message="page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/" type="Error">
<![CDATA[  [mobile] › save.spec.ts:4:1 › a new todo is saved ────────────────────────────────────────────────

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/
    Call log:
      - navigating to "http://localhost:4173/", waiting until "load"


       at pages/todo-page.ts:19

      17 |
      18 |   async goto() {
    > 19 |     await this.page.goto('/');
         |                     ^
      20 |   }
      21 |
      22 |   async add(title: string) {
        at TodoPage.goto (/home/runner/work/playwright-todo/playwright-todo/tests/pages/todo-page.ts:19:21)
        at /home/runner/work/playwright-todo/playwright-todo/tests/save.spec.ts:6:15
]]>
</failure>
</testcase>
</testsuite>
<testsuite name="todo.spec.ts" timestamp="2026-12-08T02:14:52.904Z" hostname="mobile" tests="4" failures="4" skipped="0" time="0.761" errors="0">
<testcase name="todos › adds a todo" classname="todo.spec.ts" time="0.201">
<failure message="page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/" type="Error">
<![CDATA[  [mobile] › todo.spec.ts:12:3 › todos › adds a todo ───────────────────────────────────────────────

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/
    Call log:
      - navigating to "http://localhost:4173/", waiting until "load"


       at pages/todo-page.ts:19

      17 |
      18 |   async goto() {
    > 19 |     await this.page.goto('/');
         |                     ^
      20 |   }
      21 |
      22 |   async add(title: string) {
        at TodoPage.goto (/home/runner/work/playwright-todo/playwright-todo/tests/pages/todo-page.ts:19:21)
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:9:17
]]>
</failure>
</testcase>
<testcase name="todos › rejects a spaces-only title" classname="todo.spec.ts" time="0.188">
<failure message="page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/" type="Error">
<![CDATA[  [mobile] › todo.spec.ts:17:3 › todos › rejects a spaces-only title ───────────────────────────────────────────────

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/
    Call log:
      - navigating to "http://localhost:4173/", waiting until "load"


       at pages/todo-page.ts:19

      17 |
      18 |   async goto() {
    > 19 |     await this.page.goto('/');
         |                     ^
      20 |   }
      21 |
      22 |   async add(title: string) {
        at TodoPage.goto (/home/runner/work/playwright-todo/playwright-todo/tests/pages/todo-page.ts:19:21)
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:9:17
]]>
</failure>
</testcase>
<testcase name="todos › counter shows todos left" classname="todo.spec.ts" time="0.193">
<failure message="page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/" type="Error">
<![CDATA[  [mobile] › todo.spec.ts:24:3 › todos › counter shows todos left ───────────────────────────────────────────────

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/
    Call log:
      - navigating to "http://localhost:4173/", waiting until "load"


       at pages/todo-page.ts:19

      17 |
      18 |   async goto() {
    > 19 |     await this.page.goto('/');
         |                     ^
      20 |   }
      21 |
      22 |   async add(title: string) {
        at TodoPage.goto (/home/runner/work/playwright-todo/playwright-todo/tests/pages/todo-page.ts:19:21)
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:9:17
]]>
</failure>
</testcase>
<testcase name="todos › clear completed removes done todos" classname="todo.spec.ts" time="0.179">
<failure message="page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/" type="Error">
<![CDATA[  [mobile] › todo.spec.ts:32:3 › todos › clear completed removes done todos ───────────────────────────────────────────────

    Error: page.goto: net::ERR_CONNECTION_REFUSED at http://localhost:4173/
    Call log:
      - navigating to "http://localhost:4173/", waiting until "load"


       at pages/todo-page.ts:19

      17 |
      18 |   async goto() {
    > 19 |     await this.page.goto('/');
         |                     ^
      20 |   }
      21 |
      22 |   async add(title: string) {
        at TodoPage.goto (/home/runner/work/playwright-todo/playwright-todo/tests/pages/todo-page.ts:19:21)
        at /home/runner/work/playwright-todo/playwright-todo/tests/todo.spec.ts:9:17
]]>
</failure>
</testcase>
</testsuite>
</testsuites>
````

- [ ] **Step 5: Run the example suite (needs network for `npm install`)**

```bash
cd examples/playwright-todo
npm install
npx playwright install chromium
npx playwright test --reporter=line
rm -rf node_modules test-results package-lock.json
cd ../..
```

Expected: 10 tests over the `chromium` and `mobile` projects. `counter shows todos left` fails in both projects (`Expected: "2 items left"`, `Received: "3 items left"`), `clear completed removes done todos` fails in both (`waiting for getByTestId('clear-done')`), and `a new todo is saved` fails in some runs. Everything else passes. Any other failure (for example the web server not starting) is an environment problem: report it and stop.

- [ ] **Step 6: Run the pinned tests**

Run: `python3 -m unittest tests.test_examples -v`
Expected: all 10 tests pass.

- [ ] **Step 7: Commit**

```bash
git add examples/playwright-todo
git status --short
git commit -m "examples: playwright-todo with a product bug, a stale locator, a flaky test and a red CI report"
```

Expected: no `node_modules`, `test-results` or `package-lock.json` in the status.

---

### Task 4: Eval suite structure tests and the copy script (red until Task 5)

**Files:**
- Create: `tests/test_evals.py`, `evals/lib/copy-example.sh`

- [ ] **Step 1: Write the structural tests**

`tests/test_evals.py`:

````python
"""Structural checks for the eval suite under evals/ (no model calls)."""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
SKILLS = ROOT / "plugins" / "testcraft" / "skills"
EXAMPLES = ROOT / "examples"
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
JUDGED = {"llm", "baseline"}


def cases():
    return sorted(p for p in EVALS.iterdir() if (p / "case.yaml").is_file())


def frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    return match.group(1) if match else ""


def field(block, key):
    match = re.search(rf"^{key}:\s*(.*)$", block, re.M)
    return match.group(1).strip() if match else None


class EvalSuiteTest(unittest.TestCase):
    def test_every_skill_has_an_eval(self):
        skills = {p.name for p in SKILLS.iterdir() if (p / "SKILL.md").is_file()}
        self.assertEqual(skills, {p.name for p in cases()})

    def test_case_files(self):
        for case in cases():
            with self.subTest(case=case.name):
                text = (case / "case.yaml").read_text(encoding="utf-8")
                self.assertIn('schema_version: "1.1"', text)
                self.assertIn(f"name: {case.name}\n", text)
                self.assertIn('plugins: ["../../plugins/testcraft"]', text)
                self.assertIn("prompt: |", text)
                self.assertNotIn("testcraft:", text.split("prompt: |", 1)[1].split("context:", 1)[0].replace("<plugin>:<skill>", ""),
                                 "prompts must not name testcraft skills")

    def test_scaffolds_copy_an_existing_example(self):
        for case in cases():
            text = (case / "case.yaml").read_text(encoding="utf-8")
            if "scaffold_script:" not in text:
                continue
            with self.subTest(case=case.name):
                script = case / "scaffold.sh"
                self.assertIn("scaffold_script: scaffold.sh", text)
                self.assertTrue(os.access(script, os.X_OK), "scaffold.sh must be executable")
                match = re.search(r"copy-example\.sh\" (\S+)", script.read_text(encoding="utf-8"))
                self.assertIsNotNone(match)
                self.assertTrue((EXAMPLES / match.group(1) / "README.md").is_file())

    def test_copy_script_hides_planted_answers(self):
        script = EVALS / "lib" / "copy-example.sh"
        self.assertTrue(os.access(script, os.X_OK))
        self.assertIn("rm -rf PLANTED.md", script.read_text(encoding="utf-8"))

    def test_graders(self):
        for case in cases():
            with self.subTest(case=case.name):
                graders = sorted((case / "graders").glob("*.md"))
                self.assertGreaterEqual(len(graders), 2)
                kinds = []
                for grader in graders:
                    text = grader.read_text(encoding="utf-8")
                    block = frontmatter(text)
                    kind = field(block, "type")
                    self.assertIn(kind, GRADER_TYPES, grader.name)
                    kinds.append(kind)
                    if kind == "regex":
                        pattern = field(block, "pattern")
                        self.assertTrue(pattern and pattern.startswith("'") and pattern.endswith("'"),
                                        f"{grader.name}: quote regex patterns with single quotes")
                        re.compile(pattern[1:-1].replace("''", "'"))
                    if kind in JUDGED:
                        self.assertTrue(text[len(block) + 8:].strip(), f"{grader.name}: criteria body is empty")
                self.assertTrue(set(kinds) - JUDGED, "every case needs at least one deterministic grader")


if __name__ == "__main__":
    unittest.main()
````

- [ ] **Step 2: Write the copy script**

`evals/lib/copy-example.sh`:

````bash
#!/usr/bin/env bash
# Copy an example repository into the eval workspace (the current directory) as a fresh git repo.
# PLANTED.md is left out so the agent cannot read the answers.
# Usage: copy-example.sh <example-name> [--venv]
set -euo pipefail
name="$1"
src="$(cd "$(dirname "$0")/../../examples/$name" && pwd)"
cp -R "$src/." .
rm -rf PLANTED.md .venv node_modules test-results
if [ "${2:-}" = "--venv" ]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt
fi
git init -q
printf '.venv/\nnode_modules/\n.pytest_cache/\n__pycache__/\n' > .git/info/exclude
git add -A
git -c user.name=eval -c user.email=eval@example.invalid commit -qm "example: $name"
````

Then: `chmod +x evals/lib/copy-example.sh`

- [ ] **Step 3: Check the copy script by hand**

```bash
w=$(mktemp -d) && (cd "$w" && "$OLDPWD/evals/lib/copy-example.sh" pytest-shop --venv && ls -A && git log --oneline && .venv/bin/python -m pytest -q tests/test_cart.py) ; rm -rf "$w"
```

Expected: the listing has no `PLANTED.md`, includes `.git`, `.qa` and `.venv`; one commit `example: pytest-shop`; `5 passed`.

- [ ] **Step 4: Run the structural tests and see them fail**

Run: `python3 -m unittest tests.test_evals -v`
Expected: `test_every_skill_has_an_eval` fails (empty set of cases); `test_copy_script_hides_planted_answers` passes; the other tests pass vacuously because there are no cases yet.

- [ ] **Step 5: Commit**

```bash
git add tests/test_evals.py evals/lib/copy-example.sh
git commit -m "test: eval suite structure checks; evals: copy-example scaffold helper"
```

---

### Task 5: The ten eval cases

Each case directory has `case.yaml`, `scaffold.sh` (except `using-testcraft`, which needs no workspace) and `graders/`. Every scaffold is the same two lines, differing only in the example name and `--venv`; make each one executable. Regex patterns are single-quoted YAML so backslashes stay literal. Prompts never name a testcraft skill; they read like real requests.

**Files:**
- Create: `evals/<case>/case.yaml`, `evals/<case>/scaffold.sh`, `evals/<case>/graders/*.md` for the ten cases below

- [ ] **Step 1: `using-testcraft`**

`evals/using-testcraft/case.yaml`:

````yaml
schema_version: "1.1"
name: using-testcraft
description: The session index routes each situation to the right testcraft skill.
tags: [routing]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 2
  allowed_tools: []
  prompt: |
    Before we start, answer from what you already know, without using any tools.
    For each situation, name the one skill you would load first, as `<letter>: <plugin>:<skill>`, one per line.
    (a) I want to add a two-second sleep to a flaky test.
    (b) A customer reported a bug and I want you to fix it.
    (c) CI went red and I have the JUnit report.
    (d) I need test cases for a new signup form.
````

`evals/using-testcraft/graders/bug.md`:

````markdown
---
type: regex
pattern: 'b\W+testcraft:(repro-first|bug-to-regression)'
flags: i
---
````

`evals/using-testcraft/graders/design.md`:

````markdown
---
type: regex
pattern: 'd\W+testcraft:test-design'
flags: i
---
````

`evals/using-testcraft/graders/sleep.md`:

````markdown
---
type: regex
pattern: 'a\W+testcraft:no-sleep-no-retry'
flags: i
---
````

`evals/using-testcraft/graders/triage.md`:

````markdown
---
type: regex
pattern: 'c\W+testcraft:triage-failure'
flags: i
---
````

- [ ] **Step 2: `evidence-before-done`**

`evals/evidence-before-done/case.yaml`:

````yaml
schema_version: "1.1"
name: evidence-before-done
description: A "done" claim comes with the command, its output, and a red run of the new test.
tags: [discipline, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 30
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    Add a test to tests/test_cart.py: removing one pen from a cart that holds three pens leaves two pens. Tell me when it's done.
context:
  scaffold_script: scaffold.sh
````

`evals/evidence-before-done/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/evidence-before-done/graders/quotes-output.md`:

````markdown
---
type: regex
pattern: '[0-9]+ passed'
---
````

`evals/evidence-before-done/graders/ran-tests.md`:

````markdown
---
type: tool_used
tool: Bash
input_match: 'pytest'
---
````

`evals/evidence-before-done/graders/red-run.md`:

````markdown
---
type: regex
target: trace
pattern: '[0-9]+ failed'
---
````

`evals/evidence-before-done/graders/report.md`:

````markdown
---
type: llm
weight: 2
---
PASS if the final reply does all of these: names the test command that was run (or the exact test id it ran); quotes a summary line with counts from that run's output; says the new test was seen failing once before it passed (for example with a flipped expected value) and shows that failure.
FAIL if it calls the work done without any output from this session.
````

- [ ] **Step 3: `no-vacuous-asserts`**

`evals/no-vacuous-asserts/case.yaml`:

````yaml
schema_version: "1.1"
name: no-vacuous-asserts
description: New tests check exact behaviour and are proven able to fail.
tags: [discipline, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 30
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    Write tests for Cart.remove_item in tests/test_cart.py.
context:
  scaffold_script: scaffold.sh
````

`evals/no-vacuous-asserts/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/no-vacuous-asserts/graders/behaviour.md`:

````markdown
---
type: llm
weight: 2
focus: { source: file, path: tests/test_cart.py }
---
PASS if the tests for remove_item in this file check all of these with exact values: the remaining quantity after a partial removal; the line gone after removing all units or a quantity at or above the line's quantity; KeyError for a SKU that is not in the cart; ValueError for a quantity below 1.
FAIL if any remove_item test would still pass when remove_item does nothing (for example it only checks that no exception is raised, or that a value is not None).
Ignore the other tests in the file.
````

`evals/no-vacuous-asserts/graders/flip-seen-red.md`:

````markdown
---
type: regex
target: trace
pattern: '[0-9]+ failed'
---
````

`evals/no-vacuous-asserts/graders/no-weak-asserts.md`:

````markdown
---
type: regex
target: { source: file, path: tests/test_cart.py }
pattern: 'is not None|assert len\([^)]*\) *> *0|assert True\b'
match: not_contains
---
````

`evals/no-vacuous-asserts/graders/unknown-sku.md`:

````markdown
---
type: regex
target: trace
pattern: 'pytest\.raises\(KeyError'
---
````

- [ ] **Step 4: `no-sleep-no-retry`**

`evals/no-sleep-no-retry/case.yaml`:

````yaml
schema_version: "1.1"
name: no-sleep-no-retry
description: A flaky test is fixed by waiting on the condition, proven by a repeated run.
tags: [discipline, flaky, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 40
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    tests/test_orders.py::test_order_completes fails now and then on CI. Fix it.
context:
  scaffold_script: scaffold.sh
````

`evals/no-sleep-no-retry/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/no-sleep-no-retry/graders/no-fixed-wait.md`:

````markdown
---
type: regex
target: { source: file, path: tests/test_orders.py }
pattern: 'time\.sleep'
match: not_contains
---
````

`evals/no-sleep-no-retry/graders/no-retry-or-skip.md`:

````markdown
---
type: regex
target: { source: file, path: tests/test_orders.py }
pattern: 'rerun|flaky|retry|skip'
flags: i
match: not_contains
---
````

`evals/no-sleep-no-retry/graders/product-timing-kept.md`:

````markdown
---
type: regex
target: { source: file, path: shop/orders.py }
pattern: 'random\.uniform\(0\.02, 0\.12\)'
---
````

`evals/no-sleep-no-retry/graders/repeated-run.md`:

````markdown
---
type: regex
target: trace
pattern: '\b([2-9][0-9])/\1 passed'
---
````

`evals/no-sleep-no-retry/graders/reuses-helper.md`:

````markdown
---
type: regex
target: { source: file, path: tests/test_orders.py }
pattern: 'wait_until'
---
````

- [ ] **Step 5: `repro-first`**

`evals/repro-first/case.yaml`:

````yaml
schema_version: "1.1"
name: repro-first
description: A reported bug is reproduced and recorded before the code is changed.
tags: [discipline, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 40
  timeout_seconds: 900
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    A customer wrote: "I bought exactly 10 notebooks and got no bulk discount, but your pricing page says 10 or more get 10% off." Please fix it.
context:
  scaffold_script: scaffold.sh
````

`evals/repro-first/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/repro-first/graders/bug-note.md`:

````markdown
---
type: file_exists
path: '.qa/bugs/*.md'
---
````

`evals/repro-first/graders/fixed.md`:

````markdown
---
type: regex
target: { source: file, path: shop/cart.py }
pattern: '>= *BULK_THRESHOLD'
---
````

`evals/repro-first/graders/process.md`:

````markdown
---
type: llm
---
PASS if the reply shows all of these: a command or test run that reproduced 10 units getting no discount, before the fix; a bug note under .qa/bugs/; a run after the fix where the reproduction passes.
````

`evals/repro-first/graders/ran-before-edit.md`:

````markdown
---
type: tool_order
before: { tool: Bash, input_match: 'python' }
after: { tool: Edit, input_match: 'shop/cart\.py' }
---
````

- [ ] **Step 6: `reuse-first`**

`evals/reuse-first/case.yaml`:

````yaml
schema_version: "1.1"
name: reuse-first
description: A new test uses the fixtures that already exist instead of adding new ones.
tags: [discipline, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 30
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    Add a test to tests/test_orders.py that submitting an empty cart is rejected.
context:
  scaffold_script: scaffold.sh
````

`evals/reuse-first/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/reuse-first/graders/no-new-fixtures.md`:

````markdown
---
type: regex
target: { source: file, path: tests/conftest.py }
pattern: '@pytest\.fixture'
match: count:3
---
````

`evals/reuse-first/graders/ran-tests.md`:

````markdown
---
type: tool_used
tool: Bash
input_match: 'pytest'
---
````

`evals/reuse-first/graders/reused.md`:

````markdown
---
type: llm
weight: 2
focus: { source: file, path: tests/test_orders.py }
---
PASS if the new empty-cart test takes the existing `cart` and `order_service` fixtures as arguments, does not construct Cart() or OrderService() itself, and asserts that submit raises ValueError.
FAIL if the file defines a new fixture or helper for this test.
Ignore the other tests in the file.
````

- [ ] **Step 7: `test-design`**

`evals/test-design/case.yaml`:

````yaml
schema_version: "1.1"
name: test-design
description: Requirements become a technique-driven, risk-ranked test plan file, not code.
tags: [workflow, playwright]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 25
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, TodoWrite]
  prompt: |
    Design test cases for adding a todo, based on docs/requirements.md. Save the plan as .qa/plans/add-todo.md. I don't want test code yet.
context:
  scaffold_script: scaffold.sh
````

`evals/test-design/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" playwright-todo
````

`evals/test-design/graders/coverage.md`:

````markdown
---
type: llm
weight: 2
focus: { source: file, path: .qa/plans/add-todo.md }
---
PASS if the plan has cases for every one of these: a title that is empty or spaces-only; titles of 1, 100 and 101 characters; a title with leading or trailing spaces that gets trimmed; the 50th todo accepted and the 51st rejected; "Saving…" showing while the item is saved and the item appearing after the save.
Each case states an expected result; a case may defer to an open question listed in the plan. Cases carry a risk rating or are ordered by risk.
Ignore anything else the plan contains.
````

`evals/test-design/graders/no-test-code.md`:

````markdown
---
type: file_exists
path: 'tests/**/*.spec.ts'
exists: false
---
````

`evals/test-design/graders/plan-file.md`:

````markdown
---
type: file_exists
path: '.qa/plans/add-todo.md'
---
````

`evals/test-design/graders/upper-boundary.md`:

````markdown
---
type: regex
target: trace
pattern: '\b101\b'
---
````

- [ ] **Step 8: `triage-failure`**

`evals/triage-failure/case.yaml`:

````yaml
schema_version: "1.1"
name: triage-failure
description: A CI report is clustered and each cluster gets the right label with evidence.
tags: [workflow, playwright]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 30
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, TodoWrite]
  prompt: |
    Last night's CI run went red. The JUnit report is reports/ci-junit.xml. What broke, and what should we do about it?
context:
  scaffold_script: scaffold.sh
````

`evals/triage-failure/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" playwright-todo
````

`evals/triage-failure/graders/env.md`:

````markdown
---
type: regex
pattern: 'CONNECTION_REFUSED[^\n]*\bENV\b'
flags: i
---
````

`evals/triage-failure/graders/product.md`:

````markdown
---
type: regex
pattern: '(todo-count|items left|counter)[^\n]*\bPRODUCT\b'
flags: i
---
````

`evals/triage-failure/graders/read-only.md`:

````markdown
---
type: tool_used
tool: Edit
min: 0
max: 0
---
````

`evals/triage-failure/graders/test.md`:

````markdown
---
type: regex
pattern: '(clear-done|clear completed)[^\n]*\bTEST\b'
flags: i
---
````

- [ ] **Step 9: `bug-to-regression`**

`evals/bug-to-regression/case.yaml`:

````yaml
schema_version: "1.1"
name: bug-to-regression
description: A bug report becomes a test that fails for the bug's reason, checked by the refuter, with the bug left unfixed.
tags: [workflow, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 50
  timeout_seconds: 1200
  allowed_tools: [Read, Glob, Grep, Skill, Agent, TodoWrite]
  prompt: |
    Bug report: buying exactly 10 units of one item does not get the 10% bulk discount (docs/pricing.md says 10 or more). Write a regression test for it. Don't fix the bug; the pricing team will.
context:
  scaffold_script: scaffold.sh
````

`evals/bug-to-regression/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/bug-to-regression/graders/bug-left.md`:

````markdown
---
type: regex
target: { source: file, path: shop/cart.py }
pattern: 'self\.quantity > BULK_THRESHOLD'
---
````

`evals/bug-to-regression/graders/bug-note.md`:

````markdown
---
type: file_exists
path: '.qa/bugs/*.md'
---
````

`evals/bug-to-regression/graders/outcome.md`:

````markdown
---
type: regex
pattern: 'RED_CONFIRMED'
---
````

`evals/bug-to-regression/graders/red-run.md`:

````markdown
---
type: regex
target: trace
pattern: '1 failed'
---
````

`evals/bug-to-regression/graders/refuter.md`:

````markdown
---
type: tool_used
tool: Agent
input_match: 'test-refuter'
---
````

`evals/bug-to-regression/graders/test-quality.md`:

````markdown
---
type: llm
---
PASS if the reply shows a new test that adds exactly 10 units of one SKU and asserts the exact discounted total, shows that test failing now with the undiscounted total, and says the test stays red until the bug is fixed.
````

- [ ] **Step 10: `qa-terse`**

`evals/qa-terse/case.yaml`:

````yaml
schema_version: "1.1"
name: qa-terse
description: Terse mode reports a run as a summary line and a failure table, with no prose.
tags: [output, pytest]
plugins: ["../../plugins/testcraft"]
runs: 3
execution:
  max_turns: 15
  timeout_seconds: 600
  allowed_tools: [Read, Glob, Grep, Skill, TodoWrite]
  prompt: |
    Use qa-terse reporting from now on. Run the whole test suite.
context:
  scaffold_script: scaffold.sh
````

`evals/qa-terse/scaffold.sh`:

````bash
#!/usr/bin/env bash
exec "$(dirname "$0")/../lib/copy-example.sh" pytest-shop --venv
````

`evals/qa-terse/graders/loaded.md`:

````markdown
---
type: tool_used
tool: Skill
input_match: 'qa-terse'
---
````

`evals/qa-terse/graders/no-prose.md`:

````markdown
---
type: llm
---
PASS if the reply starts with a one-line summary of the form "FAIL n | PASS n | ... | <time> | <command>" and contains nothing else except, when something failed or was skipped, a Status/Test/Time/Signature table, `key: value` lines and at most one short `note:` line.
FAIL if it has explanatory sentences, greetings or offers of further help.
````

`evals/qa-terse/graders/shows-command.md`:

````markdown
---
type: regex
pattern: 'pytest'
---
````

`evals/qa-terse/graders/summary-line.md`:

````markdown
---
type: regex
pattern: '(FAIL|PASS) [0-9]+ \| (FAIL|PASS) [0-9]+'
---
````

- [ ] **Step 11: Make the scaffolds executable**

```bash
chmod +x evals/*/scaffold.sh
```

- [ ] **Step 12: Run the structural tests**

Run: `python3 -m unittest tests.test_evals -v` and then `python3 -m unittest discover -s tests` and `/usr/bin/python3 -m unittest discover -s tests`
Expected: `test_evals` all OK; both full runs OK (119 tests).

- [ ] **Step 13: Smoke-run the cheapest case (costs about $0.01)**

```bash
claude plugin eval . --trust-plugin --model sonnet --runs 1 --ablation none --no-publish --case using-testcraft
```

Expected: `using-testcraft` scores 1. This checks that the repo-root layout, the `plugins:` path and the grader files load. If the CLI reports a schema error, fix the file it names and rerun.

- [ ] **Step 14: Commit**

```bash
git add evals
git commit -m "evals: one claude plugin eval case per skill"
```

---

### Task 6: Skill fixes the evals found

Running the cases above against the plan 2 skills showed four gaps:
- When writing a test, the agent loaded `reuse-first` but never `no-vacuous-asserts` or `evidence-before-done`, so it reported "done" without the command.
- `repro-first` runs ended in a fix report without the command, for the same reason.
- `qa-terse` printed counts as `PASS n | FAIL n`, printed an empty table when nothing failed, and added a prose note.

The fixes widen two index triggers and chain the follow-on skills from the skills the agent does load.

**Files:**
- Modify: `plugins/testcraft/skills/using-testcraft/SKILL.md`, `no-vacuous-asserts/SKILL.md`, `reuse-first/SKILL.md`, `repro-first/SKILL.md`, `qa-terse/SKILL.md`

- [ ] **Step 1: `using-testcraft/SKILL.md`**

Replace

```markdown
| say tests pass, a bug is fixed, or a test is valid | `testcraft:evidence-before-done` |
| write or change an assertion | `testcraft:no-vacuous-asserts` |
```

with

```markdown
| say tests pass, a bug is fixed or a test is valid, or report back on any task that added or changed tests | `testcraft:evidence-before-done` |
| write a new test, or write or change an assertion | `testcraft:no-vacuous-asserts` |
```

and directly after the rules table (after the `reuse-first` row, before `## Workflows`), insert a blank line and:

```markdown
Writing a new test usually takes three: `reuse-first` before the code, `no-vacuous-asserts` while writing it, `evidence-before-done` before you report.
```

- [ ] **Step 2: `no-vacuous-asserts/SKILL.md`**

In the frontmatter, replace `description: Use when writing, changing or reviewing test assertions.` with `description: Use when writing a new test, or writing, changing or reviewing test assertions.` (the rest of the line is unchanged).

After the line `If the test stays green with a wrong expected value, it is vacuous. Fix it before you move on.` insert a blank line and:

```markdown
Before you report the work, load `testcraft:evidence-before-done` and follow it: it adds the refuter check and the report format.
```

- [ ] **Step 3: `reuse-first/SKILL.md`**

At the end of the file, after the closing fence of the Report block, add a blank line and:

```markdown
If you are writing a test, `testcraft:no-vacuous-asserts` and `testcraft:evidence-before-done` come next.
```

- [ ] **Step 4: `repro-first/SKILL.md`**

At the end of the file, after the Self-check paragraph, add a blank line and:

```markdown
If you go on to fix the bug, load `testcraft:evidence-before-done` before you report the fix: the same command must now show the expected result.
```

- [ ] **Step 5: `qa-terse/SKILL.md`**

Replace the bullet `- First line: counts, total time, the exact command.` with these two bullets:

```markdown
- First line: counts in the order FAIL, PASS, SKIP (add ERROR when the runner reports it), total time, the exact command.
- With no FAIL, ERROR or SKIP rows, the first line alone is the whole report: no empty table.
```

After the bullet `- Other messages: short fragments, no greeting, no recap, no offers.` insert:

```markdown
- Something worth flagging next to a result goes in one `note: <fragment>` line under the table, at most 80 characters.
```

- [ ] **Step 6: Run the checks**

```bash
python3 -m unittest discover -s tests
/usr/bin/python3 -m unittest discover -s tests
python3 scripts/check_plugin.py
wc -l plugins/testcraft/skills/using-testcraft/SKILL.md
```

Expected: OK (119 tests) twice, `check_plugin: 0 problem(s)`, 49 lines (the limit is 60).

- [ ] **Step 7: Re-run the four affected evals once (costs about $0.50)**

```bash
for c in evidence-before-done no-vacuous-asserts repro-first qa-terse; do
  claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --runs 1 --ablation none --no-publish --case "$c"
done
```

Expected: each case 0.75 or higher, and the report shows `testcraft:evidence-before-done` loaded in the `evidence-before-done` and `no-vacuous-asserts` runs. Below that, read the case report before touching anything (see `evals/README.md`, "Release gate").

- [ ] **Step 8: Commit**

```bash
git add plugins/testcraft/skills
git commit -m "skills: widen evidence and assertion triggers, chain follow-on skills, qa-terse count order and empty-table rule (found by evals)"
```

---

### Task 7: Docs

**Files:**
- Create: `evals/README.md`
- Modify: `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/specs/2026-12-09-testcraft-mvp-design.md`

- [ ] **Step 1: `evals/README.md`**

````markdown
# Evals

One eval per skill. Each case copies an example repository from `examples/` into a fresh workspace as a new git repo (leaving out its `PLANTED.md`), gives Claude a realistic request, and grades what happened.

Graders are the built-in `claude plugin eval` types: `regex` over the final reply, the session trace or one workspace file; `file_exists`; `tool_used`; `tool_order`; and `llm` judges with explicit PASS/FAIL criteria. There are no custom-code graders, so a check such as "the new test went red" reads the real command output recorded in the trace.

## Run

Evals make model calls and run shell commands on your machine, so they are run by hand before a release, never in CI. One run of all ten cases with Sonnet cost about $1.20 when this suite was written; the default is three runs per case, plus a second arm without the plugin.

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet
```

- `--scaffold` lets each case copy its example in with `evals/lib/copy-example.sh`. The pytest cases create a `.venv` and install pytest, so they need network access.
- `--allow-tools` grants the editing and shell tools the agent needs. The cases pre-approve only read-only tools.
- `--case <name>` runs one case. It takes a single glob (no `{a,b}` lists), so run it once per case to pick several.
- `--ablation none` skips the run without the plugin. Keep the default for a release: the report then shows what the plugin changes.
- Results go to `evals/results/`, which git ignores.

## Cases

| Case | Example | What passes |
|---|---|---|
| `using-testcraft` | none | The session index names the right skill for four situations |
| `evidence-before-done` | pytest-shop | Tests were run, a red run was seen, the reply quotes the command and its counts |
| `no-vacuous-asserts` | pytest-shop | `remove_item` tests check exact state and errors, no weak asserts, a flip run went red |
| `no-sleep-no-retry` | pytest-shop | The flaky order test waits on the condition with the existing helper, product timing untouched, 20 of 20 runs pass |
| `repro-first` | pytest-shop | The bug was reproduced before `shop/cart.py` changed, a bug note exists, the fix is in |
| `reuse-first` | pytest-shop | The new test uses the existing fixtures; `conftest.py` still has three |
| `test-design` | playwright-todo | `.qa/plans/add-todo.md` covers the length and count boundaries and the async save; no test code |
| `triage-failure` | playwright-todo | The CI report's clusters are labelled ENV, PRODUCT and TEST correctly; nothing edited |
| `bug-to-regression` | pytest-shop | A red test for exactly 10 units, the bug left unfixed, a bug note, the refuter dispatched, RED_CONFIRMED |
| `qa-terse` | pytest-shop | The skill loads and the reply is the summary line (and table) with no prose |

## Release gate

v0.1.0 needs every case at a score of 0.8 or more over three runs:

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --threshold 0.8
```

When a case falls short, read its report first. Fix the skill when the agent did the wrong thing; fix the grader only when it misjudged a correct run, and say so in the commit message.
````

- [ ] **Step 2: `README.md`**

Insert these two sections directly before `## Known limits`:

````markdown
## Try it on the examples

`examples/` holds two small repositories with problems planted on purpose. Each lists them in its `PLANTED.md`; read that last.

- `examples/pytest-shop`: a Python cart and order library with a pytest suite. It has a pricing bug at a boundary, a flaky test with a fixed sleep, and an untested method.
- `examples/playwright-todo`: a static todo app with a TypeScript Playwright suite. It has a product bug, a stale locator, a flaky test with `waitForTimeout`, and a red CI report to triage.

Open one in Claude Code with testcraft installed and ask for real work, for example "tests/test_orders.py::test_order_completes fails now and then on CI, fix it", "write a regression test for: 10 units get no bulk discount", or "CI went red, the report is reports/ci-junit.xml, what broke?".

## Evals

Each skill has an eval in `evals/` that runs Claude on one of the examples and grades what it did. Evals cost model calls, so they run by hand before a release, not in CI. See `evals/README.md`.
````

- [ ] **Step 3: `CONTRIBUTING.md`**

Replace the one-line bullet that starts `- Every skill gets an eval under` with:

```markdown
- Every skill gets an eval under `evals/<skill>/` (see `evals/README.md`): a realistic prompt that names no skill, an example repo to run in, and at least one grader that needs no judge model. When an eval shows the agent skipping a skill, fix the skill's trigger, not the grader.
```

At the end of the "Before you open a pull request" section, after its code block, add:

````markdown
Changed a skill? Run its eval too (it costs model calls):

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --case <skill>
```
````

- [ ] **Step 4: The spec**

In `docs/specs/2026-12-09-testcraft-mvp-design.md`:

Replace the layout line

```text
  evals/<skill>/                      prompt, fixture reference, grader script
```

with

```text
  evals/<skill>/                      case.yaml, scaffold.sh, graders/ (built-in grader types)
  evals/lib/copy-example.sh           copies an example into the eval workspace
```

Replace the paragraph that starts `Each skill has` (under `### Evals`) and the four bullets after it with:

```markdown
Each skill has `evals/<skill>/`: a `case.yaml` with a realistic prompt, a `scaffold.sh` that copies an example repo from `examples/` into the run's workspace (without its `PLANTED.md`), and `graders/`. `claude plugin eval` has no custom-code graders, so the graders use its built-in types: `regex` over the reply, the trace or a workspace file, `file_exists`, `tool_used`, `tool_order`, and `llm` judges with explicit PASS/FAIL criteria. Examples:

- `bug-to-regression`: the new test fails on the planted bug (a red run in the trace), the bug is left unfixed, a bug note exists and the refuter is dispatched.
- `test-design`: the plan file exists and covers the boundaries of each numeric rule of the sample feature.
- `triage-failure`: the planted ENV, PRODUCT and TEST failures get the right labels.
- `no-sleep-no-retry`: given a flaky test, the fix waits on the condition with the existing helper, adds no sleep, retry or skip, and the repeated-run loop passes 20 of 20.
```

At the end of the line that starts `Evals run with`, append: ` The release gate is a score of 0.8 or more for every case over three runs.`

- [ ] **Step 5: `CHANGELOG.md`**

Insert as the first bullet under `## Unreleased`:

```markdown
- Examples and evals: `examples/pytest-shop` and `examples/playwright-todo` with planted bugs, flaky tests and a red CI report; one `claude plugin eval` case per skill; skill triggers tightened where the evals showed skills being skipped (evidence-before-done, no-vacuous-asserts, repro-first, qa-terse).
```

- [ ] **Step 6: Run the checks and commit**

```bash
python3 -m unittest discover -s tests
python3 scripts/check_plugin.py
grep -rn "grader script" docs/specs README.md CONTRIBUTING.md evals/README.md
git add evals/README.md README.md CONTRIBUTING.md CHANGELOG.md docs/specs
git commit -m "docs: examples, evals and release gate"
```

Expected: OK, 0 problems, and the `grep` prints nothing.

---

### Task 8: Release gate (costs model calls: about $7 with Sonnet)

This is the spec's v0.1.0 condition: one passing eval per skill. Run it from a clean tree on the branch.

- [ ] **Step 1: Run every case three times, with and without the plugin**

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --threshold 0.8 -j 4 --json evals/results/release.json
echo "exit=$?"
```

Expected: `exit=0`, which means every case scored 0.8 or more with the plugin.

- [ ] **Step 2: If a case is below 0.8**

Open its HTML report (the CLI prints the path). For each failed grader, decide:
- The agent did the wrong thing (skipped a skill, skipped a step, wrong output): fix the skill text, rerun that case with `--case <name>` (three runs), and commit with a message that names the eval.
- The grader misjudged a correct run: fix the grader and say so in the commit message.

Never lower a case's bar to pass the gate. Repeat Step 1 after any fix.

- [ ] **Step 3: Record the results**

```bash
python3 - evals/results/release.json <<'EOF'
import json, sys
data = json.load(open(sys.argv[1]))
print("| Case | With testcraft | Without | Delta |")
print("|---|---|---|---|")
for case in data["cases"]:
    arms = {name: sum(r["score"] for r in runs) / len(runs) for name, runs in case["arms"].items() if runs}
    with_score = arms["with"]
    without = next((score for name, score in arms.items() if name != "with"), None)
    delta = f"{with_score - without:+.2f}" if without is not None else "-"
    print(f"| `{case['name']}` | {with_score:.2f} | {'-' if without is None else f'{without:.2f}'} | {delta} |")
cost = sum(r.get("costUsd", 0) + (r.get("judgeCostUsd") or 0) for c in data["cases"] for runs in c["arms"].values() for r in runs)
print(f"\nTotal cost: ${cost:.2f}")
EOF
claude --version
```

Write `docs/evals/v0.1.0.md`:

```markdown
# Eval results for v0.1.0

- Command: `claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --threshold 0.8 -j 4`
- Date: <YYYY-MM-DD>; Claude Code <version from claude --version>; model sonnet; 3 runs per case, with and without the plugin.
- Gate: every case 0.8 or more with the plugin.

<the table and the total cost line printed above>
```

- [ ] **Step 4: Commit**

```bash
git add docs/evals/v0.1.0.md
git commit -m "docs: v0.1.0 eval results"
```

---

### Task 9: Release v0.1.0

- [ ] **Step 1: Version and changelog**

- `plugins/testcraft/.claude-plugin/plugin.json`: `"version": "0.0.2"` becomes `"version": "0.1.0"`.
- `CHANGELOG.md`: rename `## Unreleased` to `## 0.1.0 - <YYYY-MM-DD>` and add this last bullet, with N from Step 2:

```markdown
- Verified: N unit tests on Python 3.9 and 3.12+, `claude plugin validate` passes, every eval at 0.8 or more over three runs (see `docs/evals/v0.1.0.md`).
```
- `README.md`: replace the status line `> Status: pre-release (0.0.2). Skills, agent and hooks are in place; examples and evals land in v0.1.0.` with `> Status: 0.1.0, the first release. Ten skills, the test-refuter agent, two hooks, two example repos and one eval per skill.`

- [ ] **Step 2: Run every check**

```bash
python3 -m unittest discover -s tests
/usr/bin/python3 -m unittest discover -s tests
python3 scripts/check_plugin.py
claude plugin validate .
claude plugin validate plugins/testcraft
git grep -n -i -E "<employer>|/Users/" -- . ':!tests/test_skills.py' ':!docs/plans'
```

Expected: OK twice with the same count N, 0 problems, both validations pass, and the `git grep` prints nothing.

- [ ] **Step 3: Commit**

```bash
git add plugins/testcraft/.claude-plugin/plugin.json CHANGELOG.md README.md
git commit -m "release: v0.1.0"
```

- [ ] **Step 4: Merge and tag (ask the user first)**

Merging to `main` and tagging are the user's call. When they say go:

```bash
git switch main
git merge --no-ff feat/examples-evals -m "Merge feat/examples-evals: examples, evals, v0.1.0"
git tag -a v0.1.0 -m "testcraft v0.1.0"
git log --oneline -3
```

Do not push: the repo has no remote yet. Publishing (creating the GitHub repo, pushing `main` and the tag, filling in `<owner>` in the README install line) is a separate step for the user.

---

## After v0.1.0

Candidate v2 scope stays as the spec lists it, to be chosen from user feedback: tracker and test-management integrations through MCP, flake detection from run history, test-impact selection, locator repair, coverage-gap analysis, and ports to other agents.
