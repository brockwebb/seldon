"""SEL-213 step 4: the after-action window replayed under the recurring-class hold.

Read only. Reads the four repositories' event stores and task files through the after-action's readers
(`docs/reviews/2026-12-06_after_action/evidence/lib.py`, window 2026-12-01T00:00Z to 2026-12-06T07:00Z), factory's
failure-class register through SEL-162's reader (`seldon.core.fix_first.read_register`), and decides the hold with the
shipped code (`seldon.core.recurring_hold.evaluate`), so the replay is of the rule that ships.

**The register at a moment.** The live rule reads the register as it stands at the pass. To replay a past pass at
time t, each class keeps only the instances dated at or before t, and its `cause.in_place` only if it is at or before
t. The register's classes and keys are today's (a limit, as in SEL-162's replay).

**A launch the hold would have held.** Every `dispatch_launched` in the window of a task that is a build (the
after-action's `kind_of`), not a coordination-lane task (factory `^OODA-`), not finished work waiting to land (a
launch after the task's own earlier `dispatch_finished`, SEL-142's tier as SEL-162's replay reads it), and not a member
of SEL-162's recurring-fix class (judged with `fix_first.judge` on the register at the task's filing). It is held when
`evaluate` at the launch's time holds any class.

**Holds placed.** Each run of consecutive replay moments (launches and instances, in time order) at which some class
is held, per repository.

**Recurrences after the threshold.** The distinct tasks (`repo:code`) that met a class while that class was already
held, i.e. instances beyond the count inside the window. **Prevented** is the share of those whose task's first launch
in the window is a launch the hold would have held: a held task does not run, so it cannot meet the class then. Not
modelled: a held launch runs later, after the hold ends, and may meet the class then (so "prevented" is an upper
reading); and the hold's own effect on when later instances happen.

    python docs/evidence/recurring_class_hold/replay.py [--count N --window-h H --scope repository|all] [--grid]
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs" / "reviews" / "2026-12-06_after_action" / "evidence"))
import lib  # noqa: E402
from seldon.core import dispatch as D  # noqa: E402
from seldon.core import fix_first as FF  # noqa: E402
from seldon.core import recurring_hold as RH  # noqa: E402

REGISTER = lib.GITHUB / "factory" / "state" / "failure_classes.json"
LANE = {"factory": re.compile(r"^OODA-\d+")}
FX = {"min_seen": FF.MIN_SEEN_DEFAULT, "register": str(REGISTER), "register_path": REGISTER}


def at(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def register_at(reg: dict, t: str) -> dict:
    """`read_register`'s `classes` as they stood at `t`: instances at or before it, a fix in place by it."""
    classes = []
    for c in reg["classes"]:
        inst = [i for i in c["instances"] if i["at"] <= t]
        if inst:
            classes.append({**c, "instances": inst, "in_place": c["in_place"] if (c["in_place"] or "9") <= t else None})
    return {"classes": classes, "error": None}


def register_keys_at(reg_raw: dict, t: str) -> dict:
    """SEL-162's replay reading for membership: each class's count is its distinct tasks with an instance before t."""
    out = {"keys": {}, "generated": f"counted before {t}", "error": None, "path": str(REGISTER)}
    for c in reg_raw["classes"]:
        seen = {f"{i['repo']}:{i['code']}" for i in c["instances"] if i["at"] < t}
        entry = {"id": c["id"], "tasks": len(seen)}
        for k in c["keys"]:
            out["keys"].setdefault(k, entry)
    return out


