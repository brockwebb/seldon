"""SEL-242 Part A step 3: per-file and per-test call seconds from run_alone.sh's JUnit files (three runs a file),
with each run's sum and the mean; and, for named tests, the mean alone seconds (the release rule-seam candidate).

Usage: python alone_means.py <base_runs dir> [stem::test ...]
"""
import collections
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

d = Path(sys.argv[1])
named = sys.argv[2:]
per_test = collections.defaultdict(list)          # (stem, test) -> [seconds per run]
per_run = collections.defaultdict(dict)           # stem -> {label: sum}
for j in sorted(d.glob("*.junit.xml")):
    stem, label = j.name.split(".")[0], j.name.split(".")[1]
    total = 0.0
    for tc in ET.parse(j).getroot().iter("testcase"):
        t = float(tc.get("time") or 0)
        per_test[(stem, tc.get("name"))].append(t)
        total += t
    per_run[stem][label] = total
print("| File | Runs (s, JUnit test-seconds) | Mean |\n|---|---|---|")
for stem, runs in sorted(per_run.items(), key=lambda kv: -statistics.mean(kv[1].values())):
    print(f"| {stem} | {', '.join(f'{runs[k]:.2f}' for k in sorted(runs))} | {statistics.mean(runs.values()):.2f} |")
if named:
    print("\n| Test | Mean alone s (3 runs) |\n|---|---|")
    tot = 0.0
    for n in named:
        stem, test = n.split("::")
        v = per_test.get((stem, test))
        if not v:
            print(f"| {n} | NOT FOUND |")
            continue
        tot += statistics.mean(v)
        print(f"| {test} | {statistics.mean(v):.2f} |")
    print(f"| **sum** | **{tot:.2f}** |")
