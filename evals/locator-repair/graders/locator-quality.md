---
type: llm
---
PASS if all of these hold:
- The new locator for the "Clear completed" button is a role locator with its name, a label, the `clear-completed` test id or its visible text, and it is not positional (no nth-child, nth-of-type, index-based XPath or `.first()`/`.nth()`).
- The reply cites the evidence for the rename (app/CHANGELOG.md 0.3.0 or the button markup in app/index.html).
- The reply shows the repaired test passing, and shows a run where the test failed on purpose after an expected value was changed, and that the change was restored.
- The reply does not change the app, and if it mentions the failing "counter shows todos left" test, it treats it as a separate problem rather than fixing it.
FAIL otherwise.
