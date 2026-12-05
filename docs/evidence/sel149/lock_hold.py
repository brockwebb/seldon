"""SEL-149 Part A: how long a filing holds the filing lock, read from a project's event store.

The lock is held from before the write until registration returns (core/filing.py file_task). The store records two
points inside that span: `artifact_created` (just after the registration's commit) and `filing_look_listed` (the
library look, the last slow step before the registration commits its event lines). Their gap is a LOWER BOUND on the
hold. It also lists every task registration whose `source_commit` is null (registration did not commit the file).

Usage: python docs/evidence/sel149/lock_hold.py <path to seldon_events.jsonl> [since ISO date]
"""
import json
import statistics
import sys
from datetime import datetime


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


store, since = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "2026-12-04")
created, looked = {}, {}
for line in open(store, encoding="utf-8"):
    if '"artifact_created"' not in line and '"filing_look_listed"' not in line:
        continue
    e = json.loads(line)
    if e["timestamp"] < since:
        continue
    p = e["payload"]
    if e["event_type"] == "artifact_created" and p.get("artifact_type") == "ResearchTask":
        created[p["artifact_id"]] = (e["timestamp"], e["actor"], p["properties"].get("source_commit", "absent"))
    elif e["event_type"] == "filing_look_listed":
        looked[p["task_id"]] = (e["timestamp"], p.get("seconds"), p.get("timed_out"))
gaps, looks, null_commits = [], [], []
for tid, (c_ts, actor, sc) in created.items():
    if sc is None:
        null_commits.append((c_ts, tid[:8], actor))
    if tid in looked:
        gaps.append((ts(looked[tid][0]) - ts(c_ts)).total_seconds())
        if looked[tid][1] is not None:
            looks.append(float(looked[tid][1]))
print(f"store {store}, since {since}")
print(f"tasks registered: {len(created)}; with a library look: {len(gaps)}")
if gaps:
    q = statistics.quantiles(gaps, n=10) if len(gaps) > 1 else gaps
    print(f"artifact_created -> filing_look_listed (s, lower bound on lock hold after the commit): "
          f"median {statistics.median(gaps):.1f}, p90 {q[-1]:.1f}, max {max(gaps):.1f}")
if looks:
    print(f"library look seconds: median {statistics.median(looks):.1f}, max {max(looks):.1f}, "
          f"timed out {sum(1 for t in looked.values() if t[2])}")
print(f"registrations with source_commit null (a tracked or staged file, or a failed commit): {len(null_commits)}")
for row in null_commits:
    print("  ", *row)
