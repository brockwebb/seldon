"""Optimistic dispatch: undeclared tasks are decided at the merge on their measured write sets, and a kept branch holds
what it wrote (SEL-098; AD-034-R1 as amended, R45, R46; AD-034 ADDENDUM 22).

**What it closes.** SEL-093 measured that the planner held 96% of co-pending pairs apart, 80% of them needlessly,
while 6% to 11% of pairs would conflict once ledgers merge by union, and that no prediction made before launch tells
the two apart (ADDENDUM 22 section 1, items 2 to 4). R45 moves the decision for tasks that declare nothing to the merge
round, where the write set is measured, behind an opt-in record. R46 closes the starvation case of that optimism: a
branch that failed validation and waits for its redrive would otherwise keep losing its files to later merges.

**Prior art** (ADDENDUM 22 section 2). Kung and Robinson 1981, optimistic concurrency control: read, validate, write,
with a transaction that fails validation restarted; starvation is its named failure mode, and R46 is the answer here.
Ananthanarayanan et al. 2019 (SubmitQueue): conflicts are decided on changes already made, never on a guess. Mokhov,
Mitchell and Peyton Jones 2018: a write set is a dynamic dependency, discovered by running the task.

**The opt-in (R45).** `dispatch.concurrency: declared|optimistic`, default `declared` (today's planner, byte for byte).
`optimistic` is refused at load unless an accepted record anchored at AD-034-R45 names the project in its scope, states
the project's baseline as `seldon dispatch status` prints it (`reading_words`, the form AD-037-R9's opt-in record uses:
a line over the last `READING_DAYS` days), and states that its append-only ledgers merge by union (`merge=union`,
AD-034-R47). The records are read where AD-037-R9's are (`qc.parallel_records`).

**The hold (R46).** Under `optimistic` a kept branch (a task whose newest finish did not merge, its branch still there,
and the task not ended) holds its measured write set: the non-union paths it changed since its fork. The measurement is
SEL-097's `edge_writes.measured_writes` (`kept_branch_diff`), so the hold and the `edge_writes_met` audit read one
branch one way (SEL-098 ADDENDUM 01 section 2). Another task's merge round whose own measured writes meet a held path
waits, re-measured every `kept_hold_poll_s`, for at most `kept_hold_s` (no measured basis; R46 says so), then proceeds.
Every wait and every lapse is recorded with its paths, so the first week measures `kept_hold_s`.
"""
from __future__ import annotations

import re
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from seldon.core import edge_writes as EW
from seldon.core.stations import LANDED_OUTCOMES as QS_LANDED_OUTCOMES

#: `dispatch.concurrency` (R45). `declared` is the default and today's behaviour.
CONFIG_KEY = "concurrency"
DECLARED = "declared"
OPTIMISTIC = "optimistic"
MODES = (DECLARED, OPTIMISTIC)

#: The ruling an opt-in record is anchored at, and the anchor its `rationale.anchor` carries.
RULING = "seldon:AD-034-R45"
ANCHOR = RULING.split(":", 1)[1]

#: The words an opt-in record's statement carries for R45's second condition (AD-034-R47): the project's append-only
#: ledgers merge by union. Checked as a stated fact, not measured here: which files only ever take appends is the
#: project's measurement (`scripts/sel093_write_sets.py`'s ledger table), and its `.gitattributes` is its own.
UNION_WORDS = "merge=union"

#: R45's window: the 7 days AD-037-R9's baseline is read over (`qc.PARALLEL_BASELINE_DAYS`), so a project reads its
#: two opt-ins on one calendar. No measured basis beyond that, as R9 says of its own.
READING_DAYS = 7

#: The merge-block reasons R45's reading counts. `regate_red` counts only on overlapping files (its `files` name the
#: overlap); a `regate_red` of the round's own evidence gate names none (`evidence_gate`) and is not a conflict.
REASON_REBASE = "rebase_conflict"
REASON_REGATE = "regate_red"

#: Why a record anchored at AD-034-R45 opts nothing in (`readings`' `problem`).
READING_NO_BASELINE = "no_baseline"
READING_WINDOW = "window"
READING_UNDATED = "undated"
READING_NO_UNION = "no_union"

