"""SEL-144: the gaps between a passing kit pass's progress lines, from squiddy's merge-round gate logs (read only).

Each `run i/n seed S: ... Ns elapsed` line carries the run's own elapsed seconds, so the gap between consecutive
lines of one run is the difference of their elapsed values. Only sections ending `EXIT=0` (a passing pass) count.
"""
import json
import os
import re
from pathlib import Path

sq = Path(os.path.expanduser("~/" + "Git" + "Hub/squiddy"))
logs = sorted((sq / "logs" / "dispatch").glob("*.gate.log"))
ELAPSED = re.compile(r"run (\d+)/\d+ seed (\d+): .*?(\d+)s elapsed")
DONE = re.compile(r"run (\d+)/\d+ seed (\d+): rc (\d+), .* ([\d.]+)s$")
all_gaps, per = [], []
for p in logs:
    text = p.read_text(errors="replace")
    for section in re.split(r"(?m)^=== ", text)[1:]:
        if "\nEXIT=0" not in section:
            continue
        prev = {}
        gaps = []
        for ln in section.splitlines():
            m = ELAPSED.search(ln)
            d = DONE.search(ln)
            if m:
                key, t = (m.group(1), m.group(2)), int(m.group(3))
                gaps.append(t - prev.get(key, 0))
                prev[key] = t
            elif d:
                key, t = (d.group(1), d.group(2)), float(d.group(4))
                gaps.append(t - prev.get(key, 0))
                prev[key] = t
        if gaps:
            per.append({"log": p.name[:60], "lines": len(gaps), "max_gap_s": max(gaps)})
            all_gaps += gaps
print(json.dumps(per, indent=1))
all_gaps.sort()
print("passing sections:", len(per), "gaps:", len(all_gaps), "max:", all_gaps[-1] if all_gaps else None,
      "top10:", all_gaps[-10:])
