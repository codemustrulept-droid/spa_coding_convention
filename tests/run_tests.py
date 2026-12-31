#!/usr/bin/env python3
"""
run_tests.py — regression suite for CONVENTION.md's linter.

    python3 tests/run_tests.py

Each case names a fixture project under tests/fixtures, the exit code the
linter must return, and substrings that must appear in its output. Fixtures
are deliberately broken; the point is that they stay broken exactly as
diagnosed, and that the clean one stays clean.

Why this file exists: v6.0 had three silent-pass failure modes (single-project
invocation, nested projects, regex-invisible JS) and four false positives.
Each case below pins one of them down.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"
LINTER = ROOT / "lint_convention.py"

REFERENCE = ROOT / "projects"

CASES = [
    {
        "name": "nopositive — patterns the old regex scanner mis-flagged",
        "fixture": "nopositive",
        "exit": 0,
        "expect": ["PASS"],
        "forbid": ["is not a token", "queries"],
    },
    {
        "name": "vendored — third-party artifacts hashed and exempt",
        "fixture": "vendored",
        "exit": 0,
        "expect": ["PASS"],
        "forbid": [],
    },
    {
        "name": "nested — a nested project folder is linted",
        "fixture": "nested",
        "exit": 1,
        "expect": ["PASS ./", "FAIL inner/", "totally-bare"],
        "forbid": [],
    },
    {
        "name": "astonly — Object.assign, quoted keys, generators, brackets",
        "fixture": "astonly",
        "exit": 1,
        "expect": ["undeclaredKey", "bracketKey", "definedKey", "'gen'", "'quoted'", "this.raw"],
        "forbid": [],
    },
    {
        "name": "modulegone — module script and a 404 with a query string",
        "fixture": "modulegone",
        "exit": 1,
        "expect": ['type="module"', "missing.js?v=2"],
        "forbid": [],
    },
    {
        "name": "lengths — name length and an undeclared custom property",
        "fixture": "lengths",
        "exit": 1,
        "expect": ["2–32 characters", "_cssVAR_ghost_"],
        "forbid": [],
    },
    {
        "name": "copyok — copy section, composition and locale maps",
        "fixture": "copyok",
        "exit": 0,
        "expect": ["PASS"],
        "forbid": ["copy entry", "copy section"],
    },
    {
        "name": "copyinline — inline UI text and a broken copy section",
        "fixture": "copyinline",
        "exit": 1,
        "expect": ["must declare its copy section first", "'plainKey'",
                   "Saved successfully", "Close dialog", "alert()", "_copy_ghost_",
                   "inconsistent locales"],
        "forbid": [],
    },
    {
        "name": "inlineorder — inline blocks load first and must not short-circuit the checker",
        "fixture": "inlineorder",
        "exit": 1,
        "expect": ["Hardcoded English", "_jsCONST_note_node_"],
        "forbid": ["must be the first script loaded"],
    },
    {
        "name": "typo — a token that resolves to nothing is caught",
        "fixture": "typo",
        "exit": 1,
        "expect": ["mentions _jsPROP_paint_all_, which nothing declares"],
        "forbid": [],
    },
    {
        "name": "reference — the full example project stays clean",
        "fixture": "ledger",
        "root": REFERENCE,
        "exit": 0,
        "expect": ["PASS"],
        "forbid": ["!"],
    },
    {
        "name": "reference — the minimal example project stays clean",
        "fixture": "counter",
        "root": REFERENCE,
        "exit": 0,
        "expect": ["PASS"],
        "forbid": ["!"],
    },
    {
        "name": "empty — nothing to check is never a pass",
        "fixture": "empty",
        "exit": 1,
        "expect": ["no index.html found", "not a pass"],
        "forbid": ["PASS"],
    },
]


def run_linter(target: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(LINTER), str(target)],
                          capture_output=True, text=True, timeout=180)


def main() -> int:
    failures = 0
    for case in CASES:
        target = case.get("root", FIXTURES) / case["fixture"]
        result = run_linter(target)
        output = result.stdout + result.stderr
        problems = []
        if result.returncode != case["exit"]:
            problems.append(f"exit {result.returncode}, expected {case['exit']}")
        for needle in case["expect"]:
            if needle not in output:
                problems.append(f"missing {needle!r}")
        for needle in case["forbid"]:
            if needle in output:
                problems.append(f"unexpected {needle!r}")

        if problems:
            failures += 1
            print(f"FAIL  {case['name']}")
            for problem in problems:
                print(f"        {problem}")
            for line in output.strip().splitlines():
                print(f"        | {line}")
        else:
            print(f"ok    {case['name']}")

    print()
    print(f"{len(CASES)} case(s), {failures} failing")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
