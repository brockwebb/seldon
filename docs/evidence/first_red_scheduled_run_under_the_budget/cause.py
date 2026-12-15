"""SEL-260 step 1: for the two budgeted gates (lines 24774, 25151) read, from the gate_run events before each, when
each of the two files last failed and last ran, and set that beside the windows the gate used."""
import json, sys
from datetime import datetime
from pathlib import Path

store = Path(sys.argv[1])
FILES = ["tests/test_dispatch_serial_transcript.py", "tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py"]
lines = store.read_text().splitlines()


def ts(e):
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))


for gl in (24774, 25151):
    g = json.loads(lines[gl - 1])
    at = ts(g)
    b = g["payload"]["budget"]
    print(f"== gate line {gl} {g['timestamp']} task {g['payload'].get('task_id')} change_set {g['payload'].get('change_set')}"
          f" Wf {b['failure_window_s']} We {b['execution_window_s']}")
    for f in FILES:
        fails, runs = [], []
        for n, raw in enumerate(lines[:gl - 1], 1):
            if '"gate_run"' not in raw:
                continue
            e = json.loads(raw)
            if e.get("event_type") != "gate_run":
                continue
            q = e.get("payload") or {}
            if f in (q.get("failed_files") or []):
                fails.append((n, e["timestamp"], q.get("call_site"), q.get("tier"), q.get("task_id")))
            if q.get("tier") == "full" or f in (q.get("tests") or []):
                runs.append((n, e["timestamp"], q.get("call_site"), q.get("tier")))
        lf = fails[-1] if fails else None
        lr = runs[-1] if runs else None
        age = lambda x: round((at - datetime.fromisoformat(x[1].replace("Z", "+00:00"))).total_seconds() / 3600, 1)
        print(f"  {f}")
        print(f"    failures on record before the gate: {len(fails)}; newest {lf} age {age(lf) if lf else None} h"
              f" (Wf = {b['failure_window_s']/3600} h)")
        print(f"    failures since 2026-12-06: {[x[:2] for x in fails if x[1] >= '2026-12-06']}")
        print(f"    newest run {lr} age {age(lr) if lr else None} h (We = {b['execution_window_s']/3600} h)")
        print(f"    in left_out: {f in b['left_out']}; in always: {f in b['always']}")