#: R46: how long a merge round waits on a kept branch's held paths before it proceeds and records the lapse.
#: **No measured basis** (R46: "`kept_hold_s` has no measured basis; the building task records every hold and every
#: lapse so the first week measures it"). Thirty minutes is the declared starting value: a redrive that resolves only
#: its conflict is 50k to 80k tokens (factory DN-012 section 5), a session of minutes, and a merge round that waits
#: longer than that holds a parallel slot for nothing.
KEPT_HOLD_S_DEFAULT = 1800
#: How often a waiting round measures the held paths again. **No measured basis**: a pass is minutes apart, and a
#: re-measure is a few git calls.
KEPT_HOLD_POLL_S_DEFAULT = 30

#: The records (R46): a round met a held path and waits; a round waited `kept_hold_s` and proceeds.
EVENT_KEPT_HOLD_WAITED = "kept_hold_waited"
EVENT_KEPT_HOLD_LAPSED = "kept_hold_lapsed"
#: The merge record's key: what the round waited on, for how long, and whether it lapsed.
MERGE_KEY = "kept_hold"

#: Task states in which a kept branch no longer holds: the task ended (R46: "until it lands or is ended").
ENDED_STATES = ("completed", "verified", "superseded", "withdrawn", "rejected")
#: Finish outcomes that landed the branch: the one definition, `stations.LANDED_OUTCOMES` (SEL-135, REVIEW-012 F-01).
#: A `parts_not_in_merge` branch is on main, so it holds no path against another round.
LANDED_OUTCOMES = QS_LANDED_OUTCOMES


class OptimisticConfigError(ValueError):
    """`dispatch.concurrency` or the hold's keys cannot be honoured."""


# ------------------------------------------------------------------------------------------- the config, at load

def _seconds(block: dict, key: str, default) -> float:
    value = block.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise OptimisticConfigError(f"dispatch.{key} must be a positive number of seconds, got {value!r}")
    return value


def load_settings(block: dict, project_dir: Path, config: dict, records=None) -> None:
    """Validate and fill `concurrency`, `kept_hold_s` and `kept_hold_poll_s` in the dispatch `block`, in place.

    `optimistic` is refused unless an opt-in record counts for this project (`opted_in`); the refusal names the
    ruling, the record it needs and, where a record is anchored there but does not count, that record and why.
    `records` is the register's records (default `qc.parallel_records(project_dir, config)`), read only for
    `optimistic`, so a `declared` project reads no register here.
    """
    mode = block.get(CONFIG_KEY, DECLARED)
    if mode not in MODES:
        raise OptimisticConfigError(f"dispatch.{CONFIG_KEY} must be one of {', '.join(MODES)}, got {mode!r} "
                                    f"(AD-034-R45)")
    block[CONFIG_KEY] = mode
    block["kept_hold_s"] = _seconds(block, "kept_hold_s", KEPT_HOLD_S_DEFAULT)
    block["kept_hold_poll_s"] = _seconds(block, "kept_hold_poll_s", KEPT_HOLD_POLL_S_DEFAULT)
    if mode != OPTIMISTIC:
        return
    if records is None:
        from seldon.core import qc
        records = qc.parallel_records(project_dir, config)
    repo = Path(project_dir).resolve().name
    mine = readings(records).get(repo, [])
    if any(r["problem"] is None for r in mine):
        return
    said = "; ".join(f"{r['id']} {problem_words(r)}" for r in mine)
    raise OptimisticConfigError(
        f"dispatch.{CONFIG_KEY} is {OPTIMISTIC!r} but no accepted record anchored at AD-034-R45 names {repo!r} in "
        f"its scope, states its baseline as `seldon dispatch status` prints it (\"last {READING_DAYS} days: N "
        f"finish(es), ...\") and states that its append-only ledgers merge by union ({UNION_WORDS}, AD-034-R47)"
        + (f" ({said})" if said else "")
        + f"; write that record (AD-034-R45) or set dispatch.{CONFIG_KEY}: {DECLARED}")


