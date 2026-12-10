"""SEL-215, zero tokens: the gate records of the gates that held the replayed reds — wall, seconds asleep, load,
tests run and failed files — so a red whose seconds dwarf its greens can be read against the machine.

    python docs/evidence/test_ceilings/tools/red_gates.py <primary checkout> <task8> [...]
"""
import json
import sys
from pathlib import Path

store = Path(sys.argv[1]) / ".git" / "seldon" / "events.jsonl"
want = set(sys.argv[2:])
print("| at | task | tier | call site | wall (s) | asleep (s) | tests run | load1 start/end | failed files |")
print("|---|---|---|---|---|---|---|---|---|")
for line in store.open(encoding="utf-8", errors="replace"):
    if '"gate_run"' not in line:
        continue
    e = json.loads(line)
    p = e.get("payload") or {}
    if e.get("event_type") != "gate_run" or e["timestamp"] < "2026-12-01":
        continue
    if (p.get("task_id") or "")[:8] in want and p.get("outcome") != "pass":
        print(f"| {e['timestamp'][:16]} | {(p.get('task_id') or '')[:8]} | {p.get('tier')} | {p.get('call_site')} | "
              f"{p.get('wall_seconds')} | {p.get('asleep_s')} | {p.get('tests_run')} | {p.get('load1_start')}/"
              f"{p.get('load1_end')} | {', '.join(f.replace('tests/', '') for f in p.get('failed_files') or [])} |")
