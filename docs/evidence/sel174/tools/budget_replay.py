"""SEL-174R: the experiment of AD-034 ADDENDUM 34 section 5, and the table Part A step 2 asks for.

Usage: python budget_replay.py <worktree> <data dir> <out .json>

Inputs (all in `<data dir>`, made by `long_run.py` and `seed_plans.py`): `merges.json.gz` (every merge main's reflog
holds, planned by the built planner against the current table, with the table's unit seconds), `gate_records.json`
(every recorded gate run), `seed_plans.json` (SEL-169's seeds planned against the current table).

Everything is planned by the built `gate_budget.apply`, unchanged; only the record it reads is made here:

- **Seeds.** Each real seed's plan, with a record holding one full gate an hour before and no failure: every file ran
  within We, none failed within Wf, so nothing but R31's own files (none, for a seed) is promoted. This is the
  conservative reading: a seeded fault has no failure history. Caught before merge: the budgeted plan, in the planner's
  own order, holds at least one test file the seed breaks. The probability of that over 2,000 other orders is reported
  beside it (the planner's order is one draw).
- **The week.** The code merges of the 7 days to the newest merge, in order. The record each one reads: the real
  recorded failures (Wf), and a simulated execution record (We): a full gate at the week's start and every 86,400 s
  (R38's `full_every_s`), each merge's own budgeted plan at its merge, and every file at a merge whose plan is full.
  Predicted wall seconds are planned unit-seconds times the record's median wall seconds per unit-second of passing
  scoped gates (`gate_budget._wall_per_test_second`, the estimate R56 records).

No model call and no test run: tokens 0. The whole run takes seconds, so it is not checkpointed (CLAUDE.md section 15
covers loops over about two minutes).
"""
from __future__ import annotations

import gzip
import json
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

WT = Path(sys.argv[1]).resolve()
DATA = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3])
sys.path.insert(0, str(WT))
from seldon.core import gate_budget as GB  # noqa: E402
from seldon.core.stations import xmr_limits  # noqa: E402

#: The budgets replayed, in table unit-seconds: the starting value (the long run's centre) and points across the range
#: (the suite is 18,682): about 5%, 10%, 25%, 35% and 65% of the suite, and the long run's median.
BUDGETS = [1000, 2000, 4670, 6500, 9098, 10835, 12000]
CHOSEN = 9098
WINDOWS = {"failure_window_s": 12 * 3600, "execution_window_s": 48 * 3600}
FULL_EVERY_S = 86400
WEEK = timedelta(days=7)
ORDERS = 2000


class _Table:
    def __init__(self, seconds: dict):
        self.seconds = seconds
        self.units = seconds


def _cfg(seconds: float) -> dict:
    return GB.load_config({"seconds": seconds, **WINDOWS, "recent_window_s": 7 * 86400, "min_points": 10})


def _ev(at: datetime, **payload) -> dict:
    return {"event_type": "gate_run", "timestamp": at.isoformat().replace("+00:00", "Z"), "payload": payload}


def _at(s: str) -> datetime:
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def ratio_from_record(records: list, seconds: dict) -> float:
    evs = [{"event_type": "gate_run", "payload": r} for r in records]
    return GB._wall_per_test_second(evs, seconds)


def seeds(seed_plans: dict, table: _Table, now: datetime) -> dict:
    record = [_ev(now - timedelta(hours=1), tier="full", outcome="pass", failed_files=[])]
    out = {}
    for B in BUDGETS:
        rows = {}
        for sid, s in seed_plans.items():
            if s["void"]:
                continue
            p = {"tests": list(s["selected"]), "always": s["always"], "change_set": s["change_set"]}
            b = GB.apply(p, table, record, _cfg(B), now=now)
            failing = set(s["failing"])
            planned = set(p["tests"])
            caught = bool(failing & planned)
            # The same plan under other orders: how often the budget's fill would have held a failing file.
            rest = [f for f in s["selected"] if f not in b["always"]]
            hits = 0
            rng = random.Random(f"{sid}:{B}")
            for _ in range(ORDERS if b["binding"] else 0):
                order = rest[:]
                rng.shuffle(order)
                used, got = b["always_s"], set(b["always"])
                for f in order:
                    if used + table.seconds.get(f, 0.0) <= B:
                        got.add(f)
                        used += table.seconds.get(f, 0.0)
                hits += bool(got & failing)
            rows[sid] = {"selected": len(s["selected"]), "selected_s": b["selected_s"], "binding": b["binding"],
                         "planned": len(planned), "planned_s": b["planned_s"], "failing": len(failing),
                         "failing_planned": len(failing & planned), "failing_left_out": len(failing - planned),
                         "caught_before_merge": caught,
                         "p_caught_over_orders": (round(hits / ORDERS, 4) if b["binding"] else 1.0 if caught else 0.0),
                         "load_only": s.get("load_only") or []}
        out[str(B)] = {"seeds": rows, "caught": sum(r["caught_before_merge"] for r in rows.values()),
                       "real": len(rows), "failing_files": sum(r["failing"] for r in rows.values()),
                       "failing_files_left_out": sum(r["failing_left_out"] for r in rows.values()),
                       "expected_caught": round(sum(r["p_caught_over_orders"] for r in rows.values()), 2)}
    return out


