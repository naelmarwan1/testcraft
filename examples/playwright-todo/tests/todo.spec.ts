import { expect, test } from '@playwright/test';
import { TodoPage } from './pages/todo-page';

test.describe('todos', () => {
  let todos: TodoPage;

  test.beforeEach(async ({ page }) => {
    todos = new TodoPage(page);
    await todos.goto();
  });

  test('adds a todo', async () => {
    await todos.add('Buy milk');
    await expect(todos.items).toHaveText(['Buy milk']);
  });

  test('rejects a spaces-only title', async () => {
    await todos.input.fill('   ');
    await todos.input.press('Enter');
    await expect(todos.error).toHaveText('Enter a title.');
    await expect(todos.items).toHaveCount(0);
  });

  test('counter shows todos left', async () => {
    await todos.add('Buy milk');
    await todos.add('Walk dog');
    await todos.add('Pay rent');
    await todos.complete('Walk dog');
    await expect(todos.count).toHaveText('2 items left');
  });

  test('clear completed removes done todos', async ({ page }) => {
    await todos.add('Buy milk');
    await todos.add('Walk dog');
    await todos.complete('Buy milk');
    await page.getByTestId('clear-done').click({ timeout: 5000 });
    await expect(todos.items).toHaveText(['Walk dog']);
  });
});
