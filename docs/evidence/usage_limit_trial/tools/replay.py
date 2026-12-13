"""SEL-237 Part A step 6: replay 2026-12-12 over the record with the built code.

The limit's answers are step 2's readings: refused from 08:15:52Z (the record written 08:40:27Z by OODA-382), and
serving from his reset R, which no reading dates (before.md section 2): R is at or before 17:15Z (FCT-23 line 10) and
"during the morning" EST. Replayed for R = 17:15:00Z (the bound on record) and R = 13:00:00Z (the morning's earliest
hour), and once with the interval as configured in the registry.

Two dispatchers fire as the logs show: factory every 316 s from 08:45:35Z (its median fire to fire, DIAG-010
episodes.md) and seldon every 300 s from 09:11:59Z (its first pass that printed the hold). A trial's launch is 15 s
after its pass's claim (OODA-382: claim 08:40:14.9Z, CLI start 08:40:21.4Z, rounded up); a refused launch finishes 21 s
after its claim (OODA-382); a served session's first model turn is in its first seconds, and its inspector ticks every
`poll_interval_s` = 300 s (seldon.yaml), so a served trial is retired at its first tick, 300 s after launch.

Runs the module itself (`seldon.core.usage_limit`, this branch) on a temporary record; writes nothing else.
"""
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, "/Users/brock/GitHub/seldon/.claude/worktrees/typed-sparking-hippo")
from seldon.core import usage_limit as UL  # noqa: E402

Z = timezone.utc
FIRST = datetime(2026, 12, 12, 8, 40, 27, tzinfo=Z)
END = datetime(2026, 12, 12, 22, 10, 0, tzinfo=Z)        # the rename by hand
POLL = 300
LIMIT = {"status": "rejected", "rate_limit_type": "seven_day", "resets_at": "2026-12-19T02:00:00Z",
         "resets_at_epoch": 1797645600, "overage_status": "rejected"}


def run(reset: datetime, every: int) -> dict:
    clock = {"now": FIRST}
    UL.now = lambda: clock["now"]
    path = Path(tempfile.mkdtemp()) / UL.RECORD_FILE
    UL.remember(LIMIT, {"project": "/x/factory", "task_id": "d0733a11"}, path)
    passes = []
    for name, start, step in (("factory", datetime(2026, 12, 12, 8, 45, 35, tzinfo=Z), 316),
                              ("seldon", datetime(2026, 12, 12, 9, 11, 59, tzinfo=Z), 300)):
        t = start
        while t < END:
            passes.append((t, name))
            t += timedelta(seconds=step)
    passes.sort()
    events, held_passes, n = [], 0, 0
    for at, name in passes:
        clock["now"] = at
        got = UL.hold(path, project=f"/x/{name}", every_s=every, at=at)
        if got is None:
            break
        if not got["trial"]:
            held_passes += 1
            continue
        n += 1
        launch = at + timedelta(seconds=15)
        child = f"trial{n}"
        UL.bind_trial(path, project=f"/x/{name}", task_id=f"{n:08d}", child_session_id=child, at=launch)
        if launch < reset:
            clock["now"] = at + timedelta(seconds=21)
            UL.remember(LIMIT, {"project": f"/x/{name}", "task_id": f"{n:08d}", "child_session_id": child}, path)
            events.append({"trial": n, "by": name, "claimed": at.isoformat(), "answer": "refused"})
            continue
        tick = launch + timedelta(seconds=POLL)
        clock["now"] = tick
        lift = UL.observe_trial(path, child_session_id=child,
                                lines=[json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-5"}})],
                                repository=name, task_id=f"{n:08d}", at=tick)
        events.append({"trial": n, "by": name, "claimed": at.isoformat(), "answer": "served", "lift": lift})
        break
    lift = events[-1].get("lift") if events else None
    return {"reset": reset.isoformat(), "every_s": every, "passes_held": held_passes, "trials": events,
            "retired_at": lift and lift["lifted_at"], "held_s": lift and lift["held_s"],
            "stale_s": lift and lift["stale_s"],
            "stale_after_reset_s": lift and int((datetime.strptime(lift["lifted_at"], "%Y-%m-%dT%H:%M:%SZ")
                                                 .replace(tzinfo=Z) - reset).total_seconds()),
            "found_stale_after_reset_s": int((END - reset).total_seconds())}


every = UL.trial_every_s()
out = [run(datetime(2026, 12, 12, 17, 15, 0, tzinfo=Z), every),
       run(datetime(2026, 12, 12, 13, 0, 0, tzinfo=Z), every)]
print(json.dumps(out, indent=1, default=str))
