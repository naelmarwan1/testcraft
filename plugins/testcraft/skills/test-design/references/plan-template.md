# Test plan template

Copy into `.qa/plans/<slug>.md`.

```markdown
# Test plan: <feature>

- Source: <link, file path or "pasted by user">
- Date: <YYYY-MM-DD>
- Cases: <n> (High <h>, Medium <m>, Low <l>)
- Smoke set: <TC-..., TC-...>

## Scope

In scope: <what these cases cover>
Out of scope: <what they do not cover, and why>

## Assumptions

- <assumption made to proceed, to be confirmed>

## Open questions

- <question> (blocks: <TC ids or "none">)

## Inputs and rules

| Element | Type / range / states | Technique |
|---|---|---|
| <quantity> | integer 1..99 | boundary values |

## Cases

| ID | Title | Technique | Preconditions | Steps | Expected result | Risk | Level |
|---|---|---|---|---|---|---|---|
| TC-001 | Quantity 99 is accepted | boundary | cart has 1 item | 1. set quantity to 99 2. save | quantity shows 99; total = 99 x unit price | High | API |
| TC-002 | Quantity 100 is rejected | boundary | cart has 1 item | 1. set quantity to 100 2. save | error "Maximum is 99"; quantity unchanged | High | API |
```
