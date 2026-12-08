"""SEL-181 ADDENDUM 01 item 1: the reds main's scheduled run caught over the same window as SEL-179's `sensors.py`.

Read-only, zero tokens. Read beside `sensors.py` sensor (b) at the ten-launch reading, not instead of it.

SEL-179's red-gate baseline (8 of 44, 18.2%) was measured on merge gates that ran every selected test. Since SEL-186 a
merge gate runs up to `dispatch.gate.budget.seconds` (1,000 unit-seconds); a break it left out shows up on main's
scheduled whole-suite run (`gate_run` at call site `scheduled`, `seldon/core/gate_plan.py` `CALL_SITE_SCHEDULED`) and,
when a landed change's budgeted gate left that file out, as a `gate_budget_escape` (`seldon/core/gate_budget.py`
`EVENT_ESCAPE`, AD-034-R58). This lists both. A red scheduled run whose failed files all lie in
`sensors.LOAD_SENSITIVE` while two launch intervals overlapped is marked "possibly attributable to load"; it is a
reading for the reader of SEL-179's hypothesis 2, not a refutation (ADDENDUM 01).

Usage (same arguments as sensors.py):
  python docs/evidence/sel181/scheduled_reds.py --store <primary>/.git/seldon/events.jsonl \
      --tasks <primary>/cc_tasks --since <merge time> --until <now>
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

_SENSORS = Path(__file__).resolve().parents[1] / "sel179" / "sensors.py"
_spec = importlib.util.spec_from_file_location("sel179_sensors", _SENSORS)
sensors = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sensors)

#: `seldon.core.gate_plan.CALL_SITE_SCHEDULED` and `seldon.core.gate_budget.EVENT_ESCAPE`, by value: this script reads
#: a store and imports nothing from seldon, as `sensors.py` does not.
CALL_SITE_SCHEDULED = "scheduled"
EVENT_ESCAPE = "gate_budget_escape"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True, type=Path)
    ap.add_argument("--tasks", required=True, type=Path)
    ap.add_argument("--since", required=True)
    ap.add_argument("--until", required=True)
    a = ap.parse_args()
    since, until = sensors.ts(a.since), sensors.ts(a.until)
    events = []
    for line in a.store.read_text(encoding="utf-8").splitlines():
        if line.strip():
            e = json.loads(line)
            if e.get("timestamp") and since <= sensors.ts(e["timestamp"]) <= until:
                events.append(e)
    events.sort(key=lambda e: e["timestamp"])
    ivs = sensors.intervals(events, until)
    pairs = [(x, y) for i, x in enumerate(ivs) for y in ivs[i + 1:] if sensors.overlaps(x, y)]

    print(f"# SEL-181 scheduled-run reds, {a.since} to {a.until}\n")
    runs = [e for e in events if e.get("event_type") == "gate_run"
            and (e.get("payload") or {}).get("call_site") == CALL_SITE_SCHEDULED]
    reds = [e for e in runs if (e["payload"].get("outcome") or "") != "pass"]
    print(f"- scheduled runs: {len(runs)}; red: {len(reds)}")
    for e in reds:
        p = e["payload"]
        gt = sensors.ts(p.get("started_at") or e["timestamp"]), sensors.ts(p.get("ended_at") or e["timestamp"])
        two_lanes = any(x["start"] < gt[1] and gt[0] < x["end"] and y["start"] < gt[1] and gt[0] < y["end"]
                        for x, y in pairs)
        failed = p.get("failed_files") or []
        confined = bool(failed) and set(failed) <= sensors.LOAD_SENSITIVE
        print(f"  - {e['timestamp'][:16]} commit={str(p.get('commit'))[:10]} outcome={p.get('outcome')} "
              f"load1 {p.get('load1_start')}->{p.get('load1_end')} failed={failed} "
              f"two lanes overlapped: {two_lanes}; possibly attributable to load: {confined and two_lanes}")
    esc = [e for e in events if e.get("event_type") == EVENT_ESCAPE]
    print(f"\n- {EVENT_ESCAPE}: {len(esc)}")
    for e in esc:
        p = e.get("payload") or {}
        print(f"  - {e['timestamp'][:16]} {p.get('test')} branch={p.get('branch')} task={p.get('task_id')} "
              f"load-sensitive: {p.get('test') in sensors.LOAD_SENSITIVE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
