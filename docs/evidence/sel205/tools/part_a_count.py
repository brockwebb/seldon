"""SEL-205 Part A step 1: the finish-classification tests, from SEL-188R's classification and the newest JUnit.

Usage: python part_a_count.py <junit.xml>
Prints (1) SEL-188R's `finish classification` rows by file, with SEL-186's seconds and the given JUnit's seconds,
and (2) every test file under tests/ that names the finish event (EVENT_FINISHED / dispatch_finished).
"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CLS = ROOT / "docs/evidence/sel188/classification_all.md"

junit = {}
for tc in ET.parse(sys.argv[1]).getroot().iter("testcase"):
    mod = (tc.get("classname") or "").replace(".", "/") + ".py"
    junit[(mod, tc.get("name"))] = float(tc.get("time") or 0)

rows, cur = [], None
for line in CLS.read_text().splitlines():
    m = re.match(r"## (tests/\S+\.py)", line)
    if m:
        cur = m.group(1)
        continue
    if line.startswith("| `test") and "| finish classification |" in line:
        c = [x.strip() for x in line.split("|")]
        rows.append((cur, c[1].strip("`"), c[2], c[3], c[4], float(c[8])))

print(f"## 1. SEL-188R finish-classification rows ({len(rows)})\n")
print("| file | test | class | + | moves | SEL-186 s | newest JUnit s |")
print("|---|---|---|---|---|---:|---:|")
tot = defaultdict(lambda: [0, 0.0, 0.0])
for f, t, c, plus, mv, s in rows:
    nj = junit.get((f, t))
    print(f"| {f} | `{t}` | {c} | {plus} | {mv} | {s:.2f} | {'' if nj is None else f'{nj:.2f}'} |")
    k = "one-claim" if not plus else "two-claim"
    tot[k][0] += 1
    tot[k][1] += s
    tot[k][2] += nj or 0
print()
for k, (n, s, nj) in tot.items():
    print(f"- {k}: {n} tests, {s:.1f} s (SEL-186), {nj:.1f} s (newest JUnit)")

print("\n## 2. Files naming the finish event (EVENT_FINISHED / dispatch_finished)\n")
pat = re.compile(r"EVENT_FINISHED|[\"']dispatch_finished[\"']")
n = 0
for p in sorted((ROOT / "tests").rglob("test_*.py")):
    ev = sum(1 for line in p.read_text(errors="replace").splitlines() if pat.search(line))
    if ev:
        n += 1
        print(f"- {p.relative_to(ROOT)}: {ev} lines")
print(f"\n{n} files.")
