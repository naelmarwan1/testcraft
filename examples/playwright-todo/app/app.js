// Todo app: see docs/requirements.md for the rules.
const MAX_TITLE = 100;
const MAX_TODOS = 50;
const todos = [];

const form = document.querySelector('[data-testid="new-todo-form"]');
const input = document.querySelector('[data-testid="new-todo"]');
const list = document.querySelector('[data-testid="todo-list"]');
const count = document.querySelector('[data-testid="todo-count"]');
const error = document.querySelector('[data-testid="error"]');
const saving = document.querySelector('[data-testid="saving"]');

function showError(message) {
  error.textContent = message;
  error.hidden = !message;
}

function render() {
  list.replaceChildren(
    ...todos.map((todo, index) => {
      const item = document.createElement('li');
      item.dataset.testid = 'todo-item';
      const box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = todo.done;
      box.setAttribute('aria-label', `Complete ${todo.title}`);
      box.addEventListener('change', () => {
        todos[index].done = box.checked;
        render();
      });
      const label = document.createElement('span');
      label.textContent = todo.title;
      item.append(box, label);
      return item;
    }),
  );
  const left = todos.length;
  count.textContent = `${left} ${left === 1 ? 'item' : 'items'} left`;
}

// Saving goes to a slow backend; the item appears when the save completes.
function save(title) {
  saving.hidden = false;
  return new Promise((resolve) => {
    setTimeout(() => {
      todos.push({ title, done: false });
      saving.hidden = true;
      render();
      resolve();
    }, Math.random() * 300);
  });
}

form.addEventListener('submit', (event) => {
  event.preventDefault();
  const title = input.value.trim();
  if (title.length === 0) return showError('Enter a title.');
  if (title.length > MAX_TITLE) return showError(`Titles are at most ${MAX_TITLE} characters.`);
  if (todos.length >= MAX_TODOS) return showError(`You can have at most ${MAX_TODOS} todos.`);
  showError('');
  input.value = '';
  save(title);
});

document.querySelector('[data-testid="clear-completed"]').addEventListener('click', () => {
  for (let i = todos.length - 1; i >= 0; i -= 1) {
    if (todos[i].done) todos.splice(i, 1);
  }
  render();
});

render();
