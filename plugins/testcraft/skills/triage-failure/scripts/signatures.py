#!/usr/bin/env python3
"""Normalize test failure messages into signatures and cluster failures by signature.

Usage:
  signatures.py --junit report.xml   parse a JUnit XML report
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
# Order matters: specific shapes first, bare numbers last.
REPLACEMENTS = [
    (re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I), "<ID>"),
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?"), "<TS>"),
    (re.compile(r"\b0x[0-9a-f]+\b", re.I), "<HEX>"),
    (re.compile(r"\b[0-9a-f]{12,}\b", re.I), "<ID>"),
    (re.compile(r"[\w.-]*(?:[/\\][\w.-]+)+"), "<PATH>"),
    (re.compile(r"\d+(?:\.\d+)?"), "<N>"),
]


def normalize(message: str) -> str:
    line = next((part.strip() for part in message.splitlines() if part.strip()), "")
    for rx, token in REPLACEMENTS:
        line = rx.sub(token, line)
    return " ".join(line.split())[:MAX_LEN]


def cluster(failures: list) -> list:
    groups = {}
    for failure in failures:
        sig = normalize(str(failure.get("message", "")))
        group = groups.setdefault(sig, {"signature": sig, "count": 0, "tests": []})
        group["count"] += 1
        if failure.get("test") not in group["tests"]:
            group["tests"].append(failure.get("test"))
    return sorted(groups.values(), key=lambda g: (-g["count"], g["signature"]))


def parse_junit(path: str) -> list:
    out = []
    for case in ET.parse(path).getroot().iter("testcase"):
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None:
                name = ".".join(x for x in (case.get("classname"), case.get("name")) if x)
                out.append({"test": name, "message": node.get("message") or (node.text or ""), "kind": tag})
                break
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Cluster test failures by normalized signature.")
    parser.add_argument("failures", nargs="?", help="JSON file with a list of {test, message}")
    parser.add_argument("--junit", help="JUnit XML report")
    args = parser.parse_args(argv)
    if args.junit:
        failures = parse_junit(args.junit)
    elif args.failures:
        with open(args.failures, encoding="utf-8") as fh:
            failures = json.load(fh)
    else:
        failures = json.load(sys.stdin)
    print(json.dumps(cluster(failures), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
