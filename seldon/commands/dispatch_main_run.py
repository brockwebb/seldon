"""SEL-294 (AD-034 ADDENDUM 53, AD-034-R72): main's whole run, its recording and the release trial run beside the queue.

Before, a pass ran them itself under the pass lease with no session in flight, so nothing launched until they ended:
33.9 hours of four queues in the week to 2026-12-24 (`docs/evidence/mains_run_beside_the_queue/`). Now:

- a **pass** calls `take_in` (what an earlier child left for it: the reach table and the ledger's line to commit, a
  refusal to count, a child that died) and `maybe_start` (one detached child when something is due), and waits for
  neither;
- the **child** (`seldon dispatch main-run`, hidden) holds its project's `main_run.lock` for its whole life, waits in line
  for the machine's one slot, reads again what is due, and runs it. It writes records to the event store and nothing to
  the primary's tree.

The child is started and found alive as a worktree supervisor is (AD-034-R5, `dispatch_worktree.supervisor_env`,
`dispatch.worktree_holder_alive`): the kernel drops a flock when its holder dies, however it dies, and keeps it while the
machine sleeps.
"""
from __future__ import annotations

import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import click

import seldon
from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import step_times as STEPS

#: What the child leaves for the project's next pass, beside its lock.
PENDING_FILE = "main_run_pending.json"
#: The machine's one slot, beside the usage-limit record every dispatcher reads.
SLOT_FILE = "main_run.slot"
LOG_FILE = "main_run.log"
#: The phase of a child that waits for the slot. The others are the call sites `dispatch_gate._phase` names.
PHASE_WAITING = "waiting"
#: The standing condition of a child that keeps dying: one pass of the stuck streak for each death.
MAIN_RUN_DIED = "main_run_died"
#: The standing condition of what a child left and no pass could commit yet (REVIEW-020 F-02).
NOT_TAKEN_IN = "main_run_not_taken_in"


def pending_path(project_dir: Path, cfg: dict) -> Path:
    return GATE.main_run_path(project_dir, cfg).with_name(PENDING_FILE)


def slot_path() -> Path:
    from seldon.core import usage_limit as UL
    return UL.record_path().parent / SLOT_FILE


# =============================================================================================== the pass's half

@STEPS.timed("main_run_start")
def maybe_start(project_dir: Path, cfg: dict, *, idle: bool) -> bool:
    """Start main's child when its run or a release trial is due and none is alive. True when one was started."""
    path = GATE.main_run_path(project_dir, cfg)
    body = D.read_lease(path)
    if body.get("holder"):
        # Alive, or dead since `take_in` looked: the next pass's `take_in` records that before another is started.
        click.echo(f"main's run: {_line(state(project_dir, cfg))}; not started again (AD-034-R72)")
        return False
    if pending_path(project_dir, cfg).is_file():
        # `take_in` could not take it in (the primary is on another branch, or a commit failed): a second
        # run would write over it.
        click.echo("main's run: not started: what the last one left is not committed yet (AD-034-R72)", err=True)
        return False
    if GATE.due(project_dir, cfg, idle=idle) is None and not _trial_due(project_dir):
        return False
    _spawn(project_dir, cfg, path, idle)
    return True


def _trial_due(project_dir: Path) -> bool:
    try:
        return S.release_trial_due(project_dir) is not None
    except Exception as exc:                                    # noqa: BLE001  (printed every pass it lasts)
        click.echo(f"release trial: NOT run: {type(exc).__name__}: {exc}", err=True)
        return False


def _spawn(project_dir: Path, cfg: dict, path: Path, idle: bool) -> None:
    """The child, detached, running this pass's code. Its lock names it before this returns, so the next pass sees a
    holder and never a gap."""
    from seldon.commands import dispatch_worktree as W
    log = D.config_path(project_dir, cfg["log_dir"]) / LOG_FILE
    log.parent.mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    env = W.supervisor_env(Path(seldon.__file__).resolve().parent.parent, os.environ)
    argv = [sys.executable, "-P", "-m", "seldon", "dispatch", "main-run"] + (["--idle"] if idle else [])
    with path.open("a+", encoding="utf-8") as fh, log.open("a", encoding="utf-8") as out:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)     # so the child writes its own body after this one (`run_child`)
        proc = subprocess.Popen(argv, cwd=project_dir, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                                env=env, start_new_session=True)
        now = GATE._iso_now()
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps({"holder": D.holder_id(proc.pid), "pid": proc.pid, "acquired_at": now, "heartbeat_at": now,
                             "task": None, "run": {"phase": PHASE_WAITING, "since": now}, **S._release_fields()},
                            indent=1) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    click.echo(f"main's run: started beside the queue (pid {proc.pid}); output {D.config_rel(project_dir, log)} "
               f"(AD-034-R72)")


