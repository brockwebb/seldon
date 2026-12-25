"""SEL-297 ADDENDUM 02 section 2: main's whole runs a week, and the longest gap between two, with and without a daily rule.

    PYTHONPATH=. python docs/evidence/map_redrawn_where_out_of_date/tools/runs_a_week.py

SEL-294's simulation (`docs/evidence/mains_run_beside_the_queue/tools/simulate.py`: the same week, passes, sessions,
landings, trials and one slot) at its middle setting, owed landings at most every 12 hours. It never held the table's
age as a cause, so its own count is the one without the age rule. `daily` adds: on any pass, once main's newest
scheduled run started over a day ago and a change has landed since.
"""
import bisect
import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mains_run_beside_the_queue" / "tools"))
import simulate as M  # noqa: E402

A, B, TICK, DAY = M.A, M.B, M.TICK, M.DAY


def run(world, which, daily, owed_every_s=43200):
    state = {n: {"start": A - timedelta(hours=12), "busy": False, "ends": None, "slot": None} for n in world}
    queue, free_at, used, now = [], A, 0.0, A
    starts = {n: [state[n]["start"]] for n in world}
    while now < B:
        if queue and free_at <= now:
            n, kind = queue.pop(0)
            s = world[n]["s"][kind == "trial"]
            used += s
            free_at = now + timedelta(seconds=s)
            state[n]["ends"] = free_at
            if kind == "run":
                state[n]["start"] = now
                starts[n].append(now)
        for n, w in world.items():
            st = state[n]
            if st["busy"] and st["ends"] and st["ends"] <= now and not any(q[0] == n for q in queue):
                st["busy"], st["ends"] = False, None
            if st["busy"] or any(a <= now < b for a, b in w["spans"]):
                continue
            i = bisect.bisect(w["launches"], now)
            idle = i >= len(w["launches"]) or (w["launches"][i] - now).total_seconds() > TICK
            age = (now - st["start"]).total_seconds()
            since = [t for t, _ in w["landings"] if st["start"] <= t <= now]
            owed = [t for t, kept in w["landings"] if st["start"] <= t <= now and (kept or which == "high")]
            due = (age > 2 * DAY or (idle and age > DAY) or (daily and age > DAY and since) or (
                owed and ((idle and age > owed_every_s) or (now - owed[0]).total_seconds() > DAY)))
            slot = now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
            trial = n in M.TRIALS and st["slot"] != slot
            if due or trial:
                st["busy"], st["ends"] = True, None
                if due:
                    queue.append((n, "run"))
                if trial:
                    st["slot"] = slot
                    queue.append((n, "trial"))
        now += timedelta(seconds=TICK)
    gaps = {n: round(max((b - a).total_seconds() for a, b in zip(s, s[1:] + [B])) / 3600) for n, s in starts.items()}
    return {"owed_landings": which, "daily": daily, "runs": {n: len(s) - 1 for n, s in starts.items()},
            "longest_gap_h": gaps, "slot_used": round(used / (B - A).total_seconds(), 2)}


if __name__ == "__main__":
    world = M.load()
    for which in ("low", "high"):
        for daily in (False, True):
            print(json.dumps(run(world, which, daily)))
