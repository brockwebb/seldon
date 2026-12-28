"""SEL-055 (AD-034 ADDENDUM 13, R38, R39): the full suite runs on main on a schedule, and its red closes the merges that
can change a test.

`maybe_run` is called by main's own child (`seldon.commands.dispatch_main_run`, which a pass starts and does not wait
for, SEL-294, AD-034-R72). It asks `gate_plan.scheduled_due` whether the scheduled run is due (on an idle pass after `full_every_s`, on any
pass after `full_overdue_s`, or at once after a merge under a red main) and, if so, runs `run_scheduled`. `seldon gate
main` runs `run_scheduled` by hand.

`run_scheduled` checks out main's head, detached, at `dispatch.gate.scheduled_worktree` (fresh for each run, with
`dispatch.worktree_links` linked in, removed after), runs `dispatch.gate_command` there under `dispatch.gate_timeout_s`,
and writes one `gate_run` record with call site `scheduled`. A red run that opens a closure (the previous scheduled run
passed, or none is recorded) rings `dispatch.notify` once and opens one Issue (`main_red`); a pass that ends a closure
rings `notify` once (`main_green`). The merge round reads the closure from the records (`gate_plan.main_red`).

SEL-345 (AD-034 ADDENDUM 65): the Issue is resolved when its red ends (`resolve_ended_issues`), by the scheduled run
that passed or by the finish of the branch that landed on a passing full gate. Every scheduled run also resolves any
whose closing was missed.

Prior art (the addendum's section 2): Google TAP's split of selection at submission and the whole suite on a batched
schedule (Memon et al. 2017, as squiddy DN-043 read it), and tree closure on a red continuous build.

SEL-175 (AD-034 ADDENDUM 33, R38 as amended): where `dispatch.gate.coverage_map` declares `record`, a scheduled run
whose gate passed re-records the reach table in the same checkout (`record_reach`, a second pass: the gate's own run
stays `gate_command`, which R39 and R41 read) and commits it on main as its own record commit, with one
`gate_reach_recorded` record.

SEL-293 (AD-034 ADDENDUM 51): the run is also due when a change landed on a gate that named what it could not judge
(`gate_plan.owed_landings`). SEL-297 (AD-034 ADDENDUM 54): the reach table's age makes no run due, as SEL-208 had it do.
A passing run draws the whole map again once it is `dispatch.gate.reach_redraw_s` old, and until then records only the
test files the map cannot speak for (`gate_reach.to_draw`).

SEL-174R (AD-034 ADDENDUM 34, R58, R59): after its own record, every scheduled run writes one `gate_budget_escape` per
test file it failed that a landed change's budgeted gate left out since the last green run, and, where
`dispatch.gate.budget` is set, one `gate_budget_reading` (the budget's range from the long run, the recent window's
drift, the predicted-against-actual chart, the hypothesis's comparison). Both are records; nothing reads them to stop.

SEL-266 Part B (filing e4bb351d): where the full tier is the declared pass record (`dispatch.gate_record.at:
scheduled`, `gate_record_rule.full_tier`), the run's full gate is that record command in the same checkout
(`run_record`): its line is committed on main as its own record commit, as SEL-175 commits the reach table, and the
`gate_run` outcome R39 reads is the line's pass field (`gate_record_rule.scheduled_reading`), with the record named on
the `gate_run` under `gate_record`.

SEL-294 (AD-034 ADDENDUM 53): changes land while this run is on. Its record names those its commit did not hold
(`landed_during`), and it is written when the gate ends, before the recording. Run by the child, nothing is written to
the primary's tree: the reach table and the ledger's lines are left in `pending` for the next pass, which commits them
under the pass lease (`dispatch_main_run.take_in`).
"""
from __future__ import annotations

import fcntl
import shutil
import sys
from collections import Counter
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path

import click

from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec
from seldon.core import gate_record_rule as RR
from seldon.core import worktree as WT
from seldon.core.events import read_events, store_lock, store_path

ACTOR = "dispatcher"
#: The notification outcomes R39 adds to `dispatch.notify`'s `SELDON_NOTIFY_OUTCOME`.
NOTIFY_MAIN_RED, NOTIFY_MAIN_GREEN = "main_red", "main_green"
#: The Issue type a red scheduled run opens (R39).
ISSUE_MAIN_RED = "main_red"
#: SEL-062 (AD-034-R38 amended, REVIEW-001 F-12): a scheduled run that raised something other than a busy checkout or a
#: configuration error. Recorded once per failing pass with the reason it was due; the next pass asks again.
EVENT_SCHEDULED_ERROR = "gate_scheduled_error"
#: SEL-070 (REVIEW-002 F-06, AD-034-R38 as amended by ADDENDUM 17): the standing condition of a scheduled run the
#: configuration refuses (a checkout the run did not create, a gate that cannot be checked out). Recorded once per
#: episode as `gate_scheduled_error` with `refused: true`, and counted in the stuck streak under this key so it rings.
REFUSED_SCHEDULED_CHECKOUT = "gate_scheduled_refused"
#: How many failed files a notification and an Issue name (the record holds them all).
NAMED_FILES_CAP = 10
#: SEL-175 (AD-034 ADDENDUM 33): one record per scheduled run that passed in a project whose coverage map declares
#: `record`, saying whether the reach table was re-recorded and committed, and if not, why.
EVENT_REACH_RECORDED = "gate_reach_recorded"
REACH_RECORDED, REACH_CURRENT, REACH_NOT_RECORDED = "recorded", "current", "not_recorded"
#: SEL-218 (AD-037 ADDENDUM 16, Amendment 16.1 of AD-037-R17): the `gate.call_site` the pass lease names while the
#: re-record's recorder runs. The recording writes only its scratch directory (gitignored runtime state no consumer
#: reads), so the lease is in the `gate` phase for it, as for the gate it follows; only the table's copy into the
#: primary and its commit are in `pass`.
CALL_SITE_REACH_RECORD = "reach_record"
#: The recorder's own progress log in its scratch directory (`gate_reach.record`), which `seldon dispatch status` and a
#: consumer's refusal read for the recording's progress (AD-037-R20).
REACH_PROGRESS_LOG = "progress.log"


#: SEL-294 (AD-034-R72): one record per ledger line the child's run left for a pass to commit: whether it was, and if
#: not, why. A run by hand commits its own and says so on its `gate_run`.
EVENT_LEDGER_RECORDED = "gate_ledger_recorded"
#: What a `gate_run`'s `gate_record.reason` says while its line waits for the pass.
LEDGER_PENDING = "pending: the project's next pass commits the line (AD-034-R72)"


def main_run_path(project_dir: Path, cfg: dict) -> Path:
    """SEL-294: the lock main's child holds for its whole life, beside the pass lease."""
    return D.config_path(project_dir, cfg["lease_file"]).with_name("main_run.lock")


