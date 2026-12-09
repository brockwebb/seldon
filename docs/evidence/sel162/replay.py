"""SEL-162 steps 2 and 4: the share of the week's tasks the recurring-fix class would have held, and the week replayed
under the new order.

Read only. Reads the four repositories' event stores and task files through the after-action's readers
(`docs/reviews/2026-12-06_after_action/evidence/lib.py`, window 2026-12-01T00:00Z to 2026-12-06T07:00Z), factory's
failure-class register (`factory/state/failure_classes.json`, as it stands; it is rewritten every tick), and judges
each task with the shipped code (`seldon.core.fix_first.judge`), so the replay is of the rule that ships.

**The register at filing.** The live rule reads the register as it stands at the pass. To replay a past pass, each
class's count is taken as the distinct tasks its `instance_list` holds dated before the task's filing, so a class
counted after the week does not admit a task that would not have been admitted then. The register's classes and keys
are today's: a class defined after the week is read as if it had existed (a limit, stated in the output).

**The order replayed.** Per repository, the launches that happened are the slots that freed (coordination-lane
launches, factory's `^OODA-`, use their own slot and are left out). Walking the slots in time:
1. a redrive of a task that had already finished once is finished work waiting to land (SEL-142's tier) and keeps
   its slot;
2. otherwise the first-filed class member that was filed by then and had not yet launched takes the slot;
3. otherwise the slot goes to the first-filed of the task that took it and the tasks a member displaced earlier.
A member never launches later than it did. Not modelled: a member's own holds (an `After:` edge, the spend band, a
premise), so its replayed wait is a lower bound; and slots that were idle (a member filed into an idle slot launched
at its next pass in fact, and keeps that time).

    python docs/evidence/sel162/replay.py [--min-seen N] [--register-now]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "reviews" / "2026-12-06_after_action" / "evidence"))
import lib  # noqa: E402
from seldon.core import dispatch as D  # noqa: E402
from seldon.core import fix_first as FF  # noqa: E402

REGISTER = lib.GITHUB / "factory" / "state" / "failure_classes.json"
LANE = {"factory": r"^OODA-\d+"}


def register_at(reg: dict, when: str | None) -> dict:
    """`FF.read_register`'s shape, each class's count being its distinct tasks with an instance before `when`."""
    out = {"keys": {}, "generated": f"{reg['generated']} counted before {when}", "error": None, "path": str(REGISTER)}
    for c in reg["classes"]:
        if not isinstance(c, dict) or c.get("candidate"):
            continue
        seen = {f"{i.get('repo')}:{i.get('code')}" for i in c.get("instance_list") or []
                if when is None or (i.get("at") or "") < when}
        entry = {"id": c.get("id"), "tasks": len(seen) if when is not None else int(c.get("instance_tasks") or 0)}
        for k in [c.get("id"), *(c.get("keys") or [])]:
            if isinstance(k, str) and k:
                out["keys"].setdefault(k, entry)
    return out


def med(xs):
    xs = [x for x in xs if x is not None]
    return (round(statistics.median(xs), 1), len(xs)) if xs else (None, 0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-seen", type=int, default=FF.MIN_SEEN_DEFAULT)
    ap.add_argument("--register-now", action="store_true", help="read the register as it stands, not at filing")
    args = ap.parse_args(argv)
    reg = json.loads(REGISTER.read_text())
    fx = {"min_seen": args.min_seen, "register": str(REGISTER), "register_path": REGISTER}
    print(f"register {REGISTER} generated {reg['generated']}, {len(reg['classes'])} classes; min_seen {args.min_seen}; "
          f"register read {'as it stands' if args.register_now else 'at each filing'}")
    import re
    all_rows = []
    for name in lib.REPOS:
        r = lib.Repo(name)
        lane = re.compile(LANE[name]) if name in LANE else None
        pop, rows = [], []
        for tk in r.tasks.values():
            first = tk["launches"][0]["timestamp"] if tk["launches"] else None
            if not (lib.in_window(tk["created"]) or lib.in_window(first)):
                continue
            text = r.task_text(tk) or ""
            kind = D._header_value(text, "Kind")
            if (kind and "filing" in kind.lower()) or tk["kind"].startswith("filing ("):
                continue
            if lane and lane.search(tk["name"] or ""):
                continue
            pop.append(tk)
            value = D._header_value(text, FF.HEADER)
            j = FF.judge(value, fx, register_at(reg, None if args.register_now else tk["created"])) if value else None
            row = {"repo": name, "id": tk["id"], "code": tk["code"], "filed": tk["created"], "launched": first,
                   "line": value is not None, "claims": bool(j and j["claims"]), "member": bool(j and j["member"]),
                   "reason": j and j["reason"], "key": j and j["key"], "seen": j and j["seen"],
                   "register_tasks": j and j["register_tasks"],
                   "lands": D._header_value(text, "Lands") is not None}
            rows.append(row)
        # ---- the share
        n = len(rows)
        mem = [x for x in rows if x["member"]]
        print(f"\n== {name}: {n} tasks in the window (filings and lane tasks left out)")
        print(f"   with a Failure class line: {sum(x['line'] for x in rows)}; claiming the class: "
              f"{sum(x['claims'] for x in rows)}; members: {len(mem)} ({100 * len(mem) / n:.0f}% of tasks)"
              if n else "   none")
        why = {}
        for x in rows:
            if x["claims"] and not x["member"]:
                why[x["reason"]] = why.get(x["reason"], 0) + 1
        if why:
            print(f"   claims ordered as ordinary work, by reason: {why}")
        print(f"   with a Lands header (finished-work tier, SEL-142): {sum(x['lands'] for x in rows)}")
        # ---- the replay
        launches = sorted((e["timestamp"], e["payload"]["task_id"]) for e in r.launches)
        finished_by = {}
        for e in r.finishes:
            finished_by.setdefault(e["payload"]["task_id"], e["timestamp"])
        slots = [(t, tid) for t, tid in launches
                 if not (lane and lane.search(r.tasks[tid]["name"] or ""))]
        filed = {tid: tk["created"] for tid, tk in r.tasks.items()}
        actual_first = {tid: (tk["launches"][0]["timestamp"] if tk["launches"] else None) for tid, tk in r.tasks.items()}
        members = sorted((x for x in rows if x["member"]), key=lambda x: x["filed"])
        member_ids = {x["id"] for x in members}
        new_launch, backlog, seen_launch = {}, [], set()
        for t, tid in slots:
            redrive = tid in seen_launch and finished_by.get(tid, "9") < t
            first_of = tid not in seen_launch
            seen_launch.add(tid)
            if redrive or not first_of:
                continue                                   # a relaunch keeps its slot (finished work first)
            waiting = [m for m in members if m["id"] not in new_launch and m["filed"] <= t
                       and (actual_first.get(m["id"]) or "9") >= t]
            if waiting:
                m = waiting[0]
                new_launch[m["id"]] = t
                if tid != m["id"] and tid not in member_ids:
                    backlog.append(tid)
                continue
            if tid in member_ids and tid in new_launch:    # an already-moved member's old slot goes to the backlog
                if backlog:
                    backlog.sort(key=lambda x: filed.get(x) or "")
                    new_launch[backlog.pop(0)] = t
                continue
            if tid in member_ids:
                new_launch[tid] = t
                continue
            if backlog:
                backlog.append(tid)
                backlog.sort(key=lambda x: filed.get(x) or "")
                new_launch[backlog.pop(0)] = t
            else:
                new_launch[tid] = t
        for x in rows:
            x["replay_launched"] = new_launch.get(x["id"], x["launched"])
            if x["member"] and x["launched"] and x["replay_launched"] and x["replay_launched"] > x["launched"]:
                x["replay_launched"] = x["launched"]
            end = lib.WINDOW_END
            x["wait_h"] = lib.hours(x["filed"], x["launched"] or end)
            x["replay_wait_h"] = lib.hours(x["filed"], x["replay_launched"] or end)
        for label, sel in (("members", [x for x in rows if x["member"]]),
                           ("others", [x for x in rows if not x["member"]])):
            a, na = med([x["wait_h"] for x in sel])
            b, nb = med([x["replay_wait_h"] for x in sel])
            print(f"   {label}: filed to launch, median h: actual {a} (n={na}), replayed {b} (n={nb})")
        if backlog:
            print(f"   displaced tasks with no later slot in the record: {len(backlog)} (their wait runs to the "
                  f"window's end)")
        all_rows += rows
    out = HERE / ("replay_rows.json" if args.min_seen == FF.MIN_SEEN_DEFAULT and not args.register_now
                  else f"replay_rows_min{args.min_seen}{'_now' if args.register_now else ''}.json")
    out.write_text(json.dumps(all_rows, indent=0))
    n = len(all_rows)
    m = sum(x["member"] for x in all_rows)
    print(f"\n== all four: {n} tasks, {m} members ({100 * m / n:.0f}%); rows written: {out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