@STEPS.timed("main_run_take_in")
def take_in(project_dir: Path, cfg: dict, session_id) -> None:
    """What the last child left, taken in under the pass lease, before the pass reads the tree. A file that is not JSON
    is said, recorded and removed, and the pass goes on.

    REVIEW-020 F-02: one that could not be committed is kept for the next pass, since it can hold the only copy of the
    pass record of a whole run. It is recorded once and counted each pass, so one that lasts rings. A store that cannot
    be written raises, as in every step of a pass, and the file is kept then too."""
    path = GATE.main_run_path(project_dir, cfg)
    body = D.read_lease(path)
    if body.get("holder"):
        if D.worktree_holder_alive(path, body):
            return
        _died(project_dir, cfg, session_id, path, body)
    pending = pending_path(project_dir, cfg)
    if not pending.is_file() or D.current_branch(project_dir) != cfg["branch"]:
        return
    try:
        got = json.loads(pending.read_text(encoding="utf-8"))
    except ValueError as exc:
        err = f"{type(exc).__name__}: {exc}"[:500]
        click.echo(f"main's run: what it left cannot be read, and is removed: {err}", err=True)
        S._emit(project_dir, session_id, GATE.EVENT_SCHEDULED_ERROR, {"why": "take_in", "error": err})
        pending.unlink()
        return
    try:
        _commit_pending(project_dir, cfg, session_id, got, pending)
    except Exception as exc:                                    # noqa: BLE001  (recorded, counted and printed)
        _not_taken_in(project_dir, cfg, session_id, pending, exc)
        return
    pending.unlink()
    S._standing_cleared(project_dir, cfg, NOT_TAKEN_IN)


class NotCommitted(RuntimeError):
    """A line the child left could not be committed now (git refused, or the ledger holds uncommitted lines); the next
    pass tries it again."""


def _not_taken_in(project_dir: Path, cfg: dict, session_id, pending: Path, exc: Exception) -> None:
    err, identity = f"{type(exc).__name__}: {exc}"[:500], type(exc).__name__
    click.echo(f"main's run: what it left was not taken in and is kept for the next pass: {err}", err=True)
    prior = D.read_stuck_state(project_dir, cfg).get(D.standing_key(NOT_TAKEN_IN)) or {}
    if prior.get("identity") != identity:
        S._emit(project_dir, session_id, GATE.EVENT_SCHEDULED_ERROR, {"why": "take_in", "error": err, "kept": True})
    S._standing_streak(project_dir, session_id, cfg, NOT_TAKEN_IN, identity=identity, detail={"error": err},
                       remedy=f"main's next whole run waits until a pass commits what the last one left in {pending}: "
                              f"{err[:300]}")


def _commit_pending(project_dir: Path, cfg: dict, session_id, got: dict, pending: Path) -> None:
    """Each part is dropped from the file once it is done, so a later part that fails repeats only itself."""
    ledger, table, refused = got.get("ledger"), got.get("table"), got.get("refused")
    if ledger:
        done = {"committed": False, "ledger_commit": None, "reason": None,
                **GATE.commit_ledger_lines(project_dir, ledger["ledger"], ledger["commit"], ledger["lines"],
                                           ledger["outcome"])}
        if not done["committed"]:
            if not str(done["reason"]).startswith(f"{GATE.LEDGER_MOVED}:"):
                raise NotCommitted(f"{ledger['ledger']}: {done['reason']}")
            done["lines"] = ledger["lines"]         # the file is dropped, so the record holds them (REVIEW-021 F-03)
        S._emit(project_dir, session_id, GATE.EVENT_LEDGER_RECORDED,
                {"gate_run": got.get("gate_run"), "commit": ledger["commit"], "ledger": ledger["ledger"], **done})
        click.echo(f"scheduled gate: {ledger['ledger']} "
                   + (f"committed ({done['ledger_commit'][:12]})" if done["committed"] else f"not committed: "
                                                                                            f"{done['reason']}"),
                   err=not done["committed"])
        del got["ledger"]
        leave(pending, got)
    if table:
        reach = table["reach"]
        reach.update(GATE.commit_table(project_dir, reach["table"], Path(table["built"]), reach["commit"],
                                       table["message"]))
        GATE.say_reach(project_dir, reach, got.get("gate_run"), session_id=session_id)
        del got["table"]
        leave(pending, got)
    if refused:
        GATE._refused_streak(project_dir, cfg, session_id, refused.pop("why"), refused.pop("error"), **refused)
    elif got.get("cleared"):
        S._standing_cleared(project_dir, cfg, GATE.REFUSED_SCHEDULED_CHECKOUT)
        S._standing_cleared(project_dir, cfg, MAIN_RUN_DIED)


