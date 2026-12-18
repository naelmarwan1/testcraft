#!/usr/bin/env python3
"""Bash hook: catch focused tests, fixed waits and new skips that a shell command adds to test files.

Usage: guard_shell.py pre|post, with the Claude Code hook payload on stdin.
- pre (PreToolUse on Bash) saves the uncommitted added lines of test files: `git diff HEAD` plus
  untracked test files.
- post (PostToolUse on Bash) recomputes them and checks only the lines that are new since `pre`.
  On a hit it prints a PostToolUse "block" decision, which tells the agent to revert the line.
  The command already ran, so nothing is undone here.
Skipped when HEAD moved during the command (commit, reset, checkout are git operations, not edits).
Not a git repo, a git error, a missing snapshot or any internal error: fail open (print nothing).
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import guard_tests  # noqa: E402

GIT_TIMEOUT = 4
MAX_FILE_BYTES = 1_000_000
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          errors="replace", timeout=GIT_TIMEOUT, check=True).stdout


def _diff_added(diff: str) -> dict:
    """{path: [(line number in the new file, text)]} for every added line of a unified diff."""
    out, path, lineno, header = {}, None, 0, False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            header, path = True, None
        elif header and line.startswith("+++ "):
            target = line[4:]
            path = target[2:] if target.startswith("b/") else None  # "+++ /dev/null": file deleted
        elif line.startswith("@@"):
            header = False
            match = HUNK.match(line)
            lineno = int(match.group(1)) if match else 0
        elif not header and line.startswith("+") and path is not None:
            out.setdefault(path, []).append((lineno, line[1:]))
            lineno += 1
    return out


def added_test_lines(root: Path, globs: list) -> dict:
    """Uncommitted added lines of test files under root: {relative path: [(line number, text)]}."""
    diff = _git(root, "-c", "core.quotepath=off", "diff", "--no-color", "--no-ext-diff", "-U0", "HEAD", "--")
    found = {p: lines for p, lines in _diff_added(diff).items() if guard_tests.is_test_file(p, globs)}
    untracked = _git(root, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    for rel in filter(None, untracked):
        path = root / rel
        if guard_tests.is_test_file(rel, globs) and path.is_file() and path.stat().st_size <= MAX_FILE_BYTES:
            text = path.read_text(encoding="utf-8", errors="replace")
            found[rel] = list(enumerate(text.splitlines(), start=1))
    return found


def new_since(before: dict, after: dict) -> dict:
    """{path: ([(lineno, text) added since before], [text of lines gone since before])}."""
    out = {}
    for path, lines in after.items():
        remaining = Counter(text for _, text in before.get(path, []))
        added = []
        for lineno, text in lines:
            if remaining[text] > 0:
                remaining[text] -= 1
            else:
                added.append((lineno, text))
        if added:
            out[path] = (added, list(remaining.elements()))
    return out


def snapshot_path(payload: dict) -> Path:
    ids = [str(payload.get(k) or "") for k in ("session_id", "tool_use_id")]
    name = "-".join(re.sub(r"[^\w-]", "_", i) for i in ids if i) or "default"
    return Path(tempfile.gettempdir()) / f"testcraft-shell-{name}.json"


def _stack(payload: dict):
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    sys.path.insert(0, str(HERE.parent / "lib"))
    import detect_stack  # inside the call so a broken lib fails open in main()
    stack = detect_stack.detect(root)
    return root, stack, stack["test_globs"] or detect_stack.ALL_TEST_GLOBS


def _state(root: Path, globs: list):
    """(HEAD sha, added test lines), or None when git cannot answer (not a repo, no commit yet)."""
    try:
        return _git(root, "rev-parse", "HEAD").strip(), added_test_lines(root, globs)
    except (subprocess.SubprocessError, OSError):
        return None


def pre(payload: dict) -> None:
    root, stack, globs = _stack(payload)
    state = _state(root, globs) if stack["guard"]["enabled"] else None
    if state:
        snapshot_path(payload).write_text(json.dumps({"head": state[0], "files": state[1]}), encoding="utf-8")


def post(payload: dict, out) -> None:
    snap = snapshot_path(payload)
    if not snap.is_file():
        return  # no baseline: flagging every uncommitted line would accuse the user's own work
    try:
        saved = json.loads(snap.read_text(encoding="utf-8"))
    finally:
        snap.unlink()
    root, stack, globs = _stack(payload)
    state = _state(root, globs)
    if state is None or state[0] != saved["head"]:
        return
    before = {p: [tuple(x) for x in lines] for p, lines in saved["files"].items()}
    guard = stack["guard"]
    messages = []
    for path, (added, removed) in sorted(new_since(before, state[1]).items()):
        for v in guard_tests.violations(added, guard["extra_block_patterns"], guard["allow_patterns"], removed):
            messages.append(guard_tests._message(v, path))
    if messages:
        reason = ("testcraft: a shell command changed test files around the edit guard. "
                  "Undo these lines with the Edit tool:\n" + "\n".join(messages))
        print(json.dumps({"decision": "block", "reason": reason}), file=out)


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        payload = json.load(sys.stdin)
        if payload.get("tool_name") != "Bash":
            return 0
        if args[:1] == ["pre"]:
            pre(payload)
        elif args[:1] == ["post"]:
            buf = io.StringIO()
            post(payload, buf)
            sys.stdout.write(buf.getvalue())
        return 0
    except Exception as exc:  # fail open: a testcraft bug must never block work
        print(f"testcraft shell guard: internal error, ignored ({exc!r})", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
