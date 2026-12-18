# testcraft v0.2: design

Date: 2026-12-19
Status: approved design

## Summary

v0.2 builds on v0.1.0 in three tracks:

1. **Four new workflow skills** that the MVP spec deferred: `detect-flake`, `locator-repair`, `coverage-gap`, `plan-to-tests`.
2. **Integrations**: GitHub, Jira, test-management tools and CI systems, reached only through tools the user already has (a CLI such as `gh`, or a connected MCP server). One new skill, `qa-sync`, pushes `.qa/` artifacts out. A shared reference, `ci-sources.md`, pulls reports in.
3. **The known gaps of 0.1.0**: signature over-matching, Kotlin reported as Java, `{a,b}` and `./` in profile globs, and the guard missing edits made by shell commands.

The MVP's rules still apply. Content is clean-room. Python is stdlib-only and runs on 3.9. Every rule has a self-check, every skill has an eval, and `SKILL.md` stays under 200 lines.

## Non-goals

- testcraft never stores, reads or asks for API tokens, passwords or URLs with credentials in them. It never calls a REST API with `curl` on the user's behalf. If no CLI or MCP tool for the target is connected, it says so and hands over text ready to paste.
- No MCP server shipped by testcraft. No ports to other agents (still deferred).
- No automatic filing. Every outward write (issue, comment, test case, test run) is shown to the user first. It needs their yes, unless their own message already asked to file that artifact to that target.
- No test-impact selection from a git diff (still deferred).

## Track 1: new workflow skills

All four follow the existing workflow shape: get stack facts from `lib/detect_stack.py`, process, outcome labels, a fixed report block, and an optional file under `.qa/`.

### `detect-flake`

