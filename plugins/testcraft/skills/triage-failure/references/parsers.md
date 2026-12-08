# Test report formats

Prefer JUnit XML: `signatures.py --junit` reads it directly and accepts several files.

## Producing JUnit XML

| Runner | How |
|---|---|
| pytest | `pytest --junitxml=report.xml` |
| Playwright | `PLAYWRIGHT_JUNIT_OUTPUT_NAME=report.xml npx playwright test --reporter=junit` |
| Jest | add the `jest-junit` reporter: `npx jest --reporters=default --reporters=jest-junit` (writes `junit.xml`) |
| Vitest | `npx vitest run --reporter=junit --outputFile=report.xml` |
| Cypress | `npx cypress run --reporter junit --reporter-options "mochaFile=results/report-[hash].xml"` |
| Maven Surefire | already written: `target/surefire-reports/TEST-*.xml` (one file per class; pass them all) |
| Gradle | already written: `build/test-results/test/*.xml` |
| Go | `gotestsum --junitfile report.xml` or `go test -v 2>&1 \| go-junit-report > report.xml` |

## Reading other formats into `{test, message}`

- **Playwright JSON** (`--reporter=json`): walk `suites[]` recursively, then `specs[].tests[].results[]`. A failure has `status` other than `passed` or `skipped`. Test is the spec `title` joined with its parent suite titles. Message is `results[].error.message`.
- **Jest JSON** (`--json --outputFile=out.json`): `testResults[].assertionResults[]` where `status == "failed"`. Test is `fullName`; message is the first entry of `failureMessages[]`.
- **pytest console output**: run with `-rf`. The short summary lists `FAILED path::name - <message>`; split on ` - ` once.
- **go test -json**: lines with `"Action":"fail"` and a `"Test"` field name the test; the message is in the preceding `"Action":"output"` lines for the same test.
- **Plain CI log**: find each failure header for the runner (`FAILED`, `✘`, `--- FAIL`, `Tests run: ... Failures:`) and take the first error line after it.

Write the list as JSON and pass the file to `signatures.py`:

```json
[{"test": "tests/test_cart.py::test_total", "message": "AssertionError: assert 3 == 4"}]
```
