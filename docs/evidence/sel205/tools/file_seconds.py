"""SEL-205: test-seconds per test file in a JUnit, for the files named (or every file).

Usage: python file_seconds.py <junit.xml> [tests/test_x.py ...]
"""
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

files, n = defaultdict(float), defaultdict(int)
for tc in ET.parse(sys.argv[1]).getroot().iter("testcase"):
    f = (tc.get("classname") or "").replace(".", "/") + ".py"
    files[f] += float(tc.get("time") or 0)
    n[f] += 1
want = sys.argv[2:] or sorted(files)
tot = 0.0
for f in want:
    tot += files.get(f, 0.0)
    print(f"{f}\t{n.get(f, 0)}\t{files.get(f, 0.0):.1f}")
print(f"total\t{sum(n.get(f, 0) for f in want)}\t{tot:.1f}")