def is_optimistic(cfg: dict | None) -> bool:
    """Whether a loaded dispatch block runs under R45."""
    return (cfg or {}).get(CONFIG_KEY) == OPTIMISTIC


# ------------------------------------------------------------------------------------------- R45's reading

def reading(events: list, now: datetime | None = None, days: int = READING_DAYS) -> dict:
    """R45's reading over the last `days` days of a project's own store: the finishes (`merged` and `merge_blocked`,
    the population AD-037-R9's baseline counts), and of them the ones blocked `rebase_conflict`, or `regate_red` on
    overlapping files. An empty window gives None for the share, never a zero that reads as a measurement."""
    from seldon.core.timestamps import parse_ts
    now = now or datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    merged = blocked = rebase = regate = 0
    for e in events:
        if e.get("event_type") != "dispatch_finished":
            continue
        p = e.get("payload") or {}
        if p.get("outcome") not in ("merged", "merge_blocked"):
            continue
        at = parse_ts(e.get("timestamp"))
        if at is None or not since <= at <= now:
            continue
        if p["outcome"] == "merged":
            merged += 1
            continue
        blocked += 1
        m = p.get("merge") or {}
        if m.get("reason") == REASON_REBASE:
            rebase += 1
        elif m.get("reason") == REASON_REGATE and m.get("files"):
            regate += 1
    finishes = merged + blocked
    conflicts = rebase + regate
    return {"days": days, "since": since.isoformat().replace("+00:00", "Z"), "finishes": finishes,
            "merged": merged, "merge_blocked": blocked, "conflicts": conflicts, "rebase_conflict": rebase,
            "regate_red_overlap": regate, "share": None if not finishes else conflicts / finishes}


def reading_words(b: dict) -> str:
    """One line of `reading` for `seldon dispatch status`, which an opt-in record's statement carries."""
    if not b["finishes"]:
        return f"no finish in the last {b['days']} days"
    return (f"last {b['days']} days: {b['finishes']} finish(es), {b['conflicts']} blocked on overlapping writes "
            f"({b['rebase_conflict']} rebase_conflict, {b['regate_red_overlap']} regate_red on overlap) "
            f"({b['share']:.0%} of finishes)")


_READING_RE = re.compile(
    r"last (?P<days>\d+) days: (?P<finishes>\d+) finish\(es\), (?P<conflicts>\d+) blocked on overlapping writes "
    r"\((?P<rebase_conflict>\d+) rebase_conflict, (?P<regate_red_overlap>\d+) regate_red on overlap\)")


def parse_reading_words(text: str) -> dict | None:
    """The figures of the first `reading_words` line in `text`, or None when it holds none. "no finish in the last N
    days" is not a baseline: it measured nothing, and the return rule has nothing to compare with."""
    m = _READING_RE.search(text or "")
    if not m:
        return None
    out = {k: int(v) for k, v in m.groupdict().items()}
    out["share"] = out["conflicts"] / out["finishes"] if out["finishes"] else None
    return out


def _day(raw) -> date | None:
    try:
        return date.fromisoformat(str(raw or "")[:10])
    except ValueError:
        return None


def readings(records) -> dict:
    """`{repo: [reading, ...]}`: every accepted record other than R45 itself whose `rationale.anchor` is AD-034-R45,
    under each repository its scope names, oldest first. A reading is `{id, date, day, baseline, problem}`; `problem`
    is None for a reading that counts, else why not (`READING_*`). A baseline that counted no finish is
    `READING_NO_BASELINE`: it measured nothing, its share is None, and R45's return rule could never find a reading
    above it; status prints "no finish in the last N days" for that window, never the figures (SEL-119)."""
    out: dict = {}
    for r in records:
        if r.status != "accepted" or r.id == RULING:
            continue
        if ((r.get("rationale") or {}).get("anchor") or "") != ANCHOR:
            continue
        statement = str(r.get("statement") or "")
        baseline = parse_reading_words(statement)
        day = _day(r.get("date"))
        problem = (READING_NO_BASELINE if not baseline or not baseline["finishes"]
                   else READING_WINDOW if baseline["days"] != READING_DAYS
                   else READING_UNDATED if day is None
                   else READING_NO_UNION if UNION_WORDS not in statement else None)
        rd = {"id": r.id, "date": str(r.get("date") or ""), "day": day, "baseline": baseline, "problem": problem}
        for repo in r.get("scope") or []:
            out.setdefault(repo, []).append(rd)
    for rs in out.values():
        rs.sort(key=lambda x: (x["day"] is None, x["day"] or date.min, x["id"]))
    return out


