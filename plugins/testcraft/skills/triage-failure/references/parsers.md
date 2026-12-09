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
| Go | `gotestsum --junitfile report.xml` (or go-junit-report, below) |

Go with go-junit-report:

```bash
go test -v ./... 2>&1 | go-junit-report > report.xml
```

## Reading other formats into `{test, message}`

- **Playwright JSON** (`PLAYWRIGHT_JSON_OUTPUT_NAME=out.json npx playwright test --reporter=json`): walk `suites[]` recursively (suites nest), then `specs[].tests[]`. A failure is a test with `status == "unexpected"`; `"flaky"` means it passed on retry, so list those separately. Test is the spec `title` joined with its parent suite titles plus `projectName`. Message is the `error.message` of the last entry in `results[]`.
- **Jest JSON** (`--json --outputFile=out.json`): `testResults[].assertionResults[]` where `status == "failed"`. Test is `fullName`; message is the first entry of `failureMessages[]`. Also take every `testResults[]` entry with `status == "failed"` and an empty `assertionResults`: test is `name` (the file), message is the first line of `message`.
- **pytest console output**: run with `-rfE`. The short summary lists `FAILED path::name - <message>`; split on ` - ` once. Read both `FAILED path::name - <message>` and `ERROR path::name - <message>` lines (ERROR lines are setup failures, usually ENV). Summary lines are cut to terminal width; take the full message from the failure section when it matters.
- **go test -json**: lines with `"Action":"fail"` and a `"Test"` field name the test; the message is in the preceding `"Action":"output"` lines for the same test.
- **Plain CI log**: find each failure header for the runner (`FAILED`, `✘`, `--- FAIL`, `Tests run: ... Failures:`) and take the first error line after it.

Strip ANSI colour codes (regex `\x1b\[[0-9;]*m`) from every message before writing the JSON.

Write the list as JSON and pass the file to `signatures.py`:

```json
[{"test": "tests/test_cart.py::test_total", "message": "AssertionError: assert 3 == 4"}]
```
