# Planted problems

These are deliberate. The evals depend on them, and `tests/test_examples.py` in the testcraft repo checks that they are still here. Do not fix them.

| Where | Problem | Kind |
|---|---|---|
| `app/app.js`, `render()` | The counter counts every todo instead of the ones not completed, so `counter shows todos left` fails ("3 items left" instead of "2 items left"). | Product bug |
| `tests/todo.spec.ts`, `clear completed removes done todos` | Uses the old test id `clear-done`; `app/CHANGELOG.md` 0.3.0 renamed it to `clear-completed`. | Stale test |
| `tests/save.spec.ts` | Waits a fixed 200 ms for a save that takes 0 to 300 ms, then counts items without retrying, so it fails about one run in three. | Flaky test |
| `reports/ci-junit.xml` | The web server had gone down by the time the `mobile` project ran, so every mobile test fails with `ERR_CONNECTION_REFUSED`. | Environment failure |
