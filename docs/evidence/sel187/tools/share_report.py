"""SEL-187 step 4: the fixture's measured share per file, before and after, from `fixture_share.py`'s logs.

For each file: `make_project` calls, their seconds (sum, median, max), the file's test-seconds (JUnit) and the share.
Usage: python share_report.py <out dir> <stem>...
"""
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

out = Path(sys.argv[1])
print("| file | side | calls | make_project s (median, max) | test-s | share |")
print("|---|---|---:|---|---:|---:|")
for stem in sys.argv[2:]:
    for side in ("before", "after"):
        ts = [float(ln.split("\t")[0]) for ln in (out / f"share_{side}_{stem}.log").read_text().splitlines()]
        test_s = sum(float(tc.get("time") or 0)
                     for tc in ET.parse(out / f"share_{side}_{stem}.xml").getroot().iter("testcase"))
        print(f"| {stem} | {side} | {len(ts)} | {sum(ts):.1f} ({statistics.median(ts):.3f}, {max(ts):.3f}) | "
              f"{test_s:.1f} | {sum(ts) / test_s * 100:.1f} % |")