def mark_main_run(project_dir: Path, cfg: dict, **run) -> None:
    """Record on that lock what the child is doing (`phase`, `commit`, `gate`), for `seldon dispatch status`. A process
    that does not hold it (a run by hand, a pass) changes nothing."""
    import os
    if not cfg.get("lease_file"):
        return
    path = main_run_path(project_dir, cfg)
    body = D.read_lease(path)
    if body.get("holder") and body.get("pid") == os.getpid():
        D._rewrite_lease(path, {**body, "run": {**run, "since": _iso_now()}})


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@contextmanager
def _phase(project_dir: Path, cfg: dict, call_site: str, log: Path, commit: str):
    """One gate, recording or trial: marked on the pass lease when this process holds it (AD-037-R17) and on
    `main_run.lock` when it holds that (AD-034-R72)."""
    from seldon.commands import dispatch_worktree as W
    log = Path(log)
    mark_main_run(project_dir, cfg, phase=call_site, commit=commit,
                  gate={"call_site": call_site, "log": str(log), "started_at": _iso_now(),
                        "offset": log.stat().st_size if log.is_file() else 0})
    with W._gate_phase(project_dir, cfg, call_site, log, None):
        yield


def _append(project_dir: Path, ev: dict) -> None:
    from seldon.core.events import append_event
    append_event(project_dir, ev)


def budget_records(project_dir: Path, gcfg: dict, events: list, scheduled: dict, *, session_id: str | None,
                   actor: str = ACTOR) -> dict:
    """SEL-174R (AD-034-R58, R59): the scheduled run's budget records, appended after its `gate_run` (`scheduled`,
    already in `events`). Returns `{escapes, reading}` (the count, and the reading or None)."""
    from seldon.core import gate_budget as GB
    from seldon.core.events import make_event
    got = GB.escapes(events, scheduled)
    written = []
    for row in got:
        ev = make_event(GB.EVENT_ESCAPE, actor, "accepted", row, session_id=session_id)
        _append(project_dir, ev)
        written.append(ev)
    reading = None
    if gcfg.get("budget"):
        # SEL-260: the reading's escape counts include the escapes this run just wrote.
        reading = GB.reading(events + written, gcfg["budget"])
        reading["scheduled_run"] = scheduled.get("event_id")
        _append(project_dir, make_event(GB.EVENT_READING, actor, "accepted", reading, session_id=session_id))
    # SEL-260 (AD-034-R39 as amended): the rows go back to the run, whose red notification and Issue name them.
    return {"escapes": len(got), "rows": got, "reading": reading}


def candidates_text(rows: list) -> str:
    """SEL-260 (AD-034-R39 as amended): R58's candidates for a red run, one clause per failed file, for the
    notification and the `main_red` Issue: `<file>: attributed to <task>` when one change is charged, else `<file>: N
    candidates (<tasks>)`. Empty when no budgeted gate left out a failed file (the red is not an escape)."""
    by: dict = {}
    for r in rows:
        by.setdefault(r.get("test"), []).append(str(r.get("task_id") or r.get("branch")))
    parts = []
    for f in sorted(by):
        tasks = by[f]
        parts.append(f"{f}: attributed to {tasks[0]}" if len(tasks) == 1
                     else f"{f}: {len(tasks)} candidates ({', '.join(tasks)})")
    return "; ".join(parts)


