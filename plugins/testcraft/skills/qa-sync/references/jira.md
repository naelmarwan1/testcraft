# Jira

Through a connected Jira MCP tool (its name contains `jira` or `atlassian`), or a Jira CLI the user signed in to (`jira` from jira-cli, or `acli`). Tool and flag names differ between servers and versions: list the MCP tools, or read `<cli> --help`, before the first call.

## Check

- MCP: a tool to search issues with JQL and a tool to create issues must both exist. Some servers need a site or cloud id first: use their "accessible resources" tool.
- CLI: `jira me` (jira-cli) or `acli jira auth status`.
- The project key comes from `integrations.issues_project` or the user's message. Confirm it exists (a project lookup or a JQL search with `project = <KEY>`) before drafting.

## Duplicates (JQL)

```text
project = <KEY> AND summary ~ "<3-6 title words>" ORDER BY created DESC
project = <KEY> AND text ~ "\"<decisive error text>\"" ORDER BY created DESC
```

Strip numbers and ids from the error text first. Search all statuses; a resolved match that describes the same failure: propose a comment or a reopen to the user, not a new issue.

## Fields

| Field | From |
|---|---|
| Project | `integrations.issues_project` |
| Issue type | `Bug` (FLAKY rows: `Bug`, or `Task` if the user prefers) |
| Summary | the note's title, or `Flaky: <test id>`, at most 120 characters |
| Description | Expected vs actual · Reproduction (command and output in code blocks) · Environment · Regression test (path, red run) · Source: `.qa/...` path |
| Labels | `integrations.labels`, plus `flaky` for flaky tests |
| Priority | only if the project requires it: High risk -> High, Medium -> Medium, Low -> Low; ask when the scheme differs |

Required custom fields the create call rejects without: read the error, ask the user for the values, never guess them. Some servers take the description as Markdown, others as Atlassian Document Format; use what the tool's schema says.

## Create and write back

- Create, or add a comment to the existing issue. The response carries the issue key (for example `SHOP-123`) and usually a URL: write back `Tracker: SHOP-123 (<YYYY-MM-DD>)`.
- Linking the regression test: a comment with the test path, the commit and the red run, or a "remote link" when the tool offers one.

## Paste-ready draft (NOT_CONNECTED)

```text
Project:     <KEY>
Issue type:  Bug
Summary:     <summary>
Labels:      <labels>
Description:
<description, as above>
```
