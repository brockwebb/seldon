#!/usr/bin/env python3
"""SEL-296: the minutes from one task's finish to the next launch, read from the event records.

    python3 docs/evidence/next_pass_at_a_finish/read_gaps.py --since 2026-12-17 [--until <iso>] [--json] <repo> ...

A gap is counted when, after a `dispatch_finished`, the next record of either kind is a `dispatch_launched` whose task was
registered (`artifact_created`) before the finish. A gap in which a whole run on main, a recording of the reach table or
a release trial was recorded is left out: until SEL-294 those held the queue themselves.

`by` says which process made the finish: `job` when the finish's session was launched in place (the launchd job waits for
it), `supervisor` when a detached supervisor ran it. Reads only; writes nothing.
"""
import argparse
import json
import statistics
from datetime import datetime
from pathlib import Path

BETWEEN = ("gate_reach_recorded", "release_trial", "gate_scheduled_error")


def ts(e):
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))


def store(repo: Path) -> Path:
    for rel in (".git/seldon/events.jsonl", "seldon_events.jsonl"):
        if (repo / rel).is_file():
            return repo / rel
    raise SystemExit(f"{repo}: no event store at .git/seldon/events.jsonl or seldon_events.jsonl")


def supervised(repo: Path, launched: dict) -> bool:
    """A supervised launch leaves `<stem>.supervisor.log` naming its session; an in-place one leaves none."""
    log = launched.get("log_path")
    if not log:
        return False
    path = repo / (log[:-len(".log")] + ".supervisor.log")
    return path.is_file()


def gaps(repo: Path, since: str, until: str | None) -> list:
    created, launches, rows, last = {}, {}, [], None
    events = []
    for line in store(repo).read_text(encoding="utf-8").splitlines():
        e = json.loads(line) if line.strip() else {}
        if e.get("timestamp") and e.get("event_type"):      # squiddy's store holds lines of another writer's form
            events.append(e)
    events.sort(key=ts)
    held = False
    for e in events:
        p, kind = e.get("payload") or {}, e["event_type"]
        if kind == "artifact_created":
            created[p.get("artifact_id")] = ts(e)
        elif kind == "dispatch_launched":
            launches[p.get("child_session_id")] = p
            if last is not None and not held:
                fin = ts(last)
                reg = created.get(p.get("task_id"))
                if since <= last["timestamp"] and (until is None or last["timestamp"] < until) and reg and reg < fin:
                    before = launches.get((last["payload"] or {}).get("child_session_id")) or {}
                    rows.append({"finished": last["timestamp"], "launched": e["timestamp"],
                                 "outcome": last["payload"].get("outcome"), "task": p.get("task_id"),
                                 "minutes": round((ts(e) - fin).total_seconds() / 60, 2),
                                 "by": "supervisor" if supervised(repo, before) else "job"})
            last, held = None, False
        elif kind == "dispatch_finished":
            last, held = e, False
        elif kind in BETWEEN or (kind == "gate_run" and p.get("call_site") == "scheduled"):
            held = True
    return rows


def fires(repo: Path) -> list:
    """When the wrapper fired, from its log and the log's rotations (`=== <iso>Z | <name> fire`)."""
    out = []
    logs = [*(repo / "logs").glob("*_dispatch*.log"), *(repo / "logs" / "dispatch").glob("*_dispatch.*.log")]
    for log in {p.resolve() for p in logs}:
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("=== 2") and line.endswith(" fire"):
                out.append(datetime.fromisoformat(line.split()[1].replace("Z", "+00:00")))
    return sorted(out)


def split_at_fire(rows: list, fired: list) -> None:
    """Each gap in two: `wait_min`, finish to the fire of the pass that launched, and `work_min`, that fire to the launch.
    Left out where the log no longer holds the fire, or the launch was a pass's that was already running."""
    for r in rows:
        fin, lau = (datetime.fromisoformat(r[k].replace("Z", "+00:00")) for k in ("finished", "launched"))
        inside = [f for f in fired if fin <= f <= lau]
        if inside:
            r["wait_min"] = round((inside[-1] - fin).total_seconds() / 60, 2)
            r["work_min"] = round((lau - inside[-1]).total_seconds() / 60, 2)
            r["fires"] = len(inside)


def summary(rows: list) -> str:
    if not rows:
        return "0 gaps"
    m = sorted(r["minutes"] for r in rows)
    p80 = statistics.quantiles(m, n=5, method="inclusive")[3] if len(m) > 1 else m[0]
    return (f"{len(m)} gaps, median {statistics.median(m):.1f} min, 80th percentile {p80:.1f} min, "
            f"total {sum(m) / 60:.1f} h")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("repos", nargs="+", type=Path)
    ap.add_argument("--since", required=True, help="count finishes at or after this ISO time (UTC)")
    ap.add_argument("--until", help="count finishes before this ISO time (UTC)")
    ap.add_argument("--json", action="store_true", help="one line per gap as well")
    a = ap.parse_args()
    for repo in a.repos:
        rows = gaps(repo, a.since, a.until)
        split_at_fire(rows, fires(repo))
        print(f"{repo.name}: {summary(rows)}")
        for by in ("job", "supervisor"):
            part = [r for r in rows if r["by"] == by]
            if part:
                print(f"  finished by the {by}: {summary(part)}")
        cut = [r for r in rows if "wait_min" in r]
        if cut:
            print(f"  {len(cut)} with a fire in the log: median wait for the pass "
                  f"{statistics.median(r['wait_min'] for r in cut):.1f} min, median work before its launch "
                  f"{statistics.median(r['work_min'] for r in cut):.1f} min; launched by the first pass after the "
                  f"finish: {sum(1 for r in cut if r['fires'] == 1)}")
        if a.json:
            for r in rows:
                print("  " + json.dumps(r))


if __name__ == "__main__":
    main()
