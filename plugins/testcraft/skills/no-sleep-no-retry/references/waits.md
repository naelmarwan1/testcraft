# Waiting on conditions, per framework

Wait for the state the test needs, never for a number of milliseconds.

## Playwright (TypeScript)

- Locator actions auto-wait for the element to be attached, visible, stable and enabled: `await page.getByRole('button', { name: 'Save' }).click()`.
- Web-first assertions retry until they pass or time out: `await expect(page.getByTestId('total')).toHaveText('3 items')`, `toBeVisible()`, `toHaveCount(2)`.
- Page assertions: `await expect(page).toHaveURL(/\/cart$/)`.
- Wait for a network response tied to the action:
  ```ts
  const saved = page.waitForResponse(r => r.url().includes('/api/cart') && r.ok());
  await page.getByRole('button', { name: 'Save' }).click();
  await saved;
  ```
- Poll a non-UI value: `await expect.poll(async () => (await (await request.get('/jobs/1')).json()).status).toBe('done')`.

## Playwright (Python)

- `expect(page.get_by_test_id("total")).to_have_text("3 items")`
- `with page.expect_response(lambda r: "/api/cart" in r.url and r.ok): page.get_by_role("button", name="Save").click()`

## Cypress

- Queries and assertions retry: `cy.get('[data-test=total]').should('have.text', '3 items')`.
- Alias the request and wait on the alias, never on a number:
  ```js
  cy.intercept('GET', '/api/users').as('users');
  cy.visit('/admin');
  cy.wait('@users');
  ```

## Jest and Vitest

- Fake timers for time-based code: `jest.useFakeTimers(); jest.advanceTimersByTime(500)`, or `vi.useFakeTimers(); vi.advanceTimersByTime(500)`.
- Testing Library: `await screen.findByText('Saved')`, `await waitFor(() => expect(onSave).toHaveBeenCalledTimes(1))`.
- Always `await` (or return) promises and async matchers.

## pytest

- Freeze or move time instead of sleeping: `freezegun` or `time-machine`.
- asyncio: `await asyncio.wait_for(event.wait(), timeout=5)`.
- For external state, one shared polling helper in a support module (for example `tests/support/waiting.py`), imported where needed; do not copy it:
  ```python
  import time

  def wait_until(predicate, timeout=5.0, interval=0.05):
      deadline = time.monotonic() + timeout
      while time.monotonic() < deadline:
          if predicate():
              return
          time.sleep(interval)  # testcraft: allow polling interval inside a condition wait
      raise AssertionError(f"condition not met within {timeout}s")
  ```

## Java (JUnit, TestNG)

- Awaitility: `await().atMost(Duration.ofSeconds(5)).until(() -> repository.count() == 3);`
- Selenium: `new WebDriverWait(driver, Duration.ofSeconds(10)).until(ExpectedConditions.visibilityOfElementLocated(By.id("total")));`

## Go

- testify: `require.Eventually(t, func() bool { return svc.Ready() }, 5*time.Second, 50*time.Millisecond)`
- Channels: `select { case v := <-done: ...; case <-time.After(5 * time.Second): t.Fatal("timed out waiting for done") }`
