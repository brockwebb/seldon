"""SEL-400: count each past handoff window's tasks as the AD-030-R9 reading did before and does now. Read only.

Usage: PYTHONPATH=. python docs/evidence/sel400/replay.py <project root> <code actor>... --last YYYY-MM-DD [--days N]
Windows are the ones `previous_session_window` derives, one per handoff; the events and task files are the project's own.
"""
import argparse
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from seldon.core.events import read_events
from seldon.core.handoff import actor_is_gated, gated_task_ids, handoff_boundary, handoff_files
from seldon.core.timestamps import parse_ts

ap = argparse.ArgumentParser()
ap.add_argument("root", type=Path)
ap.add_argument("actors", nargs="+")
ap.add_argument("--days", type=int, default=14)
ap.add_argument("--last", required=True, help="date of the newest handoff to read")
a = ap.parse_args()

last = date.fromisoformat(a.last)
created = [(parse_ts(e["timestamp"]), e) for e in read_events(a.root)
           if e.get("event_type") == "artifact_created" and e["payload"].get("artifact_type") == "ResearchTask"]
files = handoff_files(a.root)
for newer, older in zip(files, files[1:]):
    day = date.fromisoformat(newer.name[:10])
    if not last - timedelta(days=a.days) <= day <= last:
        continue
    start, end = handoff_boundary(older), handoff_boundary(newer)
    if start >= end:  # previous_session_window's fallback
        start = end - timedelta(hours=12)
    events = [e for when, e in created if start <= when < end]
    before = [e for e in events if actor_is_gated(e.get("actor"))]
    now = set(gated_task_ids(a.root, events, frozenset(a.actors)))
    dropped = [e for e in before if e["payload"]["artifact_id"] not in now]
    print(json.dumps({"handoff": newer.name[:17], "start": start.isoformat()[:16], "end": end.isoformat()[:16],
                      "before": len(before), "after": len(now),
                      "before_by_actor": Counter(e["actor"] for e in before),
                      "dropped_not_by_code": [[e["payload"]["artifact_id"][:8], e["actor"], e["payload"]["properties"].get("source_file")]
                                              for e in dropped if e["actor"] not in a.actors],
                      "kept": [[e["payload"]["artifact_id"][:8], e["actor"], e["payload"]["properties"].get("source_file")]
                               for e in before if e["payload"]["artifact_id"] in now]}))
