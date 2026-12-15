"""SEL-260, filing 17c131ea section 3: `gate_plan.plan` on SEL-236's and SEL-246's recorded change sets, with and
without SEL-260's `must_run`.

For each budgeted stop gate (event-store lines 24774 and 25151) it rebuilds the gate's own tree: a shared clone of the
primary in a scratch directory, the recorded branch name at the recorded `commit`, and `main` at the recorded `fork`,
so the planner computes the same change set from the same commits. The gate configuration is that tree's own
`seldon.yaml` `dispatch.gate` block, with its `budget` replaced by the budget block of the checkout this script runs from
(once without `must_run`, once with it). The history is the event store before the gate's line, and `now` is the gate's
own time, so R57's windows read what they read then. Prints one block per gate and exits 1 if a measure fails.

Run from the worktree root, with that worktree's code on the path:
    PYTHONPATH=. python docs/evidence/first_red_scheduled_run_under_the_budget/replay.py <events.jsonl> <primary checkout>
Writes only under a fresh temporary directory, removed at the end.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

from seldon.core import gate_plan as GP

#: (event-store line, the file the plan must hold). The first two are the filing's measure (SEL-236, SEL-246); the third
#: is SEL-255's stop gate of 2026-12-15, which left the transcript out while its change added a sentence to the launch
#: prompt the fixture records: the same escape, a day after the filing (found by this session, which met main red).
GATES = ((24774, "tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py"),
         (25151, "tests/test_dispatch_serial_transcript.py"),
         (25625, "tests/test_dispatch_serial_transcript.py"))


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {cwd}: {r.stderr.strip()}")
    return r.stdout.strip()


def main(store: Path, primary: Path) -> int:
    lines = store.read_text(encoding="utf-8").splitlines()
    here = yaml.safe_load(Path("seldon.yaml").read_text(encoding="utf-8"))["dispatch"]["gate"]["budget"]
    without = {k: v for k, v in here.items() if k != "must_run"}
    ok = True
    scratch = Path(tempfile.mkdtemp(prefix="sel260_replay_"))
    try:
        for line, measure in GATES:
            ev = json.loads(lines[line - 1])
            p = ev["payload"]
            at = datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00"))
            events = [json.loads(x) for x in lines[:line - 1] if x.strip()]
            tree = scratch / f"line{line}"
            git(scratch, "clone", "-q", "--shared", "--no-checkout", str(primary), str(tree))
            git(tree, "checkout", "-q", "-B", p["branch"], p["commit"])
            git(tree, "branch", "-f", "main", p["fork"])
            doc = yaml.safe_load((tree / "seldon.yaml").read_text(encoding="utf-8"))
            print(f"== line {line}  {ev['timestamp']}  task {p['task_id']}  branch {p['branch']}")
            print(f"   recorded: change_set {p['change_set']}  planned {p['budget']['planned_files']} of "
                  f"{p['budget']['selected_files']}  {measure} left out: {measure in p['budget']['left_out']}")
            for label, b in (("without must_run", without), ("with must_run", here)):
                block = copy.deepcopy(doc["dispatch"]["gate"])
                block["budget"] = b
                gcfg = GP.load_gate_config(block, doc["dispatch"].get("gate_command"))
                got = GP.plan(tree, gcfg, base="main", gate_command=doc["dispatch"].get("gate_command"),
                              events=events, branch=p["branch"], now=at)
                gb = got.get("budget") or {}
                holds = measure in got["tests"]
                print(f"   {label:17s}: change_set {got['change_set']} (same: {got['change_set'] == p['change_set']})"
                      f"  tier {got['tier']}  planned {gb.get('planned_files')} of {gb.get('selected_files')}"
                      f"  always_s {gb.get('always_s')}  planned_s {gb.get('planned_s')}")
                print(f"   {'':17s}  {measure} planned: {holds}  why: {(gb.get('always') or {}).get(measure)}")
                if label == "with must_run":
                    ok = ok and holds and got["change_set"] == p["change_set"]
    finally:
        shutil.rmtree(scratch)
    print("MEASURE", "HOLDS" if ok else "FAILS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]), Path(sys.argv[2])))
