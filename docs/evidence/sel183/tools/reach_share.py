"""SEL-183 Part B step 3: the share of the suite's test-seconds a change to one function selects, from the recorded
reach table (file-level units, function-level reaches), weighted by a whole-suite JUnit; and the same after a
hypothetical move of named tests to a rule-level file that reaches only the rule.

Usage: python reach_share.py <reach_table.json.gz> <junit.xml> <path> <func> [moved_test_names_file]
The moved-tests file holds lines `<test_file_stem>::<test_name>`; their seconds leave their file and come back at
MOVED_S each in a new unit that reaches only <path>:<func>.
"""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

MOVED_S = 0.05  # measured: three trial tests ran in 0.11 s together (docs/evidence/sel183/trial/)

table = json.load(gzip.open(sys.argv[1]))
root = ET.parse(sys.argv[2]).getroot()
path, func = sys.argv[3], sys.argv[4]
moved = set()
if len(sys.argv) > 5:
    moved = {ln.strip() for ln in open(sys.argv[5]) if ln.strip() and not ln.startswith("#")}

secs = defaultdict(float)
per_test = {}
for tc in root.iter("testcase"):
    stem = next((p for p in tc.get("classname", "").split(".") if p.startswith("test_")), None)
    if stem:
        t = float(tc.get("time") or 0)
        secs[f"tests/{stem}.py"] += t
        per_test[f"{stem}::{tc.get('name')}"] = t
total = sum(secs.values())

reaching = [u for u, row in table["units"].items() if func in (row.get("reach") or {}).get(path, [])]
sel = sum(secs.get(u, 0.0) for u in reaching)
print(f"suite {total:.0f} test-s over {len(secs)} files (JUnit {sys.argv[2].split('/')[-1][:60]})")
print(f"before: a change to {path}:{func} selects {len(reaching)} files, {sel:.0f} s = {sel/total:.1%}")

if moved:
    gone = sum(per_test.get(m, 0.0) for m in moved)
    missing = [m for m in moved if m not in per_test]
    after_sel = sel - gone + MOVED_S * len(moved)
    after_total = total - gone + MOVED_S * len(moved)
    print(f"moved {len(moved)} tests holding {gone:.0f} s (missing from JUnit: {missing})")
    print(f"after: the same change selects {after_sel:.0f} s = {after_sel/after_total:.1%} of a suite of "
          f"{after_total:.0f} s (the whole-pass tests that stay in those files still reach it)")
