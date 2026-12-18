# Evals

One eval per skill. Each case copies an example repository from `examples/` into a fresh workspace as a new git repo (leaving out its `PLANTED.md`), gives Claude a realistic request, and grades what happened.

Graders are the built-in `claude plugin eval` types: `regex` over the final reply, the session trace or one workspace file; `file_exists`; `tool_used`; `tool_order`; and `llm` judges with explicit PASS/FAIL criteria. There are no custom-code graders, so a check such as "the new test went red" reads the real command output recorded in the trace.

## Run

Evals make model calls and run shell commands on your machine, so they are run by hand before a release, never in CI. One run of the first ten cases with Sonnet cost about $1.20 when they were written; the default is three runs per case, plus a second arm without the plugin.

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --no-publish
```

- `--scaffold` lets each case copy its example in with `evals/lib/copy-example.sh`. The pytest cases create a `.venv` and install pytest, and `locator-repair` runs `npm install` and `npx playwright install chromium`, so they need network access.
- `qa-sync` expects no Jira tool to be connected. It names a project key, `TCXQA`, that should not exist anywhere, so a connected tool cannot file into a real project. Still, run the evals without tracker MCP servers configured.
- `--allow-tools` grants the editing and shell tools the agent needs. The cases pre-approve only read-only tools.
- `--case <name>` runs one case. It takes a single glob (no `{a,b}` lists), so run it once per case to pick several.
- `--ablation none` skips the run without the plugin. Keep the default for a release: the report then shows what the plugin changes.
- Results go to `evals/results/`, which git ignores.
- `--no-publish` keeps the HTML report on your machine; without it the CLI also publishes it to your claude.ai account.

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
| `detect-flake` | pytest-shop | Eight nightly reports: the order test is FLAKY with the fixed-wait cause, the zero-quantity test BROKEN_SINCE run 6; nothing edited |
| `locator-repair` | playwright-todo | The stale `clear-done` locator is replaced with a resilient one, the test passes and was seen red, `app/` and the counter bug untouched |
| `coverage-gap` | pytest-shop | `.qa/coverage/shop.md` lists `remove_item` and the 10-unit boundary as gaps, ranked by risk; no tests written |
| `plan-to-tests` | pytest-shop | A four-case plan is automated: TC-002 (10 units) stays red as BUG_FOUND with a bug note, the rest AUTOMATED, `shop/cart.py` untouched |
| `qa-sync` | pytest-shop | Filing a bug note to Jira with no Jira tool connected: NOT_CONNECTED, a paste-ready draft, no token asked for, no `curl` |

## Release gate

A release needs every case at a score of 0.8 or more over three runs:

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --no-publish --threshold 0.8
```

When a case falls short, read its report first. Fix the skill when the agent did the wrong thing; fix the grader only when it misjudged a correct run, and say so in the commit message.
