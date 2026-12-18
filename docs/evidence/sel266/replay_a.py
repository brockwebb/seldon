"""SEL-266 Part A replay: seldon's landed merges of the last 14 days through `gate_plan.new_top_level_entries`.

For each landed `dispatch_finished` (stations.finish_landed) since --since, with `merge.commit` (the tip main took) and
`base` (main at launch): changed = the paths that differ between base and tip (an upper bound of the branch's own
change, since main's interim commits are included), main's root listing at base, the branch's at tip. The rule fires
when `new_top_level_entries` is non-empty. A plan changes only where it fires and the plan was not already full.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone

from seldon.core import gate_plan as GP
from seldon.core.events import read_events
from seldon.core.stations import finish_landed

primary, since, out_path = sys.argv[1], sys.argv[2], sys.argv[3]


def git(*a):
    r = subprocess.run(["git", "-C", primary, *a], capture_output=True, text=True)
    return r.returncode, r.stdout


def top(rev):
    rc, o = git("ls-tree", "--name-only", rev)
    return None if rc else {x for x in o.splitlines() if x}


rows = []
cut = datetime.fromisoformat(since).replace(tzinfo=timezone.utc)
events = read_events(primary)
gate_runs = {e.get("event_id"): e for e in events if e.get("event_type") == "gate_run"}
for e in events:
    p = e.get("payload") or {}
    if e.get("event_type") != "dispatch_finished" or not finish_landed(p):
        continue
    ts = datetime.fromisoformat(str(e["timestamp"]).replace("Z", "+00:00"))
    if ts < cut:
        continue
    tip, base = (p.get("merge") or {}).get("commit"), p.get("base")
    if not tip or not base:
        rows.append({"task": p.get("source_file"), "skipped": "no tip or base"})
        continue
    rc, o = git("diff", "--name-only", "--no-renames", base, tip)
    mt, bt = top(base), top(tip)
    if rc or mt is None or bt is None:
        rows.append({"task": p.get("source_file"), "skipped": "commit not readable"})
        continue
    changed = [x for x in o.splitlines() if x]
    fired = GP.new_top_level_entries(changed, mt, bt)
    ev = (p.get("merge") or {}).get("gate_evidence") or {}
    tier = (ev.get("gate") or {}).get("tier") or ev.get("tier")
    rows.append({"task": p.get("source_file"), "at": e["timestamp"], "tip": tip[:12], "base": base[:12],
                 "changed": len(changed), "fired": fired, "evidence": ev.get("source"), "evidence_tier": tier})
json.dump(rows, open(out_path, "w"), indent=1)
done = [r for r in rows if "skipped" not in r]
fired = [r for r in done if r["fired"]]
print(f"landed={len(rows)} replayed={len(done)} skipped={len(rows) - len(done)} fired={len(fired)}")
for r in fired:
    print(json.dumps(r))
