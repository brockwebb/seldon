"""SEL-294 Part A step 3: one whole run at a time on the machine, over the week 2026-12-17 to 12-24.

    PYTHONPATH=. python docs/evidence/mains_run_beside_the_queue/tools/simulate.py

Reads the event stores read-only; runs no test and calls no model. Every five minutes each repository with no session in
flight makes a pass, as launchd fires it. A pass starts a run when one is due (`full_every_s` on an idle pass,
`full_overdue_s` on any, a landing with `owed` on an idle pass once `owed_every_s` has passed since the last run started,
or any pass once that landing is a day old), and a trial at each stated release time. A started run waits for the
machine's one slot, first come first served. "Idle" is that no launch follows within the pass's own five minutes.

Two bounds on which landings carry `owed`, since SEL-293 landed on the day this was written: `low` counts the gates that
were whole for a cause a fresh table does not remove (the gate's configuration, a forced path, a conftest, a lock file);
`high` counts every landing. Seconds per run are the medians of the runs measured with a one-minute load of 25 or more
at their start or end, gate and recording together (repositories with no such run: twice the measured median), about twice
what the same run takes on a quiet machine. `seconds_x` scales them: 0.5 is quiet, 1.5 is low priority under that load
(`nice.txt`).
"""
import bisect
import json
import statistics
from datetime import datetime, timedelta
from pathlib import Path

from seldon.core.stations import finish_landed

GITHUB = Path("/Users/brock/GitHub")
STORES = {"seldon": "seldon/.git/seldon/events.jsonl", "factory": "factory/.git/seldon/events.jsonl",
          "squiddy": "squiddy/seldon_events.jsonl", "critical-thinking-ai": "critical-thinking-ai/seldon_events.jsonl"}
TRIALS = ("factory", "critical-thinking-ai")
WHOLE = ("dispatch_finished", "dispatch_launched", "gate_run", "gate_reach_recorded", "release_trial")
KEPT = ("coverage_forced", "gate_config_changed", "conftest", "full_path")
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
A, B = ts("2026-12-17T16:00:00Z"), ts("2026-12-24T16:00:00Z")
TICK, DAY = 300, 86400


def read(path):
    out = []
    for line in path.open(encoding="utf-8"):
        if any(k in line for k in WHOLE):
            e = json.loads(line)
            if e.get("event_type") in WHOLE:
                out.append((ts(e["timestamp"]), e["event_type"], e.get("payload") or {}, e["event_id"]))
    return sorted(out, key=lambda x: x[0])


def seconds(events):
    """(whole run, trial) seconds under load."""
    runs = [(t, p) for t, k, p, _ in events if k == "gate_run" and p.get("call_site") == "scheduled"
            and p.get("seconds", 0) > 60 and t > ts("2026-12-10T00:00:00Z")]
    recs = [p["wall_s"] for t, k, p, _ in events if k == "gate_reach_recorded" and p.get("wall_s")]
    loaded = [p["seconds"] for _, p in runs if max(p.get("load1_start") or 0, p.get("load1_end") or 0) >= 25]
    trials = [p["seconds"] for t, k, p, _ in events if k == "release_trial" and p.get("step") == "gate"]
    trial = statistics.median(trials[-6:]) if trials else 0
    gate = statistics.median(loaded) if loaded else 2 * statistics.median([p["seconds"] for _, p in runs]) if runs else trial
    rec = 2 * statistics.median(recs) if recs else 1.5 * gate
    return gate + rec, trial


def load():
    world = {}
    for name, rel in STORES.items():
        ev = read(GITHUB / rel)
        gates = {i: p for _, k, p, i in ev if k == "gate_run"}
        launches = [t for t, k, _, _ in ev if k == "dispatch_launched"]
        spans, landings = [], []
        for t, k, p, _ in ev:
            if k != "dispatch_finished":
                continue
            i = bisect.bisect(launches, t) - 1
            if i >= 0:
                spans.append((launches[i], t))
            if A <= t < B and finish_landed(p):
                g = (p.get("merge") or {}).get("gate_evidence") or {}
                q = gates.get(g.get("event_id") or (g.get("gate") or {}).get("gate_run")) or {}
                landings.append((t, any(str(r).startswith(KEPT) for r in q.get("reasons") or [])))
        world[name] = {"spans": sorted(spans), "launches": launches, "landings": landings, "s": seconds(ev)}
    return world


def simulate(world, which, owed_every_s, factor=1.0):
    state = {n: {"start": A - timedelta(hours=12), "busy": False, "slot": None} for n in world}
    queue, free_at, count, waits, used = [], A, {n: 0 for n in world}, [], 0.0
    trials = {n: 0 for n in world}
    now = A
    while now < B:
        if queue and free_at <= now:
            asked, n, kind = queue.pop(0)
            s = factor * world[n]["s"][kind == "trial"]
            waits.append((now - asked).total_seconds())
            used += s
            free_at = now + timedelta(seconds=s)
            state[n]["ends"] = free_at
            if kind == "run":
                state[n]["start"] = now
                count[n] += 1
            else:
                trials[n] += 1
        for n, w in world.items():
            st = state[n]
            if st["busy"] and st.get("ends") and st["ends"] <= now and not any(q[1] == n for q in queue):
                st["busy"], st["ends"] = False, None
            if st["busy"] or any(a <= now < b for a, b in w["spans"]):
                continue
            i = bisect.bisect(w["launches"], now)
            idle = i >= len(w["launches"]) or (w["launches"][i] - now).total_seconds() > TICK
            age = (now - st["start"]).total_seconds()
            owed = [t for t, kept in w["landings"] if st["start"] <= t <= now and (kept or which == "high")]
            due = age > 2 * DAY or (idle and age > DAY) or (
                bool(owed) and ((idle and age > owed_every_s) or (now - owed[0]).total_seconds() > DAY))
            slot = now.replace(hour=now.hour // 6 * 6, minute=0, second=0, microsecond=0)
            trial = n in TRIALS and st["slot"] != slot
            if due or trial:
                st["busy"], st["ends"] = True, None
                if due:
                    queue.append((now, n, "run"))
                if trial:
                    st["slot"] = slot
                    queue.append((now, n, "trial"))
        now += timedelta(seconds=TICK)
    waits.sort()
    return {"landings": which, "seconds_x": factor, "owed_every_h": owed_every_s / 3600, "runs": count, "trials": trials,
            "slot_used": round(used / (B - A).total_seconds(), 2), "wait_median_h": round(statistics.median(waits) / 3600, 1),
            "wait_p90_h": round(waits[int(.9 * len(waits))] / 3600, 1), "wait_max_h": round(waits[-1] / 3600, 1),
            "still_waiting": len(queue)}


if __name__ == "__main__":
    world = load()
    for n, w in world.items():
        print(n, "landings", len(w["landings"]), "owed for a cause a fresh table keeps", sum(k for _, k in w["landings"]),
              "run s", round(w["s"][0]), "trial s", round(w["s"][1]))
    for factor in (0.5, 1.0, 1.5):
        for which in ("low", "high"):
            for h in (0, 6, 12) if factor == 1.0 else (12,):
                print(json.dumps(simulate(world, which, h * 3600, factor)))
