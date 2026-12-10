"""DIAG-006, read-only. Print blocks.json (tools/blocks.py) one block at a time: the gate, its reasons, its
failed files and failing lines, the class, and what came next. Writes stdout only.
    python rows.py <blocks.json> [--brief]
"""
import json
import sys

d = json.load(open(sys.argv[1]))
brief = "--brief" in sys.argv
rows = [b for r in d["repos"].values() for b in r["blocks"]]
rows.sort(key=lambda b: b["at"])
print(f"read at {d['ran_at']}; blocks: {len(rows)}")
for n, b in enumerate(rows, 1):
    run = b.get("run") or {}
    log = b.get("log") or {}
    g = b["gate"]
    print(f"\n#{n} {b['repo']} {b['code']} | store line {b['line']} | {b['at'][:19]}Z | attempt {b['attempt']} | "
          f"{'evidence gate' if b['evidence_gate'] else 're-gate after rebase'} | class {b['class']}"
          + (f" (block says {b['block_red_class']})" if b.get("block_red_class") else ""))
    print(f"   gate: tier={g.get('tier')} reason={g.get('reason')} s={g.get('seconds')} exit={g.get('exit_code')} "
          f"timed_out={g.get('timed_out')} | run: tests={run.get('tests_run')} files={run.get('files_selected')}/"
          f"{run.get('files_total')} load1={run.get('load1_start')}->{run.get('load1_end')} cpus={run.get('cpu_count')} "
          f"site={run.get('call_site')}")
    if run:
        for x in run.get("reasons") or []:
            print(f"   plan reason: {str(x)[:260]}")
        ff = run.get("failed_files") or []
        print(f"   failed files ({len(ff)}): {ff[:8]}")
        print(f"   branch changed {b.get('writes_count')} path(s): {(b.get('writes') or [])[:6]}")
        if not brief:
            print(f"   class why: {str(b.get('class_why'))[:300]}")
    if b.get("overlap_files"):
        print(f"   main changed under it: {b['overlap_files'][:6]}")
    if log.get("exists"):
        print(f"   log: {log.get('counts')} | {log.get('failed_line_count')} FAILED/ERROR line(s)")
        for ln in (log.get("failed_lines") or [])[: (4 if brief else 12)]:
            print(f"      {ln[:330]}")
        if log.get("tail"):
            for ln in log["tail"]:
                print(f"      tail: {ln[:260]}")
    else:
        print(f"   log: {log.get('log')} (not on disk)")
    for a in (b.get("later") or [])[: (5 if brief else 9)]:
        extra = " ".join(f"{k}={a[k]}" for k in ("actor", "by", "outcome", "merge_reason", "reason", "authority")
                         if a.get(k))
        print(f"   then {a['at'][:19]}Z {a['what']} {extra}")
    print(f"   last state on record: {b.get('last_state')}")
