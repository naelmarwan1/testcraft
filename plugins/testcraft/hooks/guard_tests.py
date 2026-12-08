#!/usr/bin/env python3
"""PreToolUse hook: block focused tests, fixed waits and new skips added to test files.

Reads the Claude Code hook payload on stdin. Exit 2 blocks the edit and shows stderr to
Claude. Any internal error fails open (exit 0), so a testcraft bug never blocks editing.
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections import Counter, namedtuple
from pathlib import Path

LIB = str(Path(__file__).resolve().parent.parent / "lib")

Violation = namedtuple("Violation", "lineno text kind skill needs_reason")

FOCUS, WAIT, SKIP = "focused test", "fixed wait", "new skip"
RULES = [
    (FOCUS, re.compile(r"\b(?:it|test|describe|context|suite)(?:\.\w+)*\.only\b"), "evidence-before-done"),
    (FOCUS, re.compile(r"(?<![\w.$])(?<!def )(?<!function )f(?:it|describe)\("), "evidence-before-done"),
    (WAIT, re.compile(r"\btime\.sleep\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bThread\.sleep\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bwaitForTimeout\("), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\bcy\.wait\(\s*\d"), "no-sleep-no-retry"),
    (WAIT, re.compile(r"\basyncio\.sleep\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"@pytest\.mark\.(?:skip\w*|xfail)\b"), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\bpytest\.skip\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"@(?:Disabled|Ignore)\b"), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\b(?:it|test|describe|context|suite)(?:\.\w+)*\.skip\b"), "no-sleep-no-retry"),
    (SKIP, re.compile(r"(?<![\w.$])(?<!def )(?<!function )x(?:it|describe)\("), "no-sleep-no-retry"),
    (SKIP, re.compile(r"\bt\.Skip\("), "no-sleep-no-retry"),
]
ALLOW = re.compile(r"testcraft:\s*allow\b(.*)")


def glob_to_regex(pattern: str) -> re.Pattern:
    """Compile a glob where `**/` spans zero or more directories and `*` stays inside one."""
    out, i = [], 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def is_test_file(rel_path: str, globs: list) -> bool:
    return any(glob_to_regex(g).match(rel_path) for g in globs)


def _new_lines(old: str, new: str) -> list:
    """(index in new, line) for lines of `new` not present in `old`, compared as a multiset."""
    remaining = Counter(old.splitlines())
    out = []
    for i, line in enumerate(new.splitlines()):
        if remaining[line] > 0:
            remaining[line] -= 1
        else:
            out.append((i, line))
    return out


def added_lines(tool_name: str, tool_input: dict, current: str | None) -> list:
    """(1-based line number in the file, or None when unknown, text) for each added line."""
    if tool_name == "Write":
        return [(i + 1, line) for i, line in _new_lines(current or "", tool_input.get("content", ""))]
    edits = tool_input.get("edits") if tool_name == "MultiEdit" else [tool_input]
    # Diff whole lines of the resulting file so an edit inside a line keeps its trailing allow comment.
    content, fragments = current, []
    for edit in edits or []:
        old, new = edit.get("old_string", ""), edit.get("new_string", "")
        if content is not None and old and old in content:
            content = content.replace(old, new) if edit.get("replace_all") else content.replace(old, new, 1)
        else:
            fragments.extend((None, line) for _, line in _new_lines(old, new))
    out = fragments
    if current is not None:
        out = [(i + 1, line) for i, line in _new_lines(current, content)] + fragments
    return out


def violations(lines: list, extra_block_patterns: list, allow_patterns: list) -> list:
    rules = RULES + [("blocked pattern", re.compile(p), "using-testcraft") for p in extra_block_patterns]
    allowed = [re.compile(p) for p in allow_patterns]
    found = []
    for lineno, text in lines:
        if any(rx.search(text) for rx in allowed):
            continue
        allow = ALLOW.search(text)
        if allow and allow.group(1).strip().rstrip("*/}->").strip():
            continue
        for kind, rx, skill in rules:
            if rx.search(text):
                found.append(Violation(lineno, text.strip(), kind, skill, allow is not None))
                break
    return found


def _rel(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix().lstrip("/")


def _message(v: Violation, rel: str) -> str:
    where = f"{rel}:{v.lineno}" if v.lineno else rel
    msg = f"testcraft: {v.kind} added in {where} (`{v.text}`). Load testcraft:{v.skill} and fix the cause instead."
    if v.needs_reason:
        return msg + " The allow comment needs a reason: `testcraft: allow <reason>`."
    return msg + " If it is intentional, add the comment `testcraft: allow <reason>` on the same line."


def check(payload: dict, stderr) -> int:
    """Return 2 (block) when the edit adds a blocked line to a test file, else 0."""
    tool = payload.get("tool_name")
    if tool not in ("Edit", "Write", "MultiEdit"):
        return 0
    tool_input = payload.get("tool_input") or {}
    file_path = tool_input.get("file_path")
    if not file_path:
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd())
    path = Path(file_path) if Path(file_path).is_absolute() else root / file_path
    sys.path.insert(0, LIB)
    import detect_stack  # inside check() so a broken lib fails open in main()
    stack = detect_stack.detect(root)
    guard = stack["guard"]
    if not guard["enabled"]:
        return 0
    rel = _rel(path, root)
    if not is_test_file(rel, stack["test_globs"] or detect_stack.ALL_TEST_GLOBS):
        return 0
    current = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None
    found = violations(added_lines(tool, tool_input, current), guard["extra_block_patterns"], guard["allow_patterns"])
    for v in found:
        print(_message(v, rel), file=stderr)
    return 2 if found else 0


def main() -> int:
    try:
        return check(json.load(sys.stdin), sys.stderr)
    except Exception as exc:  # fail open: a testcraft bug must never block editing
        print(f"testcraft guard: internal error, edit allowed ({exc!r})", file=sys.stderr)
        return 0


if __name__ == "__main__":
    sys.exit(main())
