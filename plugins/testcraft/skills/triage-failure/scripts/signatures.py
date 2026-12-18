#!/usr/bin/env python3
"""Normalize test failure messages into signatures and cluster failures by signature.

Usage:
  signatures.py --junit a.xml [b.xml ...]   parse one or more JUnit XML reports
  signatures.py failures.json        a JSON list of {"test": ..., "message": ...}
  signatures.py < failures.json      the same, from stdin
Prints a JSON list of clusters {"signature", "count", "tests"}, largest first.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET

MAX_LEN = 200
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
COUNTER_SUFFIX = re.compile(r"_\d{1,4}\Z")


def _mixed_id(m) -> str:
    # A short trailing counter (test_case_123) names a thing; an id has its digits inside the token.
    token = m.group(0)
    return "<ID>" if sum(c.isdigit() for c in COUNTER_SUFFIX.sub("", token)) >= 3 else token


# Order matters: specific shapes first, bare numbers last.
REPLACEMENTS = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<ID>"),
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<TS>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<HEX>"),
    (re.compile(r"\b(?=[0-9]*[a-f])[0-9a-f]{12,}\b", re.I), "<ID>"),
    # Only file paths with an extension: routes, URLs and MIME types (vnd.api+json) stay intact.
    (re.compile(r"(?<![:/\w.~-])(?:[A-Za-z]:)?[\w.~-]*(?:[\\/][\w.-]+)+\.\w{1,5}\b(?!\+)"), "<PATH>"),
    # Mixed ids: >=8 chars, >=3 digits, at least one letter (cus_Q8x7Lm2KpZ).
    (re.compile(r"(?<![A-Za-z0-9])(?=(?:[A-Za-z_]*\d){3})(?=[A-Za-z0-9_]*[A-Za-z])[A-Za-z0-9_]{8,}(?![A-Za-z0-9])"), _mixed_id),
]
NUMBER = re.compile(r"(?<![A-Za-z_\d])\d+(?:\.\d+)?")
STATUS_LINE = re.compile(r"\b(status|http|code)\b|==|!=|\bexpected:\s*<", re.I)


def normalize(message: str) -> str:
    message = ANSI.sub("", message)
    parts = [part.strip() for part in message.splitlines() if part.strip()]
    line = parts[0] if parts else ""
    if line.startswith("expect(") and len(parts) > 1:  # Jest/Vitest/Playwright matcher header: the value line tells failures apart
        line += " | " + parts[1]
    for rx, token in REPLACEMENTS:
        line = rx.sub(token, line)
    keep_status = bool(STATUS_LINE.search(line))

    def number(m):
        # shortcut: any 100-599 integer counts as a status code on status-like lines.
        text = m.group(0)
        return text if keep_status and re.fullmatch(r"[1-5]\d\d", text) else "<N>"

    line = NUMBER.sub(number, line)
    return " ".join(line.split())[:MAX_LEN]


def cluster(failures: list) -> list:
    groups = {}
    for failure in failures:
        if not isinstance(failure, dict):
            continue
        sig = normalize(str(failure.get("message", "")))
        group = groups.setdefault(sig, {"signature": sig, "count": 0, "tests": []})
        group["count"] += 1
        if failure.get("test") not in group["tests"]:
            group["tests"].append(failure.get("test"))
    return sorted(groups.values(), key=lambda g: (-g["count"], g["signature"]))


UNUSABLE_MESSAGE = re.compile(r"^\S+:\d+:\d+ ")
ERROR_LINE = re.compile(r"\b(\w*Error|\w*Exception|assert|expect|panic)\b", re.I)


def _usable(message) -> bool:
    msg = (message or "").strip()
    return bool(msg) and msg.lower() not in ("failed", "failure") and not UNUSABLE_MESSAGE.match(msg)


def _message_from_text(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    lines = [ln for ln in lines if "\u203a" not in ln and not ln.startswith("\u2500")]
    lines = [ln for ln in lines if not ln.startswith(("=== ", "--- "))]  # gotestsum RUN/FAIL markers
    # Case-insensitive on every alternative, so "Error" in any case counts.
    return next((ln for ln in lines if ERROR_LINE.search(ln)), lines[0] if lines else "")


def parse_junit(path: str) -> list:
    out = []
    for case in ET.parse(path).getroot().iter("testcase"):
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None:
                name = ".".join(x for x in (case.get("classname"), case.get("name")) if x)
                message = node.get("message")
                if not _usable(message):
                    message = _message_from_text(node.text or "")
                out.append({"test": name, "message": message, "kind": tag})
                break
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Cluster test failures by normalized signature.")
    parser.add_argument("failures", nargs="?", help="JSON file with a list of {test, message}")
    parser.add_argument("--junit", nargs="+", help="one or more JUnit XML reports")
    args = parser.parse_args(argv)
    try:
        if args.junit:
            failures = [f for path in args.junit for f in parse_junit(path)]
        elif args.failures:
            with open(args.failures, encoding="utf-8") as fh:
                failures = json.load(fh)
        else:
            failures = json.load(sys.stdin)
        if not isinstance(failures, list):
            raise ValueError("input must be a JSON list of {test, message} objects")
        if not all(isinstance(f, dict) for f in failures):
            raise ValueError("every list item must be an object")
    except (ET.ParseError, ValueError, OSError) as exc:  # JSONDecodeError is a ValueError
        print(f"signatures: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(cluster(failures), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
