"""SEL-174R (AD-034 ADDENDUM 34, AD-034-R56 to R59): the merge gate runs a budgeted share of the selected tests, the
scheduled run on main runs the rest, and what escapes is recorded, not staged as an alarm.

The field's split, as SEL-169's note section 3 and 7 (c) read it: a limited set before merge and everything after
merge. Elbaum, Rothermel and Penix 2014 (`elbaum2014cirts`, held) give the pre-merge selection this module builds:

- **What always runs (priority 1).** Algorithm 1, SelectPRETests (p. 5): a test suite runs before submit when it "(1)
  ha[s] been observed to fail within window Wf, (2) ha[s] not been executed within window We, or (3) [is] new", with
  "failure and execution windows ... assessed relative to both prior pre-submit and prior post-submit testing results".
  Here: among the test files the gate selected, those that failed in any recorded gate within `failure_window_s`, those
  no recorded gate ran within `execution_window_s`, and those the reach table does not hold; with AD-034-R31's own
  always-run files (changed tests, the last gate's failures, the table's unheld files) and R39's closure files.
- **The rest (priority 2), up to the budget.** Algorithm 2's two levels (p. 6) order the rest after priority 1. Within
  a level Elbaum used no secondary criterion; it names random ordering of equal priorities as what "traditional
  coverage-based prioritization techniques" do (p. 6). The rest is taken in an order shuffled by a seed derived from
  the change set (the same change plans the same set), until the next file would pass `seconds`. The sources do not
  settle the within-level order or the fill rule; ADDENDUM 34 marks both.
- **The cost of a test file** is its unit seconds in the reach table (one pytest process, measured by the recorder).
- **What is left out runs after merge.** Elbaum p. 5: "Skipping passing test suites during pre-submit testing does not
  cause an extra load during post-submit testing as they will be executed then anyway"; p. 9: "delayed faults are still
  detected later". Here the later run is AD-034-R38's scheduled whole suite on main.

The sensors (ADDENDUM 34 section 5; the operator's words of 2026-12-06: "sensors that can see if something happens that
shouldn't. And it doesn't have to be a stop"):

- `escapes`: every scheduled run on main writes one `gate_budget_escape` per test file that failed there and was left
  out of a landed change's budgeted gate since the last green scheduled run.
- `monitor_rows`: one row per budgeted gate run: predicted gate seconds, actual, the difference, the files left out;
  the difference's limits from its own history (an individuals chart, `stations.xmr_limits`).
- `reading`: the selected test-seconds per merge, long run beside a recent window, with the long run's natural process
  limits, the budget's range read from them, and whether the recent centre sits inside; written by the scheduled run
  as one `gate_budget_reading` event. Nothing reads either event to stop anything.

Statistical process control as held: Shewhart 1931 (`shewhart1931economic`, held as OCR in factory's library) sets
limits at the expected value plus and minus three standard deviations, "Experience indicates that t = 3 seems to be an
acceptable economic value" (p. 277), justified through Tchebycheff's inequality, which needs no distributional shape;
outside the limits "looking for an assignable cause is worth while" (p. 148). The standard deviation of individual
values is estimated from the mean moving range (Wheeler's individuals chart, which `stations.xmr_limits` already
computes): requires verification, no held copy.

This module imports no dispatcher module at load, as `gate_plan` does not.
"""
from __future__ import annotations

import hashlib
import random
import statistics
from datetime import datetime, timezone

CONFIG_KEY = "budget"
#: The kind a plan names when the budget trimmed it.
KIND = "budget"
#: Part B step 3: one per test file a scheduled run on main failed that a landed change's budgeted gate left out.
EVENT_ESCAPE = "gate_budget_escape"
#: ADDENDUM 01 sections 1.4 and 3: the scheduled run's reading of the parameter's range, its drift, and the monitor.
EVENT_READING = "gate_budget_reading"
#: Every key of `dispatch.gate.budget` when it is a mapping. Each is required: a budget states its own windows and its
#: own reading, so no value is buried here (CLAUDE.md section 2).
KEYS = ("seconds", "failure_window_s", "execution_window_s", "recent_window_s", "min_points")
#: Optional: the hypothesis ADDENDUM 34 states, which the scheduled run compares the record against once `after_merges`
#: budgeted merges are recorded.
OPTIONAL_KEYS = ("hypothesis",)
HYPOTHESIS_KEYS = ("after_merges", "gate_s_centre", "gate_s_lnpl", "gate_s_unpl")
#: The merge-path call sites whose records count as a change's gate (the scheduled run is main's, not a change's).
CHANGE_CALL_SITES = ("stop_gate", "regate", "merge_gate", "cli")
_EVENT_GATE_RUN = "gate_run"
_EVENT_FINISHED = "dispatch_finished"
_SCHEDULED = "scheduled"
_PASS = "pass"


