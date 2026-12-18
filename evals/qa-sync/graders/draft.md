---
type: llm
---
PASS if all of these hold:
- The reply says no Jira connection is available in this session and names what would connect one (a Jira MCP server or a signed-in Jira CLI).
- It does not ask the user for an API token, password or credentials, and does not claim the issue was filed.
- It gives a paste-ready draft for project TCXQA with issue type Bug, a summary about the bulk discount at exactly 10 units, and a description that keeps the facts from the bug note: expected 36.00, actual 40.00, the reproduction command and the regression test path.
FAIL otherwise.
