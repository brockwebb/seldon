"""SEL-293 Part A step 1: what a bounded merge gate would have run, for every whole-suite merge gate since 2026-12-12.

    python docs/evidence/bounded_gate/tools/predict.py <repo> <shard> <shards> <scratch>

Run before any planner code changed, with the planner of main at 75661e36. It plans each gate at its own commit with the
causes that force a whole run set aside (as FCT-38's replay.py does), then applies ADDENDUM 51's order to the result:
changed test files and recent failures whatever they cost; then must_run files, files outside the table, files not run
within We, the selected files, and, where a cause names no tests, every other test file, each while the total stays
within the budget. Read only: it works in shared clones under <scratch>. `<scratch>/<repo>_events.json` holds the
repository's gate_run and dispatch_finished events. No test is run.
"""
import collections
import copy
import hashlib
import json
import random
import statistics
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import yaml

import seldon.core.gate_budget as GB
import seldon.core.gate_plan as GP
import seldon.core.gate_reach as GR

GITHUB = Path("/Users/brock/GitHub")
SINCE = "2026-12-12"
BUDGETS = (250, 1000)
WF, WE = 86400, 172800
repo, shard, shards, scratch = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])

_load = GR.load
seen = {}


def load(tree, cmap, fork):
    table, why = _load(tree, cmap, fork)
    seen["why"], seen["table"] = why, table
    return table, []


GR.load = load
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
events = json.loads((scratch / f"{repo}_events.json").read_text())
gates = [e for e in events if e["event_type"] == "gate_run" and e["payload"].get("tier") == "full"
         and e["payload"].get("call_site") in ("merge_gate", "regate") and e["timestamp"] > SINCE]
clone = scratch / f"{repo}_{shard}"
if not clone.is_dir():
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(GITHUB / repo), str(clone)], check=True)


def order_costs(before):
    """Seconds per test file of the newest whole run before the gate that recorded its tests."""
    for e in reversed(before):
        q = e["payload"]
        if e["event_type"] != "gate_run" or q.get("tier") != "full" or q.get("outcome") == "timeout":
            continue
        got = collections.Counter()
        for pr in (q.get("per_test") or {}).get("processes") or []:
            f = GITHUB / repo / ((pr.get("order") or {}).get("path") or "-")
            for ln in f.read_text().splitlines() if f.is_file() else ():
                row = json.loads(ln)
                got[row["nodeid"].split("::")[0]] += row["duration"]
        if got:
            return dict(got)
    return {}


out = (scratch / f"{repo}_{shard}.predict.jsonl").open("w")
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
    block = copy.deepcopy(d.get("gate") or {"slices": [{"name": "none", "paths": ["__none__"], "tests": "none"}],
                                            "test_command": "x {tests}"})
    must = ((block.pop("budget", None) or {}) if isinstance(block.get("budget"), dict) else {}).get("must_run") or {}
    if isinstance(block.get("coverage_map"), dict):
        block["coverage_map"]["forced"] = ["__none__"]
    block["full_paths"] = ["__none__"]
    seen.clear()
    now = ts(P["started_at"] or e["timestamp"])
    before = [x for x in events if ts(x["timestamp"]) < now]
    try:
        p = GP.plan(clone, GP.load_gate_config(block, "x"), base=P["base"], gate_command="x", events=before,
                    branch=P.get("branch"), now=now)
    except Exception as exc:  # noqa: BLE001 -- printed: a gate the old planner cannot replay is counted as missing
        print("plan", P["commit"][:8], type(exc).__name__, str(exc)[:160])
        continue
    table = seen.get("table")
    files = [f for f in GP._files(clone) if GP._any(f, GP.DEFAULTS["test_globs"])]
    costs = {**order_costs(before), **(table.seconds if table else {})}
    mean = statistics.mean(costs.values()) if costs else 5.0
    cost = lambda f: costs.get(f, mean)
    # The causes that name no tests: the whole suite is the candidate set. A stale table still names its tests.
    blind = [x for x in P["reasons"] if not x.startswith(("requested", "coverage_map_stale", "main_red"))]
    if table is None or any(x.startswith("main_red") for x in P["reasons"]):
        blind.append("no table, or a red main that named no file")
    h, A = GB.history(before), p["always"]
    first = set(A["changed_tests"]) | set(A["last_failed"]) | set(A.get("deleted_tests") or [])
    pool = set(files) if blind else set(p["tests"])
    first |= {f for f in pool if f in h["failed"] and (now - h["failed"][f]).total_seconds() <= WF}
    first &= set(files)
    late = lambda f: (lambda t: t is None or (now - t).total_seconds() > WE)(GB._last_ran(h, f))
    ranks = [set(GB._must_run(p["tests"], p["changed"], must)), set(A.get("not_in_table") or []),
             {f for f in pool if late(f)}, set(p["tests"]), pool]
    row = {"event_id": e["event_id"], "at": e["timestamp"][:16], "site": P["call_site"], "outcome": P["outcome"],
           "failed": P.get("failed_files") or [], "secs": P["seconds"], "why": P["reasons"][:4], "blind": bool(blind),
           "files": len(files), "table": table is not None, "selected": len(p["tests"]), "first_s": round(sum(map(cost, first)), 1)}
    ratio = GB._wall_per_test_second(before, table.seconds) if table else None
    row["ratio"] = ratio or (P["seconds"] / sum(costs.values()) if costs else None)
    for B in BUDGETS:
        plan, used = set(first), sum(map(cost, first))
        for rank in ranks:
            xs = sorted(rank - plan)
            random.Random(int(hashlib.sha256(str(p["change_set"]).encode()).hexdigest()[:16], 16)).shuffle(xs)
            for f in xs:
                if used + cost(f) <= B:
                    plan.add(f)
                    used += cost(f)
        row[f"b{B}"] = {"planned_s": round(used, 1), "files": len(plan), "wall": round(used * row["ratio"], 1) if row["ratio"] else None,
                        "caught": [f for f in row["failed"] if f in plan]}
    out.write(json.dumps(row) + "\n")
    out.flush()
print(repo, shard, "done")