def _died(project_dir: Path, cfg: dict, session_id, path: Path, body: dict) -> None:
    """A child that ended without releasing its lock: recorded once, what is left of its gate stopped, the lock freed.

    SEL-315 (REVIEW-020 F-05): only what the child started is stopped. A child that waited for the slot had started
    nothing. Otherwise the scratch checkout's lock is held from the look to the signal; when another run holds it
    (`seldon gate main` by hand), what works there is that run's, and nothing is signalled."""
    run = body.get("run") or {}
    stopped = []
    if run.get("phase") != PHASE_WAITING:
        try:
            with GATE._main_lock(project_dir, cfg[GP.CONFIG_KEY]) as checkout:
                stopped = _stop_leftovers(checkout)
        except GATE.ScheduledBusy as exc:
            click.echo(f"main's run: nothing it left is stopped: {exc}", err=True)
    said = (f"main's run (pid {body.get('pid')}) ended without finishing, in phase {run.get('phase')} on "
            f"{str(run.get('commit'))[:12]}")
    S._emit(project_dir, session_id, GATE.EVENT_SCHEDULED_ERROR,
            {"why": MAIN_RUN_DIED, "error": said, "phase": run.get("phase"), "commit": run.get("commit"),
             "since": run.get("since"), "stopped_groups": stopped})
    D._rewrite_lease(path, {"holder": None, "pid": None, "task": None, "last_holder": body.get("holder"),
                            "acquired_at": body.get("acquired_at"), "released_at": GATE._iso_now()})
    click.echo(f"{said}; stopped {len(stopped)} process group(s) it left; it is asked for again", err=True)
    S._standing_streak(project_dir, session_id, cfg, MAIN_RUN_DIED, identity=MAIN_RUN_DIED, detail={"error": said},
                       remedy=f"read {cfg['log_dir']}/{LOG_FILE}: main's whole run dies each time it is started")


