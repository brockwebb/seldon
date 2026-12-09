"""SEL-196: seconds of plan item 6's file (`tests/test_sel024_gate_record.py`) and the new rule-test file, per JUnit.

Usage: python item6_seconds.py <label>=<junit.xml> [...]
A JUnit path may be a bare file name, looked up under $SELDON_PRIMARY_CHECKOUT/logs/dispatch.
Prints each test of the two files with its time, the files' totals and the run's total.
"""
import os
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

FILES = ("tests.test_sel024_gate_record", "tests.test_gate_record_rule")

for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    if not os.path.exists(path):
        path = os.path.join(os.environ["SELDON_PRIMARY_CHECKOUT"], "logs", "dispatch", path)
    files, hits, total, n = defaultdict(float), {}, 0.0, 0
    for tc in ET.parse(path).getroot().iter("testcase"):
        n += 1
        t = float(tc.get("time") or 0)
        total += t
        cls = tc.get("classname") or ""
        files[cls] += t
        if cls in FILES:
            bad = tc.find("failure") is not None or tc.find("error") is not None
            skip = tc.find("skipped") is not None
            hits[f"{cls}::{tc.get('name')}"] = (t, "FAIL" if bad else "skip" if skip else "")
    print(f"## {label}: {n} tests, {total:.1f} test-s")
    for f in FILES:
        if f in files:
            print(f"- file {f}: {files[f]:.1f}")
    for k, (s, mark) in sorted(hits.items()):
        print(f"- {k}: {s:.2f} {mark}")
    print()
