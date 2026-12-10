"""A failure class that recurs holds a repository's ordinary build launches, and lets its fix through (SEL-213,
AD-034 ADDENDUM 36).

**The rule.** `dispatch.recurring_class_hold: {count, window_h, scope}`. A failure class (never a candidate group,
FAC-272) is held when the register (SEL-162's, `dispatch.recurring_fix_first.register`) shows at least `count`
distinct tasks with an instance of it inside the last `window_h` hours, counting only instances after `cause.in_place`
when the cause's fix has taken effect. While any class is held, every ordinary candidate gets criterion c19, not ok, so
the pass launches no ordinary build. The coordination lane (SEL-054), finished work waiting to land (SEL-142, AD-034
ADDENDUM 30) and the recurring-fix class (SEL-162, AD-034 ADDENDUM 35) are not ordinary and still go, in the order
those set.

**It ends by code**, whichever comes first: the class's count inside the window falls below `count`
(`count_below`), or its fix took effect so that the instances still counted fall below `count` (`fix_merged`). A fix
whose class keeps recurring is held again on the recurrences after it.

**It adds a stop and lifts none.** It never reads, writes or removes the stop file, and a row another criterion holds
keeps that criterion. An unreadable register holds nothing: the pass launches as before and one record names it.

**One record per change** (`dispatch_recurring_class_hold`, DN-006 decision 7): when the hold starts, ends, or the
classes or tasks it holds change; never one per pass while nothing changes.

**Prior art.** Jidoka (Sugimori et al. 1977, held as factory_kg:sugimori1977tps, p. 557): "to make the equipment or
operation stop whenever an abnormal or defective condition arises", with attention then directed "to the stopped
equipment"; factory F-080 names it for "stopping the line when defects appear and resuming only once their cause is
fixed". Google's SRE workbook error-budget policy (held as factory_kg:google_sre_workbook_error_budget_policy): past
the budget over a window, "halt all changes and releases" while the team works on reliability; here the halt is of
new build work and the reliability work (the fix class) goes on. A stop that counts recurrences inside a moving window
is a count-based trip as in a circuit breaker (Nygard, *Release It!*): **requires verification**, not held.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

#: The `seldon.yaml` key under `dispatch:`.
KEY = "recurring_class_hold"
#: The criterion a held row carries, numbered past DN-006's table and the c18 SEL-010R2 added.
CRITERION = "c19"
#: The refusal reason c19 reports (`dispatch.first_refusal_reason`).
REASON = "recurring_class_hold"
#: The one record per change.
EVENT = "dispatch_recurring_class_hold"

#: Which instances count: this repository's only, or every repository's in the cross-repository register.
SCOPE_REPOSITORY = "repository"
SCOPE_ALL = "all"
SCOPES = (SCOPE_REPOSITORY, SCOPE_ALL)
#: A line stops for an abnormality on that line (jidoka); a class recurring in another repository is not evidence that
#: this repository's launches produce it. AD-034 ADDENDUM 36 section 3, with both replays in its evidence.
SCOPE_DEFAULT = SCOPE_REPOSITORY

#: The record's states.
STATE_STARTED = "started"
STATE_CHANGED = "changed"
STATE_ENDED = "ended"
STATE_UNREADABLE = "unreadable"
STATE_READABLE = "readable"
#: Why a held class stopped holding.
END_COUNT_BELOW = "count_below"
END_FIX_MERGED = "fix_merged"


class RecurringHoldConfigError(ValueError):
    """`dispatch.recurring_class_hold` is malformed."""


def load(value, fix_first: dict | None) -> dict | None:
    """`dispatch.recurring_class_hold`, validated; None when absent (nothing changes).

    Requires `dispatch.recurring_fix_first` with a `register`: the hold counts from that register, and lets that
    class's members through; without the class the hold would stop the fix too, which is the stop file's defect."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise RecurringHoldConfigError(f"dispatch.{KEY} must be a mapping, got {value!r}")
    unknown = sorted(set(value) - {"count", "window_h", "scope"})
    if unknown:
        raise RecurringHoldConfigError(f"dispatch.{KEY} has unknown key(s) {unknown}: expected count, window_h, scope")
    count = value.get("count")
    if isinstance(count, bool) or not isinstance(count, int) or count < 2:
        raise RecurringHoldConfigError(f"dispatch.{KEY}.count must be a whole number of at least 2 (once is an event, "
                                       f"twice a recurrence), got {count!r}")
    window = value.get("window_h")
    if isinstance(window, bool) or not isinstance(window, (int, float)) or window <= 0:
        raise RecurringHoldConfigError(f"dispatch.{KEY}.window_h must be a number of hours above 0, got {window!r}")
    scope = value.get("scope", SCOPE_DEFAULT)
    if scope not in SCOPES:
        raise RecurringHoldConfigError(f"dispatch.{KEY}.scope must be one of {list(SCOPES)}, got {scope!r}")
    if not fix_first:
        raise RecurringHoldConfigError(f"dispatch.{KEY} needs dispatch.recurring_fix_first: the hold lets that class "
                                       f"through and counts from its register")
    if fix_first.get("register_path") is None:
        raise RecurringHoldConfigError(f"dispatch.{KEY} needs dispatch.recurring_fix_first.register: the hold counts "
                                       f"the failure-class register's instances")
    return {"count": count, "window_h": window, "scope": scope}


