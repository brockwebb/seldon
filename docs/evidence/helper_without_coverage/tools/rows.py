"""SEL-280: print each unit's newest checkpoint row against every refusal `table_from_checkpoint` makes, as a table, with
what ran without coverage.py. usage: PYTHONPATH=<seldon> python rows.py <checkpoint.jsonl>"""
import json
import sys

from seldon.core import gate_reach as GR

latest = {}
for line in open(sys.argv[1], encoding="utf-8"):
    row = json.loads(line)
    latest[row["unit"]] = row
print("| unit | exit | tests | error | hook_errors | no_coverage | unmeasured | helpers that ran no project code "
      "| (file, function) pairs | s |")
print("|---|---:|---|---|---:|---|---|---|---:|---:|")
bad = 0
for u, r in sorted(latest.items()):
    refused = bool(r.get("error") or r.get("hook_errors") or r.get("no_coverage") or GR.unmeasured(r))
    bad += refused
    print(f"| `{u}` | {r['exit']} | {r.get('summary')} | {r.get('error')} | {r.get('hook_errors')} | "
          f"{r.get('no_coverage')} | {GR.unmeasured(r)} | {r.get('helpers')} | "
          f"{sum(len(q) for q in r['reach'].values())} | {r['seconds']} |")
print(f"\n{len(latest)} rows, {bad} refused, {sum(r['exit'] not in (0, 5) for r in latest.values())} with failing tests")
