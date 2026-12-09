---
name: reuse-first
description: Use before writing a new test fixture, helper, page object, factory, builder, custom matcher or step definition. Searches the repository for an existing one first, then reuses, extends or adds in the established place, and reports what was found.
---

# Reuse first

Duplicate helpers drift apart, and then the tests disagree about how the system works.

## Process

1. **Name the need** in two or three words, plus synonyms. Example: "logged-in user" means login, auth, session, signed in, authenticated.
2. **Search where test support code lives:**
   - Python: `conftest.py` at every level, `fixtures/`, `factories/`, `tests/helpers/`, `tests/utils/`
   - JS/TS: `test/support/`, `tests/utils/`, `fixtures/`, `pages/` or `page-objects/`, `cypress/support/`, `playwright/fixtures`
   - Java: `src/test/**/support/`, `**/pages/`, `**/builders/`, `**/steps/`
   - Go: `*_test.go` helpers marked with `t.Helper()`, `testutil/`, `internal/testing/`
3. **Search by content,** not only by name. Use Grep for:
   - the domain words and synonyms (`login|signIn|authenticate`);
   - the selector, test id or route the helper would touch (`data-test="cart-total"`, `/api/cart`);
   - the model or table it would create (`UserFactory`, `create_user`, `INSERT INTO users`).
4. **Decide:**
   - **Reuse** when something does the job as is.
   - **Extend** when a small change fits, such as a new optional parameter with a default. Find its callers first (Grep for the name) and keep them working.
   - **Add new** only when nothing fits. Put it next to its siblings and follow their naming and style.
5. **Never** copy an existing helper and tweak the copy, add a second fixture for the same thing, or inline what a helper already does.

## Report

```text
Needed:  <what, in a few words>
Searched: <patterns and folders>
Found:   <path:line of candidates, or "nothing relevant">
Chose:   reuse | extend | new - <one-line reason>
```

If you are writing a test, `testcraft:no-vacuous-asserts` and `testcraft:evidence-before-done` come next.
