"""SEL-189 step 1 for squiddy: squiddy keeps no gate JUnit and no `gate_run` events; its merge gate is the kit pass
(`python -m squiddy.kitpass record-pass --checkout .`), whose `.gate.log` under logs/dispatch/ prints one line per run
("run 1/1 seed S: rc R, N passed, F failed, E errors, Ts"). This reads those lines: per gate, tests and seconds, with
the median of the seconds. Reads only.

Usage: python squiddy_gate_logs.py <squiddy_dir>
"""
import glob
import json
import os
import re
import statistics
import sys

LINE = re.compile(r"run \d+/\d+ seed \d+: rc (-?\d+), (\d+) passed, (\d+) failed, (\d+) errors, ([\d.]+)s")
STAMP = re.compile(r"^=== (\S+) \| gate record \|")
d = os.path.join(sys.argv[1], "logs", "dispatch")
rows = []
for g in sorted(glob.glob(os.path.join(d, "*.gate.log"))):
    at = None
    for ln in open(g, errors="replace"):
        m = STAMP.match(ln)
        if m:
            at = m.group(1)
        m = LINE.search(ln)
        if m:
            rows.append({"gate_log": os.path.basename(g), "at": at, "rc": int(m.group(1)), "passed": int(m.group(2)),
                         "failed": int(m.group(3)), "errors": int(m.group(4)), "seconds": float(m.group(5))})
rows.sort(key=lambda r: r["at"] or "")
secs = [r["seconds"] for r in rows[-20:]]
print(json.dumps({"gates": len(rows), "last_n": len(secs), "median_s": statistics.median(secs) if secs else None,
                  "min_s": min(secs, default=None), "max_s": max(secs, default=None),
                  "s_per_test_first": rows[0]["seconds"] / rows[0]["passed"] if rows else None,
                  "s_per_test_last": rows[-1]["seconds"] / rows[-1]["passed"] if rows else None,
                  "rows": rows}, indent=1))
