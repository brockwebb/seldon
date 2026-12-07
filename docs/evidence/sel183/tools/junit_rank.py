"""SEL-183: rank test files by test-seconds from a JUnit XML, and mark which import tests/dispatch_scaffold.py.

Usage: python junit_rank.py <junit.xml> <tests_dir> [top_n]
"""
import collections
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

junit, tests_dir = Path(sys.argv[1]), Path(sys.argv[2])
top = int(sys.argv[3]) if len(sys.argv) > 3 else 15
root = ET.parse(junit).getroot()
per_file = collections.defaultdict(lambda: [0, 0.0])
total_n, total_s = 0, 0.0
times = []
for tc in root.iter("testcase"):
    cls = tc.get("classname", "")
    t = float(tc.get("time", 0) or 0)
    mod = cls.split(".")
    # classname like tests.test_x or tests.test_x.TestClass
    name = next((p for p in mod if p.startswith("test_")), cls)
    per_file[name][0] += 1
    per_file[name][1] += t
    total_n += 1
    total_s += t
    times.append(t)


def uses_scaffold(stem):
    p = tests_dir / f"{stem}.py"
    if not p.exists():
        return None
    return bool(re.search(r"dispatch_scaffold", p.read_text(errors="replace")))


sc_n = sc_s = 0
sc_files = 0
for stem, (n, s) in per_file.items():
    if uses_scaffold(stem):
        sc_files += 1
        sc_n += n
        sc_s += s
print(f"junit={junit.name}")
print(f"tests={total_n} test_seconds={total_s:.0f} files={len(per_file)}")
print(f"scaffold files={sc_files} tests={sc_n} ({sc_n/total_n:.0%}) seconds={sc_s:.0f} ({sc_s/total_s:.0%}) "
      f"per_test={sc_s/max(sc_n,1):.2f}s")
under1 = [t for t in times if t < 1]
over10 = [t for t in times if t > 10]
print(f"under 1 s: {len(under1)} tests ({len(under1)/total_n:.0%}) {sum(under1)/total_s:.0%} of time; "
      f"over 10 s: {len(over10)} tests {sum(over10)/total_s:.0%} of time")
print("rank file tests seconds per_test scaffold")
ranked = sorted(per_file.items(), key=lambda kv: -kv[1][1])
for i, (stem, (n, s)) in enumerate(ranked[:top], 1):
    print(f"{i} {stem} {n} {s:.0f} {s/n:.1f} {uses_scaffold(stem)}")
print("top scaffold files:")
k = 0
for stem, (n, s) in ranked:
    if uses_scaffold(stem):
        k += 1
        print(f"  {k} {stem} {n} {s:.0f} {s/n:.1f}")
        if k >= 8:
            break