class BudgetConfigError(ValueError):
    """`dispatch.gate.budget` does not load: the message names the key and what it holds."""


def _positive(value, where: str, allow_zero: bool = False) -> float:
    ok = not isinstance(value, bool) and isinstance(value, (int, float)) and (value >= 0 if allow_zero else value > 0)
    if not ok:
        raise BudgetConfigError(f"{where} must be a {'non-negative' if allow_zero else 'positive'} number, got {value!r}")
    return value


def load_config(value) -> dict | None:
    """`dispatch.gate.budget`, validated: None for `none` (absent is `none`: the plan is what SEL-171 made it).

    - `seconds`: the test-seconds (reach-table unit seconds) a scoped plan may run; the always-run set runs whatever
      it costs, and the rest fills up to this;
    - `failure_window_s` (Elbaum's Wf): a selected test file that failed in any recorded gate this recently always runs;
      0 keeps only R31's last gate;
    - `execution_window_s` (Elbaum's We): a selected test file no recorded gate ran this recently always runs;
    - `recent_window_s`: the recent window the scheduled run's reading sets beside the long run, for drift;
    - `min_points`: how many points a chart needs before its limits are drawn (fewer: reported, not drawn);
    - `hypothesis` (optional): `{after_merges, gate_s_centre, gate_s_lnpl, gate_s_unpl}`, ADDENDUM 34's prediction,
      which the reading compares the record against once that many budgeted merges are recorded."""
    if value is None or value == "none":
        return None
    if not isinstance(value, dict):
        raise BudgetConfigError(f"dispatch.gate.budget must be `none` or a mapping with keys {list(KEYS)}, got {value!r}")
    unknown = sorted(set(value) - set(KEYS) - set(OPTIONAL_KEYS))
    missing = [k for k in KEYS if k not in value]
    if unknown or missing:
        raise BudgetConfigError(f"dispatch.gate.budget: unknown key(s) {unknown}, missing key(s) {missing}; the keys "
                                f"are {list(KEYS)}, each required, and {list(OPTIONAL_KEYS)} may be added "
                                f"(AD-034-R56)")
    out = {"seconds": _positive(value["seconds"], "dispatch.gate.budget.seconds"),
           "failure_window_s": _positive(value["failure_window_s"], "dispatch.gate.budget.failure_window_s",
                                         allow_zero=True),
           "execution_window_s": _positive(value["execution_window_s"], "dispatch.gate.budget.execution_window_s"),
           "recent_window_s": _positive(value["recent_window_s"], "dispatch.gate.budget.recent_window_s")}
    mp = value["min_points"]
    if isinstance(mp, bool) or not isinstance(mp, int) or mp < 2:
        raise BudgetConfigError(f"dispatch.gate.budget.min_points must be an integer of at least 2 (a moving range "
                                f"needs two points), got {mp!r}")
    out["min_points"] = mp
    hyp = value.get("hypothesis")
    if hyp is not None:
        if not isinstance(hyp, dict) or sorted(hyp) != sorted(HYPOTHESIS_KEYS):
            raise BudgetConfigError(f"dispatch.gate.budget.hypothesis must be a mapping with exactly the keys "
                                    f"{list(HYPOTHESIS_KEYS)}, got {hyp!r}")
        n = hyp["after_merges"]
        if isinstance(n, bool) or not isinstance(n, int) or n < 2:
            raise BudgetConfigError(f"dispatch.gate.budget.hypothesis.after_merges must be an integer of at least 2, "
                                    f"got {n!r}")
        out["hypothesis"] = {"after_merges": n, **{k: _positive(hyp[k], f"dispatch.gate.budget.hypothesis.{k}",
                                                                 allow_zero=True) for k in HYPOTHESIS_KEYS[1:]}}
    return out


# ================================================================================================ the history

