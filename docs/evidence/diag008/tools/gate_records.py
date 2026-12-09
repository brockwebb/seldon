"""DIAG-008: every `gate_run` record in seldon's event store since a time, with the plan's tier and every reason.

Read-only. It reads the store file it is given and writes only to stdout.

    python gate_records.py <events.jsonl> <since, ISO UTC> [--json]

A row is one gate run: when it ended, the call site (merge round, Stop gate, scheduled run), the task, the tier, the
tests run, the wall seconds, the outcome, the fork commit the plan was made against, the reach table's recorded commit
as the plan read it, the machine's load at the start and end, and all the plan's reasons (the first is `reason`).
"""
import json
import sys


def rows(path: str, since: str):
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if (e.get("event_type") or e.get("type")) != "gate_run":
                continue
            if (e.get("timestamp") or "") < since:
                continue
            p = e.get("payload") or {}
            yield {
                "store_line": n,
                "event_id": e.get("event_id"),
                "ended": e.get("timestamp"),
                "started_at": p.get("started_at"),
                "call_site": p.get("call_site"),
                "task_id": (p.get("task_id") or "")[:8],
                "branch": p.get("branch"),
                "tier": p.get("tier"),
                "tests_run": p.get("tests_run"),
                "seconds": p.get("seconds"),
                "outcome": p.get("outcome"),
                "exit_code": p.get("exit_code"),
                "fork": (p.get("fork") or "")[:10],
                "commit": (p.get("commit") or "")[:10],
                "table_commit": ((p.get("reach") or {}).get("table_commit") or "")[:10],
                "budget": bool(p.get("budget")),
                "files_selected": p.get("files_selected"),
                "files_total": p.get("files_total"),
                "changed": p.get("changed"),
                "load1_start": p.get("load1_start"),
                "load1_end": p.get("load1_end"),
                "cpu_count": p.get("cpu_count"),
                "asleep_s": p.get("asleep_s"),
                "failed_files": p.get("failed_files"),
                "reason": p.get("reason"),
                "reasons": p.get("reasons"),
            }


def main() -> int:
    path, since = sys.argv[1], sys.argv[2]
    got = list(rows(path, since))
    if "--json" in sys.argv:
        json.dump(got, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    for r in got:
        print(f"{r['ended'][:19]}Z line {r['store_line']} {r['call_site']} task {r['task_id']} tier={r['tier']} "
              f"tests={r['tests_run']} s={r['seconds']} outcome={r['outcome']} fork={r['fork']} "
              f"table={r['table_commit']} budget={r['budget']} files={r['files_selected']}/{r['files_total']} "
              f"load1={r['load1_start']}->{r['load1_end']} cpus={r['cpu_count']} asleep={r['asleep_s']}")
        ch = r["changed"]  # a list of paths, or (in a record of a long list) their count
        print(f"    changed: {ch[:6] if isinstance(ch, list) else ch}"
              + (f" (of {len(ch)})" if isinstance(ch, list) else ""))
        for x in r["reasons"] or [r["reason"]]:
            print(f"    reason: {x}")
        if r["failed_files"]:
            print(f"    failed_files: {r['failed_files']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
