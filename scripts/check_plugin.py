#!/usr/bin/env python3
"""Check every plugin under plugins/: skill and agent frontmatter has a name and a
description, and every ${CLAUDE_PLUGIN_ROOT}/... reference points to a shipped file.

Usage: check_plugin.py [repo_root]. Exit 1 when any problem is found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
REF = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s`)\"'\\]+)")


def frontmatter(text: str) -> dict | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fields = {}
    lines = text[4:end].splitlines()
    for i, line in enumerate(lines):
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "\t")):
            value = value.strip()
            if value in ("", ">", "|", ">-", "|-", ">+", "|+"):
                cont = []
                for nxt in lines[i + 1:]:
                    if not nxt.startswith((" ", "\t")) and nxt.strip():
                        break
                    if nxt.strip():
                        cont.append(nxt.strip())
                value = " ".join(cont)
            fields[key.strip()] = value.strip("\"'")
    return fields


def check(plugin: Path) -> list:
    problems = []
    for doc in sorted(list(plugin.glob("skills/*/SKILL.md")) + list(plugin.glob("agents/*.md"))):
        fields = frontmatter(doc.read_text(encoding="utf-8-sig"))
        if fields is None:
            problems.append(f"{doc}: no frontmatter")
            continue
        for key in ("name", "description"):
            if not fields.get(key):
                problems.append(f"{doc}: frontmatter missing {key}")
    for path in sorted(p for p in plugin.rglob("*") if p.is_file() and p.suffix in (".md", ".json")):
        for match in REF.finditer(path.read_text(encoding="utf-8-sig")):
            target = match.group(1).rstrip(".,;:*>]")
            if any(c in target for c in "<>{}*"):
                continue
            if not (plugin / target).exists():
                problems.append(f"{path}: missing ${{CLAUDE_PLUGIN_ROOT}}/{target}")
    return problems


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    repo = Path(args[0]) if args else REPO
    problems = [p for plugin in sorted((repo / "plugins").iterdir()) if plugin.is_dir() for p in check(plugin)]
    for problem in problems:
        print(problem)
    print(f"check_plugin: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
