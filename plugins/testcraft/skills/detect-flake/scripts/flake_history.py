#!/usr/bin/env python3
"""Classify tests across several runs: FLAKY, BROKEN_SINCE, NEW_FAILURE, ALWAYS_FAILS or STABLE.

Usage: flake_history.py --junit run1.xml run2.xml ... [--all]
One JUnit report per run, oldest first. Prints JSON: {"runs", "stable", "tests"}; "tests" holds every
test that failed at least once (every test with --all), most suspicious first. Failure messages are
normalized with triage-failure's signatures.py, so both skills cluster the same way.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "triage-failure" / "scripts"))
import signatures  # noqa: E402

ORDER = {"FLAKY": 0, "BROKEN_SINCE": 1, "NEW_FAILURE": 2, "ALWAYS_FAILS": 3, "STABLE": 4}


def read_run(path: str) -> list:
    """[(test, "pass" | "fail" | "skip", normalized message or None)] in report order."""
    messages = {}
    for failure in signatures.parse_junit(path):
        messages.setdefault(failure["test"], []).append(failure["message"])
    out = []
    for case in ET.parse(path).getroot().iter("testcase"):
        name = ".".join(x for x in (case.get("classname"), case.get("name")) if x)
        if case.find("failure") is not None or case.find("error") is not None:
            pending = messages.get(name) or [""]
            out.append((name, "fail", signatures.normalize(pending.pop(0) if len(pending) > 1 else pending[0])))
        elif case.find("skipped") is not None:
            out.append((name, "skip", None))
        else:
            out.append((name, "pass", None))
    return out


def classify(outcomes: list) -> tuple:
    """(verdict, run number where a trailing failure streak began or None) from [(run, "pass"|"fail")]."""
    seq = [o for _, o in outcomes]
    if "fail" not in seq:
        return "STABLE", None
    if "pass" not in seq:
        return "ALWAYS_FAILS", None
    first_fail = seq.index("fail")
    if "pass" in seq[first_fail:]:
        return "FLAKY", None  # a failure later followed by a pass
    streak = [run for run, o in outcomes[first_fail:]]
    return ("BROKEN_SINCE" if len(streak) >= 2 else "NEW_FAILURE"), streak[0]


def history(runs: list) -> dict:
    """runs: one read_run() result per run, oldest first."""
    tests = {}
    for number, run in enumerate(runs, start=1):
        for name, outcome, message in run:
            t = tests.setdefault(name, {"test": name, "outcomes": [], "skipped": 0, "signatures": {}})
            if outcome == "skip":
                t["skipped"] += 1
                continue
            t["outcomes"].append((number, outcome))
            if message is not None:
                t["signatures"][message] = t["signatures"].get(message, 0) + 1
    rows = []
    for t in tests.values():
        seq = [o for _, o in t["outcomes"]]
        verdict, since = classify(t["outcomes"])
        rows.append({
            "test": t["test"], "verdict": verdict, "since_run": since,
            "runs": len({n for n, _ in t["outcomes"]}), "passed": seq.count("pass"), "failed": seq.count("fail"),
            "skipped": t["skipped"], "flips": sum(a != b for a, b in zip(seq, seq[1:])),
            "fail_runs": sorted({n for n, o in t["outcomes"] if o == "fail"}),
            "signatures": [{"signature": s, "count": c} for s, c in
                           sorted(t["signatures"].items(), key=lambda kv: (-kv[1], kv[0]))],
        })
    rows.sort(key=lambda r: (ORDER[r["verdict"]], -r["failed"], r["test"]))
    return {"runs": len(runs), "stable": sum(r["verdict"] == "STABLE" for r in rows), "tests": rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Classify tests across several JUnit runs.")
    parser.add_argument("--junit", nargs="+", required=True, help="one JUnit report per run, oldest first")
    parser.add_argument("--all", action="store_true", help="also list STABLE tests")
    args = parser.parse_args(argv)
    try:
        result = history([read_run(path) for path in args.junit])
    except (ET.ParseError, OSError) as exc:
        print(f"flake_history: {exc}", file=sys.stderr)
        return 1
    if not args.all:
        result["tests"] = [r for r in result["tests"] if r["verdict"] != "STABLE"]
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
