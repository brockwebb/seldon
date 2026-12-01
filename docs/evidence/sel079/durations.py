"""SEL-079: per-test call durations from runner logs made with `--durations=0`.

usage: python durations.py <out_dir> [<out_dir> ...]
Prints, per test, the number of runs, failures, and the median and max of its `call` phase.
"""
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

DUR = re.compile(r"^([\d.]+)s call\s+(\S+)$")
for out in map(Path, sys.argv[1:]):
    calls = defaultdict(list)
    failed = defaultdict(int)
    runs = 0
    for log in sorted(out.glob("run_*.log")):
        runs += 1
        for ln in log.read_text().splitlines():
            m = DUR.match(ln.strip())
            if m:
                calls[m.group(2).split("::", 1)[1]].append(float(m.group(1)))
            if ln.startswith("FAILED "):
                failed[ln.split()[1].split("::", 1)[1]] += 1
    print(f"== {out} ({runs} runs)")
    for name in sorted(calls, key=lambda n: -statistics.median(calls[n])):
        v = calls[name]
        print(f"{name}: n={len(v)} failed={failed.get(name, 0)} call median {statistics.median(v):.1f} s "
              f"max {max(v):.1f} s")
    for name in sorted(set(failed) - set(calls)):
        print(f"{name}: failed={failed[name]} (no duration line)")
