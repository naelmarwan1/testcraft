#!/usr/bin/env python3
"""SessionStart hook: add the using-testcraft rule index to the session context.

Prints nothing when the skill file is missing or empty. Never fails the session.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL = PLUGIN_ROOT / "skills" / "using-testcraft" / "SKILL.md"


def strip_frontmatter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def build_output(path: Path) -> str | None:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return None
    # Hook output is not expanded by Claude Code, so resolve the plugin-root placeholder here.
    body = strip_frontmatter(text).strip().replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN_ROOT))
    if not body:
        return None
    return json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": body}})


def main(path: Path = SKILL) -> int:
    try:
        output = build_output(path)
        if output:
            print(output)
    except Exception as exc:  # fail open: never break session start
        print(f"testcraft session_start: {exc!r}", file=sys.stderr)
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
