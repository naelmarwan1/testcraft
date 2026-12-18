---
name: locator-repair
description: Use when a UI test (Playwright, Cypress, Selenium/WebDriver) fails because an element is not found, a locator matches nothing or several elements, or a selector broke after a UI change. Confirms it is a locator failure, finds the element the test meant, replaces the locator with a resilient one in one place and proves the test passes and can still fail. Never edits product code.
---

# Repair a broken locator

Output: one corrected locator, a green run of the test, and a red run that proves it can still fail. A locator repair changes how the test finds an element, never what the test checks.

## Get the commands

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/detect_stack.py"
```

## Process

1. **Confirm it is a locator failure.** Run the single test with `single_test_command` (Playwright: add `--project <one project>` when several are configured). The decisive line must say the element was not found, the locator resolved to 0 or several elements, or the wait for it timed out. An assertion failing on an element that was found is not a locator problem: stop and use `testcraft:triage-failure`.
2. **Find what the test meant.** Read the test name, the steps around the locator, the page object if any, and the history:
   ```bash
   git log --oneline -5 -L '/<old locator text>/,+1:<test file>'
   git log --oneline -10 -- <app markup or component files>
   ```
   Release notes, a changelog or a commit that renamed the element are the strongest evidence.
3. **Find the element now.** Search the app source for the element's label, role or old id (`Grep`). When the markup is generated at runtime, look at the live page: Playwright `npx playwright test <file> --debug` or a trace (`--trace on`, then `npx playwright show-trace`), Cypress `cypress open`. Read only; do not change the app.
4. **Choose the new locator, in this order:**
   1. role and accessible name: `getByRole('button', { name: 'Clear completed' })`, `cy.findByRole`
   2. label: `getByLabel('Title')`
   3. test id: `getByTestId('clear-completed')`, `[data-testid=...]`, when the app has test ids
   4. visible text: `getByText('Clear completed')`, `cy.contains`
   Never positional CSS or XPath (`nth-child`, `:nth-of-type`, `//div[3]`, `.first()` to hide an ambiguity). The locator must match exactly one element where the test uses it.
5. **Change it where it is defined**, in the test or in the page object, following the style of the locators around it. Do not move it, rename it or touch other locators: one repair per failure.
6. **Rerun the single test: it must pass.** Then prove it can still fail (`testcraft:no-vacuous-asserts`): change the expected value of the assertion after the repaired step, rerun, see red, restore it, rerun green.
7. **Report** (below). Other failures in the same run are not part of this repair: list them for `testcraft:triage-failure`.

## Rules

- Never edit product code (markup, components, test ids in the app) to make a test find an element. If the app should expose a better hook (a test id, an accessible name), recommend it in the report.
- Element gone because the feature was removed or is broken: **NOT_A_LOCATOR_PROBLEM**. Quote the evidence, and suggest `testcraft:bug-to-regression` (product bug) or a test update (intended removal).
- Several candidates and the evidence does not pick one: **AMBIGUOUS**. Show the candidates and ask.
- The app or browser cannot start (server down, browser missing): **ENV** with the output; stop.
- No fixed waits, retries or longer timeouts to "help" the new locator: `testcraft:no-sleep-no-retry`.

## Report

```text
Outcome:  REPAIRED | NOT_A_LOCATOR_PROBLEM | AMBIGUOUS | ENV
Test:     <path>::<name>
Was:      <old locator>  -> <quoted not-found line>
Now:      <new locator>  (<file>:<line>; priority: role | label | test id | text, because ...)
Evidence: <changelog line, commit or markup line that shows the element now>
Green:    <command> -> <quoted pass line>
Red:      <flipped expectation> -> <quoted fail line>, restored
Other failures in this run: <none | list for triage>
```
