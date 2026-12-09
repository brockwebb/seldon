"""SEL-161 step 1: full-gate seconds per consumer (gate_run records, tier full), for the rollout times' basis."""
import statistics
import sys
from pathlib import Path

from seldon.core.events import read_events

for repo in sys.argv[1:]:
    ev = [e for e in read_events(Path(repo)) if e.get("event_type") == "gate_run"]
    full = [e["payload"] for e in ev if (e["payload"].get("tier") == "full")]
    secs = sorted(float(p.get("seconds") or 0) for p in full if p.get("seconds"))
    last = [e["timestamp"] for e in ev][-1:] or ["-"]
    if secs:
        print(f"{Path(repo).name}: gate_run {len(ev)}, full {len(secs)}, median {statistics.median(secs):.0f} s, "
              f"p90 {secs[int(len(secs) * 0.9) - 1]:.0f} s, max {secs[-1]:.0f} s; last {last[0]}")
    else:
        print(f"{Path(repo).name}: gate_run {len(ev)}, no full-tier seconds; last {last[0]}")
