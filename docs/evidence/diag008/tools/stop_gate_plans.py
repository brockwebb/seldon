"""DIAG-008: each session's Stop-gate plan, launch, redrive and finish since a time, in the store's order.

Read-only. A `stop_gate` line shows the plan the Stop hook made (`gate`): a scoped plan it ran, or a full plan it
deferred to the merge round (`"deferred": "merge_round"`, SEL-132). A `dispatch_finished` line shows the merge's gate
evidence: a scoped `gate_run` from the Stop gate, or the merge round's own full gate.

    python stop_gate_plans.py <events.jsonl> <since, ISO UTC>
"""
import json
import sys

path, since = sys.argv[1:3]
with open(path, encoding="utf-8") as fh:
    for n, line in enumerate(fh, 1):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        w = e.get("timestamp") or ""
        if w < since:
            continue
        t = e.get("event_type")
        p = e.get("payload") or {}
        if t == "stop_gate":
            g = p.get("gate")
            print(n, w[:19], t, (p.get("task_id") or "")[:8], "verdict", p.get("verdict"), "round", p.get("round"),
                  "gate", json.dumps(g)[:420])
        elif t == "dispatch_finished":
            m = p.get("merge") or {}
            print(n, w[:19], t, (p.get("task_id") or "")[:8], "outcome", p.get("outcome"), p.get("reason"),
                  "| merge", json.dumps({k: m.get(k) for k in ("outcome", "reason", "attempt", "regated")}),
                  "| evidence", json.dumps(m.get("gate_evidence"))[:500],
                  "| src", (p.get("source_file") or "")[20:60])
        elif t in ("dispatch_redrive", "dispatch_launched"):
            print(n, w[:19], t, (p.get("task_id") or "")[:8], (p.get("source_file") or "")[20:60],
                  json.dumps({k: v for k, v in p.items() if k in ("reason", "why", "lane", "model")})[:200])
