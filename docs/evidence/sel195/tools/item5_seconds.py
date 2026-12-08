"""SEL-195: seconds of plan item 5's tests (and any other named test), per JUnit.

Usage: python item5_seconds.py <label>=<junit.xml> [...]
Prints each matching testcase's time, the file totals of the files named in FILES, and the run's total.
"""
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

ITEM5 = ("test_main_moving_under_the_write_set_reruns_the_gate",
         "test_a_duplicate_event_id_in_a_union_file_is_merge_blocked",
         "test_a_busy_shared_ledger_does_not_cost_a_merge_attempt")
FILES = ("tests.test_dispatch_parallel", "tests.test_merge_decision", "tests.test_disp003_regate")

for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    files, hits, total, n = defaultdict(float), {}, 0.0, 0
    for tc in ET.parse(path).getroot().iter("testcase"):
        n += 1
        t = float(tc.get("time") or 0)
        total += t
        cls = tc.get("classname") or ""
        files[cls] += t
        name = tc.get("name")
        if name.split("[")[0] in ITEM5 or cls == "tests.test_merge_decision":
            hits[f"{cls}::{name}"] = t
    print(f"## {label}: {n} tests, {total:.1f} test-s")
    for f in FILES:
        if f in files:
            print(f"- file {f}: {files[f]:.1f}")
    for k, s in sorted(hits.items()):
        print(f"- {k}: {s:.2f}")
    print()