def record_reach(project_dir: Path, wt: Path, gcfg: dict, main_sha: str, *, phase=None,
                 interpreter: str | None = None, pending: dict | None = None) -> dict | None:
    """SEL-175 (AD-034 ADDENDUM 33): after a passing scheduled gate, re-record the reach table in the same checkout of
    main's head and commit it on the primary as its own record commit. None when the project's coverage map declares
    no `record`. Otherwise `{outcome, commit, table, ...}`: `current` when the table on the checkout already records
    this commit, `recorded` (with `table_commit`, the record commit's sha, or `committed: False` and the reason) or
    `not_recorded` with `reason` (a ceiling, no unit with a good row, a recorder that cannot start). Never raises for
    what the recording finds: the gate's record is already made, and the plans name a stale table.

    SEL-289 (AD-034 ADDENDUM 50): `recorded` and `current` carry `refused_rows`, the table's own `{test file: reason}`
    of the test files left out of it because their row was refused; empty when it lacks none. The outcome is `recorded`
    all the same, since a table was, so a reader that raises only another outcome must read this field too.

    SEL-218 (AD-037 ADDENDUM 16): `phase(log)` is a context manager the recording and the table's build run inside
    (`run_scheduled` passes the gate phase's mark, with the recorder's progress log); the copy into the primary and the
    commit run after it, in the phase the caller holds. None runs everything as the caller holds it.

    SEL-267 (filing 38940c97): `interpreter` is the project's declared `dispatch.stations.interpreter`; the recorder runs
    each unit under it, as `run_record` runs the record command, and a recording whose interpreter cannot import
    coverage.py is `not_recorded` with a reason naming `gate_reach.NO_COVERAGE`, so no short table is committed.

    SEL-297 (AD-034 ADDENDUM 54, AD-034-R73): which test files run is `gate_reach.to_draw`'s answer. `drawn` is `whole`
    or `part`, `why` its reason or the count of each reason, `rows_run` and `rows_kept` the test files recorded and
    those whose row was kept. A saving is real only where `committed` is true.

    SEL-294 (AD-034-R72): with `pending` (the child's), a built table is not committed here: `pending["table"]` names it
    for the pass (`commit_table`)."""
    from seldon.core import gate_reach as GR
    phase = phase or (lambda log: nullcontext())

    cmap = gcfg.get("coverage_map")
    if not cmap or "record" not in cmap:
        return None
    # SEL-294: the limits protect against a hang only, since the recording runs beside the queue at low priority.
    factor = gcfg["main_limit_factor"]
    rcfg = {**cmap["record"], **{k: cmap["record"][k] * factor for k in ("unit_timeout_s", "wall_ceiling_s")}}
    out = {"commit": main_sha, "table": cmap["table"], "outcome": REACH_NOT_RECORDED,
           "interpreter": interpreter or sys.executable}
    current = wt / cmap["table"]
    previous = None
    if current.is_file():
        try:
            previous = GR.read_table(current)
        except GR.ReachTableError:
            pass   # unreadable: drawn whole, as a missing one is, and nothing is carried from it
    units = GR.units_of(wt, rcfg)
    # SEL-297 (AD-034 ADDENDUM 54): the whole map only when it is old enough or cannot be used; else what it lacks.
    whole, run = GR.to_draw(wt, previous, cmap["table"], cmap, units, main_sha, gcfg["reach_redraw_s"])
    if whole is None:
        # Current when it lacks nothing, or when main's tree is the last recorded one but for the table itself: a refused
        # or failing test file is not tried again on the tree that gave that answer.
        last = previous.recorded_to
        if not run or last == main_sha or WT.git(
                wt, "diff", "--quiet", last, main_sha, "--", ".", f":(exclude){cmap['table']}").returncode == 0:
            out.update({"outcome": REACH_CURRENT, "recorded_on": previous.commit, "refused_rows": previous.refused_rows,
                        "rows_run": 0, "rows_kept": len(previous.units)})
            return out
        out.update({"drawn": "part", "why": dict(Counter(run.values())), "rows_run": len(run),
                    "rows_kept": len(units) - len(run)})
        why = f"{len(run)} of {len(units)} test files"
    else:
        run = None
        out.update({"drawn": "whole", "why": whole, "rows_run": len(units), "rows_kept": 0})
        why = "the whole map"
    click.echo(f"scheduled gate: drawing {why} of the reach table: {out['why']} (AD-034-R73)")
    scratch = D.config_path(project_dir, rcfg["scratch"])
    run_dir = scratch / main_sha[:12]
    if scratch.is_dir():
        # One recorded commit's scratch is kept (a killed run resumes on the same commit); older ones go.
        for d in scratch.iterdir():
            if d.is_dir() and d.name != run_dir.name:
                shutil.rmtree(d)
    out["scratch"] = D.config_rel(project_dir, run_dir)
    built = run_dir / "reach_table.json.gz"
    # SEL-218: everything up to the table's copy writes only `run_dir` (and the recorder's units run in `wt`).
    with phase(run_dir / REACH_PROGRESS_LOG):
        try:
            got = GR.record(wt, run_dir, rcfg, cmap["copies"], primary=project_dir, env_primary=project_dir,
                            say=click.echo, interpreter=interpreter, only=None if run is None else sorted(run))
        except GR.RecordError as exc:
            out["reason"] = f"recorder: {exc}"[:500]
            return out
        out.update({"units": len(units), "ran": got["ran"], "failures": got["failures"],
                    "wall_s": got["wall_s"], "recorder": got["recorder"], "pilot": got["pilot"],
                    # Test files whose tests still failed after the retries: their rows stand (a failing test records
                    # less than its file reaches), named here so a person can see which rows are short.
                    "failing_tests": got["failing_tests"]})
        if got["ceiling"]:
            out["reason"] = (f"wall_ceiling_s: the recording crossed {rcfg['wall_ceiling_s']} s; the partial "
                             f"checkpoint is kept")
            return out
        try:
            table = GR.table_from_checkpoint(run_dir / GR.CHECKPOINT, built, units=units, commit=got["commit"],
                                             rcfg=rcfg, copies=cmap["copies"],
                                             source=f"R38's scheduled run (seldon.core.gate_reach.record, row format "
                                                    f"{GR.ROW_FORMAT}) on {main_sha[:12]}",
                                             # SEL-268 (AD-034 ADDENDUM 43): the table this one replaces, so a pair
                                             # a faster run dropped from unchanged code is kept, and counted.
                                             previous=previous, tree=wt, run=run, why=whole)
        except GR.RecordError as exc:
            out["reason"] = f"table: {exc}"[:500]
            return out
    out["carried_pairs"] = table.carried_pairs
    if table.carry and table.carry.get("reason"):
        out["carry_reason"] = table.carry["reason"]   # a previous table was there but nothing could be compared
    message = (f"record: reach table re-recorded on {main_sha[:12]} by the scheduled run, {len(table.units)} test "
               f"files (AD-034-R38, AD-034 ADDENDUM 33)")
    if run is not None:
        message += f"; {len(run)} recorded, the other rows kept from {previous.commit[:12]} (AD-034 ADDENDUM 54)"
    if table.carried_pairs:
        message += (f"; {table.carried_pairs} (file, function) pair(s) carried from unchanged code (AD-034 "
                    f"ADDENDUM 43)")
    if table.refused_rows:
        message += f"; {len(table.refused_rows)} test file(s) left out, their rows refused (AD-034 ADDENDUM 50)"
    out.update({"outcome": REACH_RECORDED, "rows": len(table.by_func), "refused_rows": table.refused_rows})
    if pending is not None:
        pending["table"] = {"built": str(built), "message": message, "reach": out}
        return out
    out.update(commit_table(project_dir, cmap["table"], built, main_sha, message))
    return out


def commit_table(project_dir: Path, table: str, built: Path, main_sha: str, message: str) -> dict:
    """The built reach table committed on the primary, alone: `{committed, table_commit}`, and `reason` when it was not.
    Only over the table the run started from (SEL-294: `table_moved` otherwise). The primary is left as it was on any
    failure, a commit that raises too: an uncommitted table is c7 dirt that would hold every launch (`WT.put_back`)."""
    out = {"committed": False, "table_commit": None}
    dest = Path(project_dir) / table
    now = dest.read_bytes() if dest.is_file() else None
    if now != WT.show(project_dir, main_sha, table):
        return {**out, "reason": f"table_moved: {table} on the primary is not main's at {main_sha[:12]}; the new one was "
                                 f"not committed"}
    if not Path(built).is_file():
        return {**out, "reason": f"table_gone: {built} is not there any more"}
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copyfile(built, dest)
        done = D.commit_paths(project_dir, [table], message)
    except Exception:
        WT.put_back(project_dir, {table: now})
        raise
    if done.get("committed"):
        return {"committed": True, "table_commit": WT.rev(project_dir, "HEAD")}
    WT.put_back(project_dir, {table: now})
    return {**out, "reason": f"commit: {done.get('reason')}: {str(done.get('stderr') or '')[:300]}"}


#: SEL-266 Part B: the record commit's subject on main.
RECORD_COMMIT_SUBJECT = "gate_record: {outcome} recorded for {commit} in {ledger} by the scheduled run (AD-034-R38, SEL-266)"


