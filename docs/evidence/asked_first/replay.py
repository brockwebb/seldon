"""SEL-295 Part A step 1: 14 days of launches replayed with work he asked for ahead of the rest.

Read only. SEL-162's replay (`docs/evidence/sel162/replay.py`) is the form: the after-action's readers
(`docs/reviews/2026-12-06_after_action/evidence/lib.py`), the launch slots that happened kept, coordination-lane tasks
left out, a relaunch keeping its slot, and each task judged by the code that ships (`seldon.core.asked_first.judge`,
`seldon.core.fix_first.judge` with the register's count at the task's filing).

**What is different from SEL-162's: a task's own holds are read from the record.** That replay ignored them, so its
waits were a lower bound. Here a task is taken to be ready from its filing, or, when a task that today's order puts
BEHIND it took a slot while it waited, from just after the last such slot: something (a predecessor, a premise, an
overlap, the band) was holding it then. With those ready times today's order replays to the launches that happened,
exactly, which the script asserts; the new order is then replayed over the same slots and the same ready times.

**The order today** has the recurring-fix class in seldon and factory only; **the new order** has it in all four.

Limits, stated in the output's reader (`replay.md`): slots keep their times, though a different task would have run for
a different time; a hold is known only from slots given to later work, so a task may have been held where nothing shows
it; tasks never launched by the window's end are counted and left out; edges a person wrote by hand are part of what
happened, so they are inside today's order.

    python docs/evidence/asked_first/replay.py > docs/evidence/asked_first/replay.out.txt
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "reviews" / "2026-12-06_after_action" / "evidence"))
import lib  # noqa: E402
from seldon.core import asked_first as AF  # noqa: E402
from seldon.core import dispatch as D  # noqa: E402
from seldon.core import fix_first as FF  # noqa: E402

lib.WINDOW_START, lib.WINDOW_END = "2026-12-11T00:00:00Z", "2026-12-25T00:00:00Z"
REGISTER = lib.GITHUB / "factory" / "state" / "failure_classes.json"
LANE = {"factory": re.compile(r"^OODA-\d+")}
FIXES_TODAY = {"seldon", "factory"}
FX = {"min_seen": FF.MIN_SEEN_DEFAULT, "register": str(REGISTER), "register_path": REGISTER}


def register_at(reg: dict, when: str) -> dict:
    """`FF.read_register`'s shape, each class counting its distinct tasks with an instance before `when` (SEL-162's)."""
    out = {"keys": {}, "generated": reg["generated"], "error": None, "path": str(REGISTER)}
    for c in reg["classes"]:
        if c.get("candidate"):
            continue
        seen = {f"{i.get('repo')}:{i.get('code')}" for i in c.get("instance_list") or [] if (i.get("at") or "") < when}
        for k in [c.get("id"), *(c.get("keys") or [])]:
            if k:
                out["keys"].setdefault(k, {"id": c.get("id"), "tasks": len(seen)})
    return out


def tier(row: dict, new: bool) -> int:
    if row["fix"] and (new or row["repo"] in FIXES_TODAY):
        return 0
    return 1 if (new and row["asked"]) else 2


def key(row: dict, new: bool) -> tuple:
    return (tier(row, new), row["filed"], row["id"])


def replay(rows: dict, slots: list, ready: dict, new: bool) -> dict:
    """`{task id: launch time}`: each slot to the first in the order that is ready then."""
    out, waiting = {}, set(rows)
    for t, taker in slots:
        able = [rows[i] for i in waiting if rows[i]["filed"] <= t and ready[i] < t]
        pick = min(able, key=lambda r: key(r, new))["id"] if able else taker
        out[pick] = t
        waiting.discard(pick)
    return out


def readiness(rows: dict, slots: list) -> dict:
    """From when each task could launch: `""` (its filing), or the last slot given to work today's order puts behind
    it while it waited."""
    launched = {tid: t for t, tid in slots}
    ready = {}
    for i, r in rows.items():
        ready[i] = max((t for t, taker in slots if r["filed"] <= t < launched[i]
                        and key(rows[taker], False) > key(r, False)), default="")
    return ready


def spread(xs: list) -> str:
    if not xs:
        return "n=0"
    p80 = xs[0] if len(xs) == 1 else statistics.quantiles(xs, n=5, method="inclusive")[3]
    return f"n={len(xs):3d}  median {statistics.median(xs):5.1f}  80th {p80:5.1f}  longest {max(xs):6.1f}"


def main() -> int:
    reg = json.loads(REGISTER.read_text())
    print(f"window {lib.WINDOW_START} to {lib.WINDOW_END}; hours from filing to first launch; register generated "
          f"{reg['generated']}")
    saved, narrow_missed = [], []
    for name in lib.REPOS:
        r = lib.Repo(name)
        lane, rows, never = LANE.get(name), {}, 0
        for tk in r.tasks.values():
            if lane and lane.search(tk["name"] or ""):
                continue
            first = tk["launches"][0]["timestamp"] if tk["launches"] else None
            text = r.task_text(tk) or ""
            asked = AF.judge(text, AF.load(None))
            if not lib.in_window(tk["created"]):
                if not lib.in_window(first):
                    continue
            elif asked and not AF._opens(["Desktop thread"]).match(D._header_value(text, "Authored by") or ""):
                narrow_missed.append(f"{name} {tk['code']}: {asked['header']}: {asked['value'][:60]}")
            if first is None or not lib.in_window(first):
                never += 1
                continue
            value = D._header_value(text, FF.HEADER)
            rows[tk["id"]] = {"id": tk["id"], "repo": name, "code": tk["code"], "filed": tk["created"],
                              "launched": first, "asked": bool(asked),
                              "fix": bool(value and FF.judge(value, FX, register_at(reg, tk["created"]))["member"])}
        slots = sorted((x["launched"], x["id"]) for x in rows.values())
        ready = readiness(rows, slots)
        today, new = replay(rows, slots, ready, False), replay(rows, slots, ready, True)
        off = [rows[i]["code"] for i, t in today.items() if t != rows[i]["launched"]]
        assert not off, f"{name}: today's order does not replay to what happened: {off}"
        for i, x in rows.items():
            x["wait_h"], x["new_wait_h"] = lib.hours(x["filed"], x["launched"]), lib.hours(x["filed"], new[i])
        print(f"\n== {name}: {len(rows)} launched ({sum(x['asked'] for x in rows.values())} asked, "
              f"{sum(x['fix'] for x in rows.values())} recurring fixes); {never} not launched, left out")
        for label, sel in (("asked", lambda x: x["asked"]), ("the rest", lambda x: not x["asked"])):
            part = [x for x in rows.values() if sel(x)]
            print(f"   {label:8s} today  {spread([x['wait_h'] for x in part])}")
            print(f"   {'':8s} new    {spread([x['new_wait_h'] for x in part])}")
        moved = sorted((x for x in rows.values() if abs(x["wait_h"] - x["new_wait_h"]) >= 1),
                       key=lambda x: x["new_wait_h"] - x["wait_h"])
        for x in moved[:6] + moved[6:][-6:]:
            print(f"      {x['code']:12s} {'asked' if x['asked'] else 'rest ':5s} {x['wait_h']:6.1f} -> "
                  f"{x['new_wait_h']:6.1f}")
        saved += rows.values()
    print(f"\nHis tasks filed in the window that 'Authored by: Desktop thread' alone would have missed: "
          f"{len(narrow_missed)}")
    for m in narrow_missed:
        print("   ", m)
    (HERE / "replay_rows.json").write_text(json.dumps(saved, indent=0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