def problem_words(r: dict) -> str:
    """Why one reading does not count, in words for a refusal."""
    return {READING_NO_BASELINE: "states no baseline as status prints it",
            READING_WINDOW: f"states a baseline over {r['baseline'] and r['baseline']['days']} days, not "
                            f"{READING_DAYS}",
            READING_UNDATED: f"has a date {r['date']!r} that does not parse",
            READING_NO_UNION: f"does not state that the project's ledgers merge by union ({UNION_WORDS})"}.get(
        r["problem"], "counts")


def state(project_dir: Path, cfg: dict, events: list, records, now: datetime | None = None) -> dict:
    """What `seldon dispatch status` shows of R45 for a loaded config: `{mode, line, ...}`. Under `optimistic`, the
    reading now, the opt-in record's baseline, and, once `READING_DAYS` have passed since the opt-in, whether the share
    is above the baseline's (R45's return rule: the project records the reading and returns to `declared`)."""
    mode = cfg.get(CONFIG_KEY, DECLARED)
    if mode != OPTIMISTIC:
        return {"mode": mode, "line": f"{DECLARED} (AD-034-R1: `Exclusive` absent means yes; {OPTIMISTIC} needs an "
                                      f"accepted record anchored at AD-034-R45)"}
    now = now or datetime.now(timezone.utc)
    b = reading(events, now)
    repo = Path(project_dir).resolve().name
    counted = [r for r in readings(records).get(repo, []) if r["problem"] is None]
    opt_in = counted[0] if counted else None
    out = {"mode": mode, "reading": b, "opt_in": opt_in and opt_in["id"],
           "baseline": opt_in and opt_in["baseline"], "return_due": None,
           "kept_hold_s": cfg.get("kept_hold_s"), "kept_hold_poll_s": cfg.get("kept_hold_poll_s")}
    line = f"{OPTIMISTIC} (AD-034-R45): {reading_words(b)}"
    if opt_in:
        base = opt_in["baseline"]
        line += f"; baseline in {opt_in['id']}: {base['conflicts']} of {base['finishes']}"
        line += f" ({base['share']:.0%})" if base["share"] is not None else ""
        if opt_in["day"] is not None and now.date() >= opt_in["day"] + timedelta(days=READING_DAYS):
            above = b["share"] is not None and base["share"] is not None and b["share"] > base["share"]
            out["return_due"] = above
            line += ("; ABOVE the baseline: R45 returns this project to declared (record this reading)" if above
                     else "; not above the baseline (record this reading)")
        else:
            line += f"; compared after {READING_DAYS} days"
    line += f"; kept_hold_s {cfg.get('kept_hold_s')}"
    out["line"] = line
    return out


# ------------------------------------------------------------------------------------------- R46: the kept branch

def kept_candidates(events: list, exclude: str | None = None) -> list:
    """Task ids whose newest `dispatch_finished` did not land and names a branch: the kept branches a hold may read.
    Whether the branch is still there is `measured_writes`' to say (it reads `refs/heads/<branch>`)."""
    last: dict = {}
    for e in events:
        if e.get("event_type") == "dispatch_finished":
            p = e.get("payload") or {}
            if p.get("task_id"):
                last[p["task_id"]] = p
    return [tid for tid, p in last.items()
            if tid != exclude and p.get("outcome") not in LANDED_OUTCOMES and p.get("branch")]