def _stop_leftovers(checkout: Path) -> list:
    """SIGTERM the process groups that still work in the scratch checkout: a gate whose child was killed. Found by their
    working directory, so a recycled pid is never signalled. Returns the groups."""
    checkout = checkout.resolve()
    if not checkout.is_dir():
        return []
    try:
        r = subprocess.run(["lsof", "-a", "-u", str(os.getuid()), "-d", "cwd", "-Fpn"], capture_output=True, text=True,
                           timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        click.echo(f"main's run: a gate it left may still be running in {checkout}: {exc}", err=True)
        return []
    pid, groups = None, set()
    for ln in r.stdout.splitlines():
        if ln.startswith("p"):
            pid = int(ln[1:])
        elif ln.startswith("n") and pid and Path(ln[1:]).is_relative_to(checkout):
            try:
                groups.add(os.getpgid(pid))
            except ProcessLookupError:
                continue
    out = []
    for g in sorted(groups - {os.getpgrp()}):
        try:
            os.killpg(g, signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            continue
        out.append(g)
    return out


# =============================================================================================== the child's half

@contextmanager
def machine_slot(project_dir: Path):
    """The machine's one slot for the length of the block, waited for in line. Yields the seconds waited."""
    path = slot_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    with path.open("a+", encoding="utf-8") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            click.echo(f"main's run: waiting for the machine's slot, held by {slot_holder() or 'another run'}")
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps({"project": str(project_dir), "pid": os.getpid(), "since": GATE._iso_now()}) + "\n")
        fh.flush()
        try:
            yield round(time.monotonic() - t0, 3)
        finally:
            fh.seek(0)
            fh.truncate()
            fh.flush()


def slot_holder() -> str | None:
    """The project that holds the machine's slot now, or None."""
    path = slot_path()
    if not D.flock_held(path):
        return None
    return D.read_lease(path).get("project")


def _stopped(project_dir: Path, cfg: dict) -> str | None:
    """Why nothing may start now: the reading each pass makes before it evaluates anything (AD-038-R57)."""
    present = D.present_stop(project_dir, cfg)
    if present is not None:
        return f"stop_file ({present})"
    if not cfg["enabled"]:
        return "disabled"
    unread = D.machine_stop_unread()
    return D.machine_stop_unread_line(unread) if unread else None


def run_child(project_dir: Path, load, *, idle: bool, session_id=None, driver=None, database=None,
              domain_config=None) -> None:
    """The child's whole life: its lock, then the whole run and the release trial, each in its own turn at the machine's
    slot. `load()` reads the dispatch configuration, again after each wait."""
    cfg = load()
    path = GATE.main_run_path(project_dir, cfg)
    # The pass that started this process holds the lock for the moment it takes to write its name there.
    lease = D.acquire_waiting(path, 60.0, 0.05, extra=S._release_fields())
    try:
        lease.write({**D.read_lease(path), "supervising": True, "run": {"phase": PHASE_WAITING, "since": GATE._iso_now()}})

        def whole_run(cfg: dict, extra: dict) -> None:
            pending: dict = {}
            try:
                GATE.maybe_run(project_dir, cfg, idle=idle, session_id=session_id, driver=driver, database=database,
                               domain_config=domain_config, pending=pending, extra=extra)
            finally:
                if pending:
                    leave(pending_path(project_dir, cfg), pending)

        def trial(cfg: dict, extra: dict) -> None:
            S._release_trial(project_dir, session_id, cfg, extra=extra)

        for wanted, stage in ((lambda c: GATE.due(project_dir, c, idle=idle), whole_run),
                              (lambda c: _trial_due(project_dir), trial)):
            if not wanted(cfg):
                continue
            GATE.mark_main_run(project_dir, cfg, phase=PHASE_WAITING)
            with machine_slot(project_dir) as waited:
                cfg = load()
                why = _stopped(project_dir, cfg)
                if why:
                    click.echo(f"main's run: not started: {why}")
                    return
                stage(cfg, {"slot_wait_s": waited})
    finally:
        lease.__exit__(None, None, None)


def leave(path: Path, pending: dict) -> None:
    """Written whole and then named, so a pass never reads half of it."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(pending), encoding="utf-8")
    os.replace(tmp, path)


@S.dispatch_group.command("main-run", hidden=True)
@click.option("--idle", is_flag=True, help="the pass that started this had nothing eligible to launch")
def main_run_command(idle):
    """Main's whole run and the release trial, when due. Started by a pass; not for operators (`seldon gate main` runs
    the whole suite by hand)."""
    from seldon.config import load_project_config
    project_dir, config, driver, database, domain_config, session_id = S._open_project()
    try:
        cfg = D.load_dispatch_config(project_dir, config)
        os.nice(cfg[GP.CONFIG_KEY]["main_nice"])
        run_child(project_dir, lambda: D.load_dispatch_config(project_dir, load_project_config(project_dir)), idle=idle,
                  session_id=session_id, driver=driver, database=database, domain_config=domain_config)
    finally:
        driver.close()


# =================================================================================================== the status

def state(project_dir: Path, cfg: dict) -> dict | None:
    """What main's child is doing, for `seldon dispatch status`: `{phase, commit, since, elapsed_s, alive, holder, gate,
    slot_holder}`, or None when there is none."""
    from seldon.core import stations as QS
    path = GATE.main_run_path(project_dir, cfg)
    body = D.read_lease(path)
    if not body.get("holder"):
        return None
    run = body.get("run") or {}
    since = datetime.fromisoformat((run.get("since") or body["acquired_at"]).replace("Z", "+00:00"))
    phase = run.get("phase") or PHASE_WAITING
    return {"phase": phase, "commit": run.get("commit"), "since": since.isoformat(),
            "elapsed_s": round((datetime.now(timezone.utc) - since).total_seconds(), 1),
            "alive": D.worktree_holder_alive(path, body), "holder": body["holder"], "release": body.get("release"),
            "gate": QS.gate_progress(run.get("gate")), "slot_holder": slot_holder() if phase == PHASE_WAITING else None}


def _line(st: dict | None) -> str:
    if st is None:
        return "none"
    what = {PHASE_WAITING: "waiting for the machine's slot"
                           + (f", held by {st['slot_holder']}" if st["slot_holder"] else ""),
            GP.CALL_SITE_SCHEDULED: "the whole suite", GATE.CALL_SITE_REACH_RECORD: "recording the reach table",
            GATE.CALL_SITE_RELEASE_TRIAL: "a release trial"}.get(st["phase"], st["phase"])
    return (f"{what}" + (f" on {st['commit'][:12]}" if st["commit"] else "") + f" for {D.human_age(st['elapsed_s'])}"
            + ("" if st["alive"] else f" ({st['holder']} is GONE; the next pass records it)"))