def _when(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def evaluate(register: dict, hold: dict, repo: str | None, now: datetime) -> dict:
    """The hold's state for one pass: `{error, held, classes}`.

    `classes` maps every failure class with an instance inside the window to `{id, keys, count, count_before_fix,
    in_place}`: `count` the distinct tasks (`repo:code`, the register's `instance_tasks` measure) after the fix took
    effect, `count_before_fix` the same ignoring the fix. `held` is those whose `count` reaches `hold["count"]`, by
    count then id. An unreadable register holds nothing and carries its `error`."""
    out = {"error": register.get("error"), "held": [], "classes": {}}
    if out["error"]:
        return out
    cutoff = now - timedelta(hours=hold["window_h"])
    for c in register.get("classes") or []:
        fixed = _when(c.get("in_place"))
        before, after = set(), set()
        for i in c.get("instances") or []:
            at = _when(i.get("at"))
            if at is None or at < cutoff:
                continue
            if hold["scope"] == SCOPE_REPOSITORY and i.get("repo") != repo:
                continue
            task = f"{i.get('repo')}:{i.get('code')}"
            before.add(task)
            if fixed is None or at > fixed:
                after.add(task)
        if before:
            out["classes"][c["id"]] = {"id": c["id"], "keys": c.get("keys") or [c["id"]], "count": len(after),
                                       "count_before_fix": len(before), "in_place": c.get("in_place")}
    out["held"] = sorted((v for v in out["classes"].values() if v["count"] >= hold["count"]),
                         key=lambda v: (-v["count"], str(v["id"])))
    return out


def is_ordinary(row: dict, exempt: set, lane: dict | None) -> bool:
    """A candidate that is not a lane task, not finished work waiting to land and not a recurring fix."""
    from seldon.core import lane as LN
    return bool(row.get("candidate")) and row.get("task_id") not in exempt and not LN.is_lane(row.get("name"), lane)


def apply(rows: list, state: dict, hold: dict, exempt: set, lane: dict | None) -> list:
    """Set c19 (not ok) on every ordinary candidate while a class is held; return the held task ids. Adds a criterion
    and never removes one, so a row another criterion holds stays held by it."""
    if not state["held"]:
        return []
    c19 = {"classes": [{k: v[k] for k in ("id", "count", "count_before_fix", "in_place")} for v in state["held"]],
           "count": hold["count"], "window_h": hold["window_h"], "scope": hold["scope"], "ok": False}
    out = []
    for row in rows:
        if not is_ordinary(row, exempt, lane):
            continue
        criteria = row.setdefault("criteria", {})
        criteria[CRITERION] = dict(c19)
        row["eligible"] = False
        row["failed"] = [*(f for f in row.get("failed") or [] if f != CRITERION), CRITERION]
        out.append(row["task_id"])
    return out


def _identity(classes: list, tasks: list) -> tuple:
    """What a hold is, for the one-record-per-change rule: the classes it holds and the tasks it holds."""
    return (tuple(sorted(str(c["id"]) for c in classes)), tuple(sorted(str(t["task_id"]) for t in tasks)))


def record_due(state: dict, hold: dict, held_rows: list, last: dict | None, repo: str | None) -> dict | None:
    """The record this pass writes, or None when nothing changed since `last` (the newest `EVENT` payload).

    `held_rows` are the rows c19 holds this pass. A hold that starts, changes the classes or tasks it holds, or ends is
    one record; an unreadable register is one record when it starts being unreadable, and one when it is read again."""
    base = {"count": hold["count"], "window_h": hold["window_h"], "scope": hold["scope"], "repository": repo}
    if state["error"]:
        if last and last.get("state") == STATE_UNREADABLE and last.get("error") == state["error"]:
            return None
        return {**base, "state": STATE_UNREADABLE, "error": state["error"], "classes": [], "tasks_held": [],
                "why": f"the failure-class register cannot be read ({state['error']}); no class is held, and the "
                       f"pass launches as it would without the hold"}
    classes = [{k: v[k] for k in ("id", "keys", "count", "count_before_fix", "in_place")} for v in state["held"]]
    tasks = [{"task_id": r["task_id"], "name": r.get("name")} for r in held_rows]
    now_payload = {**base, "classes": classes, "tasks_held": tasks}
    was_unreadable = bool(last and last.get("state") == STATE_UNREADABLE)
    prev = [] if not last or was_unreadable else list(last.get("classes") or [])
    prev_tasks = [] if not last or was_unreadable else list(last.get("tasks_held") or [])
    if not was_unreadable and _identity(classes, tasks) == _identity(prev, prev_tasks):
        return None
    if not classes and not prev:
        # Only reached from an unreadable register: it is read again and holds nothing.
        return {**now_payload, "state": STATE_READABLE, "ended": [],
                "why": "the failure-class register is read again; no class is held"}
    held_ids = {c["id"] for c in classes}
    ended = []
    for c in prev:
        if c["id"] in held_ids:
            continue
        info = state["classes"].get(c["id"])
        if info is None:
            # No instance of it is left inside the window (or the register dropped the class).
            reason, count, in_place = END_COUNT_BELOW, 0, c.get("in_place")
        elif info["count_before_fix"] >= hold["count"] and info["count"] < hold["count"]:
            reason, count, in_place = END_FIX_MERGED, info["count"], info["in_place"]
        else:
            reason, count, in_place = END_COUNT_BELOW, info["count"], info["in_place"]
        ended.append({"id": c["id"], "reason": reason, "count": count, "in_place": in_place})
    if not classes:
        st = STATE_ENDED
    elif not prev:
        st = STATE_STARTED
    else:
        st = STATE_CHANGED
    names = ", ".join(f"{c['id']} ({c['count']} tasks)" for c in classes)
    why = (f"failure class(es) {names} recurred at least {hold['count']} times in {hold['window_h']} h "
           f"({hold['scope']}); {len(tasks)} ordinary build task(s) wait, the recurring-fix class, finished work and "
           f"the coordination lane go" if classes else
           "the hold ended: " + "; ".join(f"{e['id']} {e['reason']}" for e in ended))
    return {**now_payload, "state": st, "ended": ended, "why": why}
