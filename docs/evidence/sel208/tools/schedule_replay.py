"""DIAG-008: replay R38's schedule and the reach table's age over seldon's own records.

Read-only: it reads the event store file and asks git (in the tree it is run from) for commit times. It writes only
to stdout. It imports nothing from seldon, so that the reading does not depend on the code it reads about; the two
rules it replays are quoted from the code in `docs/evidence/diag008/README.md`:

  * `gate_plan.scheduled_due`: the anchor is the newer of the newest scheduled run and the newest PASSING FULL gate at
    any call site; the run is due on an idle pass once the anchor is older than `full_every_s`, and on any pass once it
    is older than `full_overdue_s`.
  * `gate_reach.load`: the table is stale when the branch's fork commit is more than `max_age_s` newer (by commit
    time) than the commit the table was recorded on.

    python schedule_replay.py <events.jsonl> <since, ISO UTC> <table recorded commit> \
        [--full-every-s 86400] [--full-overdue-s 172800] [--max-age-s 172800]
"""
import argparse
import json
import subprocess
from datetime import datetime, timedelta, timezone


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def commit_time(rev: str) -> datetime:
    out = subprocess.run(["git", "show", "-s", "--format=%ct", rev], capture_output=True, text=True, check=True)
    return datetime.fromtimestamp(int(out.stdout.strip()), tz=timezone.utc)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("events")
    ap.add_argument("since")
    ap.add_argument("table_commit")
    ap.add_argument("--full-every-s", type=int, default=86400)
    ap.add_argument("--full-overdue-s", type=int, default=172800)
    ap.add_argument("--max-age-s", type=int, default=172800)
    a = ap.parse_args()

    counts = {"gate_run": 0, "scheduled": 0, "gate_reach_recorded": 0, "gate_scheduled_error": 0}
    anchors, last_event = [], None
    with open(a.events, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            t, when = e.get("event_type"), e.get("timestamp") or ""
            last_event = when or last_event
            if when < a.since:
                continue
            if t in ("gate_reach_recorded", "gate_scheduled_error"):
                counts[t] += 1
                print(f"{when[:19]}Z line {n} {t}: {json.dumps(e.get('payload'))[:300]}")
                continue
            if t != "gate_run":
                continue
            counts["gate_run"] += 1
            p = e.get("payload") or {}
            sched = p.get("call_site") == "scheduled"
            counts["scheduled"] += sched
            if sched or (p.get("tier") == "full" and p.get("outcome") == "pass"):
                anchors.append((ts(when), n, p.get("call_site"), (p.get("task_id") or "")[:8], p.get("outcome"),
                                (p.get("reasons") or [p.get("reason")])))

    print(f"\nrecords since {a.since}: {counts}")
    t_table = commit_time(a.table_commit)
    stale_from = t_table + timedelta(seconds=a.max_age_s)
    print(f"\nthe table's recorded commit {a.table_commit[:10]} has commit time {t_table.isoformat()}")
    print(f"a fork committed after {stale_from.isoformat()} makes every plan full (max_age_s {a.max_age_s})\n")

    print("the schedule's anchors (a scheduled run, or a passing full gate at any call site), and how long each stood:")
    end = ts(last_event) if last_event else datetime.now(timezone.utc)
    longest = 0.0
    for i, (when, n, site, task, outcome, reasons) in enumerate(anchors):
        nxt = anchors[i + 1][0] if i + 1 < len(anchors) else end
        stood = (nxt - when).total_seconds()
        longest = max(longest, stood)
        why = [r for r in reasons if r and not r.startswith("requested: --full")] or reasons
        mark = ""
        if stood > a.full_overdue_s:
            mark = "  <-- past full_overdue_s: due on any pass with no session in flight"
        elif stood > a.full_every_s:
            mark = "  <-- past full_every_s: due on an idle pass with no session in flight"
        print(f"  {when.isoformat()[:19]}Z line {n} {site:10s} {task or '-':8s} {outcome} stood {stood / 3600:6.2f} h"
              f"  [{(why[0] or '')[:70]}]{mark}")
    print(f"\nlongest an anchor stood: {longest / 3600:.2f} h (full_every_s is {a.full_every_s / 3600:.0f} h, "
          f"full_overdue_s {a.full_overdue_s / 3600:.0f} h)")
    if anchors:
        newest = anchors[-1][0]
        print(f"newest anchor {newest.isoformat()[:19]}Z; by it the run is next due on an idle pass after "
              f"{(newest + timedelta(seconds=a.full_every_s)).isoformat()[:19]}Z and on any pass after "
              f"{(newest + timedelta(seconds=a.full_overdue_s)).isoformat()[:19]}Z, unless a full gate passes first")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
