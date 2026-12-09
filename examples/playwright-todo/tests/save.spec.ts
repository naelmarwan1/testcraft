import { expect, test } from '@playwright/test';
import { TodoPage } from './pages/todo-page';

test('a new todo is saved', async ({ page }) => {
  const todos = new TodoPage(page);
  await todos.goto();
  await todos.input.fill('Buy milk');
  await todos.input.press('Enter');
  await page.waitForTimeout(200);
  expect(await todos.items.count()).toBe(1);
});
