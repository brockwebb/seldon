"""SEL-208 Part A step 1: replay the proposed due rule (the scheduled run is ALSO due by the reach table's age) at every
dispatcher pass in a window, beside R38's rule as it stands today.

It extends DIAG-008's `schedule_replay.py` (the anchors of today's rule, read from `gate_run` records) and `passes.py`
(the pass log's blocks and their `nothing launched (... R running)` counts), copied unchanged beside it. Read-only: it
reads the event store, the pass logs and git (main's reflog and commit times, in the tree it is run from) and writes
only to stdout. It imports nothing from seldon, so the reading does not depend on the code it is about.

The two rules, at a pass at time t:

* **today** (`gate_plan.scheduled_due` at base `a0586e88`): the anchor is the newer of the newest scheduled run (any
  outcome) and the newest passing full gate at any call site; due on a pass with no session in flight once the anchor
  is older than `full_overdue_s`, or older than `full_every_s` when nothing is eligible.
* **proposed** (SEL-208 step 3): the table's age is the commit time of main's head at t less the commit time of the
  commit the table was recorded on (`gate_reach.load`'s clock, with main's head for the fork). When no scheduled run of
  any outcome is newer than `full_every_s`: past `full_every_s`, due on a pass with no session in flight; past
  `max_age_s`, the pass launches nothing new, and the run starts on the first pass with none in flight.

Sessions in flight at a pass: the count the pass printed (`nothing launched (N open, C candidate(s), R running)`, or
0 for `nothing eligible`), else the store's `dispatch_launched` records with no `dispatch_finished` of the same task
before t. Main's head at t: the newest entry of main's reflog at or before t.

After the first firing the record is counterfactual (the run would have taken the lease for `--run-s` seconds and the
hold would have stopped launches that did happen). The replay goes on with a simulated table recorded on main's head
at each firing and landing `--run-s` later, and reports, for every gate the store records in the window, the table age
its fork would have met: the measure of "no fork in the window would have met a table older than max_age_s".

    python due_replay.py <events.jsonl> <since ISO> <until ISO> <table recorded commit> <pass log> [<pass log> ...]
        [--full-every-s 86400] [--full-overdue-s 172800] [--max-age-s 172800] [--run-s 5640] [--branch main]
"""
import argparse
import bisect
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone

FIRE = re.compile(r"^=== (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) \| seldon-dispatch fire")
NOTHING = re.compile(r"^nothing launched \((\d+) open, (\d+) candidate\(s\), (\d+) running\)")


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).isoformat()[:19] + "Z"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


_ct_cache: dict = {}


def commit_time(rev: str) -> int:
    if rev not in _ct_cache:
        _ct_cache[rev] = int(git("show", "-s", "--format=%ct", rev).strip())
    return _ct_cache[rev]


def main_heads(branch: str) -> list:
    """`[(unix time main moved, sha)]`, oldest first, from main's reflog."""
    out = []
    for line in git("reflog", "show", "--date=unix", "--format=%H %gd", branch).splitlines():
        sha, sel = line.split()
        out.append((int(sel.split("@{")[1].rstrip("}")), sha))
    return sorted(out)


def head_at(heads: list, t: datetime) -> str | None:
    i = bisect.bisect_right([x[0] for x in heads], t.timestamp()) - 1
    return heads[i][1] if i >= 0 else None


def read_passes(paths: list) -> list:
    """DIAG-008 `passes.py`'s parse: one block per fire, with the printed running count where the pass printed one."""
    blocks = []
    for path in paths:
        cur = None
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                m = FIRE.match(line)
                if m:
                    cur = {"at": m.group(1), "kind": "other", "running": None}
                    blocks.append(cur)
                    continue
                if cur is None:
                    continue
                m = NOTHING.match(line)
                if m:
                    cur.update(kind="nothing_launched", running=int(m.group(3)))
                elif line.startswith("launching ") or " launching " in line[:40]:
                    cur["kind"] = "launched"
                elif line.startswith("nothing eligible"):
                    cur.update(kind="nothing_eligible", running=0)
                elif line.startswith("scheduled gate:"):
                    cur["scheduled"] = line.strip()[:200]
                elif "lease" in line and ("held" in line or "could not take" in line) and cur["kind"] == "other":
                    cur["kind"] = "lease_held"
    seen, out = set(), []
    for b in sorted(blocks, key=lambda b: b["at"]):
        if b["at"] not in seen:
            seen.add(b["at"])
            out.append(b)
    return out


