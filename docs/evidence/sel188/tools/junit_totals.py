"""Totals of whole-suite JUnit files: tests, test-seconds, suite attributes.

Usage: python junit_totals.py <logs/dispatch dir> <glob> [<glob> ...]
"""
import glob
import os
import sys
import xml.etree.ElementTree as ET

base = sys.argv[1]
for pattern in sys.argv[2:]:
    for path in sorted(glob.glob(os.path.join(base, pattern))):
        root = ET.parse(path).getroot()
        cases = list(root.iter("testcase"))
        secs = sum(float(c.get("time", 0)) for c in cases)
        suites = [(s.get("tests"), s.get("failures"), s.get("errors"), s.get("skipped"), s.get("time"),
                   s.get("timestamp")) for s in root.iter("testsuite")]
        print(os.path.basename(path)[:70], len(cases), round(secs, 1), suites)
