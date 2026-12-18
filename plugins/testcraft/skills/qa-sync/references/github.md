# GitHub Issues

Through a connected GitHub MCP tool, or the `gh` CLI signed in by the user. The steps are the same; the commands below are for `gh`.

## Check

```bash
gh auth status
gh repo view <owner/repo> --json nameWithOwner,hasIssuesEnabled
```

`<owner/repo>` comes from `integrations.issues_project`, the user's message, or `gh repo view --json nameWithOwner` in the project. Issues disabled: say so and stop.

## Duplicates

```bash
gh issue list -R <owner/repo> --state all --search "<3-6 title words> in:title" --json number,title,state,url --limit 10
gh issue list -R <owner/repo> --state all --search "\"<decisive error text>\" in:body" --json number,title,state,url --limit 10
```

Strip numbers and ids from the error text first (use the normalized signature). A closed match that describes the same failure: propose reopening it with a comment, not a new issue.

## Labels

Labels must exist or `gh issue create` fails. Check: `gh label list -R <owner/repo> --search <label>`. A missing label: drop it and say so, or ask before `gh label create`.

## Create

```bash
body="$(mktemp)"            # outside the project
# write the body to "$body" with the Write tool or a heredoc
gh issue create -R <owner/repo> --title "<title>" --body-file "$body" --label bug --label <more>
gh issue comment <number> -R <owner/repo> --body-file "$body"     # update instead of create
```

`gh issue create` prints the new issue URL: that is the value written back as `Tracker:`.

## Body

| Artifact | Title | Body sections |
|---|---|---|
| bug note | the note's title | Expected vs actual · Reproduction (command and output in fenced blocks) · Environment · Regression test (path, red run) · Source: `.qa/bugs/<slug>.md` |
| triage PRODUCT cluster | `<signature, shortened>` | Count and example tests · Evidence line · Next action · Report: `.qa/triage/<date>.md` |
| FLAKY row | `Flaky: <test id>` | Fails/runs and run numbers · Cause and evidence line · Next action · Report: `.qa/flake/<date>.md` |
| results | not applicable | a comment: command, counts, the decisive lines, commit (`git rev-parse --short HEAD`) |

Keep code, logs and stack traces in fenced code blocks. Never paste secrets, tokens or personal data from logs: redact them as `<redacted>`.