def run_record(project_dir: Path, cfg: dict, wt: Path, main_sha: str, log: Path, *, factor: float = 1,
               pending: dict | None = None) -> tuple:
    """SEL-266 Part B (filing e4bb351d; AD-034-R38, R39 as amended): the scheduled run's full tier where it is the
    declared pass record (`gate_record.at: scheduled`). Runs the record command in the checkout of main's head `wt`
    as the merge round runs it (`gate_record.run`, under the computed limit, the declared interpreter and the stall
    bound, AD-034-R55), reads the line it appended for `main_sha` (`gate_record_rule.scheduled_reading`), and commits
    the ledger on the primary as its own record commit, as SEL-175 commits the reach table, so a consumer that reads
    the ledger on main (squiddy DN-043 R-185, R-188) finds the pass there.

    A fail line is a reading and is committed too. A run that could not judge (`unrunnable`) commits nothing. When the
    primary's ledger has only grown since `main_sha` (a change landed during the run), the line is appended after what is
    there (SEL-294); when it changed in any other way nothing is written: `committed: False`, `reason: ledger_moved`, and
    the reading still decides the outcome. `factor` multiplies the command's limits; with `pending` (the child's) the
    line is left there for the pass to commit.

    SEL-275 (filing a857a9dd, AD-034 ADDENDUM 45): a command that passed and appended nothing is read from main's ledger
    as the merge round reads a tip (`gate_record.coverage`, the same `tree_paths` and housekeeping). The answer is on
    the record as `coverage`, whose `recorded` is the commit of the line that decided. A covered run's step is
    `gate_record_covered`, so it is not counted as a run of the test files (AD-034-R57).

    Returns `(result, record)`: `result` is what `gate_plan.record_payload` reads, `record` is
    `{command, line, reading, gate, committed, ledger_commit, reason}`, and `coverage` when the ledger was asked."""
    import os
    from seldon.commands import dispatch_worktree as W
    from seldon.core import stations as Q
    gr = cfg[GRec.CONFIG_KEY]
    scfg = Q.load_stations_config(cfg, project_dir)
    env = {**os.environ, WT.PRIMARY_CHECKOUT_ENV: str(project_dir)}
    limit = GRec.pass_limit(project_dir, gr, check_limit=scfg["check_limit"], events=read_events(project_dir),
                            tree=wt)
    limit = {**limit, **{k: limit[k] * factor for k in ("look_s", "stop_s", "gap_stop_s")
                         if isinstance(limit.get(k), (int, float))}}
    with _phase(project_dir, cfg, GP.CALL_SITE_SCHEDULED, log, main_sha):
        row = GRec.run(wt, gr, interpreter=scfg.get("interpreter"), env=env, log_path=log, limit=limit,
                       volatile=scfg["no_progress_volatile"])
    appended = GRec.appended_lines(wt, gr)
    reading = RR.scheduled_reading(row["outcome"], appended, main_sha,
                                   lambda: GRec.coverage(wt, main_sha, gr, W._housekeeping(wt, cfg)))
    cov = reading.get("coverage")
    rec = {"command": gr["command"], "line": list(reading["line"]) if reading["line"] else None,
           "reading": reading["reason"], "gate": GRec.summary(row), "committed": False, "ledger_commit": None,
           "reason": None}
    if row["outcome"] == "unrunnable":
        rec["reason"] = f"{RR.GATE_UNRUNNABLE}: nothing recorded"
    elif cov is not None and cov["recorded"]:
        said = "a pass" if cov["covered"] else "a fail"
        rec["reason"] = (f"{reading['reason']}: the command appended no line; the newest line in {gr['ledger']} for "
                         f"this tree is {said}, recorded for {cov['recorded'][:12]}")
    elif not appended:
        rec["reason"] = f"{RR.NO_LINE}: the command appended no line to {gr['ledger']}"
    else:
        at_main = WT.show(project_dir, main_sha, gr["ledger"]) or b""
        now = (wt / gr["ledger"]).read_bytes()
        if not now.startswith(at_main):
            rec["reason"] = f"ledger_rewritten: the command changed lines of {gr['ledger']} that main holds"
        elif pending is None:
            rec.update(commit_ledger_lines(project_dir, gr["ledger"], main_sha, now[len(at_main):].decode("utf-8"),
                                           reading["outcome"]))
        else:
            pending["ledger"] = {"ledger": gr["ledger"], "commit": main_sha, "outcome": reading["outcome"],
                                 "lines": now[len(at_main):].decode("utf-8")}
            rec["reason"] = LEDGER_PENDING
    if cov is not None:
        rec["coverage"] = cov
    ok = reading["outcome"] == RR.OUTCOME_PASS
    failed = {"files": []}
    if not ok:
        # SEL-325: the names the deciding line keeps, read in the checkout the command ran in.
        failed = GRec.failed_files(wt, gr, reading["line"][0] if reading["line"] else (cov or {}).get("recorded"))
        if reading["line"] is None and cov is None and gr.get("failed_field"):
            failed["reading"]["reason"] += f": {reading['reason']}"
    kind = RR.COVERED_BY_RECORD if reading["reason"] == RR.COVERED else RR.FULL_BY_RECORD
    result = {"ok": ok, "outcome": reading["outcome"], "exit_code": row.get("exit"),
              "timed_out": reading["outcome"] == RR.OUTCOME_TIMEOUT, "seconds": float(row.get("seconds") or 0.0),
              "started_at": row.get("started_at"), "ended_at": row.get("ended_at"),
              "wall_seconds": row.get("wall_seconds"), "asleep_s": row.get("asleep_s"),
              "steps": [{"kind": kind, "command": gr["command"], "ran": True}],
              "failed_files": failed["files"], "failed_reading": failed.get("reading"), "log_path": str(log),
              "tail": row.get("tail") or ""}
    return result, rec


#: How `commit_ledger_lines` begins the reason of a refusal. Only `LEDGER_MOVED` is final: main's own ledger no longer
#: begins with what the run was given. A commit git refused and a ledger with somebody's uncommitted lines may both be
#: answered by another try (REVIEW-021 F-01).
COMMIT_REFUSED = "commit"
LEDGER_DIRTY = "ledger_dirty"
LEDGER_MOVED = "ledger_moved"


def commit_ledger_lines(project_dir: Path, ledger: str, main_sha: str, lines: str, outcome: str) -> dict:
    """The lines the record command appended, committed on the primary's ledger, alone: `{committed, ledger_commit}` or
    `{reason}`. SEL-294: they go after whatever landed on the ledger since `main_sha`; a ledger that no longer begins
    with main's text at `main_sha`, or holds uncommitted lines, is left alone. So is the primary on any failure.

    REVIEW-020 F-02: lines main already holds since `main_sha` are not added again (a pass that committed them and died
    before it said so), and the primary is put back when the commit raises as when it is refused.

    REVIEW-021 F-01: it is put back by its bytes and not by `git checkout`, which needs the index another writer may
    hold: that hold is why the commit was refused. Lines a pass wrote and died before committing are committed here."""
    dest = Path(project_dir) / ledger
    at_main = WT.show(project_dir, main_sha, ledger)
    now = dest.read_bytes() if dest.is_file() else None
    head = WT.show(project_dir, "HEAD", ledger)
    if not (head or b"").startswith(at_main or b""):
        return {"reason": f"{LEDGER_MOVED}: {ledger} on the primary is not main's at {main_sha[:12]} with whole lines "
                          f"added; the line was not committed"}
    sep = b"" if not head or head.endswith(b"\n") or lines.startswith("\n") else b"\n"
    with_lines = (head or b"") + sep + lines.encode("utf-8")
    if now == with_lines:
        now = head
    if (now or b"") != (head or b""):
        return {"reason": f"{LEDGER_DIRTY}: {ledger} on the primary holds uncommitted lines; the line was not committed"}
    if lines and lines.encode("utf-8") in (now or b"")[len(at_main or b""):]:
        had = WT.git(project_dir, "log", "--reverse", "--format=%H", f"-S{lines}", f"{main_sha}..HEAD", "--", ledger)
        return {"committed": True, "ledger_commit": (had.stdout.split() or [None])[0]}
    dest.parent.mkdir(parents=True, exist_ok=True)
    # On any failure the primary is left as it was: an uncommitted ledger is c7 dirt that would hold every launch.
    try:
        dest.write_bytes(with_lines)
        done = D.commit_paths(project_dir, [ledger], RECORD_COMMIT_SUBJECT.format(
            outcome=outcome, commit=main_sha[:12], ledger=ledger))
    except Exception:
        WT.put_back(project_dir, {ledger: now})
        raise
    if done.get("committed"):
        return {"committed": True, "ledger_commit": WT.rev(project_dir, "HEAD")}
    WT.put_back(project_dir, {ledger: now})
    return {"reason": f"{COMMIT_REFUSED}: {done.get('reason')}: {str(done.get('stderr') or '')[:300]}"}