def replay(reg: dict, repos: dict, count: int, window_h: float, scope: str, verbose: bool) -> dict:
    hold = {"count": count, "window_h": window_h, "scope": scope}
    totals = {}
    for name, r in repos.items():
        lane = LANE.get(name)
        moments = []                      # (time, kind, payload)
        build_launches = []
        finished_at = {}
        for e in r.finishes:
            finished_at.setdefault(e["payload"]["task_id"], e["timestamp"])
        members = {}
        for e in sorted(r.launches, key=lambda e: e["timestamp"]):
            t = e["timestamp"]
            if not lib.in_window(t):
                continue
            tk = r.tasks[e["payload"]["task_id"]]
            if tk["kind"] != "build" or (lane and lane.search(tk["name"] or "")):
                continue
            if finished_at.get(tk["id"], "9") < t:
                continue                  # finished work waiting to land goes, held or not
            if tk["id"] not in members:
                value = D._header_value(r.task_text(tk) or "", FF.HEADER)
                members[tk["id"]] = bool(value) and FF.judge(value, FX, register_keys_at(reg, tk["created"]))["member"]
            if members[tk["id"]]:
                continue                  # the recurring-fix class goes
            build_launches.append((t, tk))
            moments.append((t, "launch", tk))
        for c in reg["classes"]:
            for i in c["instances"]:
                if lib.in_window(i["at"]) and (scope == RH.SCOPE_ALL or i["repo"] == name):
                    moments.append((i["at"], "instance", (c["id"], f"{i['repo']}:{i['code']}", i["code"])))
        moments.sort(key=lambda m: (m[0], m[1]))
        held_launches, holds, in_hold, cur = [], [], False, None
        first_launch = {}
        for t, kind, p in moments:
            if kind == "launch":
                first_launch.setdefault(p["code"], t)
        after, prevented, seen_after = 0, 0, set()
        held_codes = set()
        # Pass 1: which launches are held, and the holds.
        for t, kind, p in moments:
            st = RH.evaluate(register_at(reg, t), hold, name, at(t))
            held_ids = [c["id"] for c in st["held"]]
            if held_ids and not in_hold:
                cur = {"start": t, "classes": set(held_ids), "launches": 0, "end": None}
                holds.append(cur)
                in_hold = True
            elif not held_ids and in_hold:
                cur["end"] = t
                in_hold = False
            if in_hold:
                cur["classes"] |= set(held_ids)
            if kind == "launch" and held_ids:
                held_launches.append((t, p["code"], held_ids))
                cur["launches"] += 1
                if first_launch.get(p["code"]) == t:
                    held_codes.add(p["code"])
        # Pass 2: recurrences after the threshold (the class held just before the instance).
        for t, kind, p in moments:
            if kind != "instance":
                continue
            cid, task, code = p
            prior = register_at(reg, _just_before(t))
            before = RH.evaluate(prior, hold, name, at(t))
            if cid in {c["id"] for c in before["held"]} and (cid, task) not in seen_after:
                if task in {f"{i['repo']}:{i['code']}" for c in prior["classes"] if c["id"] == cid
                            for i in c["instances"]}:
                    continue              # the task had already met the class: not a new recurrence
                seen_after.add((cid, task))
                after += 1
                if task.split(":", 1)[0] == name and code in held_codes:
                    prevented += 1
        n = len(build_launches)
        share = len(held_launches) / n if n else 0.0
        totals[name] = {"build_launches": n, "held": len(held_launches), "share": share, "holds": holds,
                        "after": after, "prevented": prevented}
        if verbose:
            print(f"\n== {name}: {n} build launches in the window (lane, finished work and fix-class members left out)")
            print(f"   held: {len(held_launches)} ({100 * share:.0f}%); holds placed: {len(holds)}; recurrences after "
                  f"the threshold: {after}; of them on a task whose first launch the hold would have held: "
                  f"{prevented}")
            for h in holds:
                print(f"   hold {h['start']} to {h['end'] or 'past the window'}: {h['launches']} launch(es) held; "
                      f"classes {sorted(h['classes'])}")
    return totals


def _just_before(t: str) -> str:
    """One second before `t`: the register as it stood strictly before an instance at `t`."""
    from datetime import timedelta
    return (at(t) - timedelta(seconds=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=None)
    ap.add_argument("--window-h", type=float, default=None)
    ap.add_argument("--scope", choices=RH.SCOPES, default=None)
    ap.add_argument("--grid", action="store_true", help="the share held for a grid of counts and windows, both scopes")
    args = ap.parse_args(argv)
    reg = FF.read_register(REGISTER)
    if reg["error"]:
        print(f"register unreadable: {reg['error']}")
        return 1
    print(f"register {REGISTER} generated {reg['generated']}, {len(reg['classes'])} failure classes "
          f"(candidate groups left out); window {lib.WINDOW_START} to {lib.WINDOW_END}")
    repos = {name: lib.Repo(name) for name in lib.REPOS}
    if args.grid:
        print("\ncount window_h scope       " + "  ".join(f"{n[:10]:>16}" for n in lib.REPOS) +
              "   (held/build launches share, holds; after threshold / prevented)")
        for scope in RH.SCOPES:
            for count in (3, 4, 5, 6, 8, 10):
                for window_h in (6, 12, 24, 48):
                    t = replay(reg, repos, count, window_h, scope, verbose=False)
                    cells = [f"{100 * t[n]['share']:3.0f}% h{len(t[n]['holds']):<2} {t[n]['after']:>2}/"
                             f"{t[n]['prevented']:<2}" for n in lib.REPOS]
                    print(f"{count:>5} {window_h:>8g} {scope:<11} " + "  ".join(f"{c:>16}" for c in cells))
        return 0
    from seldon.core.dispatch import load_dispatch_config
    cfg = load_dispatch_config(ROOT)[RH.KEY]
    count = args.count or cfg["count"]
    window_h = args.window_h or cfg["window_h"]
    scopes = [args.scope] if args.scope else list(RH.SCOPES)
    for scope in scopes:
        print(f"\n######## count {count}, window_h {window_h:g}, scope {scope}"
              f"{' (configured)' if scope == cfg['scope'] else ''}")
        t = replay(reg, repos, count, window_h, scope, verbose=True)
        print(f"\n   all four: holds placed {sum(len(x['holds']) for x in t.values())}; launches held "
              f"{sum(x['held'] for x in t.values())} of {sum(x['build_launches'] for x in t.values())}; recurrences "
              f"after the threshold {sum(x['after'] for x in t.values())}, on held tasks "
              f"{sum(x['prevented'] for x in t.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
