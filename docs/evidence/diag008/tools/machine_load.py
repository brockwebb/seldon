"""DIAG-008: what every repository's dispatcher had running on this machine while seldon's gates ran.

Read-only. For each repository directory given, it reads the event store (`<repo>/.git/seldon/events.jsonl` when the
store is sealed outside the tree, else `<repo>/seldon_events.jsonl`) and builds two kinds of interval:

  * a session: `dispatch_launched` to the same task's next `dispatch_finished` (open if none yet);
  * a gate: a `gate_run` record's `started_at` to its timestamp, with its tests run and call site.

Then, for each seldon gate that ended after <since>, it prints the sessions and gates of every repository that
overlap it, and the most that ran at one moment.

    python machine_load.py <since, ISO UTC> <seldon dir> <other repo dir> [...]
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def store(repo: Path) -> Path | None:
    for p in (repo / ".git" / "seldon" / "events.jsonl", repo / "seldon_events.jsonl"):
        if p.is_file():
            return p
    return None


def intervals(repo: Path, since: datetime, now: datetime) -> list:
    path = store(repo)
    if path is None:
        return []
    out, open_ = [], {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            when = e.get("timestamp")
            if not when:
                continue
            t, p = e.get("event_type"), e.get("payload") or {}
            if t == "dispatch_launched":
                open_[p.get("task_id")] = (ts(when), Path(p.get("source_file") or "?").name[11:34])
            elif t == "dispatch_finished" and p.get("task_id") in open_:
                a, name = open_.pop(p["task_id"])
                if ts(when) >= since:
                    out.append({"repo": repo.name, "kind": "session", "start": a, "end": ts(when), "what": name})
            elif t == "gate_run" and p.get("started_at") and ts(when) >= since:
                out.append({"repo": repo.name, "kind": "gate", "start": ts(p["started_at"]), "end": ts(when),
                            "what": f"{p.get('call_site')} {p.get('tier')} {p.get('tests_run')} tests "
                                    f"{p.get('outcome')} load1 {p.get('load1_start')}->{p.get('load1_end')}",
                            "task": (p.get("task_id") or "")[:8], "tests": p.get("tests_run") or 0,
                            "payload": p})
    for a, name in open_.values():
        if (now - a).total_seconds() < 86400:  # an older open launch is a record without its finish, not a session
            out.append({"repo": repo.name, "kind": "session", "start": a, "end": now, "what": name + " (open)"})
    return out


def peak(rows: list, lo: datetime, hi: datetime) -> int:
    marks = []
    for r in rows:
        a, b = max(r["start"], lo), min(r["end"], hi)
        if a < b:
            marks += [(a, 1), (b, -1)]
    n = best = 0
    for _, d in sorted(marks, key=lambda m: (m[0], m[1])):
        n += d
        best = max(best, n)
    return best


def main() -> int:
    since = ts(sys.argv[1])
    repos = [Path(x) for x in sys.argv[2:]]
    now = datetime.now(timezone.utc)
    rows = []
    for r in repos:
        got = intervals(r, since, now)
        print(f"{r.name}: store {store(r)}; {sum(1 for x in got if x['kind'] == 'session')} session(s), "
              f"{sum(1 for x in got if x['kind'] == 'gate')} gate(s) ending since {since.isoformat()[:16]}Z")
        rows += got
    print()
    seldon = repos[0].name
    gates = sorted((x for x in rows if x["repo"] == seldon and x["kind"] == "gate"), key=lambda x: x["end"])
    for g in gates:
        p = g["payload"]
        lo, hi = g["start"], g["end"]
        others = [x for x in rows if x is not g and x["start"] < hi and x["end"] > lo]
        sess = [x for x in others if x["kind"] == "session"]
        gts = [x for x in others if x["kind"] == "gate"]
        whole = [x for x in gts if x["tests"] > 3000]
        print(f"seldon gate {lo.isoformat()[11:16]}-{hi.isoformat()[5:16]}Z task {g['task']} {p.get('tier')} "
              f"{p.get('tests_run')} tests {(hi - lo).total_seconds() / 60:5.1f} min {p.get('outcome')} "
              f"load1 {p.get('load1_start')}->{p.get('load1_end')} on {p.get('cpu_count')} cores, asleep "
              f"{p.get('asleep_s')} s")
        print(f"    overlapping: {len(sess)} session(s), most at once {peak(sess, lo, hi)}; {len(gts)} other gate(s), "
              f"{len(whole)} of them whole-suite; most gates at once, this one counted, {peak(gts + [g], lo, hi)}")
        for x in sorted(others, key=lambda x: x["start"]):
            ov = (min(x["end"], hi) - max(x["start"], lo)).total_seconds() / 60
            print(f"      {x['repo']:14s} {x['kind']:7s} {x['start'].isoformat()[11:16]}-{x['end'].isoformat()[11:16]}Z "
                  f"overlap {ov:5.1f} min  {x['what'][:90]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