class ScheduledBusy(RuntimeError):
    """Another scheduled run holds this project's scheduled-worktree lock."""


def _lock_path(wt: Path) -> Path:
    return wt.parent / f"{wt.name}.lock"


@contextmanager
def _main_lock(project_dir: Path, gcfg: dict):
    """Hold the scratch checkout's lock (`dispatch.gate.scheduled_worktree`) for the block; yields its path. Shared by
    the scheduled run and SEL-161's release trial, so one project never runs two full gates on main at once.
    `ScheduledBusy` when another run holds it."""
    wt = D.config_path(project_dir, gcfg["scheduled_worktree"])
    wt.parent.mkdir(parents=True, exist_ok=True)
    lock = _lock_path(wt).open("a")
    try:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ScheduledBusy(f"a scheduled run holds {_lock_path(wt)}") from exc
        yield wt
    finally:
        lock.close()


def _check_out_main(project_dir: Path, cfg: dict, wt: Path) -> str:
    """Main's head checked out detached at `wt` (whatever a killed run left there removed first, under its marker),
    with `dispatch.worktree_links` linked in. Returns the commit. The caller removes it with `_clear`."""
    main_sha = WT.rev(project_dir, cfg["branch"])
    if not main_sha:
        raise GP.GateConfigError(f"no commit for branch {cfg['branch']!r} in {project_dir}")
    _clear(project_dir, wt)
    _marker_path(wt).write_text(f"{wt}\n", encoding="utf-8")
    r = WT.git(project_dir, "worktree", "add", "-q", "--detach", str(wt), main_sha)
    if r.returncode != 0:
        raise GP.GateConfigError(f"git worktree add --detach {wt} {main_sha[:12]} failed: "
                                 f"{(r.stderr or r.stdout).strip()}")
    return main_sha


#: SEL-161 (AD-037-R34): the call site a release trial's gate phase names on the pass lease, and its log's name under
#: `dispatch.log_dir`.
CALL_SITE_RELEASE_TRIAL = "release_trial"
RELEASE_TRIAL_LOG = "release_trial.gate.log"


def trial_gate(project_dir: Path, cfg: dict, root: Path, sha: str) -> dict:
    """SEL-161 (AD-037-R34): the project's declared full gate (`dispatch.gate_command`) on main's head, in the scratch
    checkout, under release `root` (`sha`): its root first on `PYTHONPATH`, as a pass that runs it would give its gate
    (`release.child_env`). `gate_plan.run`'s result plus `commit` (main's head). Writes no `gate_run` record: a red
    trial is the candidate's, not main's, so it must not open R39's closure."""
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.core import stations as Q
    project_dir = Path(project_dir)
    gcfg = cfg.get(GP.CONFIG_KEY) or GP.load_gate_config(None, cfg.get("gate_command"))
    if not cfg.get("gate_command"):
        raise GP.GateConfigError("a release trial needs dispatch.gate_command")
    with _main_lock(project_dir, gcfg) as wt:
        main_sha = _check_out_main(project_dir, cfg, wt)
        try:
            WT.link(project_dir, wt, list(cfg.get("worktree_links") or []))
            plan = GP.scheduled_plan(wt, gcfg, f"release trial of {sha[:12]}", cfg["branch"])
            log = D.config_path(project_dir, cfg["log_dir"]) / RELEASE_TRIAL_LOG
            env = REL.child_env(Path(root), sha, RC._base_env())
            click.echo(f"release trial: running the full gate on {cfg['branch']} {main_sha[:12]} under seldon "
                       f"{sha[:12]}; output {D.config_rel(project_dir, log)} (AD-037-R34)")
            with _phase(project_dir, cfg, CALL_SITE_RELEASE_TRIAL, log, main_sha):
                result = GP.run(wt, plan, gcfg, gate_command=cfg["gate_command"],
                                timeout_s=cfg["gate_timeout_s"] * gcfg["main_limit_factor"],
                                log_path=log, primary=project_dir, env=env,
                                **Q.interpreter_kw(Q.load_stations_config(cfg, project_dir)))
        finally:
            _clear(project_dir, wt)
    return {**result, "commit": main_sha}


def _marker_path(wt: Path) -> Path:
    """The ownership marker `run_scheduled` writes before it checks out `wt` and `_clear` removes after it: beside the
    checkout, as the lock is, so nothing the gate command does inside the checkout can forge or remove it."""
    return wt.parent / f"{wt.name}.scheduled"


def _clear(project_dir: Path, wt: Path) -> None:
    """Remove a scheduled checkout a killed run left: as a worktree first, then the directory itself, then git's record
    of it, then the ownership marker.

    REVIEW-001 F-01: a path is removed only when the marker this module writes before each checkout claims it.
    `dispatch.gate.scheduled_worktree` is configuration, so a typo or a merged edit can point it at a tracked directory
    or an in-flight task's worktree, and the removal is `git worktree remove --force` and `rmtree`. A path the marker
    does not claim is refused (GateConfigError, which `maybe_run` reports) and left as it is."""
    marker = _marker_path(wt)
    if wt.exists() or wt.is_symlink():
        claimed = (marker.is_file() and
                   Path(marker.read_text(encoding="utf-8").strip()).resolve() == wt.resolve())
        if not claimed:
            raise GP.GateConfigError(
                f"dispatch.gate.scheduled_worktree names {wt}, which exists and which the scheduled run did not "
                f"create (no ownership marker {marker}); refusing to remove it. Point the key at a scratch path such "
                f"as the default {GP.DEFAULTS['scheduled_worktree']!r}, or remove the path by hand if it is a "
                f"scheduled checkout a run older than REVIEW-001 left")
        WT.remove(project_dir, wt)
        if wt.exists():
            shutil.rmtree(wt)
    WT.git(project_dir, "worktree", "prune")
    marker.unlink(missing_ok=True)


