"""SEL-196: the share of a whole-suite JUnit's test-seconds that a change to each of `gate_record_rule`'s functions
selects (SEL-195's rule_share.py, re-pointed).

The reach table was recorded before `gate_record_rule.py` existed (at 38a53fb0). So a rule function's reachers are
taken as the union of the reachers of the functions that call it today, plus the new rule file:
- `coverage_decision`: `gate_record.coverage` (and through it `dispatch_worktree._coverage`);
- `must_run`, `without_running`, `after_running`: `dispatch_worktree._ensure_record`.
Retired tests (lines `<stem>::<name>` in the optional file) are taken out of their files' seconds. Moved tests (lines
in the optional third file) cost `MOVED_S` each in place of their seconds.

Usage: python rule_share.py <reach_table.json.gz> <junit.xml> [retired.txt [moved.txt]]
"""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

DW, GRP = "seldon/commands/dispatch_worktree.py", "seldon/core/gate_record.py"
CALLERS = {
    "coverage_decision": [(GRP, "coverage"), (DW, "_coverage")],
    "must_run / without_running / after_running": [(DW, "_ensure_record")],
}
PARALLELISM = 5.75   # SEL-186's gate: 10,194 test-s over 1,773 s of wall
MOVED_S = 0.05       # SEL-183's trial, as SEL-188R and reach_share.py use it


def lines(path):
    return {ln.strip() for ln in open(path) if ln.strip() and not ln.startswith("#")}


table = json.load(gzip.open(sys.argv[1]))
retired = lines(sys.argv[3]) if len(sys.argv) > 3 else set()
moved = lines(sys.argv[4]) if len(sys.argv) > 4 else set()
secs = defaultdict(float)
for tc in ET.parse(sys.argv[2]).getroot().iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    key = f"{stem}::{tc.get('name')}"
    if stem and key not in retired:
        secs[f"tests/{stem}.py"] += MOVED_S if key in moved else float(tc.get("time") or 0)
total = sum(secs.values())
for rule, callers in CALLERS.items():
    units = {u for u, row in table["units"].items()
             for path, func in callers if func in (row.get("reach") or {}).get(path, [])}
    sel = sum(secs.get(u, 0.0) for u in units)
    print(f"{rule}: {len(units)} files ({', '.join(sorted(units))}), {sel:.0f} test-s = {sel / total:.1%} of "
          f"{total:.0f}; about {sel / PARALLELISM / 60:.1f} min at {PARALLELISM}")
