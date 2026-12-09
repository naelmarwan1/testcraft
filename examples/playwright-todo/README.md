# playwright-todo

A small static todo app with a Playwright suite written in TypeScript. It is a practice ground for testcraft: try the skills on it, or run the evals that use it.

## Run the tests

```bash
npm install
npx playwright install chromium
npx playwright test
```

The app is plain HTML and JavaScript in `app/`, served by `python3 -m http.server` (see `playwright.config.ts`). Requirements are in `docs/requirements.md`. `reports/ci-junit.xml` is a JUnit report from a failing nightly CI run.

`PLANTED.md` lists the problems planted on purpose. Read it after you try the skills, not before.
