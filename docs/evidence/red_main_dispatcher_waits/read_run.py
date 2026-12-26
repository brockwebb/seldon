"""Read a kept `--basetemp` of the dispatcher tests: for each scaffold project, what its supervisors spent.

    python read_run.py <basetemp>

Per project: how long each finish waited for the pass lease and held it (the lock journal), whether one gave up, and how
long after the first launch the last lease was given back. Seconds.
"""
import json
import sys
from datetime import datetime
from pathlib import Path


def at(row):
    return datetime.fromisoformat(row["at"].replace("Z", "+00:00")).timestamp()


for journal in sorted(Path(sys.argv[1]).rglob("lock_journal.jsonl")):
    rows = [json.loads(line) for line in journal.read_text().splitlines()]
    leases = [r for r in rows if r["lock"] == "worktree_lease"]
    if not leases:
        continue
    merge = [r for r in rows if r["lock"] == "merge_lock"]
    waits = [round(r["waited_s"]) for r in merge if r["event"] == "acquired"]
    holds = [round(r["held_s"]) for r in merge if r["event"] == "released"]
    gave_up = [round(r["waited_s"]) for r in merge if r["event"] == "refused"]
    took = [r for r in leases if r["event"] == "acquired"]
    back = [r for r in leases if r["event"] == "released"]
    lives = [round(r["held_s"]) for r in back]
    span = round(at(back[-1]) - at(took[0])) if back and took else None
    print(f"{journal.parts[-4][:-1]:32} waits {waits} holds {holds} gave_up {gave_up} supervisors {lives} span {span}")
