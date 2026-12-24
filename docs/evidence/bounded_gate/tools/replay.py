"""SEL-293 Part C step 4: the new planner, over every whole-suite merge gate since 2026-12-12.

    PYTHONPATH=. python docs/evidence/bounded_gate/tools/replay.py <repo> <shard> <shards> <scratch>

Unlike predict.py, nothing is set aside: each gate is planned at its own commit by `gate_plan.load_gate_config` and
`gate_plan.plan` of this branch, on that commit's own `dispatch` block and the events recorded before the gate. Read
only, in shared clones under <scratch>; no test is run. `<scratch>/<repo>_events.json` holds the repository's gate_run
and dispatch_finished events. `table.py <scratch> replay` summarises the rows.
"""
import json
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

import seldon.core.gate_budget as GB
import seldon.core.gate_plan as GP

GITHUB = Path("/Users/brock/GitHub")
SINCE = "2026-12-12"
repo, shard, shards, scratch = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
events = json.loads((scratch / f"{repo}_events.json").read_text())
gates = [e for e in events if e["event_type"] == "gate_run" and e["payload"].get("tier") == "full"
         and e["payload"].get("call_site") in ("merge_gate", "regate") and e["timestamp"] > SINCE]
clone = scratch / f"{repo}_{shard}"
if not clone.is_dir():
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(GITHUB / repo), str(clone)], check=True)

out = (scratch / f"{repo}_{shard}.replay.jsonl").open("w")
for n, e in enumerate(gates):
    if n % shards != shard:
        continue
    P = e["payload"]
    r = subprocess.run(["git", "-C", str(clone), "checkout", "-q", "--force", "--detach", P["commit"]],
                       capture_output=True, text=True)
    if r.returncode:
        print("checkout", P["commit"][:8], r.stderr[:100])
        continue
    subprocess.run(["git", "-C", str(clone), "clean", "-fdq"], capture_output=True)
    d = yaml.safe_load((clone / "seldon.yaml").read_text())["dispatch"]
    now = ts(P["started_at"] or e["timestamp"])
    before = [x for x in events if ts(x["timestamp"]) < now]
    record = d.get("gate_record")          # squiddy: its pass record is its full tier (SEL-266)
    cfg = GP.load_gate_config(d.get("gate"), d.get("gate_command"),
                              record_full=isinstance(record, dict) and record.get("at") == "scheduled")
    p = GP.plan(clone, cfg, base=P["base"], gate_command=d.get("gate_command"), events=before, branch=P.get("branch"),
                now=now, primary=GITHUB / repo)
    b = p.get("budget") or {}
    costs = GB.whole_run_costs(before, GITHUB / repo)
    # Wall over test seconds: as the budget block states it, else this gate's own seconds over its suite's.
    wall = b.get("predicted_wall_s")
    if wall is None and costs and b.get("planned_s") is not None:
        wall = round(b["planned_s"] * P["seconds"] / sum(costs.values()), 1)
    failed = P.get("failed_files") or []
    out.write(json.dumps({
        "event_id": e["event_id"], "at": e["timestamp"][:16], "site": P["call_site"], "outcome": P["outcome"],
        "failed": failed, "secs": P["seconds"], "tier": p["tier"], "reason": p["reason"], "owed": p["owed"],
        f"b{cfg['budget']['seconds']}": {"planned_s": b.get("planned_s"), "files": len(p["tests"]), "wall": wall,
                                         "caught": [f for f in failed if f in p["tests"]]}}) + "\n")
    out.flush()
print(repo, shard, "done")