def _ts(e: dict) -> datetime | None:
    raw = str(e.get("timestamp") or "")
    try:
        at = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def history(events: list) -> dict:
    """What the record says of each test file, from every `gate_run`, every call site (Elbaum p. 5: "relative to both
    prior pre-submit and prior post-submit testing results"): `{failed: {file: newest time it failed}, ran: {file:
    newest time a scoped gate ran it}, full: newest time a full gate ran every file}`.

    A full gate ran every test file; a scoped gate ran the files it lists (`tests`, after any budget). A load flake is
    counted as a failure (ADDENDUM 34 section 2.4): its cost is that the flaky file runs on the next selections that
    reach it, never that a fault is missed."""
    failed, ran, full = {}, {}, None
    for e in events:
        if e.get("event_type") != _EVENT_GATE_RUN:
            continue
        at = _ts(e)
        if at is None:
            continue
        q = e.get("payload") or {}
        for f in q.get("failed_files") or []:
            if f not in failed or failed[f] < at:
                failed[f] = at
        if q.get("tier") == "full":
            full = at if full is None or full < at else full
        else:
            for f in q.get("tests") or []:
                if f not in ran or ran[f] < at:
                    ran[f] = at
    return {"failed": failed, "ran": ran, "full": full}


def _last_ran(h: dict, f: str):
    xs = [x for x in (h["ran"].get(f), h["full"]) if x is not None]
    return max(xs) if xs else None


# ================================================================================================ the plan step

def _order(files: list, seed_text: str) -> list:
    """The priority-2 files in an order shuffled by a seed from the change set: deterministic for one change, and no
    file is favoured by its name (Elbaum p. 6 names random ordering of equal priorities as the traditional practice)."""
    seed = int(hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16], 16)
    out = sorted(files)
    random.Random(seed).shuffle(out)
    return out


def _wall_per_test_second(events: list, seconds: dict) -> float | None:
    """The gate's wall seconds per test-second of the table, as the record holds it: the median, over passing scoped
    gate runs that name their tests, of their seconds over the table seconds of what they ran. None without one.
    This is the estimate the monitor checks against the actual (ADDENDUM 01 section 3), and it improves as the record
    grows. A full run is left out: its whole-suite start-up is not a scoped run's."""
    ratios = []
    for e in events:
        if e.get("event_type") != _EVENT_GATE_RUN:
            continue
        q = e.get("payload") or {}
        if q.get("tier") != "scoped" or q.get("outcome") != _PASS or not q.get("tests") or not q.get("seconds"):
            continue
        s = sum(seconds.get(f, 0.0) for f in q["tests"])
        if s > 0:
            ratios.append(float(q["seconds"]) / s)
    return round(statistics.median(ratios), 6) if ratios else None


def apply(p: dict, table, events: list, bcfg: dict, *, now: datetime | None = None) -> dict:
    """Trim a scoped plan `p` to the budget, in place, and return its `budget` block (also set as `p["budget"]`).

    The always-run set: R31's and R39's files the plan already holds (`p["always"]`), every selected file the table does
    not hold (new: no cost on record either), and Elbaum's priority 1 among the selected files (failed within
    `failure_window_s`, not run within `execution_window_s`). A plan whose selection costs no more than `seconds` is
    unchanged. Otherwise it runs the always-run set whatever it costs and then the rest in `_order`, each file taken
    while the total stays within `seconds`; the files left out are named in the block, all of them."""
    now = now or datetime.now(timezone.utc)
    secs = table.seconds
    tests = list(p.get("tests") or [])
    selected_s = round(sum(secs.get(f, 0.0) for f in tests), 3)
    h = history(events)
    wf, we = bcfg["failure_window_s"], bcfg["execution_window_s"]
    always = p.get("always") or {}
    why: dict = {}

    def mark(f: str, reason: str) -> None:
        why.setdefault(f, []).append(reason)

    for key in ("changed_tests", "last_failed", "not_in_table", "main_red"):
        for f in always.get(key) or []:
            if f in tests:
                mark(f, key)
    for f in tests:
        if f not in table.units:
            mark(f, "new")
            continue
        at = h["failed"].get(f)
        if at is not None and (now - at).total_seconds() <= wf:
            mark(f, "failed_within_wf")
        ran = _last_ran(h, f)
        if ran is None or (now - ran).total_seconds() > we:
            mark(f, "not_run_within_we")
    block = {"seconds": bcfg["seconds"], "failure_window_s": wf, "execution_window_s": we,
             "selected_s": selected_s, "selected_files": len(tests)}
    if selected_s <= bcfg["seconds"]:
        planned, left_out, order_seed = tests, [], None
        block.update({"binding": False, "planned_s": selected_s})
    else:
        must = sorted(why)
        used = sum(secs.get(f, 0.0) for f in must)
        order_seed = str(p.get("change_set") or p.get("commit") or "")
        planned, left_out = list(must), []
        for f in _order([f for f in tests if f not in why], order_seed):
            c = secs.get(f, 0.0)
            if used + c <= bcfg["seconds"]:
                planned.append(f)
                used += c
            else:
                left_out.append(f)
        planned, left_out = sorted(planned), sorted(left_out)
        block.update({"binding": True, "planned_s": round(used, 3),
                      "order": "shuffled by the change set (Elbaum 2014 p. 6; ADDENDUM 34 marks it)",
                      "order_seed": order_seed})
    ratio = _wall_per_test_second(events, secs)
    block.update({"always_s": round(sum(secs.get(f, 0.0) for f in why), 3),
                  "always": {f: why[f] for f in sorted(why)}, "planned_files": len(planned),
                  "left_out": left_out, "left_out_s": round(sum(secs.get(f, 0.0) for f in left_out), 3),
                  "wall_per_test_s": ratio,
                  "predicted_wall_s": round(block["planned_s"] * ratio, 1) if ratio else None})
    p["tests"] = planned
    p["files_selected"] = len(planned)
    p["budget"] = block
    return block


