"""SEL-263: for each regate_red merge block in the window, the gate and evidence_gate fields and the failed tests of
the gate_run it names."""
import json, sys
from datetime import datetime

def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))

store, lo, hi = sys.argv[1], ts(sys.argv[2]), ts(sys.argv[3])
evs = [json.loads(l) for l in open(store) if l.strip()]
by_id = {e.get("event_id"): e for e in evs}
for e in evs:
    p = e.get("payload") or {}
    if e.get("event_type") != "dispatch_finished" or p.get("outcome") != "merge_blocked":
        continue
    if not (lo <= ts(e["timestamp"]) <= hi):
        continue
    m = p.get("merge") or {}
    if m.get("reason") != "regate_red":
        continue
    print("==", e["timestamp"], p["task_id"][:8], p["source_file"][9:60])
    for k in ("gate", "evidence_gate"):
        g = m.get(k)
        s = json.dumps(g)
        print(f"  {k}: {s[:700]}")
        gid = g.get("event_id") if isinstance(g, dict) else None
        if gid and gid in by_id:
            gp = by_id[gid].get("payload") or {}
            print(f"    -> gate_run {gid[:8]} keys={sorted(gp)[:40]}")
            for key in ("failed", "failed_tests", "failures", "verdict", "outcome", "call_site", "scope", "red_files"):
                if key in gp:
                    print(f"       {key}: {str(gp[key])[:400]}")