def run_scheduled(project_dir: Path, cfg: dict, why: str, *, session_id: str | None = None, driver=None,
                  database=None, domain_config=None, actor: str = ACTOR, pending: dict | None = None,
                  extra: dict | None = None) -> dict:
    """Run the full gate on main's head (R38) and record it. Returns `{ok, outcome, seconds, gate_run, commit,
    failed_files, opened, closed, issue, issues_resolved}`. Raises `ScheduledBusy` when another run holds the lock and
    `GP.GateConfigError` when the project has no gate command or main cannot be checked out.

    SEL-294 (AD-034-R72): with `pending` (the child's dict) nothing is committed on the primary; what a pass must commit
    is left in it. `extra` is added to the `gate_run` record (`slot_wait_s`)."""
    from seldon.commands import dispatch as S
    from seldon.core import stations as Q

    project_dir = Path(project_dir)
    gcfg = cfg.get(GP.CONFIG_KEY) or GP.load_gate_config(None, cfg.get("gate_command"))
    full = RR.full_tier(cfg.get("gate_command"), cfg.get(GRec.CONFIG_KEY))
    if full is None:
        raise GP.GateConfigError("the scheduled run needs a full tier: dispatch.gate_command, or dispatch.gate_record "
                                 "with `at: scheduled` (SEL-266)")
    rec, factor = None, gcfg["main_limit_factor"]
    with _main_lock(project_dir, gcfg) as wt:
        since = datetime.now(timezone.utc)      # before main's head is read: a finish from here on may not be in it
        main_sha = _check_out_main(project_dir, cfg, wt)
        try:
            WT.link(project_dir, wt, list(cfg.get("worktree_links") or []))
            plan = GP.scheduled_plan(wt, gcfg, why, cfg["branch"])
            log = D.config_path(project_dir, cfg["log_dir"]) / "scheduled.gate.log"
            click.echo(f"scheduled gate: running the full gate on {cfg['branch']} {main_sha[:12]} ({why}); output "
                       f"{D.config_rel(project_dir, log)} (AD-034-R38)")
            if full == RR.FULL_BY_RECORD:
                # SEL-266 Part B (filing e4bb351d): the declared record is the full tier; its line is committed on
                # main as its own record commit, and the outcome R39 reads is that line's pass field.
                result, rec = run_record(project_dir, cfg, wt, main_sha, log, factor=factor, pending=pending)
            else:
                with _phase(project_dir, cfg, GP.CALL_SITE_SCHEDULED, log, main_sha):
                    result = GP.run(wt, plan, gcfg, gate_command=cfg["gate_command"],
                                    timeout_s=cfg["gate_timeout_s"] * factor, log_path=log, primary=project_dir,
                                    **Q.interpreter_kw(Q.load_stations_config(cfg, project_dir)))
            # SEL-294: recorded as soon as it is known, so a red run closes merges (R39) and a recording that is cut
            # short loses no gate. Under the store's lock, so no landing falls between the reading and the record.
            with store_lock(store_path(project_dir)):
                events = read_events(project_dir)
                was_red = GP.main_red(events)
                payload = GP.record_payload(plan, result, call_site=GP.CALL_SITE_SCHEDULED, events=events,
                                            branch=cfg["branch"], log_rel=D.config_rel(project_dir, log))
                payload[GP.LANDED_DURING] = GP.landings_not_held(events, since, lambda sha: WT.git(
                    project_dir, "merge-base", "--is-ancestor", sha, main_sha).returncode == 0)
                payload.update(extra or {})
                if rec is not None:
                    payload["gate_record"] = rec
                ev = GP.emit(project_dir, payload, actor=actor, session_id=session_id)
            if pending is not None:
                pending.update({"gate_run": ev["event_id"], "commit": main_sha})
                if pending.get("ledger"):
                    # REVIEW-020 F-03 (AD-034-R72): on disk before the recording, which can take most of an hour, so a
                    # child killed during it loses the recording only. A pass reads it once this child is gone.
                    from seldon.commands import dispatch_main_run as MAIN
                    MAIN.leave(MAIN.pending_path(project_dir, cfg), pending)
            try:
                budget = budget_records(project_dir, gcfg, events + [ev], ev, session_id=session_id, actor=actor)
            except Exception as exc:  # noqa: BLE001 -- printed, never swallowed: a sensor must not lose the gate's record
                budget = {"error": f"{type(exc).__name__}: {exc}"[:500]}
                click.echo(f"scheduled gate: the budget records were not written: {budget['error']}", err=True)
            # SEL-175 (AD-034 ADDENDUM 33): a passing run re-records the reach table as a second pass in the same
            # checkout; a red run writes no table (its rows would describe a main that does not pass).
            reach = None
            if result["ok"]:
                try:
                    # SEL-218 (AD-037 ADDENDUM 16): the recording is marked as the gate is; before, the lease read
                    # `pass` for all of it (2,702.6 s on 2026-12-09) and refused every consumer's pass meanwhile.
                    reach = record_reach(project_dir, wt, gcfg, main_sha, phase=lambda progress: _phase(
                        project_dir, cfg, CALL_SITE_REACH_RECORD, progress, main_sha), pending=pending,
                        interpreter=Q.load_stations_config(cfg, project_dir).get("interpreter"))
                except Exception as exc:  # noqa: BLE001 -- recorded below and printed: the gate's record must still land
                    reach = {"commit": main_sha, "outcome": REACH_NOT_RECORDED,
                             "reason": f"{type(exc).__name__}: {exc}"[:500]}
        finally:
            _clear(project_dir, wt)
        if reach is not None and not (pending and pending.get("table")):
            say_reach(project_dir, reach, ev["event_id"], actor=actor, session_id=session_id)
    out = {"ok": result["ok"], "outcome": result["outcome"], "seconds": result["seconds"],
           "gate_run": ev["event_id"], "commit": main_sha, "failed_files": result["failed_files"],
           "opened": False, "closed": False, "issue": None, "issues_resolved": [], "reach": reach, "budget": budget,
           "gate_record": rec}
    files = result["failed_files"]
    named = ", ".join(files[:NAMED_FILES_CAP]) + (f" (+{len(files) - NAMED_FILES_CAP} more)"
                                                   if len(files) > NAMED_FILES_CAP else "")
    unnamed = (result.get("failed_reading") or {}).get("reason")
    click.echo(f"scheduled gate: {result['outcome']} in {result['seconds']:.0f} s on {main_sha[:12]} (record "
               f"{ev['event_id'][:8]}){': failed ' + named if files else ''}"
               + (f"; no failed file named: {unnamed}" if unnamed else "")
               + (f"; {rec['reason']}" if rec and rec.get("coverage") else ""))
    if not result["ok"] and was_red is None:
        # R39: the closure opens. Once per red episode: a second red run while it holds rings nothing new.
        out["opened"] = True
        message = (f"main_red: the scheduled full gate on {cfg['branch']} {main_sha[:12]} is {result['outcome']}"
                   + (f" ({named})" if files else " and named no failed file"
                      + (f" ({unnamed})" if unnamed else ""))
                   + "; merges that can change a test are closed until a fix passes (AD-034-R39)")
        # SEL-260 (AD-034-R39 as amended): the changes R58 charged, so the repair filed for this names its change.
        named_changes = candidates_text((budget or {}).get("rows") or [])
        if named_changes:
            message += f"; left out by a budgeted gate (AD-034-R58): {named_changes}"
        S._run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": "", "SELDON_NOTIFY_TASK_NAME": "scheduled gate", "SELDON_NOTIFY_OK": "false",
            "SELDON_NOTIFY_OUTCOME": NOTIFY_MAIN_RED, "SELDON_NOTIFY_MESSAGE": message,
            "SELDON_NOTIFY_RESULT_PATH": "", "SELDON_NOTIFY_LOG_PATH": payload["log_path"] or "",
            "SELDON_NOTIFY_WALL_SECONDS": str(int(result.get("wall_seconds") or result["seconds"])),
        }, task_id="-", label=NOTIFY_MAIN_RED)
        if driver is not None:
            out["issue"] = _open_issue(project_dir, driver, database, domain_config, session_id, cfg, ev, payload,
                                       message)
    elif result["ok"] and was_red is not None:
        out["closed"] = True
        S._run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": "", "SELDON_NOTIFY_TASK_NAME": "scheduled gate", "SELDON_NOTIFY_OK": "true",
            "SELDON_NOTIFY_OUTCOME": NOTIFY_MAIN_GREEN,
            "SELDON_NOTIFY_MESSAGE": f"main_green: the scheduled full gate on {cfg['branch']} {main_sha[:12]} passed; "
                                     f"the closure of {str(was_red.get('event_id'))[:8]} is lifted (AD-034-R39)",
            "SELDON_NOTIFY_RESULT_PATH": "", "SELDON_NOTIFY_LOG_PATH": payload["log_path"] or "",
            "SELDON_NOTIFY_WALL_SECONDS": str(int(result.get("wall_seconds") or result["seconds"])),
        }, task_id="-", label=NOTIFY_MAIN_GREEN)
    if driver is not None:
        # Not only when `was_red`: a landing may have ended the closure, or an earlier closing may have failed.
        out["issues_resolved"] = resolve_ended_issues(project_dir, driver, database, domain_config, session_id,
                                                      events + [ev])
    return out


