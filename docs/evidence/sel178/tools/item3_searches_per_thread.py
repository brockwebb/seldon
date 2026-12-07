"""SEL-180 item 3: distinct prior-art searches run from a primary checkout inside each coordinator thread's session
window (the window `seldon handoff` stamps on each factory handoff). Read-only.
Usage: python3 sel180_per_thread.py <factory handoffs dir> <log> [<log> ...]"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

PRIMARY = {"factory", "seldon", "squiddy", "critical-thinking-ai", "hazbrief-mcp", "aacps-ai-policy",
           "ai-readiness-kg", "arnold", "icsp_notebook"}
WIN = re.compile(r"\*\*Session window:\*\* (\S+) → (\S+)")
threads = []
for p in sorted(Path(sys.argv[1]).glob("2026-1*_FCT-*.md")):
    m = WIN.search(p.read_text())
    if m:
        code = re.search(r"_(FCT-\d+)_", p.name).group(1)
        threads.append((code, datetime.fromisoformat(m.group(1)), datetime.fromisoformat(m.group(2))))
runs = set()
for log in sys.argv[2:]:
    for line in open(log):
        d = json.loads(line)
        if d.get("purpose") == "search" and d.get("project") in PRIMARY:
            runs.add((d["ts"][:16], d["project"], d["query"]))
print("thread   window (UTC)                          hours  searches  per-day")
tot_h = tot_n = 0
for code, a, b in threads:
    n = 0
    for ts, _p, _q in runs:
        t = datetime.fromisoformat(ts + ":00+00:00")
        if a <= t <= b:
            n += 1
    h = (b - a).total_seconds() / 3600
    tot_h += h
    tot_n += n
    print(f"{code:7s}  {a:%Y-%m-%d %H:%M} -> {b:%Y-%m-%d %H:%M}  {h:6.1f}  {n:8d}  {n / (h / 24):7.2f}")
print(f"all      {len(threads)} threads                          {tot_h:6.1f}  {tot_n:8d}  {tot_n / (tot_h / 24):7.2f}")
