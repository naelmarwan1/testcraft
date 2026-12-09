# pytest-shop

A tiny shop library (a cart with a bulk discount, and orders confirmed asynchronously) with a pytest suite. It is a practice ground for testcraft: try the skills on it, or run the evals that use it.

## Run the tests

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
```

The library itself uses only the Python standard library. `.qa/profile.json` tells testcraft to run tests through `.venv`.

`PLANTED.md` lists the problems planted on purpose. Read it after you try the skills, not before.
