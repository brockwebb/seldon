"""How often a merge in seldon's own store named an older gate than its newest re-gate, and how often exit 5 passed."""
import os
import pathlib

from seldon.core.events import read_events

p = pathlib.Path(os.environ["SELDON_PRIMARY_CHECKOUT"])
merged = many = older = nothing = runs = 0
newest = {}
for e in read_events(p):
    q = e.get("payload") or {}
    if e["event_type"] == "gate_run":
        runs += 1
        nothing += any(s.get("none_collected") for s in q.get("steps") or [])
        if q.get("call_site") in ("regate", "merge_gate"):
            newest[q.get("task_id")] = (e["event_id"], q["call_site"])
    if e["event_type"] == "dispatch_finished" and q.get("outcome") == "merged":
        merged += 1
        m = q.get("merge") or {}
        if (m.get("attempts") or 1) > 1:
            many += 1
            last = newest.get(q["task_id"])
            named = ((m.get("gate_evidence") or {}).get("gate") or {}).get("gate_run")
            older += bool(last and last[1] == "regate" and named != last[0])
print(f"merged {merged}, of more than one attempt {many}, of those naming an older gate than the newest re-gate {older}; "
      f"gate runs {runs}, with none_collected {nothing}")
