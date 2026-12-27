"""SEL-331: how often F-01 and F-04 happened, read from event stores (read only).

Run: python docs/evidence/held_reason_and_store_back/count.py <store.jsonl> [...]
"""
import json
import sys

for path in sys.argv[1:]:
    last, again, evidence, unborne = {}, 0, 0, 0
    recorded = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                continue
            q = e.get("payload") or {}
            kind, tid = e.get("event_type"), q.get("artifact_id")
            if kind == "artifact_updated" and "block_reason" in (q.get("properties") or {}):
                reason = q["properties"]["block_reason"]
                again += reason is not None and last.get(tid) == reason
                last[tid] = reason
            elif kind == "gate_recorded":
                recorded[e["event_id"]] = q.get("lines") or []
            elif kind == "dispatch_finished":
                ev = ((q.get("merge") or {}).get("gate_evidence")) or {}
                cov = ((ev.get("record") or {}).get("coverage")) or {}
                if cov.get("recorded_kind") == "gate_recorded":
                    evidence += 1
                    lines = [x for x in recorded.get(cov.get("recorded_event"), []) if x[0] == cov.get("recorded")]
                    unborne += not (lines and lines[-1][1] is True)
    print(f"{path.split('/')[-2] if '/' in path else path}: block reasons written again unchanged {again}; "
          f"finishes on a gate_recorded event {evidence}, of them not borne out by the store {unborne}")
