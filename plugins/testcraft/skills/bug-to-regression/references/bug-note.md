# Bug note template

Copy into `.qa/bugs/<slug>.md` and fill every section. Write "unknown" rather than leaving a section out.

```markdown
# <Bug title>

- Date: <YYYY-MM-DD>
- Outcome: <REPRODUCED | NOT_REPRODUCED | RED_CONFIRMED | RED_WRONG_REASON | ENV | REFUTED>

## Report

<The bug as reported, quoted or summarised. Source: link, ticket id or "user message".>

## Expected vs actual

- Expected: <correct behaviour, specific value or state>
- Actual: <observed behaviour, specific value or state>

## Environment

<OS, runtime and versions, branch or commit (`git rev-parse --short HEAD`), config, data needed.>

## Reproduction

Command or steps:

    <exact command, request or numbered UI steps>

Output:

    <decisive lines of the output showing the actual behaviour>

Attempts that did not reproduce (if any):

- <what you tried> -> <what happened>

## Regression test

- Test: <path>::<name> (level: <unit | API | UI>)
- Red run: `<command>` -> <quoted failing line>
- Refuter: <HOLDS | REFUTED | UNVERIFIED> - <reason>

## Open questions

- <anything that blocks reproduction or a fix>
```
