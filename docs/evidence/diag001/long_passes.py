"""DIAG-001 (read-only): factory's dispatcher passes that held the pass lease longer than the stale limit, and what
each reader said in the gap between the lease's release and the next pass.

usage: long_passes.py <repo path> <since ISO> [--limit-s 900]
Reads <repo>/.seldon/lock_journal.jsonl (pass_lease acquired/released) and <repo>/state/tick_log.jsonl.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def main():
    a = sys.argv[1:]
    repo, since = Path(a[0]), a[1]
    limit = float(a[a.index("--limit-s") + 1]) if "--limit-s" in a else 900.0
    rows = []
    for line in open(repo / ".seldon/lock_journal.jsonl", encoding="utf-8"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("lock") == "pass_lease" and e.get("at", "") >= since:
            rows.append(e)
    acquired = [e for e in rows if e["event"] == "acquired"]
    released = {e["request_id"]: e for e in rows if e["event"] == "released"}
    ticks = []
    for line in open(repo / "state/tick_log.jsonl", encoding="utf-8"):
        try:
            t = json.loads(line)
        except ValueError:
            continue
        if t.get("at", "") >= since:
            ticks.append(t)
    passes = sorted(acquired, key=lambda e: e["at"])
    n_long = n_gap_tick = n_note = n_aged = 0
    print("| pass lease acquired | held (min) | released | next pass | ticks in the gap | tick said factory's pass was old | idle episode aged in that tick |")
    print("|---|---:|---|---|---:|---|---|")
    for i, e in enumerate(passes):
        r = released.get(e["request_id"])
        if not r or float(r.get("held_s") or 0) <= limit:
            continue
        n_long += 1
        nxt = passes[i + 1]["at"] if i + 1 < len(passes) else ""
        gap = [t for t in ticks if r["at"][:19] <= t["at"][:19] and (not nxt or t["at"][:19] <= nxt[:19])]
        notes = [x for t in gap for x in (t.get("read_errors") or []) if "last pass of factory" in x]
        aged = [x["key"] for t in gap for x in (t.get("new") or []) if x.get("kind") == "aged" and "idle_slot" in x.get("key", "")]
        n_gap_tick += bool(gap)
        n_note += bool(notes)
        n_aged += bool(aged)
        print(f"| {e['at'][:19]}Z | {float(r['held_s']) / 60:.1f} | {r['at'][:19]}Z | {nxt[:19] + 'Z' if nxt else 'none yet'} | {len(gap)} | "
              f"{'yes' if notes else 'no'} | {', '.join(k.split('|')[-2] + ' from ' + k.split('|')[-1] for k in aged) or 'none'} |")
    print()
    print(f"passes that held the lease over {int(limit)} s since {since}: {n_long}; with a tick in the gap before the next "
          f"pass: {n_gap_tick}; where that tick called factory's newest pass old and kept its episodes: {n_note}; where it "
          f"aged an idle episode: {n_aged}")


if __name__ == "__main__":
    main()
