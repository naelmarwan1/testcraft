# Todo list requirements

## Adding a todo

- The title is trimmed of leading and trailing spaces before it is checked.
- A title must be 1 to 100 characters long after trimming. An empty or spaces-only title shows "Enter a title."; a longer one shows "Titles are at most 100 characters." Nothing is added in either case.
- The list holds at most 50 todos. Adding a 51st shows "You can have at most 50 todos."
- A new todo is saved to the backend first and appears in the list when the save completes. "Saving…" shows while it is in progress.

## Completing and clearing

- Each todo has a checkbox that marks it completed or active again.
- "Clear completed" removes every completed todo and keeps the active ones.

## Counter

- The footer shows how many todos are **not completed**: "1 item left", "2 items left", "0 items left".