def read_store(path: str) -> dict:
    gates, launches, finishes = [], [], []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            t, when, p = e.get("event_type"), e.get("timestamp") or "", e.get("payload") or {}
            if not when:
                continue
            if t == "gate_run":
                gates.append({"at": ts(when), "line": n, "site": p.get("call_site"), "tier": p.get("tier"),
                              "outcome": p.get("outcome"), "task": (p.get("task_id") or "")[:8],
                              "fork": p.get("fork") or "", "reasons": p.get("reasons") or [p.get("reason")]})
            elif t == "dispatch_launched":
                launches.append((ts(when), p.get("task_id")))
            elif t == "dispatch_finished":
                finishes.append((ts(when), p.get("task_id")))
    return {"gates": gates, "launches": launches, "finishes": finishes}


def in_flight_from_store(store: dict, t: datetime) -> int:
    live = {}
    for when, tid in sorted(store["launches"] + [(w, ("fin", x)) for w, x in store["finishes"]], key=lambda x: x[0]):
        if when >= t:
            break
        if isinstance(tid, tuple):
            live.pop(tid[1], None)
        else:
            live[tid] = when
    # A launch older than two days with no finish is a record the store never closed, not a session.
    return sum(1 for w in live.values() if (t - w).total_seconds() < 2 * 86400)


