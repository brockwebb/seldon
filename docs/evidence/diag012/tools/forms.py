"""DIAG-012: what seldon's `premise_until` answers for every dated `at: launch` premise on disk, and every queue row of
factory since a moment in a silent-interval count. Read-only.

    /opt/anaconda3/bin/python docs/evidence/diag012/tools/forms.py forms
    /opt/anaconda3/bin/python docs/evidence/diag012/tools/forms.py rows <silent_intervals csv> <since, ISO UTC>
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from seldon.core.stations import parse_premises, premise_until

ROOT = Path("/Users/brock/GitHub")


def forms() -> None:
    """One line per `at: launch` check premise whose command runs `date +`, over every repository's cc_tasks/."""
    seen = none = 0
    for f in sorted(ROOT.glob("*/cc_tasks/*.md")):
        if f.name.endswith("_RESULT.md"):
            continue
        for p in parse_premises(f.read_text(encoding="utf-8", errors="replace"))["premises"]:
            cmd = p.get("command") or ""
            if p.get("kind") != "check" or p.get("at") != "launch" or not re.search(r"\bdate\b.*\+%Y", cmd):
                continue
            until = premise_until(p)
            seen, none = seen + 1, none + (until is None)
            print(f"{str(until):<11} {f.parent.parent.name}: {f.name[:70]} | {cmd}")
    print(f"{seen} dated launch premise(s); {none} read as no date")


def rows(path: str, since: str) -> None:
    """Factory's queue and idle-slot rows that ended at or after `since`, longest first."""
    with open(path, newline="") as fh:
        got = [r for r in csv.DictReader(fh) if r["repo"] == "factory" and (r["end"] >= since or r["open"] == "True")
               and r["kind"] in ("queue_not_moving", "idle_slot")]
    for r in sorted(got, key=lambda r: r["start"]):
        print(f"{r['kind']} {r['start']} {r['end']} {float(r['hours']):.3f} h | {r['ended_by'][:60]} | "
              f"{r['holding_up'][:90]}")
    print(f"{len(got)} row(s)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["forms"]:
        forms()
    elif sys.argv[1:2] == ["rows"] and len(sys.argv) == 4:
        rows(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
