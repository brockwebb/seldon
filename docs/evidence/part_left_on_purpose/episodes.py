"""SEL-386 Part A: every `parts_not_in_merge` finish and what the task's store says came after it. Reads only.

    PYTHONPATH=. python docs/evidence/part_left_on_purpose/episodes.py <since> <repo> [<repo> ...]
"""
import json
import sys
from pathlib import Path

from seldon.core.events import store_path

since = sys.argv[1]
for repo in map(Path, sys.argv[2:]):
    try:
        path = store_path(repo)
        lines = [(n, x) for n, x in enumerate(path.open(encoding="utf-8", errors="replace"), 1)]
    except Exception as exc:                                    # noqa: BLE001 - said, and the others are still read
        print(f"{repo.name}: NOT READ ({type(exc).__name__}: {exc})")
        continue
    hits = []
    for n, x in lines:
        if '"dispatch_finished"' in x and "parts_not_in_merge" in x:
            e = json.loads(x)
            if e["payload"].get("outcome") == "parts_not_in_merge" and e["timestamp"] >= since:
                hits.append((n, e))
    print(f"{repo.name}: {len(lines)} lines, last {json.loads(lines[-1][1]).get('timestamp')}, {len(hits)} finishes")
    for n, e in hits:
        p = e["payload"]
        tid = p["task_id"]
        print(f"  == line {n} {e['event_id'][:8]} {e['timestamp'][:19]} {tid[:8]} {p.get('source_file')}")
        print(f"     parts {json.dumps(p.get('parts'))}")
        for m, x in lines[n:]:
            if tid not in x:
                continue
            f = json.loads(x)
            q = f.get("payload") or {}
            kind = f["event_type"]
            if kind in ("artifact_state_changed", "dispatch_launched", "dispatch_finished", "dispatch_redrive",
                        "link_created", "part_complete") or "redrive" in kind:
                brief = {k: str(q[k])[:160] for k in ("artifact_id", "from_state", "to_state", "outcome", "from_id",
                         "to_id", "rel_type", "part", "reason") if q.get(k)}
                print(f"     {m} {f['timestamp'][:19]} {f.get('actor')} {kind} {json.dumps(brief)}")
