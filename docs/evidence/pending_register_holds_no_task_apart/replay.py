"""SEL-359 step 7: seldon's planner over squiddy's queue as its pass of 2026-12-28T01:30:48Z left it, with and without
the register's pending directory told to it. Reads only.

Usage: python replay.py <factory root> <squiddy root>      (from this checkout's root, so its own planner is imported)

The queue is factory's `docs/evidence/diag049/squiddy_last_pass_2026-12-28T0130Z.json`; each declaration is read from
its task file with the dispatcher's own parser. SQ-287 waits on a dated premise and gives its slot to the next (SEL-137),
so it is out of the queue.
"""
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path.cwd()))
from seldon.core import decisions as DR  # noqa: E402
from seldon.core import dispatch as D  # noqa: E402

factory, squiddy = map(Path, sys.argv[1:3])
snap = json.loads((factory / "docs/evidence/diag049/squiddy_last_pass_2026-12-28T0130Z.json").read_text())
cfg = yaml.safe_load((squiddy / "seldon.yaml").read_text())
slots, res = cfg["dispatch"]["max_parallel"], cfg["dispatch"].get("resources") or {}
RUNNING = "cc_tasks/2026-12-27_SQ-297_filing_2e2d4615_is_answered_squiddys_library_graph_gets_a_name_for_what_it_holds.md"


def row(rel):
    raw = D.parse_concurrency_headers((squiddy / rel).read_text(encoding="utf-8"))
    conc = D.parse_concurrency(raw["Exclusive"], raw["Touches"], res)
    assert not conc["error"], (rel, conc["error"])
    return {"task_id": Path(rel).name.split("_")[1], "concurrency": conc}


running = [row(RUNNING)]
queue = [r for r in (row(d["source_file"]) for d in snap["deferred"]) if r["task_id"] != "SQ-287"]
print("planner:", Path(D.__file__).relative_to(Path.cwd()), "| slots:", slots, "| pending:", DR.pending_dir(cfg))
for title, n, pending in (("before", slots, None), ("after", slots, DR.pending_dir(cfg)),
                          ("one lane, before", 1, None), ("one lane, after", 1, DR.pending_dir(cfg))):
    plan = D.plan_launches(queue, running, n, res, register_pending=pending)
    print(f"\n{title}: launches {plan['launch'] or 'nothing'} beside SQ-297")
    for tid, why in plan["deferred"].items():
        print(f"  {tid} waits ({why['reason']}) on {', '.join(why['with'])}: {'; '.join(why['overlap'])[:110]}")
