"""SEL-350: how many tasks a pass had to look at, beside how long the passes that launched nothing took.

    python docs/evidence/pass_slower_since_1223/queue_by_day.py <repository path> [--since 2026-12-12] [--hours 12]

Read-only, standard library only. From the event store: each ResearchTask's file and the times it was `proposed` or
`accepted`. A task whose file (as it reads now) is marked `**Kind:** filing` is no candidate. A *waiting* task is a
candidate that was refused `premise_waiting`, counted from that refusal to its next launch or the end of its open time:
such a task is reviewed again on every pass. From the lock journal: the seconds each pass held its lease. Per window: the
passes that launched nothing (count, 10th percentile, median), and the time-weighted mean of candidates and of waiting.
The 10th percentile is the quiet end of the window, because a pass that launches nothing records no load.
"""
import argparse
import bisect
import json
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from by_release import ts  # noqa: E402

OPEN = ("proposed", "accepted")


def intervals(repository: Path) -> tuple[list, list, list]:
    """(candidate intervals, waiting intervals, launch times), each interval (start, end, file)."""
    files, opened, wait_from, launched = {}, {}, {}, []
    cand, wait = [], []

    def close(tid, at):
        if tid in opened:
            cand.append((opened.pop(tid), at, tid))
        if tid in wait_from:
            wait.append((wait_from.pop(tid), at, tid))
    with (repository / ".git/seldon/events.jsonl").open(encoding="utf-8") as fh:
        for text in fh:
            ev = json.loads(text)
            kind, p = ev["event_type"], ev["payload"]
            if not isinstance(p, dict):
                continue
            at = ts(ev["timestamp"])
            if kind == "artifact_created" and p.get("artifact_type") == "ResearchTask":
                files[p["artifact_id"]] = (p.get("properties") or {}).get("source_file")
                if (p.get("to_state") or "proposed") in OPEN:
                    opened[p["artifact_id"]] = at
            elif kind == "artifact_updated" and p.get("artifact_id") in files:
                files[p["artifact_id"]] = (p.get("properties") or {}).get("source_file") or files[p["artifact_id"]]
            elif kind == "artifact_state_changed" and p.get("artifact_id") in files:
                if p.get("to_state") in OPEN:
                    opened.setdefault(p["artifact_id"], at)
                else:
                    close(p["artifact_id"], at)
            elif kind == "dispatch_refused" and p.get("reason") == "premise_waiting":
                wait_from.setdefault(p["task_id"], at)
            elif kind == "dispatch_launched":
                launched.append(at)
    end = datetime.now(timezone.utc)
    for tid in list(opened):
        close(tid, end)
    filing = {}
    for tid, rel in files.items():
        path = repository / rel if rel else None
        text = path.read_text(encoding="utf-8", errors="replace")[:3000] if path and path.is_file() else ""
        filing[tid] = not text or "**Kind:** filing" in text
    return [c for c in cand if not filing[c[2]]], wait, sorted(launched)


def mean_count(rows: list, start: datetime, end: datetime) -> float:
    span = (end - start).total_seconds()
    return sum(max(0.0, (min(b, end) - max(a, start)).total_seconds()) for a, b, _ in rows) / span


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repository", type=Path)
    ap.add_argument("--since", default="2026-12-12")
    ap.add_argument("--hours", type=int, default=12)
    a = ap.parse_args()
    cand, wait, launched = intervals(a.repository)
    held = defaultdict(list)
    zero = ts(a.since + "T00:00:00Z")
    step = timedelta(hours=a.hours)
    with (a.repository / ".seldon/lock_journal.jsonl").open(encoding="utf-8") as fh:
        for text in fh:
            r = json.loads(text)
            if r["event"] != "released" or r["lock"] != "pass_lease" or not isinstance(r.get("held_s"), (int, float)):
                continue
            stop = ts(r["at"])
            start = stop - timedelta(seconds=r["held_s"])
            i = bisect.bisect_left(launched, start)
            if start >= zero and not (i < len(launched) and launched[i] <= stop):
                held[(start - zero) // step].append(r["held_s"])
    print("window from: passes that launched nothing; p10 s; median s | candidates, mean; waiting, mean")
    for k in sorted(held):
        w, s = zero + k * step, sorted(held[k])
        end = min(w + step, datetime.now(timezone.utc))
        print(f"  {w:%m-%d %H}h: {len(s):3}; {s[len(s) // 10]:6.1f}; {statistics.median(s):6.1f} | "
              f"{mean_count(cand, w, end):5.1f}; {mean_count(wait, w, end):4.1f}")


if __name__ == "__main__":
    main()