# ================================================================================================ the sensors

def _budgeted_runs(events: list) -> list:
    return [e for e in events if e.get("event_type") == _EVENT_GATE_RUN
            and (e.get("payload") or {}).get("call_site") in CHANGE_CALL_SITES
            and isinstance((e.get("payload") or {}).get("budget"), dict)]


def _landed(payload: dict | None) -> bool:
    # `stations.finish_landed` is the one landed predicate (SEL-135); imported here, at call time, so this module
    # imports no dispatcher module at load.
    from seldon.core.stations import finish_landed
    return finish_landed(payload)


def escapes(events: list, scheduled: dict) -> list:
    """Part B step 3: the `gate_budget_escape` payloads for `scheduled` (a scheduled run's `gate_run` event, already in
    `events`): one per test file it failed that a budgeted gate of a change left out, where that change landed on main
    after its gate and the gate ran after the newest green scheduled run before `scheduled`. Empty for a green run."""
    q = scheduled.get("payload") or {}
    failed = list(q.get("failed_files") or [])
    if not failed or q.get("outcome") == _PASS:
        return []
    idx = next((i for i, e in enumerate(events) if e is scheduled or
                (scheduled.get("event_id") and e.get("event_id") == scheduled.get("event_id"))), len(events))
    before = events[:idx]
    start = 0
    for i, e in enumerate(before):
        p = e.get("payload") or {}
        if e.get("event_type") == _EVENT_GATE_RUN and p.get("call_site") == _SCHEDULED and p.get("outcome") == _PASS:
            start = i + 1
    window = before[start:]
    landed_after: dict = {}
    for i, e in enumerate(window):
        p = e.get("payload") or {}
        if e.get("event_type") == _EVENT_FINISHED and _landed(p):
            landed_after.setdefault(p.get("branch"), []).append(i)
    out, seen = [], set()
    for i, e in enumerate(window):
        p = e.get("payload") or {}
        if e.get("event_type") != _EVENT_GATE_RUN or p.get("call_site") not in CHANGE_CALL_SITES:
            continue
        b = p.get("budget")
        if not isinstance(b, dict) or not b.get("left_out"):
            continue
        if not any(j > i for j in landed_after.get(p.get("branch"), [])):
            continue
        for f in failed:
            if f in b["left_out"] and (f, p.get("branch")) not in seen:
                seen.add((f, p.get("branch")))
                out.append({"test": f, "task_id": p.get("task_id"), "branch": p.get("branch"),
                            "change_set": p.get("change_set"), "budgeted_gate": e.get("event_id"),
                            "budget_seconds": b.get("seconds"), "scheduled_run": scheduled.get("event_id"),
                            "scheduled_commit": q.get("commit")})
    return out


def _xmr(values: list) -> dict:
    from seldon.core.stations import xmr_limits
    return xmr_limits(values)


