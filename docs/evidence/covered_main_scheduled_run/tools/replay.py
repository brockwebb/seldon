"""SEL-275 step 6: read squiddy's two false reds (gate_runs 6f4adc6c, 4ce479a0) through the new reading.

    PYTHONPATH=. python docs/evidence/covered_main_scheduled_run/tools/replay.py <squiddy checkout>

Reads squiddy's event store, ledger and git objects only; runs no record command and writes nothing there. The command's
own outcome is the one each record holds, and `appended` is empty because each record says no line was appended.
"""
import json
import sys
from pathlib import Path

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import gate_record as GRec
from seldon.core import gate_record_rule as RR

RUNS = ("6f4adc6c-75c4-4fab-9e4f-dceff3a5a544", "4ce479a0-b8ac-470d-a484-596013b8c24e")


def main(repo: Path) -> int:
    cfg = D.load_dispatch_config(repo)
    gr = cfg[GRec.CONFIG_KEY]
    found = {}
    with (repo / "seldon_events.jsonl").open(encoding="utf-8") as fh:
        for raw in fh:
            if any(r in raw for r in RUNS):
                e = json.loads(raw)
                if e.get("event_id") in RUNS:
                    found[e["event_id"]] = e
    bad = 0
    for rid in RUNS:
        p = found[rid]["payload"]
        rec, head = p["gate_record"], p["commit"]
        assert rec["reason"].startswith("no_line: the command appended no line"), rec["reason"]
        old = RR.scheduled_reading(rec["gate"]["outcome"], [], head)
        new = RR.scheduled_reading(rec["gate"]["outcome"], [], head,
                                   lambda: GRec.coverage(repo, head, gr, W._housekeeping(repo, cfg)))
        cov = new.get("coverage") or {}
        diff = GRec.tree_differences(repo, cov["recorded"], head, gr["tree_paths"]) if cov.get("recorded") else None
        print(json.dumps({"run": rid[:8], "at": found[rid]["timestamp"], "head": head[:12],
                          "recorded_outcome": p["outcome"], "recorded_reading": rec["reading"],
                          "old_reading": [old["outcome"], old["reason"]], "new_reading": [new["outcome"], new["reason"]],
                          "covered_by": (cov.get("recorded") or "")[:12], "differs_in": diff}, indent=1))
        bad += new["outcome"] != "pass"
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))
