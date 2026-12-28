"""Sessions whose supervisor died: what the event stores say was done to the session it left (read only)."""
import collections, os
from seldon.core.events import read_events
from scan import REPOS, ROOT, SINCE
n, rows = collections.Counter(), []
for repo in REPOS:
    names = {}
    for e in read_events(os.path.join(ROOT, repo)):
        p = e.get("payload") or {}
        if e["event_type"] == "artifact_created":
            names[p.get("artifact_id")] = ((p.get("properties") or {}).get("name") or "")[:60]
        if e["event_type"] == "dispatch_finished" and e["timestamp"] >= SINCE:
            n["finishes"] += 1
            v = p.get("orphaned_session_terminated")
            if "orphaned_session_terminated" in p:
                rows.append((repo, e["timestamp"][:19], str(p.get("task_id"))[:8], names.get(p.get("task_id"), ""),
                             p.get("hard_stopped") or p.get("outcome") or p.get("reason"), "terminated=" + str(v)))
print(dict(n), "| finishes that say what became of a lost supervisor's session:", len(rows),
      dict(collections.Counter(r[-1] for r in rows)))
for r in rows:
    print("  ", *r)