def week(merges: list, records: list, table: _Table, ratio: float) -> dict:
    last = _at(merges[-1]["when"])
    start = last - WEEK
    wk = [m for m in merges if _at(m["when"]) > start and m.get("code") and not m.get("error")]
    failures = [_ev(_at(r["at"]), tier="scoped", tests=[], failed_files=r["failed_files"], outcome="fail")
                for r in records if r.get("failed_files")]
    out = {}
    for B in [None] + BUDGETS:
        sim = [_ev(start, tier="full", outcome="pass", failed_files=[])]
        next_full = start + timedelta(seconds=FULL_EVERY_S)
        rows = []
        for m in wk:
            at = _at(m["when"])
            while next_full <= at:
                sim.append(_ev(next_full, tier="full", outcome="pass", failed_files=[]))
                next_full += timedelta(seconds=FULL_EVERY_S)
            if m["tier"] == "full":
                rows.append({"commit": m["commit"], "when": m["when"], "tier": "full", "selected_s": m["selected_s"],
                             "planned_s": m["selected_s"], "left_out": 0, "binding": False, "always_s": None})
                sim.append(_ev(at, tier="full", outcome="pass", failed_files=[]))
                continue
            p = {"tests": list(m["selected"]), "always": m["always"], "change_set": m["commit"]}
            if B is None:
                planned_s, left, binding, always_s = m["selected_s"], 0, False, None
            else:
                record = sorted(sim + [f for f in failures if _at(f["timestamp"]) < at], key=lambda e: e["timestamp"])
                b = GB.apply(p, table, record, _cfg(B), now=at)
                planned_s, left, binding, always_s = b["planned_s"], len(b["left_out"]), b["binding"], b["always_s"]
            sim.append(_ev(at, tier="scoped", tests=p["tests"], outcome="pass", failed_files=[]))
            rows.append({"commit": m["commit"], "when": m["when"], "tier": "scoped", "selected_s": m["selected_s"],
                         "planned_s": planned_s, "left_out": left, "binding": binding, "always_s": always_s})
        sc = [r for r in rows if r["tier"] == "scoped"]
        walls = [r["planned_s"] * ratio for r in sc]
        out["none" if B is None else str(B)] = {
            "merges": len(rows), "scoped": len(sc), "full": len(rows) - len(sc),
            "binding": sum(r["binding"] for r in sc), "left_out_files": sum(r["left_out"] for r in sc),
            "planned_s_total": round(sum(r["planned_s"] for r in rows), 1),
            "scoped_wall_mean_s": round(statistics.mean(walls), 1), "scoped_wall_median_s": round(statistics.median(walls), 1),
            "scoped_wall_worst_s": round(max(walls), 1), "scoped_wall_xmr": xmr_limits(walls),
            "always_s_median": (round(statistics.median([r["always_s"] for r in sc if r["always_s"] is not None]), 1)
                                if B is not None else None),
            "rows": rows}
    return out


def main() -> int:
    m = json.load(gzip.open(DATA / "merges.json.gz", "rt", encoding="utf-8"))
    table = _Table(m["table_seconds"])
    records = json.loads((DATA / "gate_records.json").read_text(encoding="utf-8"))["runs"]
    sp = json.loads((DATA / "seed_plans.json").read_text(encoding="utf-8"))
    ratio = ratio_from_record(records, table.seconds)
    now = _at(m["merges"][-1]["when"])
    out = {"budgets": BUDGETS, "chosen": CHOSEN, "windows": WINDOWS, "ratio_wall_per_unit_s": ratio,
           "suite_unit_s": round(sum(table.seconds.values()), 1), "table_commit": m["table_commit"],
           "seeds": seeds(sp["seeds"], table, now), "week": week(m["merges"], records, table, ratio)}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for B in BUDGETS:
        s, w = out["seeds"][str(B)], out["week"][str(B)]
        print(f"B={B}: seeds caught {s['caught']}/{s['real']} (expected {s['expected_caught']}), failing left out "
              f"{s['failing_files_left_out']}/{s['failing_files']}; week wall mean {w['scoped_wall_mean_s']} s "
              f"median {w['scoped_wall_median_s']} worst {w['scoped_wall_worst_s']} binding {w['binding']}/{w['scoped']}")
    w0 = out["week"]["none"]
    print(f"none: week wall mean {w0['scoped_wall_mean_s']} median {w0['scoped_wall_median_s']} worst "
          f"{w0['scoped_wall_worst_s']}; ratio {ratio}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
