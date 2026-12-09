"""SEL-195: the share of a whole-suite JUnit's test-seconds that a change to each of `merge_rule`'s functions selects.

The reach table was recorded before `merge_rule.py` existed (at 38a53fb0). So a rule function's reachers are taken
as the union of the reachers of the functions that call it today, plus the new rule file:
- `regate_decision`: `_merge`;
- `housekeeping_only`: `_merge` and `_regate_unchanged`;
- `union_verdict` and `check_union_text`: `_merge` and `worktree.check_union_text`, whose callers now reach it.
Retired tests (lines `<stem>::<name>` in the optional file) are taken out of their files' seconds.

Usage: python rule_share.py <reach_table.json.gz> <junit.xml> [retired.txt]
"""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

DW, WT = "seldon/commands/dispatch_worktree.py", "seldon/core/worktree.py"
CALLERS = {
    "regate_decision": [(DW, "_merge")],
    "housekeeping_only": [(DW, "_merge"), (DW, "_regate_unchanged")],
    "union_verdict / check_union_text": [(DW, "_merge"), (WT, "check_union_text")],
}
PARALLELISM = 5.75   # SEL-186's gate: 10,194 test-s over 1,773 s of wall

table = json.load(gzip.open(sys.argv[1]))
retired = set()
if len(sys.argv) > 3:
    retired = {ln.strip() for ln in open(sys.argv[3]) if ln.strip() and not ln.startswith("#")}
secs = defaultdict(float)
for tc in ET.parse(sys.argv[2]).getroot().iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    if stem and f"{stem}::{tc.get('name')}" not in retired:
        secs[f"tests/{stem}.py"] += float(tc.get("time") or 0)
total = sum(secs.values())
for rule, callers in CALLERS.items():
    units = {u for u, row in table["units"].items()
             for path, func in callers if func in (row.get("reach") or {}).get(path, [])}
    sel = sum(secs.get(u, 0.0) for u in units)
    print(f"{rule}: {len(units)} files, {sel:.0f} test-s = {sel / total:.1%} of {total:.0f}; "
          f"about {sel / PARALLELISM / 60:.1f} min at {PARALLELISM}")
