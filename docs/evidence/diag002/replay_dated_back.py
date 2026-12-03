#!/usr/bin/env python3
"""DIAG-002 evidence: the decisive observation for condition 1, through factory's own `queue_history`.

    python docs/evidence/diag002/replay_dated_back.py --factory <factory checkout>

A hand-made record of a one-slot repository, nothing read from disk but factory's module and its configuration:
build T1 launches at 10:00:05 and runs three hours; build T2 is registered at 09:00 and waits behind it the whole time.
No slot is ever free while T1 runs, so the rule's own words ("build work waiting with a slot free and no build
launched") give no episode between 10:00:05 and 13:00.

- case 1, the order seldon writes: T1's state goes to `completed` at 13:00:00.05 and its `dispatch_finished` is
  written at 13:00:00.90 (squiddy REVIEW-007: store lines 13240 and 13242, both stamped 22:26:27Z).
- case 2, the control: the same record with the two written at one instant.

Prints each case's episodes. Writes nothing.
"""
import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--factory", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(a.factory) / "scripts"))
    import silent_intervals as si

    cfg = si.load_config(si.CONFIG_DEFAULT)
    si.ACTORS = dict(cfg["actors"])
    si.set_resolve(cfg)
    day = datetime(2026, 12, 1, tzinfo=timezone.utc)

    def at(h, m=0, s=0.0):
        return day + timedelta(hours=h, minutes=m, seconds=s)

    def record(finish_at):
        rec = si.RepoRecord(name="one-slot", path=Path("."), max_parallel=1, dispatcher=True)
        t1 = si.Task(id="t1", name="X-1 the build that runs", source_file="cc_tasks/x1.md", created=at(8),
                     created_by="desktop")
        t1.states = [(at(8), "proposed", "desktop", ""), (at(10), "in_progress", "dispatcher", ""),
                     (at(13, 0, 0.05), "completed", "dispatcher", "")]
        t1.launches = [(at(10, 0, 5), "s1")]
        t1.finishes = [(finish_at, "merged", {})]
        t2 = si.Task(id="t2", name="X-2 the build that waits", source_file="cc_tasks/x2.md", created=at(9),
                     created_by="desktop")
        t2.states = [(at(9), "proposed", "desktop", "")]
        rec.tasks = {"t1": t1, "t2": t2}
        return rec

    sessions = {}
    for label, fin in (("case 1: completed at 13:00:00.05, dispatch_finished at 13:00:00.90", at(13, 0, 0.9)),
                       ("case 2 (control): both at 13:00:00.05", at(13, 0, 0.05))):
        print(label)
        eps = si.queue_history(record(fin), cfg, at(0), at(13, 0, 30), sessions)
        for e in eps:
            print(f"  episode {si.iso(e['start'])} to {si.iso(e['end']) or 'open'}: {e['hours']} h, "
                  f"{e.get('running')} of {e.get('slots')} slot(s) running, how: {e.get('how') or 'still waiting'}, "
                  f"waiting {e.get('waiting')}")
        long_ = [e for e in eps if e["hours"] > 1]
        print(f"  episodes over one hour: {len(long_)}")


if __name__ == "__main__":
    main()
