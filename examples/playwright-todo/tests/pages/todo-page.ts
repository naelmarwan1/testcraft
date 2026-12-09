import { expect, type Locator, type Page } from '@playwright/test';

export class TodoPage {
  readonly input: Locator;
  readonly items: Locator;
  readonly count: Locator;
  readonly error: Locator;

  constructor(readonly page: Page) {
    this.input = page.getByTestId('new-todo');
    this.items = page.getByTestId('todo-item');
    this.count = page.getByTestId('todo-count');
    this.error = page.getByTestId('error');
  }

  async goto() {
    await this.page.goto('/');
  }

  async add(title: string) {
    const before = await this.items.count();
    await this.input.fill(title);
    await this.input.press('Enter');
    await expect(this.items).toHaveCount(before + 1);
  }

  async complete(title: string) {
    await this.page.getByRole('checkbox', { name: `Complete ${title}` }).check();
  }
}