def today_due(store: dict, t: datetime, idle: bool, a) -> str | None:
    anchors = [g["at"] for g in store["gates"] if g["at"] <= t and
               (g["site"] == "scheduled" or (g["tier"] == "full" and g["outcome"] == "pass"))]
    if not anchors:
        return "never" if idle else None
    age = (t - max(anchors)).total_seconds()
    if age > a.full_overdue_s:
        return f"overdue (anchor {iso(max(anchors))}, {age / 3600:.1f} h)"
    if idle and age > a.full_every_s:
        return f"due (anchor {iso(max(anchors))}, {age / 3600:.1f} h)"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("events")
    ap.add_argument("since")
    ap.add_argument("until")
    ap.add_argument("table_commit")
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--full-every-s", type=int, default=86400)
    ap.add_argument("--full-overdue-s", type=int, default=172800)
    ap.add_argument("--max-age-s", type=int, default=172800)
    ap.add_argument("--run-s", type=int, default=5640,
                    help="how long a scheduled run holds the lease: the gate (1,680 s, R36's median) and the "
                         "re-record (3,960 s, SEL-175's whole recording)")
    ap.add_argument("--branch", default="main")
    a = ap.parse_args()
    since, until = ts(a.since), ts(a.until)
    store = read_store(a.events)
    heads = main_heads(a.branch)
    passes = [b for b in read_passes(a.logs) if since <= ts(b["at"]) <= until]
    table_ct = commit_time(a.table_commit)
    print(f"window {iso(since)} to {iso(until)}: {len(passes)} pass(es)")
    print(f"table recorded on {a.table_commit[:10]}, commit time {iso(datetime.fromtimestamp(table_ct, timezone.utc))}"
          f"; full_every_s {a.full_every_s}, full_overdue_s {a.full_overdue_s}, max_age_s {a.max_age_s}, "
          f"run_s {a.run_s}")
    sched_real = [g["at"] for g in store["gates"] if g["site"] == "scheduled"]
    print(f"scheduled runs on record (any time): {len(sched_real)} {[iso(x) for x in sched_real]}\n")

    # The proposed rule, with its counterfactual runs simulated.
    tables = [(since, table_ct, a.table_commit[:10])]   # (landed at, recorded commit time, recorded sha)
    last_sched = max([x for x in sched_real if x <= since], default=None)
    fires, held, today_hits, rows = [], [], [], []
    counts = {"no_session": 0, "fires_possible": 0}
    for b in passes:
        t = ts(b["at"])
        running = b["running"] if b["running"] is not None else in_flight_from_store(store, t)
        src = "log" if b["running"] is not None else "store"
        head = head_at(heads, t)
        cur = [x for x in tables if x[0] <= t][-1]
        age = commit_time(head) - cur[1]
        recent = last_sched is not None and (t - last_sched).total_seconds() <= a.full_every_s
        decision = None
        if not recent and age > a.max_age_s:
            decision = "fire (past max_age_s)" if running == 0 else "hold: no new launch"
        elif not recent and age > a.full_every_s and running == 0:
            decision = "fire (past full_every_s, none in flight)"
        idle = b["kind"] == "nothing_eligible"
        td = today_due(store, t, idle, a) if running == 0 else None
        counts["no_session"] += running == 0
        if td:
            today_hits.append((b["at"], td, b.get("scheduled")))
        if decision and decision.startswith("fire"):
            fires.append((b["at"], decision, head[:10], age, running, src, b["kind"]))
            last_sched = t
            tables.append((t + timedelta(seconds=a.run_s), commit_time(head), head[:10]))
        elif decision:
            held.append((b["at"], age, running, b["kind"]))
        rows.append((b["at"], b["kind"], running, src, head[:10], age, decision or "-", td or "-"))

    print("every pass: time, kind, sessions in flight (source), main's head, table age on the planner's clock (s), "
          "the proposed rule, today's rule")
    for r in rows:
        print(f"  {r[0]} {r[1]:17s} {r[2]} ({r[3]:5s}) {r[4]} age {r[5]:7d}  {r[6]:42s}  today: {r[7]}")

    print(f"\npasses with no session in flight: {counts['no_session']} of {len(passes)}")
    print(f"\ntoday's rule due on a pass with no session in flight: {len(today_hits)}")
    for at, why, line in today_hits:
        print(f"  {at} {why}; the pass printed a scheduled-gate line: {line or 'NO'}")
    print(f"\nthe proposed rule fires: {len(fires)}")
    for at, why, head, age, running, src, kind in fires:
        print(f"  {at} {why}: main {head}, table age {age} s ({age / 3600:.2f} h), {running} in flight ({src}), "
              f"pass {kind}")
    print(f"passes the proposed rule holds (past max_age_s, a session in flight): {len(held)}")
    for at, age, running, kind in held[:20]:
        print(f"  {at} age {age} s, {running} in flight, pass {kind}")

    print("\nevery gate the store records in the window: the age of the table its fork met, as it was and under the "
          "proposed rule (the fork's commit time less the table's, the table being the newest one landed on main "
          "before the fork's commit landed)")
    stale_real = stale_sim = n = 0
    for g in store["gates"]:
        if not (since <= g["at"] <= until) or not g["fork"]:
            continue
        try:
            fct = commit_time(g["fork"])
        except subprocess.CalledProcessError:
            continue
        n += 1
        f_at = datetime.fromtimestamp(fct, timezone.utc)
        real_age = fct - table_ct
        sim = [x for x in tables if x[0] <= max(f_at, since)][-1]
        sim_age = fct - sim[1]
        stale_real += real_age > a.max_age_s
        stale_sim += sim_age > a.max_age_s
        print(f"  {iso(g['at'])} line {g['line']} {g['site']:10s} {g['task'] or '-':8s} {g['tier']:6s} fork "
              f"{g['fork'][:10]} as it was {real_age:7d} s{' STALE' if real_age > a.max_age_s else '      '}  "
              f"proposed {sim_age:7d} s (table {sim[2]}){' STALE' if sim_age > a.max_age_s else ''}")
    print(f"\ngates in the window: {n}; forks that met a table past max_age_s: as it was {stale_real}, under the "
          f"proposed rule {stale_sim}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
