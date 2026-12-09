# Contributing to testcraft

## Ground rules

- Write everything from scratch. Do not paste text or code from your employer's or a client's private material, and do not name companies or internal systems.
- Python scripts use the standard library only and must run on Python 3.9 (`from __future__ import annotations` for `X | None` hints, no `match`, no `tomllib`).
- Every script has a pure core and a thin `main()`, and a test file in `tests/`.

## Writing a skill

- One purpose per skill. The folder name is the skill name.
- `SKILL.md` stays under 200 lines. Templates, examples and per-framework notes go in `references/` and are linked with `${CLAUDE_PLUGIN_ROOT}/skills/<name>/references/<file>.md`.
- Every rule comes with a self-check the agent can run and show.
- Every skill gets an eval under `evals/<skill>/` (see `evals/README.md`): a realistic prompt that names no skill, an example repo to run in, and at least one grader that needs no judge model. When an eval shows the agent skipping a skill, fix the skill's trigger, not the grader.

## Before you open a pull request

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_plugin.py
```

Changed a skill? Run its eval too (it costs model calls):

```bash
claude plugin eval . --scaffold --trust-plugin --allow-tools Edit Write MultiEdit Bash --model sonnet --no-publish --case <skill>
```