def say_reach(project_dir: Path, reach: dict, gate_run: str, *, actor: str = ACTOR, session_id=None) -> None:
    """One recording's `gate_reach_recorded` record and its line."""
    from seldon.core.events import append_event, make_event
    append_event(project_dir, make_event(EVENT_REACH_RECORDED, actor, "accepted", {**reach, "gate_run": gate_run},
                                         session_id=session_id))
    click.echo(f"scheduled gate: reach table {reach['outcome']} on {reach['commit'][:12]}"
               + (f" (commit {str(reach.get('table_commit'))[:12]})" if reach.get("table_commit") else "")
               + (f"; left out, rows refused: {reach['refused_rows']}" if reach.get("refused_rows") else "")
               + (f": {reach['reason']}" if reach.get("reason") else ""), err=bool(reach.get("reason")))


def _open_issue(project_dir, driver, database, domain_config, session_id, cfg, ev, payload, message) -> str | None:
    """One `main_red` Issue per closure (R39). A graph that cannot be written is said on stderr; the record and the
    notification already carry the closure, and the merge round reads the record, not the Issue."""
    from seldon.core.artifacts import create_artifact
    try:
        return create_artifact(
            project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
            artifact_type="Issue",
            properties={"name": f"main_red: the scheduled full gate on {cfg['branch']} {payload['commit'][:12]}",
                        "description": message + f". Record {ev['event_id']}; log {payload['log_path']}. Every "
                                       "merge-round plan that selects a test also runs these files until a scheduled "
                                       "run passes or a branch merges on a passing full gate.",
                        "issue_type": ISSUE_MAIN_RED, "importance": "high", "urgency": "high",
                        "detection_method": "build_failure", "target": "content",
                        "files": payload["failed_files"], "gate_run": ev["event_id"]},
            actor=ACTOR, authority="accepted", session_id=session_id)
    except Exception as exc:  # noqa: BLE001 -- reported, never swallowed: the closure stands on the record
        click.echo(f"scheduled gate: could not open the main_red Issue: {type(exc).__name__}: {exc}", err=True)
        return None


def _ended_by(by: dict) -> str:
    """What ended a red, for an Issue's `resolution_notes`: the event `gate_plan.ended_reds` gives."""
    p = by.get("payload") or {}
    if by.get("event_type") == GP.EVENT_GATE_RUN:
        return (f"the scheduled full gate {by.get('event_id')} passed on {str(p.get('commit'))[:12]} at "
                f"{by.get('timestamp')}")
    merge = p.get("merge") or {}
    ev = merge.get("gate_evidence") or {}
    gate = ev.get("event_id") or (ev.get("gate") or {}).get("gate_run")
    return (f"task {p.get('task_id')} landed as {str(merge.get('commit'))[:12]} at {by.get('timestamp')} on a passing "
            f"full gate ({f'gate_run {gate}' if gate else ev.get('source')}; finish {by.get('event_id')})")


#: From each open state of an Issue, the states it is walked through to `resolved` (seldon/domain/research.yaml).
_TO_RESOLVED = {"open": ["resolved"], "in_progress": ["resolved"], "blocked": ["in_progress", "resolved"]}


