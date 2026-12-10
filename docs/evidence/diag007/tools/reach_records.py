"""DIAG-007 evidence tool: seldon's scheduled gate runs and reach-table records, with their wall times.

Read-only. Usage: python docs/evidence/diag007/tools/reach_records.py <seldon checkout>

Prints each `gate_run` with call site `scheduled` and each `gate_reach_recorded` record of the checkout's event
store: when it was written, by which actor, and the fields that say how long it ran.
"""
import json
import sys
from pathlib import Path


def main() -> int:
    store = Path(sys.argv[1]) / ".git/seldon/events.jsonl"
    with open(store) as fh:
        for line in fh:
            if '"gate_reach_recorded"' not in line and '"scheduled"' not in line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            p = e.get("payload") or {}
            if e.get("event_type") == "gate_reach_recorded":
                print(e["timestamp"][:19] + "Z", "gate_reach_recorded", e.get("actor"),
                      {k: p.get(k) for k in ("outcome", "wall_s", "units", "ran", "committed", "reason")})
            elif e.get("event_type") == "gate_run" and p.get("call_site") == "scheduled":
                print(e["timestamp"][:19] + "Z", "gate_run scheduled", e.get("actor"),
                      {k: p.get(k) for k in ("started_at", "seconds", "outcome", "tier", "tests_run")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
