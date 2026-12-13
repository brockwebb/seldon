"""SEL-243 Part B step 4: compare base/ and branch/ JUnit files: every test's outcome, and call seconds per file.

Run from the repository root: `python docs/evidence/seam13_ensure_installed/compare.py`. Prints markdown."""
from __future__ import annotations

import statistics
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(side: str) -> dict:
    """{stem: {label: {test: (outcome, seconds)}}}"""
    out: dict = defaultdict(dict)
    for f in sorted((HERE / side).glob("*.junit.xml")):
        stem, label = f.name.split(".")[:2]
        tests = {}
        for tc in ET.parse(f).getroot().iter("testcase"):
            outcome = "passed"
            for tag in ("failure", "error", "skipped"):
                if tc.find(tag) is not None:
                    outcome = tag
            tests[f"{tc.get('classname')}::{tc.get('name')}"] = (outcome, float(tc.get("time", 0)))
        out[stem][label] = tests
    return out


def main() -> None:
    base, branch = read("base"), read("branch")
    print("| file | runs | tests | base call s (median of runs) | branch call s | change s | outcomes differing |")
    print("|---|---|---|---|---|---|---|")
    total_b = total_r = 0.0
    for stem in sorted(set(base) | set(branch)):
        b, r = base.get(stem, {}), branch.get(stem, {})
        bs = statistics.median(sum(t for _, t in run.values()) for run in b.values()) if b else float("nan")
        rs = statistics.median(sum(t for _, t in run.values()) for run in r.values()) if r else float("nan")
        diffs = []
        for label in sorted(set(b) & set(r)):
            for test in sorted(set(b[label]) | set(r[label])):
                ob = b[label].get(test, ("absent", 0))[0]
                orr = r[label].get(test, ("absent", 0))[0]
                if ob != orr:
                    diffs.append(f"{label} {test}: {ob} -> {orr}")
        ntests = len(next(iter(r.values()))) if r else 0
        total_b += bs
        total_r += rs
        print(f"| {stem} | {len(b)}/{len(r)} | {ntests} | {bs:.2f} | {rs:.2f} | {rs - bs:+.2f} | "
              f"{len(diffs)}{': ' + '; '.join(diffs) if diffs else ''} |")
    print(f"| **all** | | | {total_b:.2f} | {total_r:.2f} | {total_r - total_b:+.2f} | |")


if __name__ == "__main__":
    main()
