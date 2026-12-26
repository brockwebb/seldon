"""SEL-325's replay, over squiddy's own record. Args: a scratch directory for the clone. Reads squiddy, writes nothing
there. 1: the ledger line of each red scheduled run through `gate_record.failed_files`, in the tree it judged. 2: the
merge gates that met the red main 4a0bc12b, planned again on their own commits, with the closure as it was recorded and
with the names the reader gives."""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec

squiddy = Path(os.environ["SELDON_PRIMARY_CHECKOUT"]).parent / "squiddy"
clone = Path(sys.argv[1]) / "squiddy"


def git(cwd, *a):
    r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
    assert r.returncode == 0, (a, r.stderr[-400:])
    return r.stdout.strip()


if not clone.exists():
    git(squiddy, "clone", "-q", "-s", "--no-checkout", str(squiddy), str(clone))
events = [json.loads(x) for x in (squiddy / "seldon_events.jsonl").read_text().splitlines() if x.strip()]
block = yaml.safe_load((squiddy / "seldon.yaml").read_text())["dispatch"]
undeclared = GRec.parse({k: v for k, v in block["gate_record"].items() if k != "failed_field"})
declared = GRec.parse({**undeclared, "failed_field": "payload.failing"})
ledger = (squiddy / undeclared["ledger"]).read_text()

print("## red scheduled runs")
named = {}
for e in events:
    p = e.get("payload") or {}
    if e.get("event_type") != GP.EVENT_GATE_RUN or p.get("call_site") != "scheduled" or p["outcome"] == "pass":
        continue
    git(clone, "checkout", "-q", "-f", p["commit"])
    (clone / undeclared["ledger"]).write_text(ledger)
    line = (p.get("gate_record") or {}).get("line")
    commit = line[0] if line else None
    got = named[e["event_id"]] = GRec.failed_files(clone, declared, commit)
    print(json.dumps({"gate_run": e["event_id"][:8], "at": e["timestamp"], "commit": p["commit"][:12],
                      "recorded": p["failed_files"], "record_reason": p["gate_record"]["reading"],
                      "undeclared": GRec.failed_files(clone, undeclared, commit), "declared": got}, indent=1))

print("## merge gates that met 4a0bc12b")
gcfg = GP.load_gate_config(copy.deepcopy(block["gate"]), None, record_full=True)
for i, e in enumerate(events):
    p = e.get("payload") or {}
    red = (p.get("main_red") or {}).get("event_id") or ""
    if e.get("event_type") != GP.EVENT_GATE_RUN or p.get("call_site") != "merge_gate" or not red.startswith("4a0bc12b"):
        continue
    if subprocess.run(["git", "-C", str(clone), "cat-file", "-e", p["commit"]], capture_output=True).returncode:
        print(json.dumps({"gate_run": e["event_id"][:8], "commit": p["commit"][:12], "skipped": "commit is gone"}))
        continue
    git(clone, "checkout", "-q", "-f", p["commit"])
    closure = next(x for x in events if x.get("event_id") == red)
    after = copy.deepcopy(closure)
    after["payload"]["failed_files"] = named[red]["files"]
    row = {"gate_run": e["event_id"][:8], "commit": p["commit"][:12], "recorded_applied": p["main_red"]["applied"]}
    for name, c in (("before", closure), ("after", after)):
        plan = GP.plan(clone, gcfg, base=p["base"], gate_command=None, events=events[:i], branch=p["branch"], closure=c,
                       primary=squiddy)
        row[name] = {"applied": plan["main_red"]["applied"], "main_red_files": plan["always"].get("main_red"),
                     "tests": len(plan["tests"]), "owed": plan["owed"],
                     "runs_the_red_file": all(f in plan["tests"] for f in named[red]["files"])}
    print(json.dumps(row, indent=1))