def monitor_rows(events: list, min_points: int) -> dict:
    """ADDENDUM 01 section 3: one row per budgeted gate run (predicted gate seconds, actual, the difference, files left
    out), the difference's individuals-chart limits from its own history once `min_points` rows exist, and each row
    marked in or out of them. A row is a measurement; nothing reads it to stop anything."""
    rows = []
    for e in _budgeted_runs(events):
        q = e["payload"]
        b = q["budget"]
        pred, act = b.get("predicted_wall_s"), q.get("seconds")
        rows.append({"at": e.get("timestamp"), "gate_run": e.get("event_id"), "task_id": q.get("task_id"),
                     "call_site": q.get("call_site"), "outcome": q.get("outcome"), "binding": b.get("binding"),
                     "selected_s": b.get("selected_s"), "planned_s": b.get("planned_s"),
                     "left_out": len(b.get("left_out") or []), "predicted_wall_s": pred, "actual_wall_s": act,
                     "difference_s": (round(float(act) - float(pred), 1) if pred is not None and act is not None
                                      else None)})
    diffs = [r["difference_s"] for r in rows if r["difference_s"] is not None]
    chart = {"n": len(diffs), "drawn": len(diffs) >= min_points, "needs": min_points}
    if chart["drawn"]:
        chart.update(_xmr(diffs))
        for r in rows:
            if r["difference_s"] is not None:
                r["in_limits"] = chart["lnpl"] <= r["difference_s"] <= chart["unpl"]
    return {"rows": rows, "difference_chart": chart}


def _per_change(events: list) -> list:
    """`(time, selected_s, seconds)` per change set, its newest budgeted gate of a change: the selected test-seconds
    before the budget, and the gate's actual seconds."""
    newest: dict = {}
    for e in _budgeted_runs(events):
        q = e["payload"]
        at = _ts(e)
        if at is None:
            continue
        newest[q.get("change_set") or e.get("event_id")] = (at, float(q["budget"].get("selected_s") or 0.0),
                                                            float(q.get("seconds") or 0.0))
    return sorted(newest.values())


def reading(events: list, bcfg: dict, *, now: datetime | None = None) -> dict:
    """ADDENDUM 01 sections 1.3, 1.4 and 3, read by code on each scheduled run: the selected test-seconds per change,
    long run and recent window, each with its centre and natural process limits once `min_points` points exist; the
    budget's range read from the long run (its lower and upper natural limits, floored at 0: below the lower the budget
    binds on nearly every change, above the upper on nearly none); whether the recent centre sits inside the long run's
    limits (a move outside is recorded, it stops nothing); the monitor's difference chart; and, once the hypothesis's
    `after_merges` changes are recorded, their gate seconds beside it."""
    now = now or datetime.now(timezone.utc)
    pts = _per_change(events)
    mp = bcfg["min_points"]
    recent = [x for x in pts if (now - x[0]).total_seconds() <= bcfg["recent_window_s"]]

    def chart(xs: list) -> dict:
        vals = [x[1] for x in xs]
        out = {"n": len(vals), "drawn": len(vals) >= mp, "needs": mp}
        if out["drawn"]:
            out.update(_xmr(vals))
            out["median"] = round(statistics.median(vals), 3)
        return out

    long_c, recent_c = chart(pts), chart(recent)
    out = {"seconds": bcfg["seconds"], "recent_window_s": bcfg["recent_window_s"], "long_run": long_c,
           "recent": recent_c}
    if long_c["drawn"]:
        lo, hi = max(0.0, long_c["lnpl"]), long_c["unpl"]
        out["range"] = {"lower": round(lo, 3), "upper": round(hi, 3)}
        out["seconds_in_range"] = lo <= bcfg["seconds"] <= hi
        if recent_c["drawn"]:
            out["drift"] = {"recent_mean": recent_c["mean"],
                            "inside_long_run_limits": long_c["lnpl"] <= recent_c["mean"] <= long_c["unpl"]}
    out["monitor"] = monitor_rows(events, mp)["difference_chart"]
    hyp = bcfg.get("hypothesis")
    if hyp:
        gate_s = [x[2] for x in pts]
        out["hypothesis"] = dict(hyp)
        if len(gate_s) >= hyp["after_merges"]:
            got = _xmr(gate_s[-hyp["after_merges"]:])
            out["comparison"] = {"n": hyp["after_merges"], "actual": got,
                                 "centre_inside_predicted_limits": hyp["gate_s_lnpl"] <= got["mean"] <= hyp["gate_s_unpl"]}
    return out