def resolve_ended_issues(project_dir, driver, database, domain_config, session_id, events: list) -> list:
    """SEL-345 (AD-034-R39, Amendment 65.1): resolve every open `main_red` Issue whose red has ended, naming what ended
    it. Returns the ids resolved. An Issue whose `gate_run` is a live red, or a run `events` does not hold, is left.

    Never raises: the record already lifted the closure, so a graph that cannot be read or written is said on stderr
    and the next scheduled run tries again."""
    from seldon.core.artifacts import commit_writes, plan_state_change, plan_update_artifact
    ended, out = GP.ended_reds(events), []
    if not ended:
        return out
    try:
        with driver.session(database=database) as s:
            rows = s.run("MATCH (i:Issue {issue_type: $kind}) WHERE i.state IN $open AND i.gate_run IN $reds "
                         "RETURN i.artifact_id AS id, i.state AS state, i.gate_run AS red ORDER BY i.created_at",
                         kind=ISSUE_MAIN_RED, open=list(_TO_RESOLVED), reds=list(ended)).data()
    except Exception as exc:  # noqa: BLE001 -- reported, never swallowed: the closure is lifted on the record
        click.echo(f"main_red Issues: could not be read, so none is resolved: {type(exc).__name__}: {exc}", err=True)
        return out
    for row in rows:
        aid, state = row["id"], row["state"]
        note = f"main_green: {_ended_by(ended[row['red']])}, which ended the red of {row['red']} (AD-034-R39)."
        try:
            writes = [plan_update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=aid,
                                           properties={"resolution_notes": note}, actor=ACTOR, authority="accepted",
                                           session_id=session_id)]
            for new in _TO_RESOLVED[state]:
                writes.append(plan_state_change(domain_config=domain_config, artifact_id=aid, artifact_type="Issue",
                                                current_state=state, new_state=new, actor=ACTOR, authority="accepted",
                                                session_id=session_id))
                state = new
            commit_writes(project_dir, driver, database, writes, expect={aid: row["state"]})
        except Exception as exc:  # noqa: BLE001 -- reported, never swallowed, and the others are still tried
            click.echo(f"main_red Issue {aid[:8]}: could not be resolved: {type(exc).__name__}: {exc}", err=True)
            continue
        click.echo(f"main_red Issue {aid[:8]} resolved: {note}")
        out.append(aid)
    return out


def resolve_at_landing(project_dir, driver, database, domain_config, session_id, finish: dict) -> list:
    """SEL-345: `resolve_ended_issues` for a branch that has just landed, when its gate evidence is one that ends a
    closure (R39's second exit). Called after the finish is recorded. Never raises."""
    if not GP.full_pass_evidence((finish.get("merge") or {}).get("gate_evidence")):
        return []
    try:
        events = read_events(Path(project_dir))
    except Exception as exc:  # noqa: BLE001 -- reported, never swallowed: the finish is written, and it stands
        click.echo(f"main_red Issues: the store could not be read, so none is resolved: {type(exc).__name__}: {exc}",
                   err=True)
        return []
    return resolve_ended_issues(project_dir, driver, database, domain_config, session_id, events)


def due(project_dir: Path, cfg: dict, *, idle: bool) -> str | None:
    """Why main's run is due now (R38: `gate_plan.scheduled_due`), or None. None too for a project with no schedule."""
    gcfg = cfg.get(GP.CONFIG_KEY)
    if not GP.declared(gcfg) or RR.full_tier(cfg.get("gate_command"), cfg.get(GRec.CONFIG_KEY)) is None:
        return None
    return GP.scheduled_due(read_events(project_dir), gcfg, idle=idle)


def maybe_run(project_dir: Path, cfg: dict, *, idle: bool, session_id: str | None = None, driver=None,
              database=None, domain_config=None, pending: dict | None = None, extra: dict | None = None) -> dict | None:
    """Run the scheduled gate when it is `due`, else None. Never raises: a run that cannot start is said on stderr and
    the next pass asks again. SEL-294: with `pending` (the child's), what a pass must do under its lease (count the
    refusal in the stuck streak, or end that streak) is left there, since only a pass writes the streak's file."""
    why = due(project_dir, cfg, idle=idle)
    if why is None:
        return None

    def refused(error: str, **kw) -> None:
        if pending is None:
            _refused_streak(project_dir, cfg, session_id, why, error, **kw)
        else:
            pending["refused"] = {"why": why, "error": error, **kw}
    try:
        out = run_scheduled(project_dir, cfg, why, session_id=session_id, driver=driver, database=database,
                            domain_config=domain_config, pending=pending, extra=extra)
    except ScheduledBusy as exc:
        click.echo(f"scheduled gate: not run ({why}): {exc}", err=True)
        return None
    except GP.GateConfigError as exc:
        click.echo(f"scheduled gate: not run ({why}): {exc}", err=True)
        refused(str(exc))
        return None
    except Exception as exc:  # noqa: BLE001 -- recorded and printed, never swallowed: the pass goes on (R38)
        # SEL-062 (AD-034-R38 as amended by ADDENDUM 15, REVIEW-001 F-12): the docstring's promise, kept. An OSError
        # from the checkout or a bug in the run used to crash every pass that found the schedule due.
        err = f"{type(exc).__name__}: {exc}"
        click.echo(f"scheduled gate: FAILED to run ({why}): {err}", err=True)
        # SEL-273 (REVIEW-016 F-08): counted as the refusal above is. Main's whole run is what finds the faults a bounded
        # gate left out, so a run that keeps failing is a standing condition. The type is the episode's identity: a message can carry a temporary path or a time that differs on every try.
        refused(err, identity=type(exc).__name__, refused=False)
        return None
    if pending is None:
        from seldon.commands import dispatch as S
        S._standing_cleared(project_dir, cfg, REFUSED_SCHEDULED_CHECKOUT)   # a run that started ends the episode
    else:
        pending["cleared"] = True
    return out


def _refused_streak(project_dir: Path, cfg: dict, session_id: str | None, why: str, error: str, *,
                    identity: str | None = None, refused: bool = True) -> None:
    """SEL-070 (REVIEW-002 F-06): a scheduled run the configuration refuses is a standing condition of the project. One
    leftover `.seldon/gate_main` with no ownership marker stops every scheduled run, and with stderr alone nothing
    told a person, while R41 completions failed for want of a full gate far from the cause. One `gate_scheduled_error`
    (`refused: true`) per episode of the same error, and one pass of the stuck streak per pass, so it rings once at its
    threshold (`_standing_streak`, as `api_key_present` and `lease_held` do).

    SEL-273: also a run that was tried and raised (`refused` False, no `refused` on its record). `identity` is what
    makes two passes one episode, the error's own text when it is not given."""
    from seldon.commands import dispatch as S
    from seldon.core.events import append_event, make_event
    identity = identity or error
    key = D.standing_key(REFUSED_SCHEDULED_CHECKOUT)
    if (D.read_stuck_state(project_dir, cfg).get(key) or {}).get("identity") != identity:
        append_event(project_dir, make_event(EVENT_SCHEDULED_ERROR, ACTOR, "accepted",
                                             {"why": why, "error": error[:500], **({"refused": True} if refused else {})},
                                             session_id=session_id))
    S._standing_streak(project_dir, session_id, cfg, REFUSED_SCHEDULED_CHECKOUT, identity=identity,
                       detail={"error": error[:500]},
                       remedy=f"the scheduled full gate cannot start: {error[:300]}. Until it runs, R41 completions "
                              f"lack a full gate of main (AD-034-R38)")

