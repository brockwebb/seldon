"""SEL-350: lease-to-claim time of a repository's launching passes, per seldon release it ran, at like load.

    python docs/evidence/pass_slower_since_1223/by_release.py <repository path> [--since 2026-12-18] [--load 30] [--rows]

Read-only, standard library only. The time is `factory_shares.py`'s: from the lease to the first launch's claim.
The release is the last `release_pinned` before the lease. Each cell gives the passes, the median seconds, the
quartiles and the median load. `--rows` prints every pass.
"""
import argparse
import json
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

SLACK = timedelta(seconds=2)


def ts(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def passes(repository: Path) -> tuple[list, list]:
    """(launching passes as dicts, release moves as (time, commit)) of one repository."""
    launches, claims, moves = defaultdict(list), defaultdict(list), []
    with (repository / ".git/seldon/events.jsonl").open(encoding="utf-8") as fh:
        for text in fh:
            if not any(k in text for k in ('"dispatch_launched"', '"in_progress"', '"release_pinned"')):
                continue
            ev = json.loads(text)
            p, at = ev["payload"], ts(ev["timestamp"])
            if ev["event_type"] == "dispatch_launched":
                launches[p.get("claimed_by")].append((at, p.get("load1"), p.get("task_id")))
            elif ev["event_type"] == "release_pinned":
                moves.append((at, p["to"][:8]))
            elif ev["event_type"] == "artifact_state_changed" and p.get("to_state") == "in_progress":
                claims[p.get("artifact_id")].append(at)
    out = []
    with (repository / ".seldon/lock_journal.jsonl").open(encoding="utf-8") as fh:
        for text in fh:
            r = json.loads(text)
            if r["event"] != "released" or r["lock"] != "pass_lease" or not isinstance(r.get("held_s"), (int, float)):
                continue
            stop = ts(r["at"])
            start = stop - timedelta(seconds=r["held_s"])
            got = sorted((x for x in launches[r.get("holder")] if start - SLACK <= x[0] <= stop + SLACK), key=lambda x: x[0])
            if not got or got[0][1] is None:
                continue
            when, load, task = got[0]
            claimed = [c for c in claims[task] if start - SLACK <= c <= when + SLACK]
            if claimed:
                release = [m[1] for m in moves if m[0] <= start]
                out.append(dict(start=start, seconds=(claimed[-1] - start).total_seconds(), load=load, task=task,
                                release=release[-1] if release else "?", request=r["request_id"]))
    return sorted(out, key=lambda p: p["start"]), moves


def cell(rows: list) -> str:
    if not rows:
        return "  0"
    s = [r["seconds"] for r in rows]
    q = statistics.quantiles(s, n=4, method="inclusive") if len(s) > 1 else [s[0]] * 3
    return f"{len(s):3}; {q[1]:5.0f} s ({q[0]:.0f} to {q[2]:.0f}); load {statistics.median(r['load'] for r in rows):.1f}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--since", default="2026-12-18")
    ap.add_argument("--load", type=float, default=30)
    ap.add_argument("--rows", action="store_true")
    a = ap.parse_args()
    got, moves = passes(a.repository)
    got = [p for p in got if f"{p['start']:%Y-%m-%d}" >= a.since]
    if a.rows:
        for p in got:
            print(f"{p['start']:%m-%d %H:%M:%S} {p['release']} {p['seconds']:6.1f} s load {p['load']}")
    at = {c: t for t, c in moves}
    print(f"release, pinned at: all passes | load {a.load:g} or less")
    for release in dict.fromkeys(p["release"] for p in got):
        rows = [p for p in got if p["release"] == release]
        print(f"  {release} {at.get(release):%m-%d %H:%MZ}: {cell(rows)} | {cell([p for p in rows if p['load'] <= a.load])}")


if __name__ == "__main__":
    main()