def held_paths(project_dir: Path, branch: str, events: list, union_of, state_of, exclude: str | None = None) -> dict:
    """`{task_id: [path, ...]}`: what each kept branch holds (R46), the non-union paths it changed since its fork.

    Args:
        project_dir: The primary checkout.
        branch: The project's main branch (`dispatch.branch`), as `measured_writes` takes it.
        events: The project's event store.
        union_of: ``paths -> the subset git merges by union``, as `edge_writes.met` takes it.
        state_of: ``task_id -> graph state``; a task in `ENDED_STATES` holds nothing.
        exclude: The task whose own round is asking (it never waits on itself).
    """
    out: dict = {}
    for tid in kept_candidates(events, exclude):
        m = EW.measured_writes(project_dir, branch, events, tid)
        if m["source"] != EW.SOURCE_KEPT_BRANCH or not m["paths"]:
            continue
        paths = sorted(EW.non_union(m["paths"], union_of))
        if not paths:
            continue
        if state_of(tid) in ENDED_STATES:
            continue
        out[tid] = paths
    return out


def meets(own: list, held: dict, union_of) -> dict:
    """`{holder: [common path, ...]}` for each held set the round's own measured writes meet (union paths left out on
    both sides, as `edge_writes.met` leaves them)."""
    mine = EW.non_union(own, union_of)
    return {tid: sorted(mine & set(paths)) for tid, paths in held.items() if mine & set(paths)}


def redrive_first(project_dir: Path, branch: str, events: list, union_of) -> set:
    """The tasks whose redrive goes first among launches (R46): each one a kept branch that holds a path. The task is
    a candidate again only once it was redriven, so a candidate in this set is a holder's redrive. Graph state is not
    read: a candidate is not ended."""
    out = set()
    for tid in kept_candidates(events):
        m = EW.measured_writes(project_dir, branch, events, tid)
        if m["source"] == EW.SOURCE_KEPT_BRANCH and EW.non_union(m["paths"] or [], union_of):
            out.add(tid)
    return out


class KeptHold:
    """One merge's wait on kept branches (R46): measured each round, bounded by `kept_hold_s` over the whole merge.

    `wait(own)` returns once no held path meets `own`, or once the merge has waited `kept_hold_s` in all; after a
    lapse it never waits again (the bound is the merge's, not each round's). `emit(type, payload)` writes the records;
    `measure()` returns `held_paths`' map now. `clock` and `sleep` are `time.monotonic` and `time.sleep`.
    """

    def __init__(self, task_id: str, hold_s: float, poll_s: float, measure, union_of, emit,
                 clock=time.monotonic, sleep=time.sleep):
        self.task_id, self.hold_s, self.poll_s = task_id, hold_s, poll_s
        self.measure, self.union_of, self.emit = measure, union_of, emit
        self.clock, self.sleep = clock, sleep
        self.started: float | None = None
        self.waited_on: dict = {}
        self.lapsed = False
        self.waited_s = 0.0

    def wait(self, own: list) -> None:
        if self.lapsed:
            return
        while True:
            met = meets(own, self.measure(), self.union_of)
            if not met:
                if self.started is not None:
                    self.waited_s = round(self.clock() - self.started, 3)
                return
            now = self.clock()
            if self.started is None:
                self.started = now
            for holder, paths in met.items():
                if self.waited_on.get(holder) != paths:
                    self.waited_on[holder] = paths
                    self.emit(EVENT_KEPT_HOLD_WAITED, {"task_id": self.task_id, "holder": holder, "paths": paths,
                                                       "kept_hold_s": self.hold_s})
            elapsed = now - self.started
            if elapsed >= self.hold_s:
                self.lapsed = True
                self.waited_s = round(elapsed, 3)
                self.emit(EVENT_KEPT_HOLD_LAPSED, {"task_id": self.task_id, "kept_hold_s": self.hold_s,
                                                   "waited_s": self.waited_s,
                                                   "holders": {h: p for h, p in met.items()},
                                                   "paths": sorted({x for p in met.values() for x in p})})
                return
            self.sleep(min(self.poll_s, self.hold_s - elapsed))

    def record(self) -> dict | None:
        """The merge record's `kept_hold`, or None when the merge never waited."""
        if self.started is None:
            return None
        return {"waited_s": self.waited_s, "lapsed": self.lapsed, "holders": dict(self.waited_on),
                "kept_hold_s": self.hold_s}
