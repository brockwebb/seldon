"""SEL-144: the part of each passing merge-round kit pass outside its runs' progress lines (an upper bound on its
silent setup and teardown spans): gate_recorded seconds minus the runs' own durations from the gate log."""
import os
import re
from pathlib import Path
from seldon.core.events import read_events

sq = Path(os.path.expanduser("~/" + "Git" + "Hub/squiddy"))
DONE = re.compile(r"run \d+/\d+ seed \d+: rc \d+, .* ([\d.]+)s$", re.M)
rows = []
for e in read_events(sq):
    if e.get("event_type") != "gate_recorded" or e["payload"].get("outcome") != "pass":
        continue
    g = e["payload"].get("gate") or {}
    lp = g.get("log_path")
    rows.append((e.get("timestamp"), g.get("seconds"), lp, e["payload"].get("task_id", "")[:8]))
for ts, secs, lp, tid in rows:
    runs = None
    if lp:
        p = Path(lp) if Path(lp).is_absolute() else sq / lp
        if p.is_file():
            runs = sum(float(m.group(1)) for m in DONE.finditer(p.read_text(errors="replace")))
    print(ts, tid, "gate_s", secs, "runs_s", runs, "outside", None if runs is None or secs is None
          else round(secs - runs, 1), "log", (lp or "")[-50:])

from datetime import timedelta
from seldon.core.timestamps import parse_ts
sections = []
for p in sorted((sq / "logs" / "dispatch").glob("*.gate.log")):
    for sec in re.split(r"(?m)^=== ", p.read_text(errors="replace"))[1:]:
        start = parse_ts(sec.split(" | ", 1)[0])
        runs = sum(float(m.group(1)) for m in DONE.finditer(sec))
        sections.append((start, runs, "\nEXIT=0" in sec, p.name[:40]))
print("--- matched by start time")
for ts, secs, _lp, tid in rows:
    end = parse_ts(ts)
    start = end - timedelta(seconds=secs)
    hit = [s for s in sections if s[0] and abs((s[0] - start).total_seconds()) < 300]
    for s in hit:
        print(tid, "gate_s", secs, "runs_s", s[1], "outside_s", round(secs - s[1], 1), s[3])
