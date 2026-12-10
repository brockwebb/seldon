"""DIAG-006 ADDENDUM 01 item 1 and item 3, read-only.

1. Of the class's members (blocks.json, tools/blocks.py), which gates ran the whole suite because of a reach-table
   reason (`coverage_map_stale`, `_missing`, `_unreadable` among the `gate_run` record's reasons), and for each
   whether any other reason beside it would have made the gate whole by itself (`requested: --full` is the
   deferred Stop-gate plan handed to the merge round, a consequence, and is not counted as a reason).
2. Every `gate_run` in seldon's store since a time whose reasons hold a table reason, and seldon's release and
   reach-table records in the same span, so a table-reason gate after SEL-208 is seen with its store line.

Writes stdout only.
    python table_reason.py <blocks.json> <seldon events.jsonl or STORE via diag008's with_store.py> <since ISO>
"""
import json
import sys

WORDS = ("coverage_map_stale", "coverage_map_missing", "coverage_map_unreadable")
blocks = json.load(open(sys.argv[1]))
rows = sorted([b for r in blocks["repos"].values() for b in r["blocks"]], key=lambda b: b["at"])
print(f"members of the class: {len(rows)}; with a gate_run record: {sum(1 for b in rows if b.get('run'))}")
hit = []
for b in rows:
    run = b.get("run") or {}
    reasons = [str(x) for x in (run.get("reasons") or []) if x]
    table = [x for x in reasons if any(w in x for w in WORDS)]
    if not table:
        continue
    other = [x for x in reasons if x not in table and not x.startswith("requested")]
    hit.append(b)
    print(f"\n{b['repo']} {b['code']} | block store line {b['line']} | gate_run store line {run.get('line')} | "
          f"{b['at'][:19]}Z | tests {run.get('tests_run')} | load {run.get('load1_start')} -> {run.get('load1_end')} "
          f"on {run.get('cpu_count')} cpus")
    for x in reasons:
        print(f"   reason: {x[:230]}")
    print(f"   another reason that makes the gate whole by itself: {other if other else 'none'}")
    print(f"   failed files: {run.get('failed_files')}")
print(f"\nmembers whose gate was whole for a table reason: {len(hit)} of {len(rows)} "
      f"({', '.join(b['code'] for b in hit)})")

store, since = sys.argv[2], sys.argv[3]
print(f"\nseldon store since {since}: gate runs with a table reason, and release / reach-table records")
n = 0
with open(store, encoding="utf-8") as fh:
    for ln, line in enumerate(fh, 1):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("timestamp") or ""
        if t < since:
            continue
        et = e.get("event_type") or ""
        p = e.get("payload") or {}
        if et == "gate_run":
            reasons = [str(x) for x in (p.get("reasons") or [p.get("reason")]) if x]
            table = [x for x in reasons if any(w in x for w in WORDS)]
            n += 1
            if table:
                print(f"   line {ln} {t[:19]}Z gate_run {p.get('call_site')} task {(p.get('task_id') or '')[:8]} "
                      f"tier={p.get('tier')} tests={p.get('tests_run')} outcome={p.get('outcome')} | {table[0][:150]}")
        elif "release" in et or "reach" in et:
            keep = {k: p.get(k) for k in ("release", "version", "commit", "to", "from", "reason", "outcome", "rows",
                                           "table_commit", "promoted", "state") if p.get(k) is not None}
            print(f"   line {ln} {t[:19]}Z {et} {json.dumps(keep, default=str)[:220]}")
print(f"   gate_run records in the span: {n}")