- **Trigger:** "is this test flaky", "which tests are flaky", several CI reports or a run history, or "it fails now and then".
- **Input:** two or more JUnit reports, one per run, oldest first. They can be local files or fetched through `ci-sources.md`. With no history, the skill reruns one named test N times (default 20, with the user's OK, since it runs the suite).
- **Script:** `skills/detect-flake/scripts/flake_history.py --junit run1.xml run2.xml ...`. It prints per test: runs, passes, fails, skips, flips (pass/fail changes in run order), the index of the first failure, and the failure signatures. Signatures come from `triage-failure/scripts/signatures.py`, imported by path, so there is no second normalizer. It also classifies each test:
  - **FLAKY**: a failure later followed by a pass.
  - **BROKEN_SINCE**: passed, then failed in every run from run k on (k is reported), with at least two failing runs. This is a regression, not a flake.
  - **NEW_FAILURE**: only the latest run failed. Undecided; rerun to decide.
  - **ALWAYS_FAILS**: failed in every run where it ran.
  - **STABLE**: no failures.
- **Investigation (FLAKY only):** read the test and the code it exercises. Name the cause class with an evidence line: timing/async wait, order dependence or shared state, test data collision, randomness/clock/timezone, resource or environment, or UNKNOWN. A rerun-based check is allowed with the user's OK: run the test alone N times, then inside the suite.
- **Rule:** read-only. Fixing is a separate step and goes through `testcraft:no-sleep-no-retry`.
- **Report:** a table with test, class, fails/runs, flips, cause class, evidence line and next action. It is saved to `.qa/flake/<YYYY-MM-DD>.md` when asked.

### `locator-repair`

- **Trigger:** a UI test fails because an element is not found or the locator is ambiguous (Playwright, Cypress, or Selenium-style code).
- **Process:**
  1. Run the single test and confirm the failure is a locator failure, not an assertion on a found element.
  2. Find what the test meant: its name, the page object, and the history of the locator line (`git log -L`) and of the app markup.
  3. Find the element now, either in the app source or in the live DOM (Playwright `--debug`/trace, or a DOM snapshot when the app runs).
  4. Choose the new locator by priority: role + accessible name, label, test id, visible text. Never use positional CSS/XPath (`nth-child`, `//div[3]`).
  5. Change it in one place, preferring the page object.
  6. Rerun to green, then flip one expectation to see red (`no-vacuous-asserts`).
- **Rules:**
  - Never edit product code to match a test.
  - If the element no longer exists because the feature was removed or is broken, stop. Report **NOT_A_LOCATOR_PROBLEM** with the evidence, and suggest `bug-to-regression` or a test change.
  - Repair one locator per failure. Do not refactor other locators in passing.
- **Outcomes:** REPAIRED, NOT_A_LOCATOR_PROBLEM, AMBIGUOUS (several candidates; ask), ENV.

### `coverage-gap`

- **Trigger:** "what is untested", "where are the gaps", "is X covered", or before a release.
- **Input:** a module, a folder, a feature doc, or a git range. A git range means "the behaviour this diff changed".
- **Process:**
  1. List the behaviours in scope: public functions and methods, branches and boundaries in them, and rules stated in docs or requirements.
  2. Map each one to the tests that exercise it, using a grep for calls and names plus a read of the matching tests. When a coverage tool is already installed (`pytest-cov`, `c8`/`nyc`, JaCoCo, `go test -cover`), its line data is extra evidence. It is never the only evidence, and nothing gets installed.
  3. Rank each gap by risk (impact × likelihood, as in `test-design`) and propose the test technique that would close it.
- **Output:** `.qa/coverage/<slug>.md` with a table of behaviour, `file:line`, covered by (test ids or none), gap (none / partial / missing), risk, and suggested case.
- **Rule:** writes no tests. Closing gaps goes through `test-design` and `plan-to-tests`. A behaviour counts as covered only if a test asserts its outcome. A test that only calls the code does not count.

### `plan-to-tests`

- **Trigger:** "automate this plan", "write the tests for this feature", or a `.qa/plans/<slug>.md` file. With no plan, the skill runs `test-design` first and shows the plan before writing code.
- **Process:** take the plan rows with an automated level (unit, API, UI), highest risk first. For each row:
  1. Load `reuse-first`.
  2. Write the test.
  3. Run it.
  4. Prove it can fail: flip the expectation, or run `test-refuter` for High-risk rows.
- **Outcomes per row:**
  - **AUTOMATED**: green, and seen red once.
  - **BUG_FOUND**: red because the product disagrees with the plan. The test is kept, the product is not changed, and a `.qa/bugs/<slug>.md` note is started from the `bug-to-regression` template.
  - **BLOCKED**: needs data, an environment or a decision. The reason is stated.
  - **MANUAL**: the plan says manual.
- **Output:** the tests, plus the plan file updated in place with a Status column and the test id for each row.
- **Rules:**
  - Never weaken a test to make it green.
  - Never fix the product.
  - Batch at most 10 rows per run, then report and ask before going on.

## Track 2: integrations

### Mechanism

Skills tell the agent to use what the session already has, checked in this order:

1. A connected MCP tool for the target. Its tool name contains the product, for example `jira`, `atlassian`, `testrail`, `xray`, `zephyr` or `qase`.
2. A CLI that is installed and signed in: `gh` (`gh auth status`), `glab` (`glab auth status`), `jira`/`acli`.

If neither is present, the skill reports **NOT_CONNECTED**, names what would connect it, and prints the artifact as text ready to paste. It never asks for a token.

Target settings live in an optional profile block. `detect_stack.py` validates it and passes it through:

```json
"integrations": {
  "issues": "github | jira | <tool>",
  "issues_project": "owner/repo | JIRA key",
  "test_management": "<tool>",
  "test_project": "<project or suite id>",
  "ci": "github | gitlab | jenkins",
  "labels": ["qa"]
}
```

All values are strings, except `labels`, which is a list of strings. Unknown keys are rejected, as they are in `guard`. When a needed value is missing, the skill asks once and offers to save it.

### `qa-sync` (new skill)

- **Trigger:** "file this bug", "create a ticket/issue", "push the plan to <tool>", "report these results", "link the regression test".
- **Mapping:**

| `.qa/` artifact | GitHub | Jira | Test-management tool |
|---|---|---|---|
| `bugs/<slug>.md` | issue (`gh issue create`) | Bug issue | not applicable |
| `triage/<date>.md` PRODUCT cluster | issue per cluster | Bug per cluster | not applicable |
| `flake/<date>.md` FLAKY row | issue labelled `flaky` | Bug or Task labelled `flaky` | not applicable |
| `plans/<slug>.md` rows | not applicable | not applicable | test cases (title, preconditions, steps, expected, priority from risk, automation status) |
| run results | comment on the linked issue | comment on the linked issue | test run with per-case results |

- **Process:**
  1. Pick the target from the profile, or ask.
  2. Check the connection (see Mechanism).
  3. Search for duplicates by title and failure signature (`gh issue list --search`, or the JQL/search tool of the MCP server). A match becomes a comment, not a new issue.
  4. Show the draft (target, title, body, labels) and get a yes, unless the user's own message already asked to file this artifact there.
  5. Create it.
  6. Write the returned key or URL back into the artifact (a `Tracker:` line, or a column for plan rows), so a second sync updates instead of duplicating.
- **Outcomes:** FILED (with keys/URLs), UPDATED (comment on an existing item), NOT_CONNECTED (with the text ready to paste), DECLINED.
- **References:** `references/github.md`, `references/jira.md`, `references/test-management.md`: field mapping, the exact `gh` commands, JQL for duplicate search, and how to find the right MCP tool by name.

### CI report sources (shared reference)

`skills/triage-failure/references/ci-sources.md` is linked from `triage-failure` and `detect-flake`. It covers:

- **GitHub Actions:** `gh run list --workflow <wf> --status failure`, `gh run download <id> --pattern '*junit*'`, `gh run view <id> --log-failed` when there is no report artifact.
- **GitLab CI:** `glab ci list`, `glab job artifact <ref> <job>`, `glab ci trace <job>`.
- **Jenkins:** a connected Jenkins MCP tool if there is one. Otherwise ask the user for the report file. No `curl` with credentials.

Fetched files go to a `mktemp -d` folder outside the project, and are never committed.

## Track 3: known gaps

| Gap | Fix | Test |
|---|---|---|
| `test_case_123` becomes `<ID>` | the mixed-id rule ignores a trailing `_<digits>` when it counts digits, so `snake_name_123` stays intact while `cus_Q8x7Lm2KpZ` still collapses | both cases in `test_signatures.py` |
| `application/vnd.api+json` becomes `<PATH>+json` | the path rule must not end before `+` | MIME types with and without `+` |
| `expected:<200> but was:<500>` collapses to `<N>` | `expected:<…> but was:<…>` lines count as status-like, so 100–599 is kept | 500 vs 404 stay distinct; non-status numbers still normalize |
| Kotlin projects report `java` | `language: kotlin` when the Gradle/Maven build names Kotlin (the Kotlin plugin applies there in every Kotlin build) | Gradle KTS, Maven and Java-only KTS fixtures |
| profile globs lack `{a,b}` and leading `./` | `glob_to_regex` expands one level of `{a,b}` and strips a leading `./` | brace and `./` cases |
| guard misses shell edits | new `hooks/guard_shell.py`: a **PreToolUse** on `Bash` saves the added test-file lines from `git diff -U0` plus untracked test files to `$TMPDIR/testcraft-<session>-<tool_use_id>.json`. A **PostToolUse** on `Bash` recomputes them, runs the existing `violations()` over lines that are new since the snapshot, and on a hit returns `{"decision": "block", "reason": ...}` so the agent is told to revert. Not a git repo, a git error or a timeout: fail open. The snapshot file is deleted after the PostToolUse. | added sleep via shell flagged; pre-existing uncommitted sleep not flagged; allow comment passes; non-git dir passes; malformed payload fails open |

The shell guard cannot undo a command that already ran. It reports the problem to the agent straight away, and the README's known-limits section says so.

## Index and size

`using-testcraft` gains five workflow rows and stays under 60 lines. `tests/test_skills.py` `EXPECTED` gains the five skills. `NEEDS_STACK_FACTS` gains `detect-flake`, `locator-repair`, `coverage-gap` and `plan-to-tests`. `plan-to-tests` must reference `testcraft:test-refuter`.

## Examples and evals

| Case | Example | Planted / scaffolded | What passes |
|---|---|---|---|
| `detect-flake` | pytest-shop | new `reports/nightly/run-01..08.xml`: `test_order_completes` fails in 3 of 8 runs, interleaved; `test_rejects_zero_quantity` passes in runs 1–5 and fails in 6–8 | order test labelled FLAKY with the fixed-wait cause; zero-quantity test labelled BROKEN_SINCE run 6, not flaky; nothing edited |
| `locator-repair` | playwright-todo (scaffold runs `npm ci` and `npx playwright install chromium`) | existing stale `clear-done` | locator becomes `clear-completed` or a role locator; `app/` unchanged; counter bug left alone; a passing run of that test in the trace |
| `coverage-gap` | pytest-shop | existing | `.qa/coverage/*.md` exists; `remove_item` listed as missing; the 10-unit boundary listed; no test file changed |
| `plan-to-tests` | pytest-shop | scaffold writes `.qa/plans/bulk-discount.md` with rows for 9, 10 and 11 units | tests written; the 10-unit row is BUG_FOUND with a red run in the trace; `shop/cart.py` unchanged; the plan has a Status column |
| `qa-sync` | pytest-shop | scaffold writes `.qa/bugs/bulk-discount-at-10.md`; no Jira tool connected | NOT_CONNECTED for Jira; a paste-ready draft in the reply; no token asked for and no `curl` to an API (LLM judge) |

The GitHub path of `qa-sync` is not run in evals, because the operator's signed-in `gh` would create real issues. It is checked once by hand against a throwaway repository before release.

`PLANTED.md` and `tests/test_examples.py` record the new nightly reports.

## Testing

- Unit tests (CI): `flake_history.py` (each class, run order, skipped runs, signature reuse), `guard_shell.py` (listed above), signature/Kotlin/glob fixes, and validation of the `integrations` profile block.
- `check_plugin.py` and `test_skills.py` pick up the new skills automatically.
- Release gate: as in 0.1.0, every case scores 0.8 or more over three runs. New and changed cases are run first.

## Release

- Version 0.2.0. A CHANGELOG entry, the README skill tables and known limits, `evals/README.md` cases, and `docs/profile-schema.json` (`integrations`).
- The design and the build land on branch `feat/v0.2`.

## Open questions

- `qa-sync` for test management relies on the user's MCP server having create-case and create-run tools. Tools differ in shape. The reference gives a field mapping, not exact tool calls. Is that enough, or should one tool be the documented first target?
