"""The parallel dispatcher: each task in its own git worktree, merged on green.

`cc_tasks/2026-10-07_SEL-004_worktree_per_task_dispatch.md`, recorded as AD-034
(`docs/design/AD-034_worktree_per_task_dispatch.md`). Reached only when
`dispatch.max_parallel > 1`; at the default of 1 `seldon.commands.dispatch._pass` is the pass,
unchanged.

**Shape.** A pass (`seldon dispatch once`, under the pass lease, seconds long) evaluates the
queue, plans which tasks may run beside the ones already running (`D.plan_launches`, from the
declared `Exclusive`/`Touches` headers, never from `precedes`), and for each non-exclusive
launch claims the task, creates `<worktree_dir>/<stem>` on branch `<branch_prefix><stem>`
from main, and starts a detached SUPERVISOR. The supervisor (`seldon dispatch supervise`,
hidden) holds that worktree's own lease for the task's whole life, runs the session in the
worktree, and at the end merges on green: rebase onto main, re-gate if main changed a file the
task changed, check the union-merged append-only files, then take the pass lease, check main
has not moved, fast-forward, complete the task, record, push, and remove the worktree. A
conflict, a red re-gate or a malformed union file is `merge_blocked`: the task is blocked, an
Issue names the files, the worktree stays, the operator is notified, and nothing is resolved.

An EXCLUSIVE task (the default, and every task with neither header) runs as every task did
before: alone, in the primary checkout, with the pass lease held for its whole run
(`dispatch._launch_inplace`). It waits until no worktree task is running, and while it waits
no new task starts (writer preference, `D.plan_launches`).

**One pass lease, two holders.** Every write to main in the primary checkout (record commits,
registration commits, shared-ledger commits, a fast-forward) happens under the pass lease,
taken either by a pass or by a finishing supervisor that waits for it. A per-worktree lease
guards only its worktree. Prior art: the merge queue (bors, 2014; GitHub merge queue), for
"main only moves to a commit tested as it will land"; Kubernetes `Lease` and Chubby for a
lease with an identified holder qualified by liveness, never by age (DD-022).
"""
from __future__ import annotations

import json
import os
import re
import shlex
import signal
import socket
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager, nullcontext
from functools import partial
from pathlib import Path

import click

import seldon
from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_stations as ST
from seldon.core import dispatch as D
from seldon.core import events as EV
from seldon.core import finish_rule as FR
from seldon.core import gate_record as GR
from seldon.core import gate_record_rule as RR
from seldon.core import interruption as INT
from seldon.core import kept_events as KE
from seldon.core import merge_rule as MR
from seldon.core import optimistic as OP
from seldon.core import own_processes as OWN
from seldon.core import redrive as RD
from seldon.core import step_times as STEPS
from seldon.core import usage_limit as UL
from seldon.core import worktree as WT
from seldon.core.artifacts import (StateMoved, create_artifact, create_link, plan_update_artifact, set_block_reason,
                                   update_artifact, walk_to_completed)
# SEL-328: the reading of a deferred Stop gate is `completion_gate`'s, so that R41 judges a recorded merge by the round's
# own definition.
from seldon.core.completion_gate import (DEFERRED_TO_MERGE_ROUND, deferred_full_tier,  # noqa: F401
                                         only_the_scoped_gate_failed, ruled_short, stop_gate_record)

#: Appended to the CC dispatch line for a worktree session. The protocol's own sentence stays
#: verbatim (`S.DISPATCH_LINE`); this says what differs when the session is not alone. It is
#: protocol text, not a tunable, as `HEADLESS_CLAUSE` is.
WORKTREE_CLAUSE = (
    "This session runs in a git worktree the Claude Code CLI created and named under "
    "{primary}/" + D.CLI_WORKTREE_DIR + "/ (your working directory, on branch "
    "`" + D.CLI_BRANCH_PREFIX + "<its name>`), not in the primary "
    "checkout at {primary}; Claude Code refuses edits and git aimed at the primary. Do all work "
    "and testing here and commit everything on this branch, including the RESULT. Do not merge, "
    "push, switch branches, or run `seldon cc complete` for this task, whatever the task file "
    "says: the dispatcher rebases onto main, re-runs the gate if main changed a file this task "
    "changed, merges on green and completes the task. For each Part you finish, run "
    "`seldon dispatch part-complete --part <name>` from here, also when the task has only one: "
    "a task merged with a Part unrecorded is blocked, not completed. "
    # SEL-302 (AD-038-R44 as amended by ADDENDUM 33): the way that works, before the guard has to refuse the other.
    "Stop only what you started: keep each run's pid and `kill` that pid or its group; `pkill`, `killall` and a `kill` "
    "fed by `pgrep` or `ps` are refused unless held to this session's own processes. Gitignored files are not in "
    "this worktree unless linked; the primary checkout's path is in $" + WT.PRIMARY_CHECKOUT_ENV + "."
)

#: The per-worktree lease's persistent fields (`D.Lease.extra`): what a released or orphaned
#: lease still has to say about which task, worktree and branch it guarded.
LEASE_EXTRA_KEYS = ("worktree_task", "stem", "source_file", "worktree", "branch", "base",
                    "child_session_id", "linked", "model_spec", "push_repos",
                    # SEL-040 (AD-034-R21): the kept worktree a resumed launch reopens, carried to the supervisor.
                    "resume",
                    # SEL-054 (AD-038-R40): a coordination-lane task, whose finish waits longer for the pass lease and
                    # whose merge refuses what its lane does not declare (R41).
                    "lane",
                    # SEL-246: the launch's one call to the context manager (`S._context_for_launch`): the supervisor
                    # prints its sections and places its reader from it, and the finish folds its push file.
                    "context",
                    # SEL-283 (AD-034-R68): the launch's own temporary folder, the session's `TMPDIR`.
                    "scratch",
                    # SEL-114 (AD-037-R26): the release the launching pass ran, which the supervisor also runs.
                    "release")

#: SEL-068 (AD-037-R9): the inspector `_supervise` gives its session's `_run`, the serial holder's own. The supervisor
#: inspects the session a parallel pass launched as the serial pass's holder inspects its own: milestone, first
#: article, spend and disk ceilings, and the reap of an unanswered hard stop. `stations.stations_live()['worktree']`
#: reads this binding, so the stations are live for parallel dispatch only while it is the holder's. The holder's
#: tick also pushes (AD-038-R21) because no pass runs beside a serial session; passes run beside a supervisor and
#: push, so the supervisor's tick does not.
SUPERVISOR_INSPECTOR = ST.holder_inspector
#: SEL-204 (AD-037-R36): the inspection both the supervisor and the serial holder hand `_run` as `on_exit`, so every
#: inspected launch gets its milestones after its session exits and before `finish_session`. `stations_live()
#: ['exited']` reads this binding.
SUPERVISOR_EXIT_INSPECTOR = ST.inspect_after_exit


def recorded_inspector(inspector, project_dir: Path, task_id: str, child_session_id: str):
    """SEL-072 (REVIEW-003 F-14): `inspector`, recording `supervisor_inspected` once, after its first inspection of
    this launch, with the error that inspection returned (`holder_inspector` records an exception as `station_error`
    and returns it as `error`). `stations_live()['worktree']` says the supervisor's code path builds an inspector; this
    record says one ran, and `seldon dispatch status` shows the newest. None stays None (no inspector).

    SEL-077 (REVIEW-004 F-04): a call `inspect_in_flight` skipped (`{"skipped": ...}`, another inspector held the
    stations lock) inspected nothing, so it is not the first inspection; the record waits for the first call that ran.
    A call that raised and came back as `error` did run, and is recorded with its error."""
    if inspector is None:
        return None
    from seldon.core import stations as QS
    done = []

    def inspect_once():
        out = inspector()
        if isinstance(out, dict) and out.get("skipped"):
            return out
        if not done:
            done.append(True)
            ST._emit(project_dir, QS.EVENT_SUPERVISOR_INSPECTED,
                     {"task_id": task_id, "child_session_id": child_session_id,
                      "error": (out or {}).get("error") if isinstance(out, dict) else None})
        return out
    return inspect_once


#: SEL-068: the worktree lease's field naming the inspected session's own process group.
SESSION_PGID_FIELD = "session_pgid"
#: SEL-364 (AD-034-R81): when that process started (`_process_started`). A pid is given again; the two together are not.
SESSION_STARTED_FIELD = "session_started"
#: REVIEW-029 F-02: when the supervisor whose group is `pgid` started, for the same reason.
PGID_STARTED_FIELD = "pgid_started"

#: `dispatch_finished.outcome` values this module writes, beside the serial `ok` boolean.
OUTCOMES = ("merged", "session_failed", "merge_blocked", "worktree_add_failed",
            "launch_failed", "model_substituted",
            "holder_gone", "released_unfinished",
            # FRICTION-002 Part D: the CLI's auto-mode breaker aborted the session.
            "classifier_breaker", "database_unavailable",
            # FRICTION-002 Part C: the session ended with its Stop gate not passed (the CLI's block cap or the token
            # ceiling ended it with a check failing, or it declared Parts and no gate ran).
            "stop_gate_unpassed",
            # SEL-040 Part B (AD-034-R21, R22): the session's transport cut it off; redriven, or, the third time, not.
            INT.INTERRUPTED, INT.INTERRUPTED_THRICE,
            # SEL-065 (AD-037-R25): the andon was pulled on the launch; blocked with its reason, never merged.
            "session_stopped",
            # SEL-155 (AD-038-R53): the account's usage limit refused the launch; redriven at its reset.
            UL.USAGE_LIMIT)

#: The notify outcome of a merged finish whose cross-repo push was refused somewhere (DISP-004R, AD-034-R12).
CROSS_REPO_PUSH_REFUSED = "cross_repo_push_refused"

#: The ResearchTask property that says what became of a worktree task's branch.
MERGE_PROPERTY = "dispatch_merge"


def worktree_prompt(rel: str, primary: Path, task_id: str | None = None, context: dict | None = None) -> str:
    """The launch prompt: the task's Recall block (RECALL-001, read from its `recall_listed` record, so the session
    reads its history before CLAUDE.md) and the context manager's sections from this launch's call (SEL-246,
    `context`), the protocol's dispatch line verbatim, the RESULT path the finish reads (SEL-255, from the finish's own
    `S.finish_result_rel`), then the worktree clause."""
    from seldon.core import recall as RC

    return (RC.task_prompt_block(primary, task_id, context=context)
            + S.DISPATCH_LINE.format(rel=rel, stem=Path(rel).stem) + " "
            + S.result_clause(rel) + " "
            + WORKTREE_CLAUSE.format(primary=primary))


# ================================================================ the CLI names the worktree (DISP-001R Part A)

#: The record that maps a launch to the worktree the CLI named: task id, stem, path, branch, base and the `init`
#: line it was read from. A record of its own, because `dispatch_launched` is committed before the CLI starts (so
#: the branch carries its own claim) and the name does not exist until the CLI has made it.
EVENT_WORKTREE_NAMED = "dispatch_worktree_named"

#: How much of the CLI's `init` line `dispatch_worktree_named` quotes (its tool and skill lists run to kilobytes).
INIT_FIELDS = ("type", "subtype", "cwd", "original_cwd", "session_id", "claude_code_version", "model")

#: How much of a launch failure's stderr line is recorded and notified.
STDERR_LINE_CHARS = 500


def _segment(log_path: Path, offset: int) -> list:
    """The session's lines: everything the CLI wrote after `offset`, without `_run`'s header and `EXIT=` lines."""
    if not Path(log_path).is_file():
        return []
    with Path(log_path).open("r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        lines = fh.read().splitlines()
    return [ln for ln in lines if ln.strip() and not ln.startswith("=== ") and not ln.startswith("EXIT=")]


def _records(lines: list):
    for ln in lines:
        if ln.startswith("{"):
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield obj


def cli_init(log_path: Path, offset: int) -> dict | None:
    """The session's `system/init` stream-json record after `offset`, or None while there is none.

    Not the first record: the CLI writes its SessionStart hooks' `hook_started`/`hook_response` records ahead of
    `init` (CLI 2.1.303, docs/evidence/disp001r/cli_init_probe.txt). `init.cwd` is the worktree the CLI made.
    """
    for obj in _records(_segment(log_path, offset)):
        if obj.get("type") == "system" and obj.get("subtype") == "init" and obj.get("cwd"):
            return obj
    return None


def reached_model(log_path: Path, offset: int) -> bool:
    """Did the session get as far as its first `assistant` message? A CLI exit before it is `launch_failed`."""
    return any(obj.get("type") == "assistant" for obj in _records(_segment(log_path, offset)))


def launch_stderr_line(log_path: Path, offset: int) -> str | None:
    """The CLI's last line that is not stream-json: its error, for a session that never reached the model. The
    CLI's stderr is merged into the log (`_run`), and everything the CLI writes on stdout in this mode is JSON."""
    plain = [ln.strip() for ln in _segment(log_path, offset) if not ln.startswith("{")]
    return plain[-1][:STDERR_LINE_CHARS] if plain else None


def name_worktree(project_dir: Path, session_id, extra: dict, init: dict, links: list, emit: bool = True) -> dict:
    """Fill `extra` with the worktree the CLI named in `init`, link `links` into it, record it. Returns the record.

    The branch is read from the worktree, not composed from its name; `base` is the branch's commit now, before the
    session has committed, which is the commit the CLI cut it from. A path outside the checkout, or no branch, is
    recorded with its `error` and fills nothing: the finish then keeps whatever it finds and merges nothing.

    `emit=False` (the parallel supervisor) holds the record in `extra` for `finish_session` to write: mid-session the
    lease carries the mapping, and a record appended to the primary's event store then would leave the tree dirty
    for every read-only `status` until the next pass reconciles it.
    """
    project_dir = Path(project_dir)
    wt = Path(init["cwd"]).resolve()
    record = {"task_id": extra["worktree_task"], "stem": extra["stem"], "source_file": extra["source_file"],
              "child_session_id": extra["child_session_id"], "init": {k: init.get(k) for k in INIT_FIELDS}}
    try:
        rel = str(wt.relative_to(project_dir.resolve()))
    except ValueError:
        rel = None
    branch = WT.git(wt, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() if wt.is_dir() else ""
    if rel is None or not rel.startswith(D.CLI_WORKTREE_DIR + "/") or not branch or branch == "HEAD":
        record["error"] = f"init cwd {wt} is not a branch worktree under {project_dir}/{D.CLI_WORKTREE_DIR}"
    else:
        # SEL-040: a resumed tree's HEAD is the interrupted session's last commit, not the commit it was cut from; its
        # base stays the one the first launch recorded.
        base = extra.get("base") if extra.get("resume") else (WT.rev(wt, "HEAD") or extra.get("base"))
        linked, skipped = WT.link_report(project_dir, wt, links)
        extra.update({"worktree": rel, "branch": branch, "base": base, "linked": linked})
        record.update({k: extra[k] for k in ("worktree", "branch", "base", "linked")})
        # SEL-052 (factory's 2026-11-25 filing): a declared link that was not made is recorded and, when the checkout
        # itself made the path, said aloud with the remedy, every launch, not found by reading worktree.py.
        # A path the primary lacks (`.env` in a repository without one) is the documented skip, and is not recorded.
        skipped = [x for x in skipped if x["reason"] != WT.LINK_ABSENT]
        if skipped:
            record["links_skipped"] = skipped
        for s in skipped:
            if s["reason"] == WT.LINK_TRACKED:
                click.echo(f"LINK SKIPPED {s['path']}: the repository tracks a file at or under it, so every "
                           f"checkout creates it and dispatch.worktree_links cannot link it; untrack it (`git rm "
                           f"--cached`) and gitignore it as `/{s['path']}` with no trailing slash (a `dir/` pattern "
                           f"does not match the link), or link the files inside it instead (SEL-052)", err=True)
        # SEL-017 Part B (AD-034-R14): the worktree's own config points at its own `.githooks`, so HOOK-001's gate
        # resolves there whatever the shared config's value is. A failure is recorded, never a launch refusal.
        from seldon.core import hooks as H
        record["hooks_path"] = H.point_worktree(wt)
    if emit:
        S._emit(project_dir, session_id, EVENT_WORKTREE_NAMED, record)
    else:
        extra[NAMED_PENDING] = record
    return record


#: The `extra` key under which a held `dispatch_worktree_named` record waits for the finish (never in the lease).
NAMED_PENDING = "_worktree_named_pending"


# =============================================================================== the pass

def pass_parallel(project_dir, config, driver, database, domain_config, session_id, cfg,
                  lease, dry_run, filing=None):
    """One pass under `max_parallel > 1`: reap, record, plan, launch. Holds the pass lease.

    The order is the serial pass's (own lines, registrations, cadence, then candidacy) with
    two steps added in front: a worktree task whose supervisor is gone is marked (decision 7),
    and a shared append-only file is committed (decision 5). The gates that ask "is a session
    working in this checkout" ask it of the in-place claim only, because worktree sessions do
    not work here.
    """
    running, inplace = _classify(project_dir, cfg, S._claims_in_flight(driver, database))
    landings: list = []         # SEL-276: a dead supervisor's green work, landed once the filing lock is released
    if not dry_run:
        running = _reap_stale(project_dir, driver, database, domain_config, session_id, cfg,
                              running, later=landings)
        if inplace:
            # REVIEW-017 F-05: an exclusive task runs in place above one lane too, so its dead holder is ended here as
            # the serial pass ends one (SEL-211): its session is stopped and its claim leaves the queue.
            inplace = reap_dead_inplace(project_dir, driver, database, domain_config, session_id, cfg, lease,
                                        inplace, later=landings)
    inplace_claim = inplace[0] if inplace else None
    done = None
    if inplace_claim is None and not dry_run:
        with S.pass_stretch(project_dir, cfg, D.STRETCH_SWEEP):
            sweep(project_dir, session_id)
        # SEL-294 (AD-034-R72): the serial pass's step, at the same point.
        from seldon.commands import dispatch_main_run as MAIN
        MAIN.take_in(project_dir, cfg, session_id)
        with S.pass_stretch(project_dir, cfg, D.STRETCH_SWEEP):
            S._sweep_stale_kept(project_dir, driver, database, session_id)
        # AD-038-R2: the serial pass's automatic redrive, at the same point. SEL-155 found the parallel pass ran none
        # (since FRICTION-001 only `_pass` called it), so in a project above one lane, seldon since SEL-181, no stop
        # the dispatcher answers itself (an interruption, an outage, a usage limit's reset, a satisfied wait) was
        # answered.
        S._auto_redrive(project_dir, driver, database, domain_config, session_id, cfg)
        S._complete_returned(project_dir, config, driver, database, domain_config, session_id, cfg)
        # AD-038-R1: the serial pass's reconcile, before the shared files and before the tree is read.
        done = S._reconcile(project_dir, config, cfg, driver, database)
        _commit_shared(project_dir, cfg)
        # AD-038-R16 (SEL-014R): the serial pass's OODA knowledge source, at the same point.
        S._ooda_fire(project_dir, config, cfg, driver, database, session_id)
    exclude = cfg["shared_paths"]
    tree = D.tree_state(project_dir, exclude)
    if cfg.get("cadence"):
        S._cadence(project_dir, config, driver, database, domain_config, session_id, cfg, tree,
                   inplace_claim, dry_run)
        tree = D.tree_state(project_dir, exclude)
    if tree["dirty"]:
        tree["unreconciled"] = [u for u in S._unreconciled(project_dir, config, driver, database, done)
                                if u["path"] not in set(exclude)]
    lease_body = D.read_lease(D.config_path(project_dir, cfg["lease_file"]))
    ids = [r["task_id"] for r in running]
    lane = _mark_running_lane(project_dir, cfg, running)
    if lane:
        # A live lane supervisor whose session moved its own task still holds its slot until its merge.
        from seldon.commands import dispatch_lane as LANE
        running = running + LANE.unclaimed_lane_leases(project_dir, cfg, {r["task_id"] for r in running})
    # AD-038-R46 (SEL-062, REVIEW-001 F-15): the serial pass's evaluation and alarm stages, so c13, c15 and the held
    # alarm (F-07) act here as they do there.
    with S.pass_stretch(project_dir, cfg, D.STRETCH_QUEUE):
        band, rows = S.evaluate_queue(project_dir, cfg, driver, database, tree, inplace_claim, lease_body,
                                      running_ids=ids, lane_running=[r for r in running if r["lane"]])
        S.pass_alarms(project_dir, session_id, cfg, rows, tree, inplace_claim, driver, database, dry_run)
    # AD-038-R20: the queue is evaluated; a filer may write now, before any launch.
    S._release_filing(filing)
    if not dry_run:
        # SEL-276 (AD-034-R18): every other merge the pass makes itself, at the serial pass's point.
        S._land_kept_work(project_dir, config, driver, database, domain_config, session_id, cfg, landings=landings,
                          kept=inplace_claim is None)
    if inplace_claim is None and not dry_run:
        # SEL-273 (AD-034-R18, R42): the serial pass's re-gate of work main's red blocked, at the same point.
        S._main_red_regate(project_dir, config, driver, database, domain_config, session_id, cfg)
        # AD-034-R18: the records an earlier release left `gate_record_pending`, outside the filing lock.
        S._record_pending(project_dir, config, driver, database, session_id, cfg)
    if inplace_claim is None:
        # SEL-088 (AD-036-R38): the serial pass's verdict work, at the same point.
        S._verdict_work(project_dir, session_id, cfg, rows, driver, database, dry_run=dry_run)

    ready = [r for r in rows if r["eligible"]]
    if inplace_claim is None and not dry_run:
        # SEL-294 (AD-034-R72): main's whole run and a release trial, in a child, as the serial pass starts it.
        from seldon.commands import dispatch_main_run as MAIN
        MAIN.maybe_start(project_dir, cfg, idle=not ready)
    if inplace_claim is None and not running and not dry_run:
        # SEL-058 (AD-033-R15): an imported register's new records reach this project's graph on the pass.
        if project_imports(project_dir, config, cfg, driver=driver, database=database, domain_config=domain_config,
                           session_id=session_id) is not None:
            S._record_and_push(project_dir, config, cfg)
    # SEL-295 (AD-034 ADDENDUM 52): the serial pass's round, for this pass: a claim that found a new order gives its
    # slot back, and the queue is evaluated and planned again beside whatever this pass launched.
    again, earlier = None, None
    with S.pass_stretch(project_dir, cfg, D.STRETCH_LAUNCH):
        while True:
            again = _launch_planned(project_dir, config, driver, database, domain_config, session_id, cfg, lease,
                                    dry_run, rows, running, lane, tree, inplace_claim, again)
            if again is None:
                if earlier and (D.read_last_pass(project_dir, cfg) or {}).get("outcome") != "launched":
                    # SEL-290: a round that launched nothing does not undo what an earlier round of this pass launched.
                    S._record_outcome(project_dir, cfg, "launched", waited=S._waited(earlier["refusals"]))
                return
            if again["launched"]:
                earlier = again
            S._record_and_push(project_dir, config, cfg)
            look = _look(project_dir, cfg, driver, database,
                         D.read_lease(D.config_path(project_dir, cfg["lease_file"])))
            rows, running, lane, tree, inplace_claim = (look[k] for k in ("rows", "running", "lane", "tree", "claim"))


def _launch_planned(project_dir, config, driver, database, domain_config, session_id, cfg, lease, dry_run, rows,
                    running: list, lane, tree, inplace_claim, again: dict | None) -> dict | None:
    """The parallel pass from its evaluated rows to its launches. None when the pass is over; else what the next round
    needs, because a claim found an order written since the evaluation (SEL-295): `refusals`, as
    `dispatch._launch_first` keeps them, and `launched`, whether this round launched any."""
    from seldon.core import stations as QS
    refusals, trial = again["refusals"] if again else [], False
    past = {r["task_id"] for r, _kind in refusals}         # refused in an earlier round: not reviewed twice
    ready = [r for r in rows if r["eligible"] and r["task_id"] not in past]
    ids = [r["task_id"] for r in running]
    any_ready, evaluated = bool(ready), _as_evaluated(ready)
    plan = _plan(ready, running, cfg, lane)
    chosen = [r for r in ready if r["eligible"]]
    # SEL-155 (AD-038-R54): nothing is launched into the account's refused usage limit, before a claim. SEL-237 (AD-038
    # ADDENDUM 28): except the hold's trial, which is this pass's first launch and its only one. SEL-290: asked in every
    # round, since a claim that launched nothing gave the trial back.
    if chosen:
        limit = S._usage_limit_gate(project_dir, cfg, dry_run)
        if limit["held"]:
            if not dry_run and inplace_claim is None:
                S._push(project_dir, cfg)
            return
        trial = limit["trial"]
    # SEL-054 (AD-038-R42, R45): the project's own conditions on any launch, before a claim.
    if chosen and not S._launch_gates(project_dir, config, session_id, cfg, dry_run):
        S._record_outcome(project_dir, cfg, "refused", detail=S.LAUNCH_GATES_DETAIL, dry_run=dry_run)
        if not dry_run and inplace_claim is None:
            S._push(project_dir, cfg)
        return
    if chosen:
        # AD-038-R46 (SEL-062, REVIEW-001 F-15): station (a)'s premise review, as the serial pass runs it, over what
        # this pass would launch. A task refused on a false premise is skipped (its Issue names it, and c13 holds it
        # from the next pass) and its slot waits for the next pass's plan; a sibling's lease on this project's
        # environment stops every launch here. SEL-137: a task whose premise waits writes no Issue (AD-038-R47), so
        # it releases its slot in this pass (`_review_and_replan`).
        plan, chosen, stopped = _review_and_replan(project_dir, config, driver, database, domain_config, session_id,
                                                   cfg, ready, running, lane, plan, chosen, dry_run, refusals,
                                                   evaluated)
        if stopped:
            S._record_outcome(project_dir, cfg, "refused", detail=QS.REFUSED_ENVIRONMENT_IN_FLIGHT,
                              dry_run=dry_run)
            if not dry_run and inplace_claim is None:
                S._push(project_dir, cfg)
            return
        refused = {r["task_id"] for r, _kind in refusals}
        outcome = S._premise_outcome(refusals)
        if not chosen and (outcome == QS.REFUSED_PREMISE_FALSE or all(r["task_id"] in refused for r in ready)):
            # A false premise kept its slot (today's handling), or every task this pass could launch was refused on its
            # own premises. With only waits refused and a task still deferred on the plan, the pass falls through to
            # `nothing launched (...)` below, which names what that task waits on.
            click.echo("nothing launched: every task this pass would launch has a false premise")
            S._echo_held_behind_predecessor(rows, tree)
            waits = D.concurrency_waits(rows)
            S._echo_waits(waits)
            S._record_waits(project_dir, cfg, waits, dry_run)
            S._record_outcome(project_dir, cfg, outcome, waited=S._waited(refusals), dry_run=dry_run)
            if not dry_run and inplace_claim is None:
                S._record_and_push(project_dir, config, cfg)
            return

    # SEL-343 (DN-006 ADDENDUM 10): read from the rows, not from the plan, so a task whose holder was already running at
    # the pass's start (a lane slot, an in-place claim: its c6 failed before the plan) is named like the plan's own.
    waits = D.concurrency_waits(rows)
    if not chosen:
        click.echo(f"nothing launched ({len(rows)} open, "
                   f"{sum(1 for r in rows if r['candidate'])} candidate(s), "
                   f"{len(running)} running)")
        S._echo_refusals(rows, tree)
        S._record_waits(project_dir, cfg, waits, dry_run)
        S._record_outcome(project_dir, cfg, "nothing_launched" if any_ready else "nothing_eligible",
                          waited=S._waited(refusals), dry_run=dry_run)
    # A wait is not a refusal and writes no event (DN-006 decision 7: it is a standing
    # condition, and `status` computes it live); it is printed whether or not something else
    # launched, so the wrapper's log says why a task did not start beside the others.
    S._echo_waits(waits)
    if not chosen:
        if not dry_run and inplace_claim is None:
            S._push(project_dir, cfg)
        return
    if dry_run:
        click.echo(json.dumps({"would_launch": [r["task_id"] for r in chosen],
                               "running": ids, "deferred": plan["deferred"]},
                              indent=1, default=str))
        return
    if trial and len(chosen) > 1:
        # SEL-237: the hold's trial is one launch; the rest wait for its answer, on a later pass.
        click.echo(f"usage limit: the trial is {chosen[0]['task_id'][:8]}; {len(chosen) - 1} more wait for its answer")
        waits += [D.wait_entry(r, D.WAIT_USAGE_LIMIT_TRIAL, [chosen[0]["task_id"]]) for r in chosen[1:]]
        chosen = chosen[:1]
    # SEL-273 (AD-038-R56): the hold's trial is claimed here, once the gates and the review have passed.
    if not S._usage_limit_claimed(project_dir, cfg):
        if inplace_claim is None:
            S._record_and_push(project_dir, config, cfg)    # the premise review may have written records
        return
    S._record_waits(project_dir, cfg, waits)        # before a launch, which may hold this pass for its session's hours
    # SEL-290: `launched` is written once a claim is made: an in-place launch writes its own before its session.
    waited, launched, held = S._waited(refusals), False, False
    for n, r in enumerate(chosen):
        if r["concurrency"]["exclusive"] and not r.get("lane"):
            # `plan_launches` launches an exclusive task only when no other non-lane task runs, and alone. A lane task
            # may run beside it (AD-038-R40): its own supervisor, its own worktree, its lane's declared writes.
            got = S._launch_inplace(project_dir, config, driver, database, domain_config, session_id, cfg, lease, r,
                                    waited=waited)
            launched, held = launched or not got, held or got == S.HELD_BY_ORDER
            continue
        if n:
            # SQ-010 ADDENDUM 02 D3.4: c12 was measured before this pass launched anything, and every worktree
            # launched since has written a tree. Measured again, so a pass that launches several cannot spend
            # the same free space on each. A shortfall here waits for a later pass, as c12 would make it.
            # SEL-075: with each launch of this pass reserved, not only the tree it has checked out so far.
            again = disk_recheck(project_dir, cfg, driver, database)
            if not again["ok"]:
                r["criteria"]["c12"] = again
                r["eligible"], r["failed"] = False, list(r["failed"]) + ["c12"]
                click.echo("  not launched after the launches before it in this pass:")
                S._echo_refusals([r], tree)
                continue
        got = _launch_worktree(project_dir, config, driver, database, domain_config, session_id, cfg, r)
        if not got and not launched:
            S._record_outcome(project_dir, cfg, "launched", waited=waited)
        launched, held = launched or not got, held or got == S.HELD_BY_ORDER
    if not launched:
        S._record_outcome(project_dir, cfg, S.NOTHING_LAUNCHED, waited=waited)
    return {"refusals": refusals, "launched": launched} if held else None


def _as_evaluated(ready: list) -> dict:
    """Each ready row's eligibility, failures and c6 as the queue's evaluation left them, before a plan writes its
    deferrals into them (`_apply_plan`), so `_review_and_replan` can plan again from the rows as evaluated."""
    return {r["task_id"]: (r["eligible"], list(r["failed"]), dict(r["criteria"]["c6"])) for r in ready}


def _review_and_replan(project_dir, config, driver, database, domain_config, session_id, cfg, ready: list,
                       running: list, lane, plan: dict, chosen: list, dry_run, refusals: list,
                       evaluated: dict) -> tuple:
    """SEL-137 (factory filings 0cb59fb7, de4c18d2): station (a)'s review over the plan's chosen rows; a row whose
    premise waits (AD-038-R47: no Issue, so nothing holds it from the next plan) is taken out of the ready set and the
    plan is made again without it, in this pass, until every chosen row has been reviewed. Returns
    `(plan, chosen, stopped)`: the last plan, its chosen rows whose premises hold, and whether a sibling's lease on this
    project's environment stopped the review. `refusals` collects `(row, kind)` as `review_launches` gives them.

    The serial pass already does this: `review_launches(..., want=1)` passes over a waiting row to the next. Here the
    plan's deferrals stand between them: a row deferred (overlap, exclusive) behind a waiting one was never reviewed,
    so FAC-173 (`until 2026-12-16`) kept its slot and 11 to 12 deferrals on every pass for 4.65 h (DIAG-004). Prior art:
    Airflow's sensor in `mode="reschedule"` (a condition not yet true releases its worker slot to other work) and
    Kubernetes' scheduler (an unschedulable pod is set aside and the queue's next pod is scheduled in the same cycle).

    A `premise_false` row keeps today's handling: it stays in the plan with its slot and its deferrals, unlaunched,
    and from the next pass its Issue holds it (c13). Each row is reviewed at most once per pass, so a premise's check,
    its timeout streak and its refusal record are not repeated; each round removes at least one row, so it ends."""
    from seldon.core import stations as QS
    outcome = {}
    while True:
        due = [r for r in chosen if r["task_id"] not in outcome]
        if not due:
            break
        before = len(refusals)
        reviewed, stopped = S.review_launches(project_dir, config, driver, database, domain_config, session_id, cfg,
                                              due, dry_run, want=len(due), refusals=refusals)
        if stopped:
            return plan, [], True
        outcome.update({r["task_id"]: "ok" for r in reviewed})
        outcome.update({r["task_id"]: kind for r, kind in refusals[before:]})
        if not any(kind == QS.REFUSED_PREMISE_WAITING for _r, kind in refusals[before:]):
            break
        for r in ready:
            eligible, failed, c6 = evaluated[r["task_id"]]
            r["eligible"], r["failed"] = eligible, list(failed)
            r["criteria"]["c6"].clear()
            r["criteria"]["c6"].update(c6)
        ready = [r for r in ready if outcome.get(r["task_id"]) != QS.REFUSED_PREMISE_WAITING]
        plan = _plan(ready, running, cfg, lane)
        chosen = [r for r in ready if r["eligible"]]
    return plan, [r for r in chosen if outcome.get(r["task_id"]) == "ok"], False


def disk_recheck(project_dir: Path, cfg: dict, driver, database) -> dict:
    """c12 measured again between two launches of one parallel pass (SQ-010 ADDENDUM 02 D3.4), with the allowance of
    every launch still running reserved (SEL-075, AD-037-R9 as amended). A launch earlier in this pass has written
    its `dispatch_launched` (with its c12 need) and its claim before the next is checked, so it is reserved whole, not
    only the tree it has checked out so far. SEL-083 (REVIEW-006 F-05): read against the launches the pass sees live
    (`dispatch.disk_reservation`), as `evaluate_queue` reads it, so a launch that ended with no `dispatch_finished`
    does not hold this pass back."""
    r = S.disk_reservation(project_dir, cfg, driver, database)
    return D.disk_state(project_dir, cfg, worktree=True, reserved_bytes=r["bytes"], reserved_stale=r["stale"])


def survey(project_dir, cfg, driver, database, lease_body) -> dict:
    """What `status` shows under `max_parallel > 1`: the pass's evaluation and plan, with no
    write, no reap and no launch. A dead supervisor is shown, not marked; marking is a pass's.

    SEL-062 (AD-038-R46, REVIEW-001 F-13): the pass's own stages, so the lane's order, its c6 and its plan are shown
    as the next pass would apply them."""
    look = _look(project_dir, cfg, driver, database, lease_body)
    return {**look, "plan": _plan([r for r in look["rows"] if r["eligible"]], look["running"], cfg, look["lane"])}


def _look(project_dir, cfg, driver, database, lease_body) -> dict:
    """The parallel pass's evaluation, before a plan: `{tree, claim, rows, running, lane, band}`. Writes nothing."""
    running, inplace = _classify(project_dir, cfg, S._claims_in_flight(driver, database))
    claim = inplace[0] if inplace else None
    tree = D.tree_state(project_dir, cfg["shared_paths"])
    ids = [r["task_id"] for r in running]
    lane = _mark_running_lane(project_dir, cfg, running)
    if lane:
        from seldon.commands import dispatch_lane as LANE
        running = running + LANE.unclaimed_lane_leases(project_dir, cfg, {r["task_id"] for r in running})
    band, rows = S.evaluate_queue(project_dir, cfg, driver, database, tree, claim, lease_body,
                                  running_ids=ids, lane_running=[r for r in running if r["lane"]])
    return {"tree": tree, "claim": claim, "rows": rows, "running": running, "lane": lane, "band": band}


def _mark_running_lane(project_dir, cfg, running: list):
    """Mark each running row `lane` by the lane's pattern and return the lane (None without one)."""
    from seldon.commands import dispatch_lane as LANE
    from seldon.core import lane as LN
    lane = LANE.lane_of(cfg)
    for r in running:
        r["lane"] = LN.is_lane(r.get("name"), lane)
    return lane


def _plan(ready: list, running: list, cfg: dict, lane) -> dict:
    """The planner over the ready rows and what runs, with the lane, its deferrals written into each row's c6."""
    plan = D.plan_launches(
        [{"task_id": r["task_id"], "concurrency": r["concurrency"], "lane": bool(r.get("lane")),
          "writes_with": r.get("writes_with") or []} for r in ready],
        [{"task_id": r["task_id"], "concurrency": r["concurrency"], "lane": bool(r.get("lane"))} for r in running],
        cfg["max_parallel"], cfg["resources"], lane=lane, one_at_a_time=cfg["one_at_a_time"],
        register_pending=cfg["register_pending"])
    _apply_plan(ready, plan)
    return plan


def _apply_plan(ready: list, plan: dict) -> None:
    """Write each deferral into its row's c6, so a wait is a recorded value (decision 2)."""
    for r in ready:
        why = plan["deferred"].get(r["task_id"])
        if why:
            r["criteria"]["c6"].update({"ok": False, "deferred": why})
            r["eligible"] = False
            r["failed"] = list(r["failed"]) + ["c6"]


def _declared(project_dir: Path, cfg: dict, source_file: str | None) -> dict:
    """A running task's declaration, re-read from its file on main. An unreadable one holds
    everything: the failure direction of a lock is waiting, never sharing."""
    path = project_dir / source_file if source_file else None
    if path is None or not path.is_file():
        return D.parse_concurrency(None, None, {})
    raw = D.parse_concurrency_headers(path.read_text(encoding="utf-8", errors="surrogateescape"))
    conc = D.parse_concurrency(raw[D.HEADER_EXCLUSIVE], raw[D.HEADER_TOUCHES],
                               cfg.get("resources") or {}, optimistic=OP.is_optimistic(cfg))
    return conc if conc["error"] is None else {**conc, "exclusive": True}


def _classify(project_dir: Path, cfg: dict, claims: list) -> tuple:
    """Split dispatcher claims into worktree tasks (a per-worktree lease names the task) and
    in-place ones (an exclusive task, or a claim whose pass died before it wrote a lease)."""
    running, inplace = [], []
    for c in claims:
        src = c.get("source_file")
        stem = Path(src).stem if src else None
        body = D.read_lease(D.worktree_lease_path(project_dir, cfg, stem)) if stem else {}
        if stem and body.get("worktree_task") == c["artifact_id"]:
            running.append({"task_id": c["artifact_id"], "name": c.get("name"), "stem": stem,
                            "source_file": src, "lease": body,
                            "concurrency": _declared(project_dir, cfg, src)})
        else:
            inplace.append(c)
    return running, inplace


@STEPS.timed()
def _reap_stale(project_dir, driver, database, domain_config, session_id, cfg,
                running, later: list | None = None) -> list:
    """Decision 7: a worktree task whose supervisor is gone is blocked; worktree and lease stay.

    Qualified by PID liveness and never by age (DD-022, DN-006 §5). A supervisor killed with
    its session leaves a lease naming a dead PID: the task moves to `blocked` the way any
    finish that was not ok does (DN-006 decision 4), one `dispatch_finished` says why, the
    operator is notified, and the worktree is kept for inspection. The lease FILE is kept too:
    releasing it is `seldon dispatch lease reap --task <stem>`, which refuses a live holder,
    so the one release path stays the operator's. A lease released without a finish (a
    supervisor that could not get the pass lease) is the same case.

    SEL-114 (AD-037-R30): except when the session had finished green before its supervisor died (exit 0, RESULT
    committed on the branch named by `dispatch_worktree_named`, Stop gate passed; `lost_landing`). Then one
    `supervisor_lost` is written and the pass hands the branch to the merge round itself (`land_lost`), with no new
    session: FAC-189 and OODA-200 (2026-12-02) died at their own merge after a passed gate, and each block cost a
    redrive into a second session.

    `later` (SEL-276): the list a caller holding the filing lock passes; see `_end_dead_holder`.

    Returns the running tasks whose supervisors are alive.
    """
    live = []
    for r in running:
        body = r["lease"]
        path = D.worktree_lease_path(project_dir, cfg, r["stem"])
        if D.worktree_holder_alive(path, body):
            live.append(r)
            continue
        outcome = "holder_gone" if body.get("holder") is not None else "released_unfinished"
        _end_dead_holder(project_dir, driver, database, domain_config, session_id, cfg, r, body, outcome,
                         lease_rel=D.config_rel(project_dir, path),
                         release=f"`seldon dispatch lease reap --task {r['stem']}`", later=later)
    return live


def inplace_holder_gone(claim: dict, lease) -> bool:
    """SEL-211: is an in-place claim's holder gone? Decided by the pass lease's flock, never by age and never by a PID.

    `worktree_holder_alive`'s rule, applied to the lock an in-place holder holds: an in-place holder (`_launch_inplace`,
    serial or exclusive) holds the pass lease, an `fcntl.flock`, from its claim to its finish, and the kernel drops a
    flock when its holder dies. So a pass that holds that flock itself (`lease`, whose body this process wrote) and
    finds an in-place claim made on this host by another process has the proof in hand: the claimant no longer holds
    the lock it held for its whole run, so it is gone. A PID alone is no proof after a restart (the number is given to
    another process), so it is never read for liveness here.

    False, the claim left in flight as before, whenever the flock cannot speak for the claimant: no lease or one this
    process does not hold, a claim this process made, a claim made on another host (a lock on this file says nothing
    of it), or a holder that is not a `dispatcher:<host>:<pid>` id."""
    if lease is None:
        return False
    body = D.read_lease(lease.path)
    if body.get("pid") != os.getpid() or body.get("holder") != D.holder_id():
        return False
    parts = str(claim.get("claimed_by") or "").split(":")
    if len(parts) != 3 or parts[0] != "dispatcher" or not parts[2].isdigit():
        return False
    return parts[1] == socket.gethostname() and int(parts[2]) != os.getpid()


def _inplace_launch(project_dir, task_id: str) -> dict:
    """What the dead in-place holder left on the record, in the shape `_end_dead_holder` reads a lease: its last
    `dispatch_launched` for the task (child session, stem, model) and the `dispatch_worktree_named` of that launch
    (worktree, branch), when the session's `init` got that far."""
    from seldon.core.events import read_events
    launched, named = None, None
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if p.get("task_id") != task_id:
            continue
        if e.get("event_type") == D.EVENT_LAUNCHED:
            launched, named = p, None
        elif (e.get("event_type") == EVENT_WORKTREE_NAMED and launched is not None
              and p.get("child_session_id") == launched.get("child_session_id") and not p.get("error")):
            named = p
    return {"child_session_id": (launched or {}).get("child_session_id"), "stem": (launched or {}).get("stem"),
            "worktree": (named or {}).get("worktree"), "branch": (named or {}).get("branch")}


#: REVIEW-016 F-04: beside the pass lease, the one session an in-place holder runs: `{child_session_id, session_pgid,
#: started}`. Not in the lease's own body, which the next pass rewrites as it takes the lock, before it asks who died.
INPLACE_SESSION_FILE = "inplace_session.json"


def inplace_session_path(project_dir, cfg) -> Path:
    return D.config_path(Path(project_dir), cfg["lease_file"]).parent / INPLACE_SESSION_FILE


def _process_started(pid: int) -> str | None:
    """When process `pid` started, as `ps` prints it, or None when there is no such process or it cannot be read. With
    the pid it names one process: a pid alone is reused, and after a restart any process may hold it."""
    try:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=10,
                           env={**os.environ, "LC_ALL": "C", "TZ": "UTC"})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return " ".join(r.stdout.split()) or None


def record_inplace_session(project_dir, cfg, child_session_id: str, pid: int) -> None:
    """The in-place holder's session, written at its spawn (the worktree supervisor writes the same to its lease)."""
    path = inplace_session_path(project_dir, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"child_session_id": child_session_id, SESSION_PGID_FIELD: pid,
                                "started": _process_started(pid)}) + "\n", encoding="utf-8")


def drop_inplace_session(project_dir, cfg) -> None:
    inplace_session_path(project_dir, cfg).unlink(missing_ok=True)


def left_inplace_session(project_dir, cfg, child_session_id: str | None) -> dict:
    """The fields `_terminate_orphaned_session` reads, when the session a dead in-place holder launched still runs:
    the record names that session, and the process with its pid started when the session did. Otherwise `{}`, and a
    live process that cannot be told to be the session is named and left alone."""
    path = inplace_session_path(project_dir, cfg)
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as exc:
        click.echo(f"STALE: {path} cannot be read ({type(exc).__name__}: {exc}); a session its holder left may still "
                   f"run", err=True)
        return {}
    pid = body.get(SESSION_PGID_FIELD)
    if not child_session_id or body.get("child_session_id") != child_session_id or not _group_alive(pid):
        return {}
    if not body.get("started") or _process_started(pid) != body["started"]:
        click.echo(f"STALE: process group {pid} is alive but is not shown to be session {child_session_id}; not "
                   f"signalled", err=True)
        return {}
    return {"supervising": True, SESSION_PGID_FIELD: pid, SESSION_STARTED_FIELD: body["started"]}


@STEPS.timed()
def reap_dead_inplace(project_dir, driver, database, domain_config, session_id, cfg, lease, claims: list,
                      later: list | None = None) -> list:
    """SEL-211 (DN-006 decision 7, AD-037-R30 on the serial path): end every in-place claim whose holder is gone, as
    `_reap_stale` ends a worktree task's, and return the claims still in flight.

    squiddy, 2026-12-09: a serial pass took a dead holder's `in_progress` claim as the claim in flight and never asked
    whether its holder lived, so no pass reconciled and 55 passes refused every candidate `dirty_tree` until a person
    blocked the task. Only an in-place claim is judged here (`_classify`: no worktree lease names it); a claim a
    worktree lease names is a supervisor's, judged by its own flock, and is returned untouched. The proof is
    `inplace_holder_gone`; the finish is `_end_dead_holder`, the one a worktree or lane task gets (the `holder_gone`
    block, R30's landing, the kept worktree, the notifier). No lease file is released or deleted. `later` is
    `_end_dead_holder`'s."""
    running, inplace = _classify(Path(project_dir), cfg, claims)
    live = list(claims)
    for c in inplace:
        if not inplace_holder_gone(c, lease):
            continue
        src = c.get("source_file")
        rec = _inplace_launch(project_dir, c["artifact_id"])
        stem = Path(src).stem if src else rec["stem"]
        if not stem or not src:
            continue
        r = {"task_id": c["artifact_id"], "stem": stem, "source_file": src, "name": c.get("name")}
        body = {"holder": c.get("claimed_by"), **{k: rec[k] for k in ("child_session_id", "worktree", "branch")},
                # REVIEW-016 F-04: a holder killed alone leaves its session spending with nothing inspecting it, and
                # this pass is about to free the queue for another beside it.
                **left_inplace_session(project_dir, cfg, rec["child_session_id"])}
        _end_dead_holder(project_dir, driver, database, domain_config, session_id, cfg, r, body, "holder_gone",
                         lease_rel=D.config_rel(project_dir, lease.path),
                         release="no worktree lease: the in-place holder held the pass lease, which this pass holds",
                         later=later)
        drop_inplace_session(project_dir, cfg)
        live = [x for x in live if x["artifact_id"] != c["artifact_id"]]
    return live


def _end_dead_holder(project_dir, driver, database, domain_config, session_id, cfg, r: dict, body: dict,
                     outcome: str, *, lease_rel: str, release: str, later: list | None = None) -> None:
    """The one finish of a task whose supervisor is gone (decision 7, AD-037-R30), for a worktree task, a lane task
    and, since SEL-211, a serial pass's in-place claim: a session that finished green is landed (`lost_landing`,
    `land_lost`); any other is blocked with one `dispatch_finished`, its worktree and branch kept, the operator
    notified. `r` is `{task_id, stem, source_file, name}`; `body` carries what the holder left (`holder`,
    `child_session_id`, `worktree`, `branch`, `model_spec`, and the groups `_terminate_orphaned_session` signals);
    `lease_rel` is the lease the dead holder held and `release` what releases it, for the record and the line.

    SEL-276 (AD-034-R18): a landing may run the project's gate, so a caller holding the filing lock passes `later`, a
    list. Work that can be landed is then only added to it, as a call of this function to make once the lock is
    released. Nothing is recorded and the task stays `in_progress` until that call, which reads the landing again; a
    pass that dies before it leaves the state the next pass finds and answers the same way."""
    killed = _terminate_orphaned_session(body, D.config_path(Path(project_dir), cfg["log_dir"]))
    # SEL-114 (AD-037-R30): a session that finished green is landed here rather than blocked for a redrive.
    landing = lost_landing(project_dir, cfg, driver, database, r["task_id"], body.get("child_session_id"),
                           r["stem"], r["source_file"], body.get("model_spec"))
    if landing["landable"] and later is not None:
        later.append(partial(_end_dead_holder, project_dir, driver, database, domain_config, session_id, cfg, r, body,
                             outcome, lease_rel=lease_rel, release=release))
        return
    if landing["landable"]:
        _emit_supervisor_lost(project_dir, session_id, cfg, r, body, landing, outcome)
        land_lost(project_dir, driver, database, domain_config, session_id, cfg, r["task_id"],
                  r.get("name") or r["stem"], landing, under_lock=False)
        return
    log_rel = f"{cfg['log_dir']}/{r['stem']}.log"
    finish = {"task_id": r["task_id"], "source_file": r["source_file"],
              "child_session_id": body.get("child_session_id"),
              "exit_code": None, "wall_clock_s": None, "result_present": False,
              "result_path": S.finish_result_rel(r['stem']),
              "graph_state_observed": "in_progress", "ok": False, "outcome": outcome,
              "log_path": log_rel, "mode": "worktree", "worktree": body.get("worktree"),
              "branch": body.get("branch"),
              "lease_path": lease_rel,
              "holder": body.get("holder") or body.get("last_holder"),
              "orphaned_session_terminated": killed,
              "landing": {"missing": landing["missing"]}}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, finish)
    S._block(project_dir, driver, database, domain_config, session_id, r["task_id"],
             "in_progress", None, log_rel, reason=S.block_reason(outcome, None, log_rel))
    # SEL-290 (REVIEW-018 F-04): as every other unmerged finish does. A supervisor holds `dispatch_worktree_named` in
    # memory until its finish, so without this no record a sweep reads named the tree a dead one left.
    _record_kept(project_dir, session_id, finish, outcome, outcome)
    # SEL-034 Part B: a holder that died leaves a kept tree like any unmerged finish.
    from seldon.config import load_project_config
    _reconcile_at_finish(project_dir, load_project_config(project_dir), driver, database, domain_config,
                         session_id, finish, outcome)
    click.echo(f"STALE: {r['task_id'][:8]} {r['stem']}: supervisor {finish['holder']} is "
               f"gone ({outcome}); blocked; worktree {body.get('worktree')} and lease kept "
               f"({release})", err=True)
    S._notify(project_dir, session_id, cfg, {**finish, "wall_clock_s": 0},
              r.get("name") or r["stem"], outcome=outcome)


#: SEL-114 (AD-037-R30): one record per supervisor found gone with its session's work finished and green.
EVENT_SUPERVISOR_LOST = "supervisor_lost"
#: The finishes a dead holder leaves, which `seldon dispatch regate` may land under R30's conditions.
LOST_OUTCOMES = ("released_unfinished", "holder_gone")
#: `dispatch_finished.finished_by` of a finish the pass made for a session whose supervisor died.
FINISHED_BY_PASS = "pass"
_EXIT_LINE = re.compile(r"^EXIT=(-?\d+)\s*$", re.M)


def _last_launch_offset(log_path: Path) -> int | None:
    """The byte offset of the last launch's header in a session log (`_run` writes `=== <ts> | dispatch | <cmd>`),
    or None when the log holds none."""
    if not log_path.is_file():
        return None
    data = log_path.read_bytes()
    at = data.rfind(b" | dispatch | ")
    if at < 0:
        return None
    return data.rfind(b"\n", 0, at) + 1


def session_exit(log_path: Path, offset: int | None) -> int | None:
    """The exit code `_run` appended for the launch starting at `offset`, or None when it wrote none (the session is
    still running, or the process that waited on it died first)."""
    if offset is None:
        return None
    with log_path.open("rb") as fh:
        fh.seek(offset)
        text = fh.read().decode("utf-8", errors="replace")
    found = _EXIT_LINE.findall(text)
    return int(found[-1]) if found else None


def _last_line(path: Path) -> str | None:
    if not path.is_file():
        return None
    lines = [x for x in path.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    return lines[-1].strip()[:500] if lines else None


def _launch_spec(events: list, child_session_id: str) -> dict | None:
    """The model spec of a launch, from its `dispatch_launched` record when the lease no longer carries it."""
    for e in reversed(events):
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_LAUNCHED and p.get("child_session_id") == child_session_id and p.get("model"):
            m = p["model"]
            return {"model": m.get("requested"), "effort": m.get("effort"), "role": m.get("role"),
                    "cli_version": m.get("cli_version"), "resolved_on": m.get("lock_resolved_on")}
    return None


def lost_landing(project_dir, cfg, driver, database, task_id: str, child_session_id: str | None, stem: str,
                 source_file: str, model_spec: dict | None = None) -> dict:
    """AD-037-R30: may the pass land a task whose supervisor is gone? Read from the record, never from the lease alone.

    Landable only when every one of these holds; `missing` names each that does not, and any one keeps the block:
    the task's `dispatch_worktree_named` record for this launch names a worktree on disk and its branch (both deaths of
    2026-12-02 printed `worktree None`: the lease is not enough); the session's log ends this launch with `EXIT=0`; the
    RESULT is committed on the branch; the launch's last Stop gate passed and a Part was declared (`is_green`); and, as
    an ordinary finish requires, the model receipt is the requested model, no hard stop or andon stop was recorded on
    the launch, the classifier breaker did not end it with work that was not green, and the task is `in_progress` or
    `blocked` (a redriven or ended task is never landed)."""
    from seldon.core.events import read_events
    events = read_events(project_dir)
    missing = []
    named = None
    for e in events:
        p = e.get("payload") or {}
        if (e.get("event_type") == EVENT_WORKTREE_NAMED and p.get("task_id") == task_id
                and p.get("child_session_id") == child_session_id and p.get("worktree") and p.get("branch")
                and not p.get("error")):
            named = p
    out = {"landable": False, "missing": missing, "worktree": named and named["worktree"],
           "branch": named and named["branch"], "base": named and named.get("base"),
           "linked": (named or {}).get("linked") or [], "child_session_id": child_session_id, "stem": stem,
           "source_file": source_file}
    if child_session_id is None or named is None:
        missing.append("no dispatch_worktree_named record for this launch")
        return out
    if not (Path(project_dir) / named["worktree"]).exists():
        missing.append(f"worktree {named['worktree']} is not on disk")
    log_path = D.config_path(project_dir, cfg["log_dir"]) / f"{stem}.log"
    offset = _last_launch_offset(log_path)
    code = session_exit(log_path, offset)
    if code != 0:
        missing.append(f"the session's log records exit {code}")
    result_rel = S.finish_result_rel(stem)
    committed = WT.show(project_dir, named["branch"], result_rel) is not None
    if not committed:
        missing.append(f"{result_rel} is not committed on {named['branch']}")
    gate = S._gate_reading(project_dir, task_id, child_session_id, cfg.get(D.EVIDENCE_COMMANDS_KEY),
                           cwd=_check_tree(project_dir, named["worktree"]),
                           env_names=cfg.get(D.EVIDENCE_ENV_NAMES_KEY))
    declared = any(e.get("event_type") == S.QS.EVENT_PART_COMPLETE and (e.get("payload") or {}).get("task_id")
                   == task_id for e in events)
    if not declared or not is_green(code, committed, gate):
        missing.append(f"the Stop gate did not pass (verdict {gate.get('verdict')}, part_complete "
                       f"{'recorded' if declared else 'absent'})")
    spec = model_spec or _launch_spec(events, child_session_id)
    receipt = None
    if spec is None or offset is None:
        missing.append("the launch's model is not on the record")
    else:
        receipt = S._model_receipt(log_path, offset, spec)
        if not receipt["ok"]:
            missing.append(f"model receipt not ok (served {receipt.get('served')}, requested "
                           f"{receipt.get('requested')})")
    if launch_hard_stops(project_dir, task_id, child_session_id):
        missing.append("a hard stop was recorded on this launch")
    if launch_andon_stops(project_dir, task_id, child_session_id):
        missing.append("an andon was pulled on this launch")
    if offset is not None:
        classifier = S._classifier_reading(project_dir, child_session_id, log_path, offset)
        if classifier["breaker"] and not is_green(code, committed, gate):
            missing.append("the classifier breaker ended the session")
    state = S._state_of(driver, database, task_id)
    if state not in ("in_progress", "blocked"):
        missing.append(f"the task is {state}")
    out.update(landable=not missing, exit_code=code, result_present=committed, stop_gate=gate,
               model_receipt=receipt, log_path=D.config_rel(project_dir, log_path), state=state)
    return out


def _emit_supervisor_lost(project_dir, session_id, cfg, r: dict, body: dict, landing: dict, outcome: str) -> None:
    sup_log = D.config_path(project_dir, cfg["log_dir"]) / f"{r['stem']}.supervisor.log"
    S._emit(project_dir, session_id, EVENT_SUPERVISOR_LOST,
            {"task_id": r["task_id"], "stem": r["stem"], "holder": body.get("holder") or body.get("last_holder"),
             "outcome_was": outcome, "worktree": landing["worktree"], "branch": landing["branch"],
             "child_session_id": landing["child_session_id"],
             "supervisor_log": D.config_rel(project_dir, sup_log), "supervisor_log_last_line": _last_line(sup_log)})
    click.echo(f"LOST: {r['task_id'][:8]} {r['stem']}: supervisor {body.get('holder')} is gone after its session "
               f"finished green; the pass lands {landing['branch']} (AD-037-R30). Its log ends: "
               f"{_last_line(sup_log)}", err=True)


def merge_extra(project_dir, task_id: str, finish: dict, stem: str) -> dict:
    """What `_merge` reads of a kept branch the pass merges itself, built here alone for its four callers (R30's landing,
    the breaker's re-merge, the regate and R42's re-gate).

    SEL-273 (REVIEW-016 F-05): `lane` is read from the task's `dispatch_launched` record (the launch `finish` answers,
    else the task's newest). Each caller built its own dictionary and all four left it out, so a coordination-lane
    branch re-merged by any of them skipped AD-038-R41's outside-writes check, which AD-034 ADDENDUM 38 section 4 says
    the re-merge applies."""
    from seldon.core.events import read_events
    launched, answered = {}, None
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_LAUNCHED and p.get("task_id") == task_id:
            launched = p
            if p.get("child_session_id") and p.get("child_session_id") == finish.get("child_session_id"):
                answered = p
    extra = {"stem": stem, "branch": finish["branch"], "source_file": finish["source_file"],
             "worktree": finish["worktree"], "linked": finish.get("linked") or []}
    if (answered or launched).get("lane"):
        extra["lane"] = True
    return extra


def _reopen(project_dir, driver, database, domain_config, session_id, task_id: str, held: str | None = None) -> bool:
    """Walk a blocked task whose kept work is about to be merged back to `in_progress`. False, and said, when it left
    `blocked` after the caller read it (REVIEW-018 F-01): work a person has just withdrawn is not merged. Nor is work a
    person holds (REVIEW-026 F-01, `redrive.unless_held`), but over `held`, the hold a person's own command lifts."""
    try:
        S.transition_task(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                          artifact_id=task_id, current_state="blocked", new_state="in_progress", actor=S.ACTOR,
                          authority="accepted", session_id=session_id, compare=True,
                          guard=RD.unless_held(project_dir, task_id, over=held))
    except StateMoved as exc:
        click.echo(f"not merged: {exc}", err=True)
        return False
    return True


def land_lost(project_dir, driver, database, domain_config, session_id, cfg, task_id: str, name: str,
              landing: dict, under_lock: bool, finish_extra: dict | None = None, held: str | None = None) -> bool:
    """Hand a dead supervisor's green branch to the merge round, under the caller's pass lease (AD-037-R30).

    The round's rule for evidence is its own and unchanged: a full-tier `gate_run` pass for the exact tree is used,
    otherwise the gate runs. So no caller may hold the filing lock (AD-034-R18): since SEL-276 the pass lands after it
    releases it. `under_lock` is the refusal for one that does: with no record for the tip yet,
    `record_ready_under_lock` writes `gate_record_pending` and this returns False. A `blocked` task
    is walked back to `in_progress` first, as the breaker's re-merge and the regate do; `held` is `_reopen`'s. Returns
    whether it was handed to the merge round (merged, or blocked again by it with its own reason)."""
    from seldon.config import load_project_config
    project_dir = Path(project_dir)
    wt = project_dir / landing["worktree"]
    if under_lock and not record_ready_under_lock(project_dir, cfg, wt, task_id, session_id, by="supervisor_lost"):
        return False
    if landing.get("state") == "blocked":
        if not _reopen(project_dir, driver, database, domain_config, session_id, task_id, held=held):
            return False
    finish = {"task_id": task_id, "source_file": landing["source_file"],
              "child_session_id": landing["child_session_id"], "exit_code": landing["exit_code"],
              "wall_clock_s": None, "result_present": landing["result_present"],
              "result_path": S.finish_result_rel(landing['stem']), "graph_state_observed": "in_progress",
              "log_path": landing["log_path"], "mode": "worktree", "worktree": landing["worktree"],
              "branch": landing["branch"], "base": landing["base"], "linked": landing["linked"],
              "stop_gate": landing["stop_gate"], "model_receipt": landing["model_receipt"],
              "finished_by": FINISHED_BY_PASS, **(finish_extra or {})}
    extra = merge_extra(project_dir, task_id, finish, landing["stem"])
    _merge(project_dir, load_project_config(project_dir), driver, database, domain_config, session_id, cfg, finish,
           name, extra, lease_cm=nullcontext, run_record=not under_lock, pass_made=True)
    return True


def lost_candidates(project_dir, driver, database, cfg, pending_only: bool) -> list:
    """Blocked tasks whose last finish is a dead holder's (`LOST_OUTCOMES`) and which R30 would land now. With
    `pending_only`, only those this pass's stale path found landable and left waiting on the gate record, and not one a
    person holds. `held` is the hold there is (`redrive.held_by_hand`), which `seldon dispatch regate` lifts by naming
    the task (REVIEW-026 F-02)."""
    from seldon.core.events import read_events
    last, events = {}, read_events(project_dir)
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_FINISHED and p.get("task_id"):
            last[p["task_id"]] = p
    out = []
    for task_id, fin in last.items():
        if fin.get("outcome") not in LOST_OUTCOMES or fin.get("mode") != "worktree":
            continue
        if pending_only and not (fin.get("landing") or {}).get("pending"):
            continue
        held = RD.held_by_hand(events, task_id)
        if S._state_of(driver, database, task_id) != "blocked" or (held and pending_only):
            continue
        stem = Path(fin["source_file"]).stem
        lease = D.read_lease(D.worktree_lease_path(project_dir, cfg, stem))
        landing = lost_landing(project_dir, cfg, driver, database, task_id, fin.get("child_session_id"), stem,
                               fin["source_file"], lease.get("model_spec"))
        out.append({"task_id": task_id, "finish": fin, "landing": landing, "held": held})
    return out


def land_lost_pending(project_dir, config, driver, database, domain_config, session_id, cfg) -> list:
    """R30 for a task a release before SEL-276 blocked with its landing left waiting on the gate record (run beside the
    breaker's re-merge, under the pass lease with the filing lock released). Returns the task ids handed to the merge
    round."""
    done = []
    for c in lost_candidates(project_dir, driver, database, cfg, pending_only=True):
        if not c["landing"]["landable"]:
            continue
        if land_lost(project_dir, driver, database, domain_config, session_id, cfg, c["task_id"],
                     _task_name(driver, database, c["task_id"]) or c["landing"]["stem"], c["landing"],
                     under_lock=False):
            done.append(c["task_id"])
    return done


def _supervising() -> dict:
    """What a supervisor's lease says of it from the moment its flock is the liveness test."""
    return {"supervising": True, "pgid": os.getpgrp(), PGID_STARTED_FIELD: _process_started(os.getpgrp())}


def _end_supervisors_group(pgid, started: str | None, child: str | None) -> bool:
    """SIGTERM what a dead supervisor left in its own group (a gate, a git); whether a signal was delivered.

    REVIEW-029 F-02: its number may since have been given to a stranger, most of all after a restart. A live leader is a
    stranger unless it started when the supervisor did, and one whose start cannot be read is not shown to be the
    supervisor. REVIEW-030 F-01: a stranger's leader can end before the rest of its group too, so with no leader a member
    must carry the supervisor's mark (`own_processes.SUPERVISOR_VAR`). What is not shown is named and left alone."""
    if not isinstance(pgid, int) or pgid == os.getpgrp() or not _group_alive(pgid):
        return False
    why = ""
    if D.pid_alive(pgid):
        shown = bool(started) and _process_started(pgid) == started
    else:
        try:
            shown = bool(child) and OWN.group_of_supervisor(pgid, child)
        except OWN.TableUnread as exc:
            shown, why = False, f" ({exc})"
    if not shown:
        click.echo(f"STALE: process group {pgid} is alive but is not shown to be the supervisor's; not signalled{why}",
                   err=True)
        return False
    try:
        os.killpg(pgid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _end_session_alone(pid, started: str | None, child: str) -> bool:
    """REVIEW-029 F-01: end an orphaned session by its own group when the process table could not be read, as
    `dispatch._reap_alone` does for a session with a holder. The pid must be shown to be the session's: by its start
    time, read for that one process, or, with none to compare, by the session id in its environment, which needs no `ps`.
    Whether a signal was delivered."""
    if not _group_alive(pid):
        return False
    now = _process_started(pid) if started else None
    if not (now == started if now else OWN.session_of(pid) == child):
        click.echo(f"STALE: process {pid} is alive but is not shown to be session {child}; not signalled", err=True)
        return False
    delivered = False
    for sig, seconds in ((signal.SIGTERM, S.REAP_GRACE_S), (signal.SIGKILL, OWN.KILL_WAIT_S)):
        try:
            os.killpg(pid, sig)
        except (ProcessLookupError, PermissionError):
            break
        delivered = True
        end = time.monotonic() + seconds
        while _group_alive(pid) and time.monotonic() < end:
            time.sleep(OWN.STOP_POLL_S)
    return delivered


def _terminate_orphaned_session(body: dict, log_dir: Path | None = None) -> bool:
    """End the session of a supervisor that died under it, with every process it started; SIGTERM the supervisor's group.

    The supervisor is started with `setsid` (`pgid`); since SEL-068 it inspects its session,
    which `_run` then starts in a group of its own (`session_pgid`, recorded at spawn). A
    supervisor killed alone leaves a session that nothing will merge, still writing to the
    kept worktree and still spending. Only what a supervisor recorded is signalled, only
    once its flock is gone, and never this process's own group. Returns whether a signal was
    delivered.

    SEL-364 (AD-034-R81): the session is ended as a reap ends it (`own_processes.Watch.stop`), from what its supervisor saw
    (kept under `log_dir`) and the process table. Its pid counts only with the start time recorded beside it, or, in a
    lease written before that was recorded, with this session's id in its environment. When the session had ended by itself
    before its supervisor died, its runs are named on the finish and not stopped, as at any other end.

    REVIEW-029 F-01: a table that cannot be read leaves the session itself still ended (`_end_session_alone`), and the
    finish says that its runs were not all found.

    REVIEW-030: what was signalled before the table was lost counts (F-03). A session that was started has a list of what
    its supervisor saw, empty when it saw nothing, so with none the finish says so (F-05). A pass may come here twice for
    one session, and the first time removes the list: what that one could not read stays on the finish.
    """
    if not body.get("supervising"):
        return False
    child = body.get("child_session_id")
    delivered = _end_supervisors_group(body.get("pgid"), body.get(PGID_STARTED_FIELD), child)
    if not child:
        return delivered
    pid, started = body.get(SESSION_PGID_FIELD), body.get(SESSION_STARTED_FIELD)
    before = OWN.noted(child)
    own = OWN.Watch(child, S.own_processes_path(log_dir, child) if log_dir else None)
    unread = before.get(OWN.ERROR_FIELD) if before else own.unread
    if own.absent and isinstance(pid, int) and not before:
        unread = f"{own.path}: the supervisor left no list of what it saw"
    try:
        live = next((p for p in OWN.table() if p.pid == pid), None) if isinstance(pid, int) else None
        if live and (live.started == started if started else OWN.session_of(pid) == child):
            own.known[live.key] = live.name
            out = own.stop(S.REAP_GRACE_S)
            delivered = delivered or bool(out.signalled)
            said = OWN.note_end(child, lambda: out.left)
        else:
            if live:
                click.echo(f"STALE: process {pid} is alive but is not shown to be session {child}; not signalled",
                           err=True)
            said = OWN.note_end(child, own.left)
        own.forget()
    except (OWN.TableUnread, OSError) as exc:
        click.echo(f"STALE: the processes of session {child} could not be read ({exc}); a run it started may go on",
                   err=True)
        OWN.note_error(child, exc)
        return _end_session_alone(pid, started, child) or delivered or bool(own.stopped.signalled)
    if unread:
        said.setdefault(OWN.ERROR_FIELD, unread)            # what only the list named is not among the rows
    if said.get(OWN.FIELD):
        click.echo(f"left running: session {child[:8]} is over and these runs of its go on: "
                   f"{OWN.line(said[OWN.FIELD])}")
    return delivered


@STEPS.timed()
def _commit_shared(project_dir: Path, cfg: dict) -> None:
    """Decision 5: commit the lines worktree sessions appended to a shared file in the primary.

    A spend ledger resolved to the primary checkout is ONE file across worktrees, appended
    under its own flock (`WT.locked`, the discipline the ledger's writer already uses). Its
    appended lines are committed here, under that same flock so no append lands half-staged,
    and only when the file is append-only against HEAD; an in-place edit is reported and left.
    """
    if D.current_branch(project_dir) != cfg["branch"]:
        return
    for rel in cfg["shared_paths"]:
        path = project_dir / rel
        if not path.is_file() or not D.is_tracked(project_dir, path):
            continue
        with WT.locked(path):
            head = WT.show(project_dir, "HEAD", rel)
            work = path.read_bytes()
            if head is None or work == head:
                continue
            if not work.startswith(head):
                click.echo(f"shared: {rel} NOT committed: not append-only against HEAD",
                           err=True)
                continue
            n = sum(1 for ln in work[len(head):].decode("utf-8", "replace").splitlines()
                    if ln.strip())
            out = D.commit_paths(project_dir, [rel],
                                 f"record: {rel} — {n} line(s) appended by worktree sessions, "
                                 f"committed by the standing dispatcher")
        if out["committed"]:
            click.echo(f"shared: {rel} {n} line(s) -> {out['commit']}")
        else:
            click.echo(f"shared: {rel} NOT committed ({out['reason']}): "
                       f"{out.get('stderr', '')}", err=True)


# ============================================================================== the launch

@STEPS.timed("launch")
def _launch_worktree(project_dir, config, driver, database, domain_config, session_id, cfg,
                     chosen) -> str | None:
    """Claim, record, start its supervisor, which launches the CLI into a worktree the CLI names. Returns at once: None
    for a launch, what `dispatch._unclaimed` says of a claim that was not made, or `NOTHING_LAUNCHED` for a launch that
    failed after its claim. That last one keeps the usage limit's trial as a void one does: due again one interval
    after its claim, so a launch that always fails is not tried on every pass (AD-038-R56)."""
    rel, tid = chosen["source_file"], chosen["task_id"]
    stem = Path(rel).stem
    log_dir = D.config_path(project_dir, cfg["log_dir"])
    log_dir.mkdir(parents=True, exist_ok=True)
    log_rel = D.config_rel(project_dir, log_dir / f"{stem}.log")

    claimed = S._claim(project_dir, driver, database, domain_config, session_id, chosen, cfg)
    if not claimed["ok"]:
        return S._unclaimed(project_dir, config, session_id, cfg, chosen, claimed)
    child_session_id = str(uuid.uuid4())
    try:
        _start_claimed(project_dir, config, driver, database, domain_config, session_id, cfg,
                       chosen, claimed, child_session_id, log_dir, log_rel)
    except Exception as exc:                                        # noqa: BLE001
        # A claim with no lease record reads as an in-place claim, which holds every gate in
        # the primary checkout shut until someone intervenes. Any failure after the claim is
        # therefore finished as one: blocked, recorded, notified, never swallowed.
        error = f"{type(exc).__name__}: {exc}"
        click.echo(f"launch failed for {tid[:8]} after its claim: {error}", err=True)
        _finish_unmerged(project_dir, config, driver, database, domain_config, session_id,
                         cfg, {"task_id": tid, "source_file": rel,
                               "child_session_id": child_session_id, "exit_code": None,
                               "wall_clock_s": 0, "result_present": False,
                               "result_path": S.finish_result_rel(stem),
                               "graph_state_observed": "in_progress", "log_path": log_rel,
                               "mode": "worktree", "worktree": None, "branch": None,
                               "error": error},
                         chosen.get("name") or stem, "launch_failed")
        return S.NOTHING_LAUNCHED


def _start_claimed(project_dir, config, driver, database, domain_config, session_id, cfg,
                   chosen, claimed, child_session_id, log_dir, log_rel) -> None:
    """Everything after a successful claim: record, start the supervisor (the CLI cuts and names the worktree)."""
    rel, tid = chosen["source_file"], chosen["task_id"]
    stem = Path(rel).stem
    # AD-035 R2 and R7: refreshed (cached for the day) before the run; the supervisor launches
    # with THIS spec, carried in the lease, so a lock bump while it starts changes nothing.
    refresh_note = S.models.ensure_fresh("dispatch")
    spec = S._session_spec(project_dir, rel)
    # SEL-040 (AD-034-R21): an interrupted task the dispatcher redrove reopens its kept worktree.
    plan = resume_for(project_dir, tid, rel)
    hook_limit = S._stop_hook_limit(project_dir, cfg, rel)
    S._emit_hook_limit(project_dir, session_id, tid, hook_limit)
    # SEL-246: the context manager is called once per launch, here; the supervisor reads its answer from the lease.
    from seldon.core import recall as RC
    context = S._context_for_launch(project_dir, config, cfg, rel, child_session_id)
    cmd = S._launch_cmd(cfg, resume_prompt(worktree_prompt(rel, project_dir, tid, context=context), plan), spec,
                        worktree=plan["name"] if plan else True,
                        settings=S._session_settings(project_dir, cfg, hook_limit,
                                                     reader_command=RC.reader_argv(context)))
    conc = chosen["concurrency"]
    # DISP-004R (AD-034-R12): the other repositories the Repo line says to push, with their HEADs before the session.
    push_repos = D.cross_repo_launch(project_dir, cfg, (project_dir / rel).read_text(encoding="utf-8",
                                                                                     errors="surrogateescape"))
    # SEL-283 (AD-034-R68): this launch's own temporary folder; the sweep removes it with the launch's worktree.
    scratch = D.make_scratch(stem, child_session_id)
    S._emit(project_dir, session_id, D.EVENT_LAUNCHED,
            {"task_id": tid, "source_file": rel, "child_session_id": child_session_id,
             "claimed_by": claimed["claimed_by"], "transitions": claimed["transitions"],
             "criteria": chosen["criteria"], "framework_layer": chosen["framework_layer"],
             "network_allowlist": chosen["criteria"]["c5"]["network_allowlist"],
             "log_path": log_rel, "command": " ".join(shlex.quote(p) for p in cmd),
             "permission_mode": cfg["permission_mode"], "launched_at": S._now(),
             "mode": "worktree", "worktree": None, "branch": None, "worktree_named_by": "cli", "stem": stem,
             # SEL-246: the context manager's call: its command (or `unset`), exit and the source ids it printed.
             "context": RC.context_event_fields(context),
             "touches": {"resources": conc["resources"], "paths": conc["paths"]}, **({"push_repos": push_repos} if push_repos else {}),
             **({"lane": True} if chosen.get("lane") else {}),
             **resume_fields(project_dir, tid, plan), **scratch,
             **S._model_fields(spec, refresh_note), **S.LOADS.launch_fields(cfg), **S._release_fields()})
    # Committed and pushed BEFORE the CLI cuts the worktree, so the task's branch starts from a
    # main that already carries its own claim.
    S._record_and_push(project_dir, config, cfg)
    base = WT.rev(project_dir, "HEAD")
    # `worktree`, `branch` and `linked` are filled by the supervisor at the session's `init` (`name_worktree`).
    extra = {"worktree_task": tid, "stem": stem, "source_file": rel, "worktree": None,
             "branch": None, "base": plan["base"] if plan else base, "child_session_id": child_session_id,
             "linked": [], "model_spec": spec, "push_repos": push_repos, "resume": plan, "context": context,
             "scratch": scratch["scratch"], **({"lane": True} if chosen.get("lane") else {})}
    lease_path = D.worktree_lease_path(project_dir, cfg, stem)
    lease_path.parent.mkdir(parents=True, exist_ok=True)
    # SEL-114 (AD-037-R26): the release this pass runs, named in the lease and on the supervisor's environment.
    from seldon import release as REL
    pkg_root = Path(seldon.__file__).resolve().parent.parent
    running = REL.running(pkg_root)
    if running:
        extra["release"] = running["sha"]
    # SEL-127 (REVIEW-011 F-01): `-P`, because `-m` puts the cwd (the project) first on `sys.path`, ahead of the
    # PYTHONPATH `supervisor_env` leads with the release root; in seldon's own project the cwd is the live checkout.
    argv = [sys.executable, "-P", "-m", "seldon", "dispatch", "supervise", tid,
            "--extra", json.dumps(extra)]
    env = {**supervisor_env(pkg_root, os.environ), OWN.SUPERVISOR_VAR: child_session_id}
    with (log_dir / f"{stem}.supervisor.log").open("a", encoding="utf-8") as fh:
        proc = subprocess.Popen(argv, cwd=project_dir, stdin=subprocess.DEVNULL, stdout=fh,
                                stderr=subprocess.STDOUT, env=env, start_new_session=True)
    # The lease record names the supervisor BEFORE this pass releases the pass lease, so the
    # next pass sees a live holder and never a gap. Written in place (same inode), because the
    # supervisor's flock is on this file's inode.
    now = S._now()
    with lease_path.open("a+", encoding="utf-8") as fh:
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps({"holder": D.holder_id(proc.pid), "pid": proc.pid,
                             "acquired_at": now, "heartbeat_at": now, "task": tid, **extra},
                            indent=1) + "\n")
    click.echo(f"launching {tid[:8]} {rel} in a worktree the CLI names -> {log_rel} "
               f"(supervisor pid {proc.pid})")
    click.echo(f"  order: {chosen.get(D.ORDER_KEY)}")
    # SQ-010 ADDENDUM 02 D3.4: the pass measures free space again before each further launch, and that reading
    # must include this launch's checkout. The CLI cuts the tree after the supervisor starts it, so the pass waits
    # until the supervisor has recorded the CLI's worktree in the lease (at `init`), the supervisor has exited, or
    # `INIT_WAIT_S` has passed.
    deadline = time.monotonic() + S.INIT_WAIT_S
    with STEPS.step("worktree_wait"):
        while proc.poll() is None and time.monotonic() < deadline and not D.read_lease(lease_path).get("worktree"):
            time.sleep(S.INIT_POLL_S)


def supervisor_env(pkg_root, environ) -> dict:
    """The supervisor's environment. It runs THIS pass's code: the package root goes first on its path, so an
    editable install that points at another checkout cannot substitute different code mid-run.

    SEL-114 (AD-037-R26): the root fixes the PATH, not the files under it. When this pass runs a release (an
    immutable clone at one commit, `seldon.release`), the root is that release and the supervisor is told so
    (`SELDON_RELEASE`, `SELDON_RELEASE_PINNED`): a merge into seldon's checkout during the session cannot reach it, as
    it reached factory's OODA-200 and FAC-189 supervisors on 2026-12-02. When it runs the live checkout (before the
    first promotion, or `SELDON_RELEASE=live`), the supervisor runs it as before and inherits no release name."""
    from seldon import release as REL
    pkg_root = str(pkg_root)
    env = {k: v for k, v in environ.items() if k not in (REL.RELEASE_ENV, REL.PINNED_ENV, REL.ASSERT_ENV,
                                                             OWN.SUPERVISOR_VAR)}
    env["PYTHONPATH"] = os.pathsep.join(
        [pkg_root] + [p for p in environ.get("PYTHONPATH", "").split(os.pathsep) if p and p != pkg_root])
    running = REL.running(pkg_root)
    if running:
        env[REL.RELEASE_ENV] = running["sha"]
        env[REL.PINNED_ENV] = "1"
    return env


# ========================================================================= the supervisor

@S.dispatch_group.command("supervise", hidden=True)
@click.argument("task_id")
@click.option("--extra", "extra_json", required=True,
              help="the per-worktree lease's fields, as JSON, from the launching pass")
def dispatch_supervise(task_id, extra_json):
    """Run one worktree task to its end and merge it on green. Started by a pass; not for
    operators. Holds the worktree's lease for its whole life (SEL-004 decision 2)."""
    project_dir, config, driver, database, domain_config, session_id = S._open_project()
    try:
        cfg = D.load_dispatch_config(project_dir, config)
        extra = {k: v for k, v in json.loads(extra_json).items() if k in LEASE_EXTRA_KEYS}
        if extra.get("worktree_task") != task_id:
            raise click.ClickException(f"--extra names task {extra.get('worktree_task')!r}, "
                                       f"not {task_id!r}")
        lease_path = D.worktree_lease_path(project_dir, cfg, extra["stem"])
        try:
            lease = D.Lease(lease_path, extra=extra, kind=D.LOCK_WORKTREE_LEASE,
                            journal=D.lock_journal_path(project_dir, cfg)).__enter__()
        except D.LeaseHeld as held:
            # Two supervisors for one worktree is the defect the lease exists for.
            raise click.ClickException(f"worktree lease held by {held.body.get('holder')}")
        # SEL-314: the supervisor's steps, its session one of them, on the worktree lease's rows in the lock journal.
        steps = STEPS.open_recording(lease.step, "supervisor")
        try:
            lease.heartbeat(task=task_id)
            # From here the flock is the liveness test (`D.worktree_holder_alive`), and the
            # process group is what a pass terminates if this supervisor dies under its session.
            lease.write({**D.read_lease(lease_path), **_supervising()})
            removals: list = []
            _supervise(project_dir, config, driver, database, domain_config, session_id, cfg,
                       task_id, extra, removals=removals)
        finally:
            STEPS.close_recording(steps)
            lease.__exit__(None, None, None)
        # SEL-314: what follows runs with every lease given back, so its rows come after the lease's `released` row.
        steps = STEPS.open_recording(lease.step, "after_release")
        try:
            # SEL-296: no pass waits for a supervisor, so its finish asks launchd for the next one itself.
            from seldon.commands import dispatch_next_pass as NEXT
            NEXT.request(project_dir, cfg)
            # SEL-313 (AD-034-R76): last, with the pass lease, the worktree's lease and the slot all given back.
            remove_after_release(project_dir, config, session_id, removals)
        finally:
            STEPS.close_recording(steps)
    finally:
        driver.close()


@contextmanager
def _pass_lease(project_dir: Path, cfg: dict, timeout_s: float | None = None):
    # SEL-094 Part B: the merge lock's wait and hold go to the lock journal (`D.LOCK_MERGE`).
    with STEPS.step("merge_lock_wait"):
        lease = D.acquire_waiting(D.config_path(project_dir, cfg["lease_file"]),
                                  timeout_s or cfg["merge_lock_timeout_s"],
                                  kind=D.LOCK_MERGE, journal=D.lock_journal_path(project_dir, cfg))
    try:
        yield lease
    finally:
        lease.__exit__(None, None, None)


def _supervise(project_dir, config, driver, database, domain_config, session_id, cfg,
               task_id, extra, removals: list | None = None) -> None:
    stem, rel = extra["stem"], extra["source_file"]
    log_path = D.config_path(project_dir, cfg["log_dir"]) / f"{stem}.log"
    headers = D.parse_headers((project_dir / rel).read_text(encoding="utf-8",
                                                            errors="surrogateescape"))
    allow = D.parse_network(headers[D.HEADER_NETWORK])["hosts"]
    spec = extra["model_spec"]
    plan = extra.get("resume")
    # SEL-095: the same Stop-hook limit `_start_claimed` recorded (recomputed; a raise was recorded there).
    # SEL-246: the context manager's answer `_start_claimed` recorded, from the lease (never a second call).
    from seldon.core import recall as RC
    context = extra.get("context")
    cmd = S._launch_cmd(cfg, resume_prompt(worktree_prompt(rel, project_dir, task_id, context=context), plan), spec,
                        worktree=plan["name"] if plan else True,
                        settings=S._session_settings(project_dir, cfg, S._stop_hook_limit(project_dir, cfg, rel),
                                                     reader_command=RC.reader_argv(context)))
    started = time.monotonic()
    offset = S._log_offset(log_path)
    lease_path = D.worktree_lease_path(project_dir, cfg, stem)

    def named(init: dict) -> None:
        # The lease says which worktree it guards once the CLI has named it (`_reap_stale`, `_classify` read it).
        name_worktree(project_dir, session_id, extra, init, cfg["worktree_links"], emit=False)
        _lease_update(lease_path, {k: extra[k] for k in ("worktree", "branch", "base", "linked")})

    def spawned(proc) -> None:
        # SEL-068: an inspected session runs in its own process group (so a reap ends its children), not in this
        # supervisor's; the lease records it so a pass that finds this supervisor dead can still end the session.
        # REVIEW-029 F-03: the pid first, since reading its start runs `ps`; alone it is judged by its environment.
        _lease_update(lease_path, {SESSION_PGID_FIELD: proc.pid})
        _lease_update(lease_path, {SESSION_STARTED_FIELD: _process_started(proc.pid)})
    # SEL-237 (AD-038 ADDENDUM 28): when the pass that launched this claimed the usage-limit hold's trial, the first
    # launch it made is the trial; its supervisor reads each tick whether a model has served it.
    S._bind_usage_limit_trial(project_dir, task_id, extra["child_session_id"])
    # Started in the PRIMARY checkout: the CLI cuts its worktree in the repository it starts in.
    code = S._run(cmd, project_dir, log_path, extra["child_session_id"], network_allowlist=allow,
                  extra_env={**S._worktree_env(project_dir, spec, cfg),
                             # SEL-054 (AD-038-R43): minted here, by the supervisor, never by the session.
                             **S._hive_env(project_dir, config, cfg, session_id, task_id, None,
                                           extra["child_session_id"]),
                             **S._scratch_env(extra)},
                  # SEL-068 (AD-037-R9): inspected as the serial pass's worktree launch is.
                  # SEL-072 (REVIEW-003 F-14): its first inspection is recorded, so status can say one ran.
                  inspector=S._trial_watch(
                      recorded_inspector(SUPERVISOR_INSPECTOR(project_dir, cfg, task_id), project_dir, task_id,
                                         extra["child_session_id"]),
                      project_dir, session_id, task_id, extra["child_session_id"], log_path, offset),
                  inspect_every_s=cfg["poll_interval_s"],
                  on_reap=lambda reap, pid, sig: ST.record_reap(project_dir, task_id, reap, pid, sig),
                  on_init=named, on_spawn=spawned,
                  # SEL-204 (AD-037-R36): the launch's reading, after its session exits and before the merge round.
                  on_exit=lambda: SUPERVISOR_EXIT_INSPECTOR(project_dir, cfg, task_id),
                  # SEL-254: the `.env` names this project passes to its sessions on purpose; the rest are withheld.
                  env_keep=cfg.get(D.SESSION_ENV_KEEP_KEY, ()), env_withhold=cfg.get(D.SESSION_ENV_WITHHOLD_KEY))
    # REVIEW-003 F-05: `_run` has waited for the session, so its pid is free for the kernel to reuse. The finish and
    # merge that follow can run for an hour; a pass that found this supervisor dead in that window would `killpg` a
    # stranger's group. Before this line the pid is the live or unreaped child, and cannot have been reused.
    _lease_update(lease_path, {}, drop=(SESSION_PGID_FIELD, SESSION_STARTED_FIELD))
    wall = round(time.monotonic() - started, 3)
    finish_session(project_dir, config, driver, database, domain_config, session_id, cfg, task_id, extra,
                   code, wall, log_path, offset, spec, removals=removals)


def _lease_update(lease_path: Path, fields: dict, drop: tuple = ()) -> None:
    """Merge `fields` into the worktree lease's body, and remove the keys in `drop`, rewritten in place: this
    process's flock is on the file's inode, so the file is never replaced."""
    with lease_path.open("r+", encoding="utf-8") as fh:
        body = {k: v for k, v in {**json.loads(fh.read() or "{}"), **fields}.items() if k not in drop}
        fh.seek(0)
        fh.truncate()
        fh.write(json.dumps(body, indent=1) + "\n")


def _merge_phased(project_dir: Path, cfg: dict, task_id: str, lease_cm):
    """`lease_cm`, marking the pass lease `merge` once it is held (AD-037-R17): the supervisor's freshly taken lease
    starts in `pass`, and a serial pass's comes back from a gate."""
    @contextmanager
    def phased():
        with lease_cm() as held:
            _mark(project_dir, cfg, D.PHASE_MERGE, task=task_id)
            yield held
    return phased


def _fold_context(project_dir, session_id, task_id: str, extra: dict) -> None:
    """SEL-246 (factory DN-029 task 4): the session has exited, so its push file is complete; fold it into one
    `recall_pushed` record, ahead of whatever the finish decides. A launch that placed no reader records nothing here
    (its `dispatch_launched.context` already says why)."""
    from seldon.core import recall as RC
    payload = RC.fold_pushes(extra.get("context"), task_id=task_id, child_session_id=extra.get("child_session_id"))
    if payload is not None:
        S._emit(project_dir, session_id, RC.EVENT_PUSHED, payload)


@STEPS.timed()
def finish_session(project_dir, config, driver, database, domain_config, session_id, cfg, task_id, extra,
                   code, wall, log_path, offset, spec, name=None, lease_cm=None,
                   removals: list | None = None) -> None:
    """A worktree session has exited: merge on green, or block and keep its worktree (AD-034-R5, R6).

    Shared by the parallel supervisor and, since FRICTION-002, the serial pass. `lease_cm` is a zero-argument
    context manager factory for the pass lease; the supervisor takes it (the default), while a serial pass already
    holds it and passes `contextlib.nullcontext`.

    SEL-043 (AD-037-R17): from here the round may write the primary checkout, so a pass lease this process holds is
    marked `merge` now and whenever the lease is taken; a gate marks `gate` for its run (`_gate_phase`).

    `removals` (SEL-313): see `sweep_after_merge`. The supervisor passes a list; a serial pass passes none, since the
    lease its finish would give back is the pass's own.
    """
    # SEL-054 (AD-038-R40): a lane task may finish while an exclusive task's holder keeps the pass lease for its whole
    # session, so it waits up to the lane's `merge_wait_s`, not a pass's `merge_lock_timeout_s`.
    wait = (cfg.get("coordination_lane") or {}).get("merge_wait_s") if extra.get("lane") else None
    lease_cm = _merge_phased(project_dir, cfg, task_id, lease_cm or (lambda: _pass_lease(project_dir, cfg, wait)))
    _mark(project_dir, cfg, D.PHASE_MERGE, task=task_id)
    pending = extra.pop(NAMED_PENDING, None)
    if pending is not None:
        S._emit(project_dir, session_id, EVENT_WORKTREE_NAMED, pending)
    _fold_context(project_dir, session_id, task_id, extra)
    if not extra.get("worktree"):
        # DISP-001R Part A: `_run` stopped watching before the CLI's `init`, or never watched (a supervisor started
        # by an older pass); the log still says which worktree the CLI made.
        init = cli_init(log_path, offset)
        if init is not None:
            name_worktree(project_dir, session_id, extra, init, cfg["worktree_links"])
    if not reached_model(log_path, offset):
        # SEL-237: a trial that ended before any record answers nothing about the limit: it is void.
        _void_usage_limit_trial(extra["child_session_id"])
        finish = {"task_id": task_id, "source_file": extra["source_file"],
                  "child_session_id": extra["child_session_id"], "exit_code": code, "wall_clock_s": wall,
                  "result_present": False, "result_path": S.finish_result_rel(extra['stem']),
                  "graph_state_observed": "in_progress", "log_path": D.config_rel(project_dir, log_path),
                  "mode": "worktree", "worktree": extra.get("worktree"), "branch": extra.get("branch"),
                  "base": extra.get("base"), "linked": extra.get("linked") or [],
                  "spend": _finish_spend(project_dir, task_id, extra, extra["source_file"], log_path)}
        try:
            with lease_cm():
                _finish_launch_failed(project_dir, config, driver, database, domain_config, session_id, cfg,
                                      finish, name or extra["stem"], launch_stderr_line(log_path, offset))
        except D.LeaseHeld as held:
            click.echo(f"could not take the pass lease in {cfg['merge_lock_timeout_s']}s (held by "
                       f"{held.body.get('holder')}); left for the next pass", err=True)
        return
    stem, rel, branch = extra["stem"], extra["source_file"], extra["branch"]
    receipt = S._model_receipt(log_path, offset, spec)
    result_rel = S.finish_result_rel(stem)
    committed = WT.show(project_dir, branch, result_rel) is not None
    classifier = S._classifier_reading(project_dir, extra["child_session_id"], log_path, offset)
    gate = S._gate_reading(project_dir, task_id, extra["child_session_id"], cfg.get(D.EVIDENCE_COMMANDS_KEY),
                           cwd=_check_tree(project_dir, extra.get("worktree")),
                           env_names=cfg.get(D.EVIDENCE_ENV_NAMES_KEY))
    db_failure = None
    try:
        graph_state = S._state_of(driver, database, task_id)
    except S.DATABASE_UNAVAILABLE as exc:
        # AD-038-R2/R6: the session's outcome cannot be read, which is the dispatcher's own condition, not the
        # session's. Recorded as `database_unavailable`, the reason the automatic redrive answers.
        graph_state = None
        db_failure = f"{type(exc).__name__}: {str(exc).splitlines()[0][:200] if str(exc) else ''}"
    finish = {"task_id": task_id, "source_file": rel,
              "child_session_id": extra["child_session_id"],
              "exit_code": code, "wall_clock_s": wall, "result_present": committed,
              "result_path": result_rel, "graph_state_observed": graph_state,
              "log_path": D.config_rel(project_dir, log_path), "mode": "worktree",
              "worktree": extra["worktree"], "branch": branch, "base": extra["base"],
              "linked": extra.get("linked") or [],
              "model_receipt": receipt, "classifier_blocks": classifier["blocks"], "stop_gate": gate,
              # SEL-158 (factory F-079 item 1): estimate, actual and ratio on every finish, passed or not.
              "spend": _finish_spend(project_dir, task_id, extra, rel, log_path)}
    # DISP-004R: written only for a task whose Repo line names other repositories, so every other record is unchanged.
    if extra.get("push_repos"):
        finish["push_repos"] = extra["push_repos"]
    click.echo(f"session exit={code} result_committed={committed} graph={graph_state} "
               f"model={receipt['served']} (requested {receipt['requested']}) "
               f"classifier_blocks={classifier['blocks']}")
    # DISP-002 (AD-034 ADDENDUM 02): the breaker does not veto green work. A trip whose session exited 0 with its
    # RESULT committed and its Stop gate passed goes on to the merge, carrying the denials; only an unpassed one stops.
    green = is_green(code, committed, gate)
    if classifier["breaker"] and green:
        finish["breaker"] = breaker_record(classifier["blocks"], classifier["reasons"])
    # SEL-205 (AD-041-R1, R8): which outcome this finish records is `finish_rule.classify_finish`, a rule over the
    # facts read above; the stops and the interruption reading are read only when the cascade reaches them, as before.
    # The cascade's order and each outcome's grounds (SEL-034, SEL-040, SEL-042, SEL-065, SEL-155, AD-035-R6) are in
    # that module.
    child = extra["child_session_id"]
    decision = FR.classify_finish(
        {"exit_code": code, "committed": committed, "gate": gate, "green": green, "breaker": classifier["breaker"],
         "database_failed": bool(db_failure), "graph_state": graph_state,
         "terminal_states": S.QS.TERMINAL_TASK_STATES, "receipt_ok": receipt["ok"],
         "max_resumes": INT.MAX_RESUMES},
        hard_stops=lambda: launch_hard_stops(project_dir, task_id, child),
        andon=lambda: launch_andon_stops(project_dir, task_id, child),
        usage_limit=lambda: UL.classify(_segment(log_path, offset), exit_code=code, result_committed=committed,
                                        served=receipt.get("served")),
        limit_after_work=lambda: UL.classify_after_work(_segment(log_path, offset), exit_code=code,
                                                        result_committed=committed, served=receipt.get("served")),
        interruption=lambda: _interruption_fact(project_dir, cfg, task_id, child, log_path, offset, code,
                                                committed, gate))
    # SEL-252 (AD-038 ADDENDUM 29): an `interrupted` finish the limit cut off after work carries the refused limit too.
    refused = decision["record"].get("usage_limit")
    if refused is None:
        # SEL-237 (AD-038 ADDENDUM 28): a trial the session's inspector did not see served (it ended within one poll)
        # is read once more here; one that ended neither served nor refused is void. A refused trial is answered by
        # `_remember_usage_limit` below, which rewrites the record with its reading.
        if S._observe_usage_limit_trial(project_dir, session_id, task_id, child, log_path, offset) is None:
            _void_usage_limit_trial(child)
    if classifier["breaker"] and not green and decision["outcome"] not in (FR.INTERRUPTED, FR.INTERRUPTED_THRICE):
        # SEL-165: the classifier's `line` stop is recorded once the rule has read the transport first, and not for a
        # session the network cut off. Recorded before it, the stop excluded the session from `interruption.classify`
        # (a stopped session is never interrupted), so a cut-off session could not be resumed.
        S._classifier_stop(project_dir, session_id, task_id, classifier)
    if decision["outcome"] == FR.DATABASE_UNAVAILABLE:
        with lease_cm():
            _finish_unreadable(project_dir, config, driver, database, domain_config, session_id, cfg,
                               {**finish, "failure": "database_unavailable", "database_error": db_failure},
                               name or stem)
        return
    name = name or _task_name(driver, database, task_id) or stem
    try:
        if decision["outcome"] == FR.MERGE:
            _merge(project_dir, config, driver, database, domain_config, session_id, cfg,
                   finish, name, extra, lease_cm=lease_cm, removals=removals)
            return
        if refused is not None:
            # SEL-155 (AD-038-R54): the refusal is recorded for every dispatcher on this machine, which holds its
            # launches until the reset; the task itself is redriven at that reset (R53). SEL-252: so is the refusal
            # that cut off a session after work, whose finish is `interrupted`.
            _remember_usage_limit(project_dir, task_id, extra, refused, finish)
        with lease_cm():
            _finish_unmerged(project_dir, config, driver, database, domain_config, session_id, cfg,
                             {**finish, **decision["record"]}, name, decision["outcome"])
    except D.LeaseHeld as held:
        # Nothing is recorded without the pass lease. The worktree lease is released by the
        # caller with no finish, which the next pass reads as `released_unfinished`.
        click.echo(f"could not take the pass lease in {cfg['merge_lock_timeout_s']}s (held by "
                   f"{held.body.get('holder')}); left for the next pass", err=True)


def _void_usage_limit_trial(child_session_id: str) -> None:
    """SEL-237: this session, if it was the hold's bound trial, answered nothing (`usage_limit.void_trial`). Said, never
    raised: the finish must still be written."""
    try:
        if UL.void_trial(child_session_id=child_session_id):
            click.echo(f"usage limit: the trial session {child_session_id[:8]} ended neither served nor refused; void "
                       f"(the next trial is one interval after its claim)")
    except (UL.UsageLimitError, OSError) as exc:
        click.echo(f"usage limit: the trial could not be settled ({type(exc).__name__}: {exc})", err=True)


def _remember_usage_limit(project_dir: Path, task_id: str, extra: dict, limit: dict, finish: dict) -> None:
    """SEL-155 (AD-038-R54): record the refused limit where every dispatcher on this machine reads it
    (`usage_limit.record_path`). A record that cannot be written is said on stderr and on the finish
    (`usage_limit_record_error`), never raised: the finish must still be written, and the task is still redriven at
    its own reset; only the other dispatchers' hold is lost."""
    source = {"project": str(Path(project_dir).resolve()), "task_id": task_id,
              "source_file": extra.get("source_file"), "child_session_id": extra.get("child_session_id"),
              "log_path": finish.get("log_path")}
    try:
        UL.remember(limit, source)
    except (UL.UsageLimitError, OSError) as exc:
        finish["usage_limit_record_error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"usage limit: the machine's record was NOT written ({finish['usage_limit_record_error']}); "
                   f"other dispatchers will not hold their launches until {limit.get('resets_at')}", err=True)


#: SEL-042 (AD-034-R25): the outcome of a session the dispatcher hard-stopped. Never merged, never completed.
#: Named in the finish rule since SEL-205.
HARD_STOPPED = FR.HARD_STOPPED
#: SEL-042 (AD-034-R26): the merge reason of a branch with no recorded evidence that a gate passed for its tip.
UNGATED = "ungated"


def _finish_spend(project_dir: Path, task_id: str, extra: dict, source_file: str, log_path) -> dict:
    """`stations.finish_spend` for this launch (SEL-158): its `dispatch_launched` is read for the tokens an
    interrupted predecessor spent (`launch_prior_tokens`). A reading that fails is recorded as the error, never
    raised: the finish must still be written (CLAUDE.md section 15.7, failures are rows)."""
    from seldon.core import stations as QS
    from seldon.core.events import read_events
    try:
        launch = next((e for e in reversed(read_events(project_dir)) if e.get("event_type") == D.EVENT_LAUNCHED
                       and (e.get("payload") or {}).get("child_session_id") == extra.get("child_session_id")
                       and (e.get("payload") or {}).get("task_id") == task_id), None)
        return QS.finish_spend(project_dir, source_file, Path(log_path) if log_path else None,
                               (launch or {}).get("payload") or {})
    except Exception as exc:                                        # noqa: BLE001 - recorded on the finish
        return {"error": f"{type(exc).__name__}: {str(exc)[:300]}"}


def launch_hard_stops(project_dir: Path, task_id: str, child_session_id: str) -> list:
    """The `session_stop` records of kind `hard` written for `task_id` since this launch (AD-037-R6's dispatcher
    stops: spend and disk ceilings, a terminal task), oldest first. Read from the store the stations write to; a stop
    of an earlier launch of the same task is not this session's."""
    from seldon.core import stations as QS
    from seldon.core.events import read_events

    events = read_events(project_dir)
    launch = next((e for e in reversed(events) if e.get("event_type") == D.EVENT_LAUNCHED
                   and (e.get("payload") or {}).get("child_session_id") == child_session_id), None)
    since = str((launch or {}).get("timestamp") or "")
    return [{"event_id": e.get("event_id"), "timestamp": e.get("timestamp"), **(e.get("payload") or {})}
            for e in events if e.get("event_type") == QS.EVENT_SESSION_STOP
            and (e.get("payload") or {}).get("task_id") == task_id
            and (e.get("payload") or {}).get("kind") == "hard" and str(e.get("timestamp") or "") >= since]


#: SEL-065 (AD-037-R25): the outcome of a session whose launch carries an andon (`seldon dispatch stop`). Never merged.
SESSION_STOPPED = FR.SESSION_STOPPED


def launch_andon_stops(project_dir: Path, task_id: str, child_session_id: str) -> list:
    """The andon stops (`session_stop` of kind `andon`, written by `seldon dispatch stop`) for `task_id` since this
    launch, oldest first, read from the primary's event store, where `seldon dispatch stop` writes them since SEL-065
    (AD-037-R25), from a worktree too.

    SEL-072 (REVIEW-003 F-11, AD-037-R25 as amended by AD-037 ADDENDUM 09): the branch's committed store is no longer
    read. It was kept (SEL-070, a KLUDGE dated 2026-11-29) only for a stop written by a `seldon` older than SEL-065,
    which wrote to the worktree's store (AP-08's did); on 2026-11-29 no launch on record in seldon, factory, squiddy,
    hazbrief-mcp, aacps-ai-policy or ai-readiness-kg predated SEL-065's merge and was still unfinished, and the
    branch's store is written by the session itself, a second trust root. Station stops (`line`, from the milestone
    and first-article stations) are not read here: their failing checks already fail the Stop gate, and a kept branch
    blocked `stop_gate_unpassed` keeps its regate path."""
    from seldon.core import stations as QS
    from seldon.core.events import read_events

    events = read_events(project_dir)
    launch = next((e for e in reversed(events) if e.get("event_type") == D.EVENT_LAUNCHED
                   and (e.get("payload") or {}).get("child_session_id") == child_session_id), None)
    since = str((launch or {}).get("timestamp") or "")
    out, seen = [], set()
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") != QS.EVENT_SESSION_STOP or p.get("task_id") != task_id or p.get("kind") != "andon" \
                or str(e.get("timestamp") or "") < since or e.get("event_id") in seen:
            continue
        seen.add(e.get("event_id"))
        out.append({"event_id": e.get("event_id"), "timestamp": e.get("timestamp"), **p})
    return sorted(out, key=lambda s: str(s.get("timestamp") or ""))


#: SEL-072 (REVIEW-003 F-01): programs that run a string as a shell list when given `-c`.
_SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
#: `python`, `python3`, `python3.12` and the like: an interpreter whose `-m <module>` is the program that runs.
_PYTHON_RE = re.compile(r"python(?:\d+(?:\.\d+)*)?$")
#: SEL-107 (REVIEW-009 F-03): `env` is read through only a closed set: `-i`, `-u NAME` (two words), `--`, and
#: `NAME=VALUE` assignments (`_env_name_read_through`). Every other option (`-C`/`--chdir` runs elsewhere, `-S` splits a
#: string, BSD `-P` searches another path, `--unset`, `-0`, `-`), and any clustered short option (`-iu`, `-iC/tmp`), is
#: read as `env` itself, which is never an evidence command. SEL-076 read every dash word through, so `env --unset
#: pytest echo hi` (which runs `echo`) read as `pytest echo hi`. SEL-128: `-u NAME` reads through only for a name the
#: allow-list holds, as an assignment does. `env -u PYTHONPATH` removes the tree `stations.tree_path` put first, so a
#: test's subprocess or a git hook imports the installed seldon, not the tree's: which code runs changes.
_ENV_READ_FLAGS = ("-i",)
_ENV_READ_VALUE = ("-u",)
#: SEL-128 (REVIEW-011 F-04): which variables an `env` assignment, or the file a `dotenv run` loads, may set is an
#: allow-list, the project's `dispatch.evidence_env_names` (`D.load_evidence_env_names`; default
#: `D.DEFAULT_EVIDENCE_ENV_NAMES`, the Neo4j connection names). SEL-107 refused names by a deny-list of prefixes
#: (`PYTEST_`, `PYTHON`, `LD_`, `DYLD_`, `PATH`), which missed `BASH_ENV` (bash runs that file before a `-c` string)
#: and `HOME` (Python imports `usercustomize` from the user site under it); those names now refuse at load
#: (`D.EVIDENCE_ENV_REFUSED_*`), so no allowed name can be one.
#: The one assignment read through by value: `PYTHONPATH=.` names the check's own tree (a check runs in its tree, so
#: `.` is the directory `stations.tree_path` already puts first). seldon's task files write it in every check.
_ENV_TREE_ASSIGNMENTS = (("PYTHONPATH", "."),)
#: python-dotenv's CLI group options (`dotenv/cli.py`, python-dotenv 1.2.1): `-f/--file` names the file `run` loads;
#: `-q/--quote` and `-e/--export` take a value and change only `set` and `list`. Any other option reads as `dotenv`.
_DOTENV_FILE_OPTIONS = ("-f", "--file")
_DOTENV_VALUE_OPTIONS = ("-q", "--quote", "-e", "--export")
#: python-dotenv's file when `-f` is absent: `.env` in the working directory (`cli.enumerate_env`).
_DOTENV_DEFAULT_FILE = ".env"
#: SEL-076 (REVIEW-004 F-01): options that make any program print and exit 0 without doing its work (click's and
#: argparse's help, the usual version flags). Never evidence, whatever the template.
_NEVER_ANY = ("--help", "-h", "--version", "-V")
#: SEL-076 (REVIEW-004 F-01), SEL-107 (REVIEW-009 F-02): pytest's options that run no test, in every spelling its
#: option declarations accept (pytest 9.0.2: `_pytest/helpconfig.py`; `main.py`, where `--collectonly`,
#: `--collect-only` and `--co` are one option; `fixtures.py`; `mark/__init__.py`; `cacheprovider.py`; `setuponly.py`
#: and `setupplan.py`, which declare `--setuponly` and `--setupplan` beside the hyphenated forms): help and version,
#: collection only, the fixture, marker and cache listings, the setup plan, and `--pyargs` (tests of an installed
#: package, not the tree). pytest's parser sets `allow_abbrev=False` (`config/argparsing.py`), so these exact
#: spellings are the whole set; `tests/test_sel107_part_a.py` reads the declarations and fails on an alias missed.
_PYTEST_NEVER = ("--version", "-V", "--help", "-h", "--collectonly", "--co", "--collect-only", "--fixtures",
                 "--funcargs", "--fixtures-per-test", "--markers", "--cache-show", "--setupplan", "--setup-plan",
                 "--setuponly", "--setup-only", "--pyargs")
#: SEL-107 (REVIEW-009 F-02): pytest's options naming the ini file it loads in place of the tree's (`-c FILE`,
#: `--config-file FILE`, `main.py`; `--inifile` is no pytest 9 spelling and is refused in case another version takes
#: it). That file's `addopts = --co` runs no test and this reading cannot see it, so a check naming one is no evidence.
_PYTEST_CONFIG_FILE = ("-c", "--config-file", "--inifile")
#: pytest's short options that take a value (`-k EXPRESSION`, `-m MARKEXPR`, `-r chars`, `-W`, `-c FILE`, `-p name`,
#: `-o OVERRIDE_INI`, xdist's `-n`). In a cluster such as `-qk x`, the rest of the word or the next word is the value.
_PYTEST_VALUE_SHORTS = "kmrWcpon"
#: SEL-076: an `-o`/`--override-ini` value that names pytest's `addopts` adds arguments this reading cannot see.
_PYTEST_ADDOPTS_INI = "addopts"
#: SEL-107 (REVIEW-009 F-04): options of a template's command that let the check choose what the command measures.
#: `seldon gate run --base HEAD` measures the change set from HEAD to HEAD, which is empty, so its plan is
#: `declared_none` and passes at once (`gate_plan.plan`). SEL-128 (REVIEW-011 F-05): `--task <stem>` picks the task
#: text the plan reads (`gate._context`), so a session whose own task asks for the full tier could name another
#: task's and run a scoped plan. Keyed by words a template holds in order; refused under any template that holds them.
_TEMPLATE_NEVER = {("seldon", "gate", "run"): ("--base", "--task")}


def _check_tree(project_dir: Path, worktree: str | None) -> Path | None:
    """SEL-107 (REVIEW-009 F-03): the tree a session's Stop gate checks ran in (its worktree, `stations.stop_gate`'s
    `cwd`), where `evidential_check` reads a `dotenv run`'s file; None when the launch names none or it is gone, and a
    dotenv check is then no evidence."""
    if not worktree:
        return None
    tree = Path(project_dir) / worktree
    return tree if tree.is_dir() else None


def _has_directory(word: str) -> bool:
    """A program word naming a file by path (`/tmp/evil/pytest`, `./pytest`, `bin/sh`): the runner executes that file,
    not the program a template names."""
    return bool(os.path.dirname(word))


def _launcher_name_allowed(name: str, env_names: tuple) -> bool:
    """SEL-128: a variable a launcher may set and the check still count: one `env_names` (the project's
    `dispatch.evidence_env_names`) holds. The refused set is checked again here, so a caller that passes names not
    read by `D.load_evidence_env_names` still cannot allow one."""
    return name in env_names and not D.evidence_env_name_refused(name)


def _env_name_read_through(word: str, env_names: tuple) -> bool:
    """An `env` `NAME=VALUE` word the reading may pass over: `PYTHONPATH=.`, or a name the allow-list holds."""
    name, _, value = word.partition("=")
    if not name:
        return False
    return (name, value) in _ENV_TREE_ASSIGNMENTS or _launcher_name_allowed(name, env_names)


def _dotenv_file_clean(file: str | None, cwd: Path | None, env_names: tuple) -> bool:
    """SEL-107 (REVIEW-009 F-03), SEL-128: whether the file `dotenv run` loads was read here and sets only variables
    the allow-list holds (`_launcher_name_allowed`). It is resolved against the check's working directory; with none
    known, or a file not there or not readable, the answer is no, and the reading is `dotenv` itself. Parsed by
    python-dotenv's own `dotenv_values`, the parser `dotenv run` uses, so `export HOME=/x` is seen as it would be
    loaded."""
    if cwd is None:
        return False
    path = Path(cwd) / (file or _DOTENV_DEFAULT_FILE)
    if not path.is_file():
        return False
    try:
        from dotenv import dotenv_values
        keys = list(dotenv_values(path).keys())
    except (ImportError, OSError, UnicodeDecodeError, ValueError):
        return False
    return all(_launcher_name_allowed(k, env_names) for k in keys)


def _env_reading(rest: list, env_names: tuple) -> list:
    """The argv `env` runs, or `["env", *rest]` when a word falls outside the closed set (`_ENV_READ_*`)."""
    i, opts = 0, True
    while i < len(rest):
        word = rest[i]
        if opts and word in _ENV_READ_FLAGS:
            i += 1
        elif opts and word in _ENV_READ_VALUE and i + 1 < len(rest):
            if not _launcher_name_allowed(rest[i + 1], env_names):
                return ["env", *rest]
            i += 2
        elif opts and word == "--":
            i, opts = i + 1, False
        elif word.startswith("-"):
            return ["env", *rest]
        elif "=" in word:
            if not _env_name_read_through(word, env_names):
                return ["env", *rest]
            i, opts = i + 1, False      # env reads no option after the first assignment
        else:
            break
    return rest[i:] if i < len(rest) else ["env", *rest]


def _dotenv_reading(rest: list, cwd: Path | None, env_names: tuple) -> list:
    """The argv `dotenv [options] run [--override|--no-override] [--]` runs, or `["dotenv", *rest]`."""
    i, file = 0, None
    while i < len(rest) and rest[i].startswith("-"):
        word = rest[i]
        if word in _DOTENV_FILE_OPTIONS and i + 1 < len(rest):
            file, i = rest[i + 1], i + 2
        elif word.startswith("--file="):
            file, i = word[len("--file="):], i + 1
        elif word.startswith("-f") and len(word) > 2 and not word.startswith("--"):
            file, i = word[2:], i + 1   # click's joined short value, `-f.env`
        elif word in _DOTENV_VALUE_OPTIONS and i + 1 < len(rest):
            i += 2
        else:
            return ["dotenv", *rest]
    if i >= len(rest) or rest[i] != "run" or not _dotenv_file_clean(file, cwd, env_names):
        return ["dotenv", *rest]
    i += 1
    while i < len(rest) and rest[i] in ("--override", "--no-override"):
        i += 1
    if i < len(rest) and rest[i] == "--":
        i += 1
    return rest[i:] if i < len(rest) else ["dotenv", *rest]


def _launch_reading(command: str, interpreter: str | None = None, cwd: Path | None = None,
                    env_names: tuple | None = None) -> list | None:
    """`executed_command`'s reading; see there."""
    env_names = D.DEFAULT_EVIDENCE_ENV_NAMES if env_names is None else tuple(env_names)
    from seldon.core.stations import check_argv
    try:
        argv = check_argv(command, interpreter)
    except ValueError:
        return None
    # SEL-107 (REVIEW-009 F-01): the interpreter `check_argv` runs a module command with, named by its path. It is the
    # one pathed program the reading follows; any other program word is kept as written, so a template (a bare name)
    # never matches a path the runner would execute instead.
    built = interpreter or sys.executable
    for _ in range(8):      # bounded: each step strips one launcher
        if not argv:
            return argv
        prog = argv[0]
        python = prog == built or (_PYTHON_RE.fullmatch(prog) is not None and not _has_directory(prog))
        if python and len(argv) > 2 and argv[1] == "-m":
            argv = [argv[2], *argv[3:]]
        elif prog == "env":
            argv = _env_reading(argv[1:], env_names)
            if argv[0] == "env":
                return argv
        elif prog == "dotenv":
            argv = _dotenv_reading(argv[1:], cwd, env_names)
            if argv[0] == "dotenv":
                return argv
        else:
            return list(argv)
    return list(argv)


def executed_command(command: str, interpreter: str | None = None, cwd: Path | None = None,
                     env_names: tuple | None = None) -> list | None:
    """SEL-072 (REVIEW-003 F-01): the program a check runs and its arguments, as `stations.check_argv` executes it: no
    shell, so `&&` and `||` are argv words. Launchers whose exit is their child's are read through: `env [-i] [-u V]
    [--] [NAME=VALUE...]`, `<python> -m <module>` (the module is the program, as `check_argv` maps `pytest` and
    `seldon`) and `python -m dotenv [-f FILE] run [--override|--no-override] [--]`. None when the command does not
    parse, which the runner records `unrunnable`.

    SEL-076 (REVIEW-004 F-01), SEL-107 (REVIEW-009 F-01, F-03): a launcher this reading cannot follow is returned as
    itself (`env`, `dotenv`): an `env` word outside its closed set (`_env_reading`), an assignment of a variable the
    allow-list does not hold (`env_names`, the project's `dispatch.evidence_env_names`, None its default; SEL-128),
    `dotenv` without `run`, or a dotenv file not read in `cwd` (the check's working directory) or found to set such a
    variable. A program named by a path is returned as written
    (only the interpreter `check_argv` itself builds is followed). No evidence command starts with a launcher or a path
    (`NO_EVIDENCE_PROGRAMS`), so each is no evidence: the fail-safe reading of a form not modelled."""
    return _launch_reading(command, interpreter, cwd, env_names)


def _shell_string(argv: list) -> str | None:
    """The string a `sh -c <string>` runs, else None. SEL-076 (REVIEW-004 F-01): only options may come before `-c`
    (`bash -o pipefail -c`, `-o` and `+o` taking a value): in `bash x.sh -c pytest` the shell runs the script `x.sh`
    with `-c` as its argument, so that is not a `-c` invocation."""
    if not argv or argv[0] not in _SHELLS:
        return None
    i = 1
    while i < len(argv):
        w = argv[i]
        if w == "-c":
            return argv[i + 1] if i + 1 < len(argv) else None
        if w in ("-o", "+o"):
            i += 2
        elif w.startswith(("-", "+")) and w not in ("-", "--"):
            i += 1
        else:
            return None     # an operand: a script, run with what follows as its arguments
    return None


def evidential_check(command: str, templates=None, cwd: Path | None = None, env_names: tuple | None = None) -> bool:
    """Whether a passing Stop gate check is merge evidence (AD-034-R26 as amended by ADDENDUMs 17, 18 and 19).

    SEL-076 (REVIEW-004 F-01): an allow-list. A check counts only when the argv its runner executes
    (`executed_command`; `cwd` is the tree the check ran in, where a `dotenv run`'s file is read, None when unknown)
    begins with one of the project's declared evidence command templates word for word (`dispatch.evidence_commands`,
    `templates` here as `load_evidence_commands` returns them; None is `DEFAULT_EVIDENCE_COMMANDS`), any variable a
    launcher sets is one the project allows (`env_names`, `dispatch.evidence_env_names` as `load_evidence_env_names`
    returns it; None is `DEFAULT_EVIDENCE_ENV_NAMES`; SEL-128), and its remaining arguments
    (`_arguments_run_the_tree`):

    * hold none of `_NEVER_ANY` (help, version), nor, under a template naming pytest, any of `_PYTEST_NEVER` (pytest's
      options that run no test), `_PYTEST_CONFIG_FILE` (an ini file read in place of the tree's, SEL-107) or an
      `-o addopts=` override, nor any option `_TEMPLATE_NEVER` names for the template (`seldon gate run --base`,
      SEL-107; `--task`, SEL-128);
    * name no path outside the tree (absolute, `~` or escaping by `..`): `pytest /elsewhere/tests` passes on a red
      tree.

    SEL-107 (REVIEW-009 F-01): the program word is matched as written, so `/tmp/evil/pytest` is not `pytest`.

    A `sh -c <string>` (options only before `-c`) is read as a shell list: it counts only when the string is an `&&`
    chain every command of which is an evidence command, and holds no expansion, redirection, grouping or glob
    (`$`, a backquote, `(`, `)`, `<`, `>`, `{`, `}`, `*`, `?`, `[`, `~`) and no assignment before a program. So
    `sh -c "cd .. && pytest"` is no evidence (`cd` is no evidence command). Every other form is no evidence: the merge
    then needs a gate record or runs the project's gate, the fail-safe direction (Saltzer and Schroeder 1975).

    SEL-062 to SEL-072 classified free text by a deny-list (constant programs, readers of the task's own RESULT, list
    operators); REVIEW-001 F-08, REVIEW-002 F-10, REVIEW-003 F-01 and REVIEW-004 F-01 each found a form it missed.
    `tests/test_sel076_part_a.py` runs every command this accepts through `stations.run_check` on a green tree and on
    a planted-red tree (DeMillo, Lipton and Sayward 1978): it must pass on the first and fail on the second."""
    if isinstance(templates, str):
        # The pre-SEL-076 call passed the task's path here; a string iterated as templates would match nothing.
        raise TypeError(f"evidential_check takes evidence command templates, not {templates!r}")
    templates = D.DEFAULT_EVIDENCE_COMMANDS if templates is None else templates
    argv = executed_command(command, cwd=cwd, env_names=env_names)
    if not argv:
        return False
    inner = _shell_string(argv)
    if inner is not None:
        return _shell_chain_evidential(inner, templates, cwd, env_names)
    return _argv_evidential(argv, templates)


def ungated_why(stop_gate: dict, templates) -> str:
    """SEL-232 Part B (AD-034-R67): the `why` of an `ungated` block, from the finish's Stop gate reading
    (`checks_run`, `checks_evidential`) and the project's evidence command templates.

    The text before this dated from SEL-042, when any check counted, and said "no Stop gate check ran" beside
    `checks_run: 3` (ai-readiness-kg AR-009, DIAG-009 condition 3); AR-006's RESULT and AR-009's task read the rule from
    it as "no `check:` line". The words now differ by what ran, so neither can be produced for the other finish: no
    check ran; checks ran and none begins with an evidence command; or evidence checks ran and the round did not take
    them (a deferred full gate, main red, an R42 re-merge, an unrecordable reading)."""
    cmds = D.evidence_commands_words(templates)
    run = int(stop_gate.get("checks_run") or 0)
    evidential = int(stop_gate.get("checks_evidential", run) or 0)
    tail = (f"no re-gate ran and no pass record is declared, and the project declares no `dispatch.gate_command` to "
            f"run. What clears it: a check that begins with an evidence command ({cmds}; "
            f"`dispatch.evidence_commands`), or `dispatch.gate_command` declared on main")
    if run == 0:
        return f"no Stop gate check ran, {tail}"
    if evidential == 0:
        return (f"the Stop gate ran {run} check(s) and none begins with an evidence command ({cmds}; "
                f"`dispatch.evidence_commands`), so none is merge evidence; {tail}")
    return (f"the Stop gate ran {run} check(s), {evidential} evidence check(s) among them, and this round did not take "
            f"them as evidence; {tail}")


def merge_gate_notice(text: str, block: dict, cwd: Path | None = None) -> str | None:
    """SEL-232 Part A (AD-034-R67): the notice a registration prints and records when the task will be blocked
    `ungated` at its merge, or None. Said when `block` (main's `dispatch` block, loaded) is enabled, declares neither
    `gate_command` nor `gate_record`, and none of the task's checks (`task_checks`) is merge evidence by
    `evidential_check` with the project's templates: one definition of evidence, read here and at the finish.

    A sensor, not a gate: it refuses nothing (FRICTION-002; a task may properly have no pytest check). Said before the
    session is spent rather than after its merge is refused (Shore 2004, "Fail Fast"; requires verification, not
    held). `cwd` is the tree a `dotenv run` check's file would be read in."""
    if not (block or {}).get("enabled") or D.has_merge_gate(block):
        return None
    templates = block.get(D.EVIDENCE_COMMANDS_KEY)
    env_names = block.get(D.EVIDENCE_ENV_NAMES_KEY)
    checks = [cmd for _part, cmd in task_checks(text)]
    if any(evidential_check(cmd, templates, cwd=cwd, env_names=env_names) for cmd in checks):
        return None
    cmds = D.evidence_commands_words(templates)
    ran = (f"none of its {len(checks)} check(s) begins with an evidence command ({cmds}; "
           f"`dispatch.evidence_commands`)" if checks else "it has no `check:` line")
    return (f"{D.NO_MERGE_GATE_PREFIX} this project dispatches with neither `dispatch.gate_command` nor "
            f"`dispatch.gate_record` on main, and {ran}, so its finish will be blocked `ungated` and will not merge "
            f"(AD-034-R26). Add a check that begins with {cmds} (`check: {cmds.split('`')[1]} tests/...`), or declare "
            f"`dispatch.gate_command` on main. Nothing is refused (AD-034-R67).")


def _holds_in_order(template: tuple, words: tuple) -> bool:
    """`words` appear in `template` as a contiguous run (`("seldon", "gate", "run")` in `("uv", "run", "seldon", ...)`)."""
    n = len(words)
    return any(template[k:k + n] == words for k in range(len(template) - n + 1))


def _argv_evidential(argv: list, templates) -> bool:
    """One executed command: it begins with a template's words and its remaining arguments run the tree."""
    for t in templates:
        t = tuple(t)
        if tuple(argv[:len(t)]) == t:
            extra = tuple(o for words, opts in _TEMPLATE_NEVER.items() if _holds_in_order(t, words) for o in opts)
            return _arguments_run_the_tree(list(argv[len(t):]), pytest="pytest" in t, extra_never=extra)
    return False


def _escapes_tree(word: str) -> bool:
    """A path argument naming something outside the check's working tree: absolute, home-relative or `..`-escaping."""
    if word.startswith(("/", "~")):
        return True
    norm = os.path.normpath(word) if word else word
    return norm == ".." or norm.startswith("../")


def _arguments_run_the_tree(args: list, pytest: bool, extra_never: tuple = ()) -> bool:
    """The arguments after an evidence template: no help or version, no path outside the tree, none of the
    template's own refused options (`extra_never`, from `_TEMPLATE_NEVER`) and, for pytest, no option that runs no
    test (`_PYTEST_NEVER`), no ini file named in place of the tree's (`_PYTEST_CONFIG_FILE`) and no `addopts`
    override. Fail-safe: a word this cannot place (a value it took for an option) can only make the check no evidence,
    never evidence."""
    never = (_PYTEST_NEVER + _PYTEST_CONFIG_FILE if pytest else _NEVER_ANY) + tuple(extra_never)
    i, operands_only = 0, False
    while i < len(args):
        w = args[i]
        i += 1
        if operands_only or not w.startswith("-") or w == "-":
            # A shell list operator as an argv word (`pytest tests/ || true`): the author meant a shell the runner
            # does not start, so the check is not the command it reads as (it runs pytest on a file named `||`).
            if _escapes_tree(w) or w in ("&&", "||", ";", "|", "&"):
                return False
            continue
        if w == "--":
            operands_only = True
            continue
        if w.startswith("--"):
            name, _, value = w.partition("=")
            if name in never or name in _NEVER_ANY:
                return False
            if value and _escapes_tree(value):
                return False
            if pytest and name == "--override-ini":
                if not value and i < len(args):
                    value, i = args[i], i + 1
                if value.strip().startswith(_PYTEST_ADDOPTS_INI):
                    return False
            continue
        # A short option, or a cluster of them (`-qx`, `-qk expr`).
        if w in never or w in _NEVER_ANY:
            return False
        if not pytest:
            continue
        for j, ch in enumerate(w[1:], start=1):
            if f"-{ch}" in never:      # `-qV`, `-hq`, SEL-107's `-qc x.ini`
                return False
            if ch in _PYTEST_VALUE_SHORTS:
                value = w[j + 1:]
                if not value and i < len(args):
                    value, i = args[i], i + 1
                if _escapes_tree(value) or (ch == "o" and value.strip().startswith(_PYTEST_ADDOPTS_INI)):
                    return False
                break
    return True


#: SEL-076: characters that make a `sh -c` word something other than a literal argv word (expansion, redirection,
#: grouping, globbing, home expansion), so the string's argv cannot be read from its text.
_SHELL_SPECIAL = set("$`()<>{}*?[~")


def _shell_chain_evidential(inner: str, templates, cwd: Path | None = None, env_names: tuple | None = None) -> bool:
    """A `sh -c` string: evidence only when it is an `&&` chain of literal commands, every one an evidence command
    (the chain then exits nonzero when any does). Any other list operator, an expansion, a redirection or an assignment
    makes it no evidence, conservatively; the merge then needs a gate record or runs the project's gate (R26)."""
    lex = shlex.shlex(inner, posix=True, punctuation_chars="&|;")
    lex.whitespace_split = True
    try:
        words = list(lex)
    except ValueError:
        return False
    if any(_SHELL_SPECIAL & set(w) for w in words):
        return False
    segments, cur = [], []
    for w in words:
        if w in ("&&", "||", ";", "|", "&") or set(w) <= set("&|;"):
            if w != "&&":
                return False
            segments.append(cur)
            cur = []
        else:
            cur.append(w)
    segments.append(cur)
    for seg in segments:
        if not seg or ("=" in seg[0] and not seg[0].startswith("-")):
            return False
        argv = executed_command(shlex.join(seg), cwd=cwd, env_names=env_names)
        if not argv or _shell_string(argv) is not None or not _argv_evidential(argv, templates):
            return False
    return True


def gate_evidence(finish: dict, regate: dict | None, record: dict | None,
                  gate_run: dict | None = None, gate_record_decl: dict | None = None,
                  stop_gate_record: dict | None = None) -> dict | None:
    """SEL-042 Part B (AD-034-R26): the recorded evidence that a gate passed for the tip being merged, or None.

    SEL-132 (the coordinator's ruling on SEL-125's question 3): when `stop_gate_record` (the session's `stop_gate`
    event, `stop_gate_record()`) records that its plan was full and deferred to the merge round, only evidence that is
    a passing full gate of the tip (`gate_plan.full_pass_evidence`, R39's and R41's one definition) is evidence. The
    plan said a full gate was required, so the Stop gate's own checks, a scoped re-gate or a kept regate are not it;
    the round runs the full gate and merges on that, or blocks. A Stop gate that deferred nothing is read as below.

    In order: the project's declared pass record for the tip (SEL-024), the round's own re-gate, a kept branch's
    regate of its declared checks (AD-034-R10), a passing `gate_run` record for the tree the session left (SEL-041,
    AD-034-R34: scoped or full, including a scoped plan whose every path matched a slice declared `tests: none`), and
    the session's Stop gate, counted only when it passed AND ran at least one check. A Stop gate that passed with no
    check to run (HB-197's three Parts each had `checks: []`, HB-198 declared none) verified nothing, so it is not
    evidence: fail-safe defaults, an absent check denies. A `tests: none` slice is not an absent check: it is a
    declaration on the record that permits the skip, and the cadence's full gate measures it (R33)."""
    ev = _r26_evidence(finish, regate, record, gate_run, gate_record_decl)
    # SEL-293 (Amendment 51.9): a deferral of any other cause refuses only the session's own checks; the round runs its
    # own gate.
    return None if ev is not None and ruled_short(ev, stop_gate_record) else ev


def _r26_evidence(finish: dict, regate: dict | None, record: dict | None, gate_run: dict | None,
                  gate_record_decl: dict | None) -> dict | None:
    """`gate_evidence`'s sources in their order, before SEL-132's deferral is read."""
    if record is not None:
        # SEL-062 (AD-034-R39 as amended, REVIEW-001 F-19): a record scoped by `tree_paths` is not a full gate of the
        # tip; the closure reads `scoped`.
        return {"source": "gate_record", "record": record,
                "scoped": list((gate_record_decl or {}).get("tree_paths") or []) or None}
    if regate is not None and regate.get("ok"):
        return {"source": "regate", "gate": regate}
    kept = finish.get("regate") or {}
    if kept.get("checks"):
        return {"source": "kept_regate", "regate_id": kept.get("regate_id"), "checks": len(kept["checks"])}
    if gate_run is not None:
        from seldon.core import gate_plan as GP
        return GP.evidence(gate_run)
    sg = finish.get("stop_gate") or {}
    # SEL-062 (F-08): only checks that could have failed count. A reading recorded before SEL-062 has no
    # `checks_evidential` and is read as it was, by `checks_run`.
    evidential = sg.get("checks_evidential", sg.get("checks_run")) or 0
    if sg.get("verdict") == "pass" and evidential > 0:
        # SEL-072 (REVIEW-003 F-15): the `stop_gate` event the reading came from. A reading recorded before SEL-072
        # names none; the merge round then cannot record its evidence (`completion_gate.evidence_refusal`), so it
        # runs the project's gate instead (fail-safe).
        return {"source": "stop_gate", "checks_run": sg["checks_run"], "checks_evidential": evidential,
                **({"event_id": sg["event_id"]} if sg.get("event_id") else {})}
    return None


def _gate_run_for(project_dir: Path, tree_hash: str) -> dict | None:
    """SEL-041 (AD-034-R34): the newest passing `gate_run` event for `tree_hash` on a clean tree, or None."""
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events
    return GP.passing_record(read_events(project_dir), tree_hash) if tree_hash else None


def interruption_reading(project_dir: Path, cfg: dict, task_id: str, child_session_id: str, log_path: Path,
                         offset: int, code, committed: bool, gate: dict) -> dict:
    """SEL-040 Part B: `interruption.classify` over this launch's log segment, with what the finish records beside it:
    when the session ended, its tokens, the tokens it carries (its own plus every earlier interrupted session's, which
    count toward the task's cap, AD-034-R22) and how many interruptions came before it."""
    from datetime import datetime, timezone

    from seldon.core import stations as QS
    from seldon.core.events import read_events

    events = read_events(project_dir)
    launch = next((e for e in reversed(events) if e.get("event_type") == D.EVENT_LAUNCHED
                   and (e.get("payload") or {}).get("child_session_id") == child_session_id), None)
    since = str((launch or {}).get("timestamp") or "")
    stopped = [e.get("payload") or {} for e in events if e.get("event_type") == QS.EVENT_SESSION_STOP
               and (e.get("payload") or {}).get("task_id") == task_id and str(e.get("timestamp") or "") >= since]
    ended = datetime.now(timezone.utc)
    out = INT.classify(lines=_segment(log_path, offset), exit_code=code, result_committed=committed, gate=gate,
                       stopped=stopped, settings=cfg[INT.CONFIG_KEY], ended_at=ended)
    tokens = QS.session_tokens(Path(log_path))["tokens"] or 0
    prior = INT.launch_prior_tokens((launch or {}).get("payload"))
    out.update({"ended_at": ended.isoformat().replace("+00:00", "Z"), "tokens": tokens, "prior_tokens": prior,
                "carried_tokens": tokens + prior,
                "resumes_before": len(INT.prior_interruptions(events, task_id))})
    return out


def _interruption_fact(project_dir: Path, cfg: dict, task_id: str, child_session_id: str, log_path: Path,
                       offset: int, code, committed: bool, gate: dict) -> tuple:
    """The finish rule's `interruption()` reader (SEL-205): `interruption_reading` and whether it says more than an
    ordinary failure (`interruption.worth_recording`), which is when the finish carries it."""
    reading = interruption_reading(project_dir, cfg, task_id, child_session_id, log_path, offset, code, committed,
                                   gate)
    return reading, INT.worth_recording(reading)


def resume_for(project_dir: Path, task_id: str, source_file: str) -> dict | None:
    """SEL-040 Part B: the kept worktree this launch resumes in (`interruption.resume_plan`), or None.

    SEL-344 (AD-034 ADDENDUM 64): a plan that goes on from a merge block (`after`) has as its `base` the commit where the
    branch leaves main now, not the one its first launch was cut from: the merge round may have rebased it.

    SEL-287: with `addenda_not_in_tree`, the task's addenda on main that the kept branch does not hold, when there are
    any. The tree was cut before they were filed, so a session that looks beside its task file cannot see them, though
    the launch lists them (`criteria.c3.addenda`, read from the primary)."""
    from seldon.core.events import read_events
    plan = INT.resume_plan(project_dir, read_events(project_dir), task_id)
    if plan is None:
        return None
    main = D.load_dispatch_config(project_dir)["branch"]
    if plan.get("after") == INT.MERGE_BLOCKED:
        fork = WT.git(project_dir, "merge-base", main, plan["branch"])
        plan = {**plan, "main": main, "base": fork.stdout.strip() if fork.returncode == 0 else plan["base"]}
    held = set(D.addenda_on(project_dir, plan["branch"], source_file))
    later = [p for p in D.addenda_on(project_dir, main, source_file) if p not in held]
    return {**plan, "addenda_not_in_tree": later, "main": main} if later else plan


def resume_fields(project_dir: Path, task_id: str, plan: dict | None) -> dict:
    """What `dispatch_launched` says of the kept tree: `resume`, the plan; or, SEL-344, `not_resumed`, why a relaunch of
    a merge-blocked task starts in a new tree (`interruption.not_resumed`); or nothing."""
    from seldon.core.events import read_events
    if plan:
        return {"resume": plan}
    why = INT.not_resumed(project_dir, read_events(project_dir), task_id)
    if why:
        click.echo(f"{task_id[:8]} starts in a new tree: {why['why']}")
    return {"not_resumed": why} if why else {}


def resume_prompt(prompt: str, plan: dict | None) -> str:
    """The launch prompt, with the interruption stated when the launch resumes a kept worktree (AD-034-R21), and the
    addenda that worktree does not hold (SEL-287)."""
    if not plan:
        return prompt
    later = plan.get("addenda_not_in_tree")
    return prompt + " " + INT.resume_clause(plan) + (
        " This task has addenda filed after that tree was cut, which it does not hold. Read each before you continue: "
        + "; ".join(f"`git show {plan['main']}:{p}`" for p in later) + "." if later else "")


def last_launch_failure(events: list, task_id: str) -> dict | None:
    """The payload of the task's newest `launch_failed` finish that recorded a stderr line, or None."""
    for e in reversed(events):
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_FINISHED and p.get("task_id") == task_id \
                and p.get("outcome") == "launch_failed" and "stderr_line" in p:
            return p
    return None


def _finish_launch_failed(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name,
                          stderr_line: str | None) -> None:
    """Under the pass lease: the CLI exited before its first model turn (DISP-001R Part A step 2).

    The task never ran, so it is put back on the queue rather than blocked: `in_progress -> blocked -> accepted`,
    the redrive's own walk (AD-038-R2), because the ResearchTask machine has no edge back to `proposed`; `accepted`
    is the dispatchable state a claimed task returns to. c15 then holds it until the launcher or the task changes
    (`S._launch_holds`). The operator is notified with the CLI's line, once: a relaunch that fails with the same
    line is recorded `repeat` and not notified again.
    """
    from seldon.core import redrive as R
    from seldon.core.events import read_events

    task_id = finish["task_id"]
    line = stderr_line or f"the CLI exited {finish.get('exit_code')} before its first model turn and wrote no error"
    previous = last_launch_failure(read_events(project_dir), task_id)
    repeat = previous is not None and previous.get("stderr_line") == line
    record = {**finish, "ok": False, "outcome": "launch_failed", "stderr_line": line, "repeat": repeat,
              "fingerprint": S.launcher_fingerprint(project_dir, finish["source_file"])}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, record)
    state = S._state_of(driver, database, task_id)
    S._block(project_dir, driver, database, domain_config, session_id, task_id, state,
             finish.get("exit_code"), finish["log_path"],
             reason=S.block_reason("launch_failed", finish.get("exit_code"), finish["log_path"]))
    if S._state_of(driver, database, task_id) == "blocked":
        try:
            R.redrive(project_dir, driver, database, domain_config, task_id, actor=S.ACTOR, session_id=session_id)
        except R.RedriveRefused as exc:         # REVIEW-026 F-03: a person blocked it while its launch was failing
            click.echo(str(exc), err=True)
    after = S._state_of(driver, database, task_id)
    _record_kept(project_dir, session_id, finish, "launch_failed", line)
    _reconcile_at_finish(project_dir, config, driver, database, domain_config, session_id, finish, "launch_failed")
    click.echo(f"finished {task_id[:8]} launch_failed exit={finish.get('exit_code')} -> {after}"
               f"{' (repeat, not notified)' if repeat else ''}: {line}", err=True)
    if not repeat:
        S._notify(project_dir, session_id, cfg, {**record, "wall_clock_s": record["wall_clock_s"] or 0}, name,
                  outcome="launch_failed", message=f"launch_failed: {line}")
    S._record_and_push(project_dir, config, cfg)


def _finish_unreadable(project_dir, config, driver, database, domain_config, session_id, cfg, finish,
                       name) -> None:
    """The graph could not be read at the finish: blocked from the state the claim left, worktree kept."""
    record = {**finish, "ok": False, "outcome": "database_unavailable"}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, record)
    S._block(project_dir, driver, database, domain_config, session_id, finish["task_id"], "in_progress",
             finish.get("exit_code"), finish["log_path"],
             reason=S.block_reason("database_unavailable", finish.get("exit_code"), finish["log_path"]))
    _record_kept(project_dir, session_id, finish, "database_unavailable", "database_unavailable")
    _reconcile_at_finish(project_dir, config, driver, database, domain_config, session_id, finish,
                         "database_unavailable")
    click.echo(f"finished {finish['task_id'][:8]} database_unavailable -> blocked; worktree "
               f"{finish['worktree']} kept", err=True)
    S._notify(project_dir, session_id, cfg, {**record, "wall_clock_s": record["wall_clock_s"] or 0}, name,
              outcome="database_unavailable")
    S._record_and_push(project_dir, config, cfg)


def _task_name(driver, database, task_id):
    with driver.session(database=database) as s:
        r = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.name AS n",
                  id=task_id).single()
    return r["n"] if r else None


# ============================================================================== the merge

@contextmanager
def _gate_phase(project_dir: Path, cfg: dict, call_site: str, log: Path, task_id: str | None):
    """SEL-043 (AD-037-R17, AD-037-R20): while a gate runs, the pass lease this process holds says so, with the gate's
    log and where in it this run starts, so another project's station (a) lets its consumers launch and `seldon
    dispatch status` shows the gate's progress. The phase before the gate is put back after it. A process that does
    not hold the pass lease (the parallel supervisor) changes nothing."""
    log = Path(log)
    gate = {"call_site": call_site, "log": str(log), "offset": log.stat().st_size if log.is_file() else 0,
            "started_at": S._now()}
    prev = _mark(project_dir, cfg, D.PHASE_GATE, task=task_id, gate=gate)
    try:
        yield
    finally:
        if prev is not None:
            _mark(project_dir, cfg, prev)


def _mark(project_dir: Path, cfg: dict, phase: str, **fields) -> str | None:
    """`D.mark_phase` on this project's pass lease (AD-037-R17). A configuration that names no lease file (a caller
    running a gate outside any dispatcher, as `seldon dispatch regate`'s helpers and their tests do) has no lease to
    mark: None."""
    if not cfg.get("lease_file"):
        return None
    return D.mark_phase(D.config_path(project_dir, cfg["lease_file"]), phase, **fields)


def gate_settings_at(project_dir: Path, session_cfg: dict, main_sha: str) -> dict:
    """SEL-352 (AD-034-R79, factory filing b37cb90b): the settings a merge round's gate runs under: the session's loaded
    block with the gate's own settings (`gate_plan.GATE_SETTINGS`) as `seldon.yaml` has them at `main_sha`, the main the
    branch is rebased onto. A session runs for hours, and its gate used to keep the limits read when it started.

    Read from the commit and never from the worktree, so a branch that edits `seldon.yaml` cannot loosen its own gate.
    `gate_plan.SETTINGS_KEY` in the result says what differs from the session's copy; absent when nothing does. When
    main's file does not load, the session's copy stands and the key says why: the gate still runs and its own result
    decides, where a block would hold finished work for a fault that is not its own."""
    import yaml
    from seldon.core import gate_plan as GP
    cfg = {k: v for k, v in session_cfg.items() if k != GP.SETTINGS_KEY}
    try:
        data = WT.show(project_dir, main_sha, "seldon.yaml")
        if data is None:
            raise D.DispatchConfigError("main holds no seldon.yaml")
        config = yaml.safe_load(data.decode("utf-8"))
        if not isinstance(config, dict):
            raise D.DispatchConfigError("seldon.yaml is not a mapping")
        main = D.load_dispatch_config(project_dir, config)
    except (D.DispatchConfigError, yaml.YAMLError, UnicodeDecodeError) as exc:
        why = f"{type(exc).__name__}: {exc}"[:500]
        click.echo(f"gate settings: main's at {main_sha[:12]} do not load, so the gate runs under those its session "
                   f"started with (AD-034-R79): {why}", err=True)
        return {**cfg, GP.SETTINGS_KEY: {"read_from": GP.SETTINGS_FROM_SESSION, "main": main_sha, "why": why}}
    cfg, moved = GP.with_gate_settings(cfg, main)
    if moved:
        click.echo(f"gate settings: main changed {', '.join(moved)} since the session started; the gate runs under "
                   f"main's at {main_sha[:12]} (AD-034-R79)")
        cfg[GP.SETTINGS_KEY] = {"read_from": GP.SETTINGS_FROM_MAIN, "main": main_sha, "moved": moved}
    return cfg


@STEPS.timed("gate")
def _gate(project_dir: Path, cfg: dict, wt: Path, stem: str, *, call_site: str, base: str,
          task_id: str | None = None, branch: str | None = None, task_rel: str | None = None,
          linked=(), closure: dict | None = None, lane: bool = False, full: bool = False, run_record: bool = True,
          session_id=None) -> dict:
    """Run the project's gate in the worktree and record it. `{ok, exit_code, log_path, timed_out, tier, reason,
    seconds, gate_run}`.

    SEL-041 (AD-034-R35): the plan comes from the planner (`gate_plan.plan`) against `base`: with slices declared it
    is scoped or full by R29 to R32; without, it is bounded too (SEL-293, AD-034-R37 as amended), and only a gate
    command the planner cannot choose from runs as it is (`unbounded`). Either way the run is one `gate_run` record
    (R33), which the merge record's `gate_evidence` names by `gate_run`. A tree the planner cannot read is gated on a bounded set (`plan_failed` in `owed`), never skipped.

    SEL-055: `closure` (AD-034-R39) is the red scheduled run the plan must answer to (`gate_plan.main_red`); `lane`
    (R40) marks the record of a coordination-lane branch.

    SEL-132: `full` asks the planner for the full tier (`gate_plan.plan(full=True)`): the merge round's gate for a
    session whose Stop gate deferred its full tier to the round.

    SEL-266 Part B (filing e4bb351d): under `dispatch.gate_record.at: scheduled` a full plan runs the declared record
    (`_gate_by_record`), and the result carries `record` (the record step's `{ok, tip, record}`, the tip now the
    branch's ledger commit) or `record_block` (its refusal, which the caller blocks on). `run_record` and `session_id`
    are the record step's (AD-034-R18)."""
    from seldon.core import gate_plan as GP
    from seldon.core import stations as Q
    from seldon.core.events import read_events

    gcfg = cfg.get(GP.CONFIG_KEY) or GP.load_gate_config(None, cfg.get("gate_command"))
    log = D.config_path(project_dir, cfg["log_dir"]) / f"{stem}.gate.log"
    events = read_events(project_dir)
    text = None
    if task_rel and (wt / task_rel).is_file():
        text = (wt / task_rel).read_text(encoding="utf-8", errors="surrogateescape")
    try:
        plan = GP.plan(wt, gcfg, base=base, gate_command=cfg["gate_command"], events=events, task_text=text,
                       branch=branch, exclude=linked, closure=closure, full=full, primary=project_dir)
    except GP.GateConfigError as exc:
        plan = GP.unplanned(wt, base, str(exc), branch, gcfg=gcfg, events=events, primary=project_dir, full=full,
                            task_text=text, closure=closure)
    if RR.gate_step(plan["tier"], cfg.get("gate_command"), cfg.get(GR.CONFIG_KEY)) == RR.FULL_BY_RECORD:
        return _gate_by_record(project_dir, cfg, wt, stem, plan, events, log, call_site=call_site, task_id=task_id,
                               branch=branch, linked=linked, lane=lane, run_record=run_record, session_id=session_id)
    with _gate_phase(project_dir, cfg, call_site, log, task_id):
        result = GP.run(wt, plan, gcfg, gate_command=cfg["gate_command"], timeout_s=cfg["gate_timeout_s"],
                        log_path=log, primary=project_dir,
                        **Q.interpreter_kw(Q.load_stations_config(cfg, project_dir)))
    rel = D.config_rel(project_dir, log)
    ev = GP.emit(project_dir, GP.record_payload(plan, result, call_site=call_site, events=events, task_id=task_id,
                                                branch=branch, log_rel=rel, lane=lane,
                                                settings=cfg.get(GP.SETTINGS_KEY)), actor=S.ACTOR)
    out = {"ok": result["ok"], "exit_code": result["exit_code"], "timed_out": result["timed_out"], "log_path": rel,
           "tier": plan["tier"], "reason": plan["reason"], "seconds": result["seconds"],
           "gate_run": ev["event_id"],
           # SEL-163 (AD-034-R42 as amended by ADDENDUM 38): the files the gate failed, which a red's class reads.
           "failed_files": list(result.get("failed_files") or [])}
    if plan.get("main_red"):
        out["main_red"] = plan["main_red"]
    return out


def _gate_by_record(project_dir: Path, cfg: dict, wt: Path, stem: str, plan: dict, events: list, log: Path, *,
                    call_site: str, task_id: str | None, branch: str | None, linked, lane: bool, run_record: bool,
                    session_id) -> dict:
    """SEL-266 Part B (filing e4bb351d): a full plan in a project whose full tier is its declared pass record
    (`gate_record.at: scheduled`). The record step runs as the merge round's own (`_ensure_record`: the ledger read
    first, the command run in the worktree only when no line covers the tip, its line committed on the branch), and
    the run is one `gate_run` record of tier full (R33), so a pass is the full gate R39 and R41 read
    (`gate_plan.full_pass_evidence`). A caller holding the filing lock (AD-034-R18) cannot run it: the record is left
    `gate_record_pending` for the pass's record step, as `record_ready_under_lock` leaves one under `at: merge`.

    `_gate`'s result plus `record` (the step's `{ok, tip, record}`) on a pass, or `record_block` (its refusal)."""
    from seldon.core import gate_plan as GP
    gr = cfg[GR.CONFIG_KEY]
    tip = WT.rev(wt, "HEAD")
    got = _ensure_record(project_dir, cfg, wt, tip, gr, task_id, session_id, linked, run_record, stem=stem)
    detail = got.get("detail") or {}
    if not got["ok"] and detail.get("deferred") == RR.FILING_LOCK:
        S._emit(project_dir, session_id, GR.EVENT_PENDING, {"task_id": task_id,
                                                            "worktree": D.config_rel(project_dir, wt), "tip": tip,
                                                            "tree": _tree_of(wt, tip), "by": call_site})
    row = ((got.get("record") or {}).get("gate") if got["ok"] else detail.get("gate")) or {}
    outcome = (GP.OUTCOME_PASS if got["ok"] else
               GP.OUTCOME_TIMEOUT if row.get("outcome") == GR.OUTCOME_STALLED or row.get("timed_out") else
               GP.OUTCOME_FAIL)
    result = {"ok": got["ok"], "outcome": outcome, "exit_code": row.get("exit"),
              "timed_out": outcome == GP.OUTCOME_TIMEOUT, "seconds": float(row.get("seconds") or 0.0),
              "started_at": row.get("started_at"), "ended_at": row.get("ended_at"),
              "wall_seconds": row.get("wall_seconds"), "asleep_s": row.get("asleep_s"),
              "steps": [{"kind": RR.FULL_BY_RECORD, "command": gr["command"],
                         "ran": bool((got.get("record") or {}).get("ran")) if got["ok"] else bool(row),
                         "reason": None if got["ok"] else got.get("reason")}],
              "failed_files": [], "log_path": str(log), "tail": row.get("tail") or ""}
    if not got["ok"]:
        failed = _record_failed(project_dir, wt, tip, gr, task_id, detail.get("record") or {})
        result["failed_files"], result["failed_reading"] = failed["files"], failed["reading"]
    rel = D.config_rel(project_dir, log)
    ev = GP.emit(project_dir, GP.record_payload(plan, result, call_site=call_site, events=events, task_id=task_id,
                                                branch=branch, log_rel=rel, lane=lane,
                                                settings=cfg.get(GP.SETTINGS_KEY)), actor=S.ACTOR)
    out = {"ok": got["ok"], "exit_code": result["exit_code"], "timed_out": result["timed_out"], "log_path": rel,
           "tier": plan["tier"], "reason": plan["reason"], "seconds": result["seconds"], "gate_run": ev["event_id"],
           "failed_files": result["failed_files"]}
    if plan.get("main_red"):
        out["main_red"] = plan["main_red"]
    out["record" if got["ok"] else "record_block"] = got
    return out


def _record_failed(project_dir: Path, wt: Path, tip: str, gr: dict, task_id: str | None, cov: dict) -> dict:
    """SEL-325: the test files a refused record names (`gate_record.failed_files`). `cov` is the refusal's coverage: its
    `recorded` commit's line is in the worktree's ledger, or, under `branch_line: discard`, was read into the
    `gate_recorded` event `recorded_event` and is in no ledger. With no deciding line the tip's own is asked for."""
    from seldon.core.events import read_events
    if cov.get("recorded_kind") == RR.FROM_EVENT:
        for e in read_events(project_dir):
            if e.get("event_id") == cov.get("recorded_event") and (e.get("payload") or {}).get("failed"):
                return e["payload"]["failed"]
    return GR.failed_files(wt, gr, cov.get("recorded") or tip)


def _spec_modified(driver, database, task_id: str, path: Path) -> bool:
    """The registered spec hash against the task file as it would land: `seldon cc complete`'s
    immutability check (cc_tasks findings may be appended below the spec, nothing above)."""
    from seldon.commands.cc import (HASH_SCOPE_SPEC, _file_hash, _get_artifact_file_hash,
                                    _spec_hash)
    registered, scope = _get_artifact_file_hash(driver, database, task_id)
    if registered is None or not path.is_file():
        return False
    if _spec_hash(path) == registered:
        return False
    return not (scope != HASH_SCOPE_SPEC and _file_hash(path) == registered)


#: SEL-168R (AD-038-R48 as amended by its sel168r addendum): the merge round's refusal of a branch that changes the
#: spec region of a registered task other than its own, and of a graph that cannot say which files are registered.
FOREIGN_SPEC_MODIFIED = "foreign_spec_modified"
FOREIGN_SPEC_UNREAD = "foreign_spec_unread"


def _task_files(writes, own_rel: str) -> list:
    """The task files a branch wrote other than its own: every `.md` under `cc_tasks/`. Whether one is registered is
    the graph's answer (`_registered_specs`), so a RESULT, an addendum or an unregistered note is read and passes."""
    return sorted(w for w in writes if w.startswith("cc_tasks/") and w.endswith(".md") and w != own_rel)


def _registered_specs(driver, database, files) -> dict:
    """`{source_file: [(artifact_id, file_hash, hash_scope), ...]}` for every registered ResearchTask whose source file
    is one of `files`: one graph read for the round. Raises what the driver raises; the caller blocks on it."""
    if not files:
        return {}
    out: dict = {}
    with driver.session(database=database) as s:
        rows = s.run("MATCH (t:Artifact:ResearchTask) WHERE t.source_file IN $files AND t.file_hash IS NOT NULL "
                     "RETURN t.artifact_id AS id, t.source_file AS sf, t.file_hash AS fh, t.hash_scope AS scope "
                     "ORDER BY t.artifact_id", files=list(files)).data()
    for r in rows:
        out.setdefault(r["sf"], []).append((r["id"], r["fh"], r["scope"]))
    return out


def _spec_changed_from(registered: str, scope, data: bytes | None) -> bool:
    """`_spec_modified`'s predicate over a file's bytes: the spec region (or, for a legacy whole-file registration,
    the whole file) no longer hashes to what registration recorded. A file absent at the tip is not a spec edit."""
    import hashlib

    from seldon.commands.cc import HASH_SCOPE_SPEC, _split_spec
    if data is None:
        return False
    spec, _ = _split_spec(data.decode("utf-8", errors="surrogateescape"))
    if hashlib.sha256(spec.encode("utf-8", errors="surrogateescape")).hexdigest() == registered:
        return False
    return not (scope != HASH_SCOPE_SPEC and hashlib.sha256(data).hexdigest() == registered)


def _spec_region(data: bytes | None) -> str | None:
    from seldon.commands.cc import _split_spec
    return None if data is None else _split_spec(data.decode("utf-8", errors="surrogateescape"))[0]


def foreign_spec_modified(wt: Path, tip: str, base: str, own_rel: str, writes, registrations: dict) -> dict:
    """SEL-168R: the registered task files, other than the branch's own, whose spec this branch changed.

    A file counts when its spec at the tip no longer matches its registered hash AND differs from the spec on `base`
    (main): the branch's own change is charged to it, and an edit main already carries is not (that is the defect the
    filing names, charged to the wrong branch). A file registered on this branch and absent from main counts on the
    hash alone. Returns `{"files": [...], "tasks": [...]}`, empty when nothing is charged."""
    files, tasks = [], []
    for rel in _task_files(writes, own_rel):
        regs = registrations.get(rel) or []
        if not regs:
            continue
        at_tip = WT.show(wt, tip, rel)
        if _spec_region(at_tip) == _spec_region(WT.show(wt, base, rel)):
            continue
        # Every registration of the file must disagree: a file one of its registrations still matches is that
        # agreement, unchanged.
        if all(_spec_changed_from(fh, scope, at_tip) for _tid, fh, scope in regs):
            files.append(rel)
            tasks.extend(tid for tid, _fh, _scope in regs)
    return {"files": files, "tasks": tasks}


def foreign_spec_block(driver, database, wt: Path, tip: str, base: str, own_rel: str, writes) -> dict | None:
    """The merge round's SEL-168R check: None, or `{reason, files, detail}` to block on. The registrations are read
    once, for every other task file the branch wrote; a graph that cannot be read is `foreign_spec_unread`, naming
    the files it could not judge and the driver's error. It never passes unread."""
    from neo4j.exceptions import DriverError, Neo4jError
    others = _task_files(writes, own_rel)
    if not others:
        return None
    try:
        regs = _registered_specs(driver, database, others)
    except (Neo4jError, DriverError) as exc:
        return {"reason": FOREIGN_SPEC_UNREAD, "files": others,
                "detail": {"error": f"{type(exc).__name__}: {exc}"[:500]}}
    found = foreign_spec_modified(wt, tip, base, own_rel, writes, regs)
    if not found["files"]:
        return None
    return {"reason": FOREIGN_SPEC_MODIFIED, "files": found["files"], "detail": {"tasks": found["tasks"]}}


#: SEL-271: the merge record's reason when the round's read of its own task, under the pass lease just before the
#: fast-forward, finds the task terminal (or cannot read it), so the branch does not land.
TASK_TERMINAL_BEFORE_FAST_FORWARD = "task_terminal_before_fast_forward"


def _terminal_before_fast_forward(driver, database, task_id: str, attempt: int) -> dict | None:
    """SEL-271 (filing 62d97b3a): the task's state, read at the moment of the fast-forward, and None when it may merge.

    A state in `TERMINAL_TASK_STATES` is routed as the finish rule routes one read at the finish (`finish_rule`
    cascade step 3: `session_failed`, `task_terminal: <state>`), so a task ended on his word after the finish's read
    never lands. A graph that cannot be read is `database_unavailable`, as the finish's own unreadable read is: the
    round does not land work whose state it cannot see. Every other state (`in_progress`, `blocked`, `completed`)
    merges as before."""
    try:
        state = S._state_of(driver, database, task_id)
    except S.DATABASE_UNAVAILABLE as exc:
        said = str(exc).splitlines()[0][:200] if str(exc) else ""
        return {"outcome": FR.DATABASE_UNAVAILABLE, "state": None,
                "database_error": f"{type(exc).__name__}: {said}",
                "merge": {"reason": TASK_TERMINAL_BEFORE_FAST_FORWARD, "files": [], "task_state": None,
                          "attempt": attempt}}
    if state not in S.QS.TERMINAL_TASK_STATES:
        return None
    return {"outcome": FR.SESSION_FAILED, "state": state, "record": {"task_terminal": state},
            "merge": {"reason": TASK_TERMINAL_BEFORE_FAST_FORWARD, "files": [], "task_state": state,
                      "attempt": attempt}}


#: SEL-315 (REVIEW-020 F-04): the merge record's reason when every attempt was spent and the last one found main red in a
#: run its gate had not answered to. The record's `main_red` and `why` name that run.
MAIN_RED_BEFORE_FAST_FORWARD = "main_red_before_fast_forward"


def evidence_stands(evidence: dict | None, red: dict | None) -> bool:
    """R39: whether the round's merge evidence stands under the closure `red` (a `gate_plan.main_red` event).

    `gate_plan.closure_admits` takes a gate of the round's own (`regate`, `merge_gate`) as made under the closure. Since
    main's run goes on beside the round (AD-034-R72) the closure can open after that gate was planned, so such a gate is
    judged here as the `gate_run` it left: it stands when it was full, when it selected nothing, or when it was planned
    under this same red."""
    from seldon.core import gate_plan as GP
    if evidence is not None and evidence.get("source") in ("regate", "merge_gate"):
        gate = evidence.get("gate") or {}
        evidence = {"source": "gate_run", "tier": gate.get("tier"), "reason": gate.get("reason"),
                    "main_red": (gate.get("main_red") or {}).get("event_id")}
    return GP.closure_admits(evidence, red)


@STEPS.timed()
def _merge(project_dir, config, driver, database, domain_config, session_id, cfg, finish,
           name, extra, lease_cm=None, run_record: bool = True, pass_made: bool = False,
           removals: list | None = None) -> None:
    """Decision 3: rebase onto main, re-gate if main changed the write set, check the union
    files, then fast-forward under the pass lease if main has not moved. Never resolves.

    Bounded by `merge_attempts`. A round ends early when main moved by a change outside the
    housekeeping set (the `merge=union` files and `shared_paths`), or when the fast-forward or
    the primary's branch refused; the last such reason is what a run of exhausted attempts is
    blocked on. A move made only of housekeeping commits, which the sweep under the lease
    itself makes whenever a ledger or the store has new lines, is rebased over inside the
    lease: it cannot conflict and is excluded from the re-gate, so it never costs a round.

    SEL-024 (AD-034-R16, R17): with `dispatch.gate_record` declared, the tip merges only when the project's ledger
    carries a pass for its tree. The round runs the declared command in the worktree when it does not, outside the
    pass lease, and commits the line on the branch; `run_record=False` (a caller holding the project's filing lock,
    AD-034-R18) reads the ledger and never runs the command.

    SEL-127 (AD-037-R29, REVIEW-011 F-02): `pass_made` is a merge the pass makes itself (R30's landing, the breaker's
    re-merge, the regate), as against a supervisor's merge of its own session. When such a merge changed what the
    pass runs (`own_code_moved`), the round raises `OwnCodeMerged` once the finish has recorded and pushed it, and
    `dispatch once` ends the pass.
    """
    lease_cm = lease_cm or (lambda: _pass_lease(project_dir, cfg))
    loaded_cfg = cfg
    stem, branch, rel = extra["stem"], extra["branch"], extra["source_file"]
    wt = project_dir / extra["worktree"]
    linked = extra.get("linked") or []
    regated, gate, last, evidence = False, None, ("main_kept_moving", [], {}), None
    # SEL-266 Part B: the declared record a full plan ran under `gate_record.at: scheduled` (`_gate_by_record`), kept
    # with the evidence it made, for the merge record.
    full_record = None
    # SEL-055 (AD-034-R39, R40): the closure a red scheduled run on main holds, and whether this is a lane branch.
    # SEL-315: main's run goes on beside this round (AD-034-R72), so a red can be recorded at any moment of it. The
    # closure is read with main's head at each attempt, and again under the pass lease before the fast-forward.
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events as _read_events

    def closure():
        return GP.main_red(_read_events(project_dir)) if GP.declared(cfg.get(GP.CONFIG_KEY)) else None

    red = None
    is_lane = bool(extra.get("lane") and cfg.get("coordination_lane"))
    # SEL-132: the session's `stop_gate` event, read once. When its plan was full and deferred to this round, the round
    # owes that full gate: its re-gate and its evidence gate are planned full, and only a passing full gate of the tip
    # is merge evidence (`gate_evidence`).
    sg_record = stop_gate_record(_read_events(project_dir), finish)
    owes_full = deferred_full_tier(sg_record)

    # SEL-078 (AD-034-R43): the store's lock, held from the journal commit to the fast-forward (below). Released
    # before anything that records the finish: those steps commit, notify and push, and a process they start that
    # appends to the store would wait on this one.
    store_held: dict = {"release": None}

    def release_store():
        if store_held["release"] is not None:
            store_held["release"]()
            store_held["release"] = None

    def unmerged(reason, files, **detail):
        release_store()
        flush_deduped()
        _finish_unmerged(project_dir, config, driver, database, domain_config, session_id,
                         cfg, finish, name, "merge_blocked",
                         merge=WT.spelled({"reason": reason, "files": files, **detail}))

    def blocked(reason, files, **detail):
        with lease_cm():
            unmerged(reason, files, **detail)

    def red_shared(gate, base, writes):
        """SEL-163 (AD-034-R42 as amended by ADDENDUM 38): what a red gate's block records besides the gate: the
        base it ran on, the red's class (`gate_plan.red_class`), and `main_red` when the class is main's, so R42's
        re-gate reads it in a project with no schedule as well. SEL-315: the closure is read now, as the other records
        are, so a red main recorded while this gate ran explains its failures too; one lifted meanwhile still does."""
        from datetime import datetime, timezone
        window_s = cfg.get("red_shared_window_s", D.PARALLEL_DEFAULTS["red_shared_window_s"])
        cls = GP.red_class(_read_events(project_dir), task_id=finish["task_id"], failed_files=gate.get("failed_files"),
                           writes=writes, base=base, at=datetime.now(timezone.utc), window_s=window_s,
                           closure=closure() or red)
        out = {"base": base, "red_class": cls}
        ra = (cfg.get(GP.CONFIG_KEY) or {}).get("red_alone")
        if ra and gate.get("failed_files"):
            # SEL-214 (AD-034 ADDENDUM 40): the failed files run alone at the merged tip and at main's base, each in a
            # throwaway checkout, before the block; the class is read from the pair, and from the records only when
            # the pair gives none (a ceiling passed, a run that named none of the files).
            pair = red_alone(gate, base)
            out["red_alone"] = pair
            cls = GP.class_from_alone(cls, pair, gate["failed_files"], _read_events(project_dir),
                                      task_id=finish["task_id"], base=base, at=datetime.now(timezone.utc),
                                      window_s=window_s)
            out["red_class"] = cls
            GP.emit_flakes(project_dir, GP.flake_payloads(cls, pair, task_id=finish["task_id"], branch=branch,
                                                          gate_run=gate.get("gate_run")), actor=S.ACTOR)
        if cls.get("main_red"):
            out["main_red"] = cls["main_red"]
        return out

    @STEPS.timed()
    def red_alone(gate, base):
        """SEL-214: `gate_plan.alone_pair` for this round's red, each run recorded as a `gate_run` at call site
        `red_alone` (never evidence: `gate_plan.runs` leaves it out), under the pass lease's gate phase."""
        gcfg = cfg.get(GP.CONFIG_KEY)
        log = D.config_path(project_dir, cfg["log_dir"]) / f"{stem}.red_alone.log"
        events = _read_events(project_dir)

        def record(plan, result):
            return GP.emit(project_dir, GP.record_payload(plan, result, call_site=GP.CALL_SITE_RED_ALONE,
                                                          events=events, task_id=finish["task_id"], branch=branch,
                                                          log_rel=D.config_rel(project_dir, log),
                                                          settings=cfg.get(GP.SETTINGS_KEY)), actor=S.ACTOR)
        with _gate_phase(project_dir, cfg, GP.CALL_SITE_RED_ALONE, log, finish["task_id"]):
            return GP.alone_pair(project_dir, tip=WT.rev(wt, "HEAD"), base=base, files=gate["failed_files"],
                                 ra=gcfg["red_alone"], gcfg=gcfg, log_path=log,
                                 links=list(cfg.get("worktree_links") or []), record=record,
                                 **S.QS.interpreter_kw(S.QS.load_stations_config(cfg, project_dir)))

    def union_bad(tip, base_sha, writes):
        # SEL-195: the round reads each union file at the tip and on main; the verdict is the rule's.
        return MR.union_verdict({path: (WT.show(wt, tip, path) or b"", WT.show(wt, base_sha, path))
                                 for path in WT.union_files(wt, writes)}, cfg["union_unique_key"])

    # SEL-041 (AD-034-R34): the tree the session left, before any rebase or drop commit of this round; a passing
    # `gate_run` for it is evidence.
    session_tree = _tree_of(wt, "HEAD")
    # SEL-046 (AD-038-R25): every task's reconciled ids, not only this task's. A branch that merged another task's
    # kept branch carries lines main already holds under that task's `kept_events_reconciled` record.
    # SEL-096 (AD-040-R1, R5): under `common_dir` no branch carries store lines, so there is nothing to dedupe and the
    # round never names the store; the tracked placement keeps all of it.
    in_tree = EV.store_in_tree(project_dir, config)
    reconciled = KE.reconciled_ids(project_dir, S._store_rel(config)) if in_tree else set()
    # SEL-042 Part C (AD-034-R27): the `kept_events_deduped` records this round owes, written to main's store only
    # once nothing stands between it and its fast-forward any more (`flush_deduped`). Appended under the lease between
    # the journal commit and `git merge --ff-only`, the line made git refuse the fast-forward over main's own store
    # (hazbrief HB-189, three attempts, `ff_refused`), and committing it moved main, which forced the rebase that
    # restored the duplicates again.
    deduped: list = []

    def dedupe():
        """SEL-034 Part B: the branch's copies of lines already reconciled into main are dropped (committed on the
        branch) before the union check reads the tip. Returns the new tip, or None when nothing was dropped."""
        if not reconciled:
            return None
        out = KE.drop_reconciled(wt, S._store_rel(config), reconciled, name)
        if out["dropped"]:
            deduped.append({"task_id": finish["task_id"], "event_ids": out["dropped"], "commit": out["commit"],
                            "stderr": out["stderr"] or None})
        return out["commit"]

    def flush_deduped():
        """Write the owed `kept_events_deduped` records: after the fast-forward, or in a finish that merges nothing
        (`unmerged`), both under the lease and both followed by the finish's own journal commit."""
        while deduped:
            S._emit(project_dir, session_id, "kept_events_deduped", deduped.pop(0))

    # SEL-097 (AD-034-R48): each `precedes` edge of this task, with the other task's measured write set, read once
    # before the rounds (outside the lease: a graph read, the store and the reflog). The meet against this branch's
    # own writes is taken after the fast-forward, so the record holds exactly the write set that landed. A task with
    # no edge reads nothing more here and its merge record is unchanged.
    from seldon.core import edge_writes as EW
    task_edges = EW.task_edges(driver, database, finish["task_id"])
    edge_rows = EW.edge_rows(project_dir, cfg["branch"], _read_events(project_dir), task_edges) if task_edges else []
    hold = _kept_hold(project_dir, cfg, driver, database, session_id, finish["task_id"], wt)

    for attempt in range(1, cfg["merge_attempts"] + 1):
        # Every round, not once: a gate that rewrote a tracked file would otherwise surface
        # as a rebase failure with no file named.
        dirt = WT.dirty_paths(wt, exclude=linked)
        if dirt:
            return blocked("uncommitted_changes", dirt, attempt=attempt)
        if hold is not None:
            # SEL-098 (AD-034-R46): before this round's rebase, outside the lease, the branch's own measured writes
            # (fork..HEAD, as the round reads them below) against every kept branch's held paths. A meet waits,
            # re-measured each poll, for at most `kept_hold_s` over the whole merge; then the round proceeds and the
            # lapse is on record. Main is read after the wait, so a holder that landed meanwhile is rebased over.
            own_fork = WT.git(wt, "merge-base", "HEAD", WT.rev(project_dir, cfg["branch"])).stdout.strip()
            with STEPS.step("kept_hold_wait"):
                hold.wait(WT.changed_files(wt, own_fork, "HEAD"))
        main_sha = WT.rev(project_dir, cfg["branch"])
        # SEL-352 (AD-034-R79): each attempt's gates run under the settings of the main it rebases onto, read here so
        # the round decides, plans, runs and records with one copy; always against the copy this process loaded.
        cfg = gate_settings_at(project_dir, loaded_cfg, main_sha)
        red = closure()
        fork = WT.git(wt, "merge-base", "HEAD", main_sha).stdout.strip()
        writes = WT.changed_files(wt, fork, "HEAD")
        protected = cfg.get("protected_paths")
        if protected:
            # SEL-066 (AD-038-R49): a path the project protects is refused for every lane, before the rebase can
            # re-gate. The branch's own changes are read (fork..HEAD), so a change main made is never charged to it.
            from seldon.core import lane as LN
            hit = LN.protected_written(writes, protected)
            if hit:
                return blocked(LN.MERGE_PROTECTED_PATH_WRITTEN, hit, protected_paths=list(protected))
        union = set(WT.union_files(wt, writes))
        regated_now = False
        if fork != main_sha:
            moved = WT.changed_files(wt, fork, main_sha)
            rb = WT.rebase(wt, main_sha)
            superseded = None
            if not rb["ok"]:
                # SEL-319 (AD-034-R78): two branches that each carry a line of the gate's own ledger.
                superseded = _superseded_lines(cfg, wt, fork, rb["conflicts"])
                if superseded:
                    rb = WT.rebase(wt, main_sha, keep_onto=(superseded["ledger"],))
            if not rb["ok"]:
                return blocked("rebase_conflict", rb["conflicts"] or WT.files_named(rb["stderr"]),
                               stderr=rb["stderr"][-500:], attempt=attempt)
            if superseded:
                S._emit(project_dir, session_id, GR.EVENT_LINES_SUPERSEDED,
                        {"task_id": finish["task_id"], "branch": branch, "onto": main_sha, **superseded})
                click.echo(f"{finish['task_id'][:8]}: main's {superseded['ledger']} moved, so the branch's "
                           f"{len(superseded['lines'])} line(s) are superseded and its tip is recorded again "
                           f"(AD-034-R78)", err=True)
            # SEL-195: whether to re-gate, and on which files, is `merge_rule.regate_decision` (the union files are
            # left out of the overlap; with no gate declared an overlap is `regate_unavailable`).
            # SEL-266: a gate is declared when the project has a full tier, its `gate_command` or, under
            # `gate_record.at: scheduled`, its record (`gate_record_rule.full_tier`).
            decision = MR.regate_decision(moved, writes, union,
                                          RR.full_tier(cfg.get("gate_command"), cfg.get(GR.CONFIG_KEY)) is not None)
            overlap = decision["overlap"]
            if decision["action"] == MR.REGATE_UNAVAILABLE:
                return blocked(MR.REGATE_UNAVAILABLE, overlap, attempt=attempt)
            if decision["action"] == MR.REGATE:
                regated, gate = True, _gate(project_dir, cfg, wt, stem, call_site="regate", base=main_sha,
                                            task_id=finish["task_id"], branch=branch, task_rel=rel, linked=linked,
                                            closure=red, lane=is_lane, full=owes_full or bool(superseded),
                                            run_record=run_record, session_id=session_id)
                if gate.get("record_block"):
                    rb_ = gate["record_block"]
                    return blocked(rb_["reason"], rb_["files"], attempt=attempt, gate=gate, **rb_["detail"])
                if not gate["ok"]:
                    return blocked("regate_red", overlap, gate=gate, attempt=attempt,
                                   **red_shared(gate, main_sha, writes))
                if superseded:
                    writes = [w for w in writes if w != superseded["ledger"]]
                regated_now = True
                # SEL-266: the full tier was the declared record; its line is committed on the branch. A re-gate that
                # ran none leaves an earlier attempt's record behind with its evidence.
                full_record = (gate.get("record") or {}).get("record")
                if full_record and full_record.get("ledger_commit"):
                    writes = sorted(set(writes) | {cfg[GR.CONFIG_KEY]["ledger"]})
        tip = dedupe() or WT.rev(wt, "HEAD")
        bad = union_bad(tip, main_sha, writes)
        if bad:
            return blocked("union_invalid", sorted(bad), union=bad)
        if extra.get("lane") and cfg.get("coordination_lane"):
            # SEL-054 (AD-038-R41): a lane task ran beside an exclusive build because it declared what it may change;
            # anything else it changed is refused here, by name. Its RESULT, the append-only files and the gate
            # record's ledger are exempt, as `_undeclared`'s audit exempts them.
            from seldon.core import lane as LN
            exempt = set(union) | set(WT.union_files(wt, writes)) | {S.finish_result_rel(stem)}
            gr_cfg = cfg.get(GR.CONFIG_KEY)
            if gr_cfg:
                exempt.add(gr_cfg["ledger"])
            outside = LN.outside_writes(writes, cfg["coordination_lane"], exempt)
            if outside:
                return blocked(LN.MERGE_LANE_WROTE_OUTSIDE, outside, writes=cfg["coordination_lane"]["writes"])
        if _spec_modified(driver, database, finish["task_id"], wt / rel):
            return blocked("spec_modified", [rel])
        # SEL-168R (filing 7e62621f): every other registered task file the branch wrote is held to the same predicate,
        # here, at the editing branch's own merge, not at the edited task's merge hours later. The registrations are
        # read once for the round; a graph that cannot be read blocks with its reason and never passes.
        foreign = foreign_spec_block(driver, database, wt, tip, main_sha, rel, writes)
        if foreign is not None:
            return blocked(foreign["reason"], foreign["files"], **foreign["detail"])
        gr = cfg.get(GR.CONFIG_KEY)
        record = None
        if RR.records_at_merge(gr):
            # SEL-266: only under `at: merge` (the default) is the record every merge's gate; under `at: scheduled` the
            # round plans its gate below as a `gate_command` project does, and a full plan runs the record there.
            got = _ensure_record(project_dir, cfg, wt, tip, gr, finish["task_id"], session_id, linked, run_record,
                                 stem=stem)
            if not got["ok"]:
                return blocked(got["reason"], got["files"], attempt=attempt, **got["detail"])
            tip, record = got["tip"], got["record"]
            if record.get("ledger_commit"):
                writes = sorted(set(writes) | {gr["ledger"]})
        # SEL-042 Part B (AD-034-R26): nothing merges without recorded evidence that a gate passed for this tip. With
        # none, the round runs the project's gate command itself (the re-gate is one of the three evidences); with no
        # gate command either, the task is blocked `ungated`. Kept across attempts: an attempt that rebases over a
        # change outside the branch's write set re-gates on overlap as before, and needs nothing new here.
        # SEL-326 (REVIEW-022 F-02): an attempt that did gate its own tip, by a re-gate or by a record made at the merge,
        # replaces what an earlier attempt left: the merge names the gate of the tip it merges, and the closure is asked
        # of that gate (Kung and Robinson 1981: what is validated is the newest attempt).
        if not evidence or regated_now or (record is not None and evidence.get("source") == "gate_record"):
            evidence = gate_evidence(finish, gate if regated else None, record,
                                     _gate_run_for(project_dir, session_tree), gate_record_decl=gr,
                                     stop_gate_record=sg_record)
            if (finish.get(GP.R42_FINISH_KEY) or (finish.get(RD.FINISH_KEY) or {}).get("reason") == "regate_red") \
                    and not regated:
                # SEL-163 (AD-034-R42 as amended by ADDENDUM 38): an R42 re-merge answers a red gate (and so does a
                # redriven one, SEL-344), so the tip
                # merges only on a gate this round runs; the session's checks or a pass of the old tree stood
                # before that red and are not evidence now.
                evidence = None
        if not evidence_stands(evidence, red):
            # R39: main is red, and this evidence was made without the closure (a session's checks, a kept regate, a
            # scoped record or a gate of this round planned before main went red). The round runs its own evidence gate
            # under the closure.
            evidence = None
        # SEL-072 (REVIEW-003 F-09, AD-034-R41 as amended by ADDENDUM 18): the completion after the fast-forward records
        # this evidence (`completion_gate.merge_completion`), and refuses evidence it cannot record. Asked here, before
        # anything reaches main: evidence the completion would refuse is no evidence, so the round runs its own gate.
        from seldon.core import completion_gate as CG
        unrecordable = CG.evidence_refusal(evidence) if evidence is not None else None
        if unrecordable:
            evidence = None
        if evidence is None:
            if RR.full_tier(cfg.get("gate_command"), gr) is None:
                # SEL-232 Part B (AD-034-R67): the words say what the Stop gate ran, read from the finish.
                return blocked(UNGATED, [], attempt=attempt,
                               why=(f"{unrecordable}; " if unrecordable else "")
                               + ungated_why(finish.get("stop_gate") or {}, cfg.get(D.EVIDENCE_COMMANDS_KEY)))
            gate = _gate(project_dir, cfg, wt, stem, call_site="merge_gate", base=main_sha,
                         task_id=finish["task_id"], branch=branch, task_rel=rel, linked=linked, closure=red,
                         lane=is_lane, full=owes_full, run_record=run_record, session_id=session_id)
            if gate.get("record_block"):
                # SEL-266: the full tier is the declared record, and its step refused the tip (no pass, a gate that
                # could not run, uncommitted changes, or deferred under the filing lock): blocked on its own reason.
                rb_ = gate["record_block"]
                return blocked(rb_["reason"], rb_["files"], attempt=attempt, gate=gate, **rb_["detail"])
            if not gate["ok"]:
                return blocked("regate_red", [], gate=gate, attempt=attempt, evidence_gate=True,
                               **red_shared(gate, main_sha, writes))
            if gate.get("record"):
                # SEL-266: the record's line is committed on the branch; the tip that merges is that commit.
                tip, full_record = gate["record"]["tip"], gate["record"]["record"]
                if full_record.get("ledger_commit"):
                    writes = sorted(set(writes) | {gr["ledger"]})
            evidence = {"source": "merge_gate", "gate": gate}
            if owes_full and not GP.full_pass_evidence(evidence):
                # SEL-132: the round asked for the full gate; a green gate of a narrower tier is not the gate the Stop
                # gate deferred, so nothing reaches main on it.
                return blocked(UNGATED, [], attempt=attempt, gate=gate,
                               why=f"the Stop gate deferred a full gate to the merge round and the round's gate ran "
                                   f"tier {gate.get('tier')!r}")
            unrecordable_gate = CG.evidence_refusal(evidence)
            if unrecordable_gate:
                # A green gate that left no `gate_run` record to name: a defect in `_gate`, refused before main moves.
                return blocked(UNGATED, [], attempt=attempt, gate=gate, why=unrecordable_gate)
        # SEL-096 (AD-040-R1): under `common_dir` the fast-forward cannot touch the store, so the round does not lock it
        # and appenders never wait on a merge.
        store_cm = (EV.store_lock(project_dir / S._store_rel(config)) if in_tree
                    else nullcontext(lambda: None))
        with lease_cm(), store_cm as release:
            # SEL-078 (AD-034-R43): the lease keeps other merges and passes out, not the processes that append to the
            # store without it (a parallel session's supervisor and its gate, a station, a session writing to the
            # primary's store). One of their lines landing between the commit below and the fast-forward left the
            # store modified, git refused the fast-forward (`ff_refused`), and three such rounds blocked finished
            # work `main_kept_moving`. Every append to the store takes this lock, so none lands inside this window.
            store_held["release"] = release
            # What a pass would commit first, committed first here: a line a Desktop tool
            # appended while a pass held the lease would otherwise make the fast-forward
            # refuse to overwrite the store. Every journal class, not the store alone (AD-034-R19, SEL-038):
            # hazbrief HB-155 was left `ff_refused` over six prior-art lines Desktop appended during its run.
            S._record_journals(project_dir, config, cfg)
            _commit_shared(project_dir, cfg)
            now = WT.rev(project_dir, cfg["branch"])
            if now != main_sha:
                arrived = WT.changed_files(wt, main_sha, now)
                if not MR.housekeeping_only(arrived, WT.union_files(wt, arrived), cfg["shared_paths"]):
                    last = ("main_kept_moving", [], {"attempts": attempt})
                    continue   # real change landed while this was gated; rebase again
                rb = WT.rebase(wt, now)
                if not rb["ok"]:
                    return unmerged("rebase_conflict", rb["conflicts"] or WT.files_named(rb["stderr"]),
                                    stderr=rb["stderr"][-500:], attempt=attempt)
                tip, main_sha = dedupe() or WT.rev(wt, "HEAD"), now
                bad = union_bad(tip, main_sha, writes)
                if bad:
                    return unmerged("union_invalid", sorted(bad), union=bad)
                if record is not None:
                    # A file read under the lease: housekeeping is outside the tree identity, so a record made before
                    # this rebase still covers the tip; anything else is a tree nobody recorded.
                    cov = _coverage(project_dir, cfg, wt, tip, gr, finish["task_id"])
                    if not cov["covered"]:
                        return unmerged(GR.PASS_UNRECORDED, [gr["ledger"]], record=cov, attempt=attempt)
            # LOOP-001 Part B: the rebased branch's register, its pending records included, verifies before main
            # takes it, so the numbering after the fast-forward cannot refuse (two branches creating one id).
            reg_bad = _register_findings(wt, config)
            if reg_bad:
                return unmerged("register_invalid", sorted({x.split(":", 1)[0] for x in reg_bad}),
                                findings=reg_bad[:12], attempt=attempt)
            if D.current_branch(project_dir) != cfg["branch"]:
                last = ("primary_wrong_branch", [], {"attempts": attempt})
                continue
            # SEL-271 (filing 62d97b3a; AD-037-R16): the task's own state, read under the pass lease immediately before
            # the fast-forward. The finish read it once, before this round's gate, which can run for many minutes;
            # SEL-041 was superseded on his word inside that window and stayed off main only because its gate timed
            # out. Check and use as one step under the lock (CWE-367's remedy for a time-of-check to time-of-use race).
            refused = _terminal_before_fast_forward(driver, database, finish["task_id"], attempt)
            if refused is not None:
                release_store()
                flush_deduped()
                if refused["outcome"] == FR.DATABASE_UNAVAILABLE:
                    return _finish_unreadable(project_dir, config, driver, database, domain_config, session_id, cfg,
                                              {**finish, "failure": "database_unavailable",
                                               "database_error": refused["database_error"],
                                               "merge": refused["merge"]}, name)
                return _finish_unmerged(project_dir, config, driver, database, domain_config, session_id, cfg,
                                        {**finish, "graph_state_observed": refused["state"],
                                         **refused["record"]}, name, refused["outcome"], merge=refused["merge"])
            # SEL-315 (REVIEW-020 F-04; AD-034-R39, R72): the closure, validated in the same place for the same reason
            # (Kung and Robinson 1981). Main's run records beside this round, so a red the attempt did not start from may
            # stand now. Evidence that never answered to it is not evidence: the locks are given back and the next
            # attempt gates under it. Evidence it would not have changed (a full gate, a plan that selects nothing)
            # stands, and a closure lifted meanwhile asks nothing.
            red = closure()
            if not evidence_stands(evidence, red):
                rp, eid = red.get("payload") or {}, red.get("event_id")
                last = (MAIN_RED_BEFORE_FAST_FORWARD, list(rp.get("failed_files") or []),
                        {"attempts": attempt, "main_red": eid,
                         "why": f"main's whole run {eid} ({rp.get('outcome')} on {str(rp.get('commit'))[:12]}) was "
                                f"recorded at {red.get('timestamp')}, while this round gated without it"})
                click.echo(f"{finish['task_id'][:8]} attempt {attempt}: not merged yet: {last[2]['why']} (AD-034-R39)",
                           err=True)
                continue
            with STEPS.step("fast_forward"):
                ff = WT.git(project_dir, "merge", "--ff-only", "-q", branch)
            release_store()
            if ff.returncode != 0:
                said = (ff.stderr or ff.stdout).strip()
                # AD-034-R20 (SEL-038): the files git named, so the Issue names them (HB-155's said "none named").
                last = ("ff_refused", WT.files_named(said), {"attempts": attempt, "stderr": said[-500:]})
                continue
            # SEL-363: `merged_onto`, main as the branch was put onto it: once main holds the branch, their merge base is
            # the branch's own tip, and the finish could not say what the branch changed.
            merge = {"commit": tip, "merged_onto": main_sha, "attempts": attempt, "regated": regated, "gate": gate,
                     "writes": writes,
                     "undeclared_writes": _undeclared(project_dir, cfg, rel, writes),
                     # SEL-017 Part A (AD-034-R13): the links the session made itself, which the dirt check counted
                     # clean as it counts the configured `linked`.
                     "linked_by_session": WT.session_links(wt, exclude=linked)}
            if record is not None or full_record is not None:
                merge["gate_record"] = record if record is not None else full_record
            merge["gate_evidence"] = evidence
            # SEL-287: this task's addenda the branch itself wrote, so the finish does not name them as never given.
            own = [w for w in writes if Path(w).name.startswith(f"{Path(rel).stem}_ADDENDUM") and w.endswith(".md")]
            if own:
                merge["addenda_written"] = own
            if red is not None:
                merge["main_red"] = red.get("event_id")
            if is_lane:
                merge["lane"] = True
            if edge_rows:
                merge[EW.RECORD_KEY] = EW.met(edge_rows, writes, lambda paths: WT.union_files(wt, paths))
            held_record = hold.record() if hold is not None else None
            if held_record is not None:
                merge[OP.MERGE_KEY] = held_record
            flush_deduped()
            numbered = number_merged_register(project_dir, config, session_id, finish["task_id"], branch,
                                              driver=driver, database=database, domain_config=domain_config)
            if numbered:
                merge["register_numbered"] = numbered
            _finish_merged(project_dir, config, driver, database, domain_config, session_id,
                           cfg, finish, name, extra, WT.spelled(merge), removals=removals)
            moved = own_code_moved(project_dir, writes) if pass_made else []
            if moved:
                raise S.OwnCodeMerged(finish["task_id"], moved)
            return
    reason, files, detail = last
    return blocked(reason, files, **detail)


def _superseded_lines(cfg: dict, wt: Path, fork: str, conflicts: list) -> dict | None:
    """SEL-319 (AD-034-R78): what the branch appended to the gate record's ledger since `fork`, when that ledger is all
    the rebase conflicts in and the record is the project's full tier; None otherwise, and the conflict blocks.

    `{ledger, lines, tip}`: the lines whole, and the tip they stood on. A line certifies the tree the branch had, which
    the rebase replaces, and one that is chained (squiddy DN-057 R-252) is valid only after the line it was written
    after. So it is not merged beside main's: the tip gets its own. A branch that changed older lines is not appending,
    and its conflict is somebody's to read."""
    gr = cfg.get(GR.CONFIG_KEY)
    if RR.full_tier(cfg.get("gate_command"), gr) != RR.FULL_BY_RECORD or conflicts != [gr["ledger"]]:
        return None
    before, now = WT.show(wt, fork, gr["ledger"]) or b"", WT.show(wt, "HEAD", gr["ledger"]) or b""
    if not now.startswith(before):
        return None
    return {"ledger": gr["ledger"], "tip": WT.rev(wt, "HEAD"),
            "lines": now[len(before):].decode("utf-8", errors="replace").splitlines()}


def _kept_hold(project_dir: Path, cfg: dict, driver, database, session_id, task_id: str, wt: Path):
    """SEL-098 (AD-034-R46): this merge's `optimistic.KeptHold`, or None under `declared` (where none of R46 runs).

    The held paths are measured afresh at every check: the store is read again (a holder's redrive may have landed or
    the holder been ended since), each kept branch by `edge_writes.measured_writes`, the union attribute in this
    worktree, and the holder's graph state. Desktop commits to main are not held (ADDENDUM 22 section 5): only a
    dispatched task's kept branch is."""
    if not OP.is_optimistic(cfg):
        return None
    from seldon.core.events import read_events

    def union_of(paths):
        return WT.union_files(wt, paths)

    def measure():
        return OP.held_paths(project_dir, cfg["branch"], read_events(project_dir), union_of,
                             lambda tid: S._state_of(driver, database, tid), exclude=task_id)

    def emit(kind, payload):
        S._emit(project_dir, session_id, kind, payload)
        held = payload.get("holders") or {payload.get("holder"): payload.get("paths")}
        click.echo(f"kept hold: {task_id[:8]} {kind.removeprefix('kept_hold_')} on "
                   + "; ".join(f"{str(h)[:8]}: {', '.join(p or [])}" for h, p in held.items())
                   + f" (kept_hold_s {cfg['kept_hold_s']})", err=True)

    return OP.KeptHold(task_id, cfg["kept_hold_s"], cfg["kept_hold_poll_s"], measure, union_of, emit)


# ====================================================== the declared pass record (SEL-024, AD-034 ADDENDUM 08)

def _housekeeping(wt: Path, cfg: dict):
    """The merge round's housekeeping, as `GR.coverage` asks for it: of `paths`, the `merge=union` files and the
    `shared_paths`, which a round rebases over without a re-gate."""
    shared = set(cfg.get("shared_paths") or [])
    return lambda paths: set(WT.union_files(wt, paths)) | (set(paths) & shared)


def _tree_of(wt: Path, rev: str) -> str:
    return WT.git(wt, "rev-parse", f"{rev}^{{tree}}").stdout.strip()


def _read_lines(project_dir: Path, task_id: str, gr: dict) -> list:
    """`branch_line: discard`: the lines this task's gate runs appended and the round read and did not commit, from
    their `gate_recorded` events, oldest first, each `(commit, passed, event_id)`: SEL-076 (REVIEW-004 F-09) carries
    the event's id, so the coverage names the record a merge on it rests on. Under `commit` the ledger alone is the
    record, so none."""
    if gr.get("branch_line") != "discard":
        return []
    from seldon.core.events import read_events
    out = []
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == GR.EVENT_RECORDED and p.get("task_id") == task_id:
            out.extend((*tuple(x)[:2], e.get("event_id")) for x in p.get("lines") or [])
    return out


def _coverage(project_dir: Path, cfg: dict, wt: Path, tip: str, gr: dict, task_id: str) -> dict:
    return GR.coverage(wt, tip, gr, _housekeeping(wt, cfg), read=_read_lines(project_dir, task_id, gr))


def _restore_ledger(wt: Path, gr: dict) -> None:
    """The ledger as the branch has it: HEAD's version, or no file when HEAD has none."""
    if WT.git(wt, "cat-file", "-e", f"HEAD:{gr['ledger']}").returncode == 0:
        WT.git(wt, "checkout", "-q", "HEAD", "--", gr["ledger"])
    else:
        (wt / gr["ledger"]).unlink(missing_ok=True)


def last_recorded(project_dir: Path, task_id: str, tree: str) -> dict | None:
    """The newest `gate_recorded` this task's worktree wrote for `tree`, or None."""
    from seldon.core.events import read_events
    hit = None
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == GR.EVENT_RECORDED and p.get("task_id") == task_id and p.get("tree") == tree:
            hit = p
    return hit


def record_pass(project_dir: Path, cfg: dict, wt: Path, tip: str, gr: dict, task_id: str, session_id,
                stem: str | None = None) -> dict:
    """Run the declared gate command in the worktree and commit the line it appended (AD-034-R16), or, under
    `branch_line: discard`, read it into the event and restore the ledger.

    Never under the filing lock (AD-034-R18): its callers are the post-session merge round, `seldon dispatch regate`
    and the pass's record step, each after `_release_filing`. A gate that could not run (AD-034-R17) commits nothing,
    restores the ledger as the branch had it, and opens a huddle naming what it lacked. Writes `gate_recorded` (with
    the appended `lines`) and returns its payload.
    """
    from seldon.core import gate_plan as GP
    from seldon.core import stations as Q
    scfg = Q.load_stations_config(cfg, project_dir)
    env = {**os.environ, WT.PRIMARY_CHECKOUT_ENV: str(project_dir)}
    # SEL-043 (AD-037-R20): the gate's output goes to the task's gate log in the dispatch log directory while it runs,
    # the log the merge round's other gates write (`_gate`), and the lease names it for `status` and station (a).
    log = D.config_path(project_dir, cfg["log_dir"]) / f"{stem or wt.name}.gate.log"
    click.echo(f"gate record: running `{gr['command']}` in {wt.name} for {tip[:12]} (AD-034-R16); output: "
               f"{D.config_rel(project_dir, log)}")
    # SEL-144 (AD-034-R55): the pass runs under the limit the Stop gate computes for the same command in this
    # repository (`timeout_s` the hand value) and is stopped as `stalled` after `stall_s` without progress; its looks
    # are rows in the event store, as the Stop gate's are.
    limit = GR.pass_limit(project_dir, gr, check_limit=scfg["check_limit"], events=EV.read_events(project_dir),
                          tree=wt)
    on_look = Q.look_rows(lambda t, p: S._emit(project_dir, session_id, t, p), task_id=task_id,
                          call_site=GR.CALL_SITE)
    click.echo(f"gate record: limit stop {limit['stop_s']}s ({limit['basis']}, n={limit['n']}, hand "
               f"{gr['timeout_s']}s), stall {limit['gap_stop_s']:g}s")
    with _gate_phase(project_dir, cfg, "gate_record", log, task_id):
        row = GR.run(wt, gr, interpreter=scfg.get("interpreter"), env=env, log_path=log, limit=limit,
                     volatile=scfg["no_progress_volatile"], on_look=on_look)
    payload = {"task_id": task_id, "worktree": D.config_rel(project_dir, wt), "tip": tip, "tree": _tree_of(wt, tip),
               "ledger": gr["ledger"], "gate": GR.summary(row), "outcome": row["outcome"]}
    if cfg.get(GP.SETTINGS_KEY):
        payload[GP.SETTINGS_KEY] = cfg[GP.SETTINGS_KEY]       # SEL-352: under `at: merge` no `gate_run` says it
    if gr.get("failed_field") and row["outcome"] != "unrunnable" and not all(x[1] for x in GR.appended_lines(wt, gr)):
        # SEL-325: read before the ledger is restored; under `discard` no commit will hold the line that names them.
        payload["failed"] = GR.failed_files(wt, gr, tip)
    if row["outcome"] == "unrunnable":
        # No reading: whatever the command wrote is not a record (AD-034-R17).
        _restore_ledger(wt, gr)
        payload["ledger_commit"], payload["lines"] = None, []
    elif gr["branch_line"] == "discard":
        # squiddy R-237 item 1: the branch's line never reaches main's ledger; the reading is kept here.
        payload["lines"] = [list(x) for x in GR.appended_lines(wt, gr)]
        _restore_ledger(wt, gr)
        payload["ledger_commit"] = None
    else:
        payload["lines"] = [list(x) for x in GR.appended_lines(wt, gr)]
        c = GR.commit_ledger(wt, gr, tip, row["outcome"])
        payload["ledger_commit"] = c["commit"]
        if c["stderr"]:
            payload["commit_error"] = c["stderr"]
    S._emit(project_dir, session_id, GR.EVENT_RECORDED, payload)
    if row["outcome"] == "unrunnable":
        missing = row.get("missing") or []
        S._emit(project_dir, session_id, Q.EVENT_HUDDLE, Q.huddle_payload(
            task_id, reading=f"{GR.GATE_UNRUNNABLE}: `{gr['command']}` lacks {', '.join(missing) or 'a tool'}: "
                             f"{(row.get('tail') or '')[-300:]}",
            opened_by="dispatcher (merge round)", cause=f"absent from the gate's environment: {', '.join(missing)}",
            gate=None, reason=GR.GATE_UNRUNNABLE, tools=missing, command=gr["command"], tip=tip))
        click.echo(f"gate record: {GR.GATE_UNRUNNABLE} for {tip[:12]}: lacks {', '.join(missing)}; huddle opened",
                   err=True)
    else:
        click.echo(f"gate record: {row['outcome']} for {tip[:12]} (exit {row.get('exit')}), ledger commit "
                   f"{(payload['ledger_commit'] or 'none')[:12]}")
    return payload


@STEPS.timed("gate_record")
def _ensure_record(project_dir: Path, cfg: dict, wt: Path, tip: str, gr: dict, task_id: str, session_id,
                   linked: list, run_record: bool, stem: str | None = None) -> dict:
    """The merge round's record step: `{ok, tip, record}` with the tip to merge, or `{ok: False, reason, files,
    detail}`, the block. Reads the ledger first; runs the command only when `run_record` and no line covers the tip.

    SEL-196 (AD-041-R2): the decisions are `gate_record_rule`'s (`must_run`, `without_running`, `after_running`); this
    function reads their facts and runs the command. Each fact is read only where the rule needs it, as before."""
    cov = _coverage(project_dir, cfg, wt, tip, gr, task_id)
    if not RR.must_run(cov, run_record):
        last = None if cov["covered"] else last_recorded(project_dir, task_id, _tree_of(wt, tip))
        return RR.without_running(cov, tip, last, gr["ledger"])
    rec = record_pass(project_dir, cfg, wt, tip, gr, task_id, session_id, stem=stem)
    dirt = after = new_tip = None
    if rec["outcome"] != "unrunnable":
        # The command wrote something besides its ledger line: nothing merges on a tree nobody committed.
        dirt = WT.dirty_paths(wt, exclude=linked)
        if not dirt:
            new_tip = WT.rev(wt, "HEAD")
            after = _coverage(project_dir, cfg, wt, new_tip, gr, task_id)
    return RR.after_running(cov, rec, dirt, after, new_tip, gr["ledger"])


def record_ready_under_lock(project_dir: Path, cfg: dict, wt: Path, task_id: str, session_id, by: str) -> bool:
    """AD-034-R18: may a caller holding the filing lock (none in the pass since SEL-276) hand this worktree to the
    merge round now? True with no `gate_record`, when the ledger covers the tip rebased onto main, or when this
    tree's record already ran (the round then blocks on it, naming it). Otherwise writes `gate_record_pending` for the
    pass's record step, which runs the command after the lock is released, and returns False: the task is left as
    it is, and the next pass merges it on the record."""
    gr = cfg.get(GR.CONFIG_KEY)
    if not RR.records_at_merge(gr):
        # No record, or SEL-266's `at: scheduled`: the round's plan decides whether the record runs, and a full plan
        # under the filing lock leaves its pending record there (`_gate_by_record`).
        return True
    main_sha = WT.rev(project_dir, cfg["branch"])
    if WT.git(wt, "merge-base", "HEAD", main_sha).stdout.strip() != main_sha \
            and not WT.rebase(wt, main_sha)["ok"]:
        return True                        # the round blocks it `rebase_conflict`, as it always has
    tip = WT.rev(wt, "HEAD")
    if _coverage(project_dir, cfg, wt, tip, gr, task_id)["covered"]:
        return True
    tree = _tree_of(wt, tip)
    if last_recorded(project_dir, task_id, tree):
        return True
    S._emit(project_dir, session_id, GR.EVENT_PENDING, {"task_id": task_id, "worktree": D.config_rel(project_dir, wt),
                                                        "tip": tip, "tree": tree, "by": by})
    click.echo(f"{by}: {task_id[:8]} has no pass record for {tip[:12]}; the pass records it after the filing lock "
               f"is released and merges it on the next pass (AD-034-R18)")
    return False


def record_pending(project_dir: Path, config: dict, driver, database: str, session_id, cfg: dict) -> list:
    """AD-034-R18, the pass's record step, after `_release_filing` and before any launch: for each task a locked path
    left `gate_record_pending`, still blocked with its worktree on disk, rebase onto main and run the declared command
    unless the tree is already covered or already recorded. Returns the `gate_recorded` payloads."""
    from seldon.core.events import read_events
    gr = cfg.get(GR.CONFIG_KEY)
    if not gr:
        return []
    pending = {}
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == GR.EVENT_PENDING and p.get("task_id"):
            pending[p["task_id"]] = p
    out = []
    for task_id, p in pending.items():
        wt = Path(project_dir) / p["worktree"]
        if not wt.exists() or S._state_of(driver, database, task_id) != "blocked":
            continue
        main_sha = WT.rev(project_dir, cfg["branch"])
        if WT.git(wt, "merge-base", "HEAD", main_sha).stdout.strip() != main_sha \
                and not WT.rebase(wt, main_sha)["ok"]:
            continue
        tip = WT.rev(wt, "HEAD")
        if _coverage(project_dir, cfg, wt, tip, gr, task_id)["covered"] \
                or last_recorded(project_dir, task_id, _tree_of(wt, tip)):
            continue
        out.append(record_pass(project_dir, cfg, wt, tip, gr, task_id, session_id))
    return out


#: LOOP-001 Part B: what the merge step records when it numbers a merged branch's pending register records.
EVENT_REGISTER_NUMBERED = "register_numbered"


def _config_at(root: Path, fallback: dict) -> dict:
    """The seldon.yaml in `root` as it stands now, or `fallback` when it is absent or does not parse.

    SEL-033: the pass loads its config before the merge, so a branch that DECLARES the project's first `decisions:`
    block (hazbrief-mcp HB-144: 337 pending records) was verified and numbered against a config with no register,
    and nothing was numbered. The register steps read the tree they act on."""
    import yaml
    try:
        data = yaml.safe_load((Path(root) / "seldon.yaml").read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return fallback
    return data if isinstance(data, dict) else fallback


@STEPS.timed()
def _register_findings(wt: Path, config: dict) -> list:
    """The decision register's findings in the worktree's tree (chain and pending), or [] with no register. The
    branch's own seldon.yaml decides whether there is a register (SEL-033)."""
    from seldon.core import decisions as dr
    s = dr.settings(wt, _config_at(wt, config))
    if s is None:
        return []
    return dr.Register(s.repository, Path(wt), s.register_dir).verify()


@STEPS.timed()
def number_merged_register(project_dir: Path, config: dict, session_id, task_id: str | None,
                           branch: str | None, driver=None, database: str | None = None,
                           domain_config=None) -> dict | None:
    """LOOP-001 Part B (AD-033 ADDENDUM 01), after the fast-forward, under the pass lease, in the primary: give every
    unnumbered record the merge brought the next seq, render REGISTER.md, commit both, and record
    `register_numbered` with the mapping (provisional id -> seq). None when nothing was pending.

    A numbering that fails after the merge is recorded on the same event with its `error` and printed; the merge
    stands (main already holds it), and the pending files stay for `seldon decision number` to retry.

    SEL-040 Part E (AD-034-R24): with a graph (`driver`), the numbered register is then projected
    (`decisions.project`, idempotent by record hash), so the graph holds what main's register holds the moment main
    holds it. hazbrief HB-186's merge numbered eleven records and nothing projected them until HB-187's `verify`
    found them missing. `projected` on the event says what the projection did, or its `error`; a projection that
    fails is printed and left for `seldon decision project`, and never undoes the merge."""
    from seldon.core import decisions as dr
    # The merged seldon.yaml, not the pass's: the branch may be the one that declared the register (SEL-033).
    config = _config_at(project_dir, config)
    s = dr.settings(project_dir, config)
    if s is None or not dr.Register(s.repository, Path(project_dir), s.register_dir).pending_files():
        return None
    payload = {"task_id": task_id, "branch": branch}
    try:
        out = dr.number_register(project_dir, config)
    except (dr.RegisterError, dr.BrokenRegister) as exc:
        payload["error"] = str(exc)[-1000:]
        S._emit(project_dir, session_id, EVENT_REGISTER_NUMBERED, payload)
        click.echo(f"REGISTER NOT NUMBERED after merging {branch}: {exc}", err=True)
        return payload
    payload["mapping"] = [{"provisional_id": r["provisional_id"], "id": r["id"], "event": r["event"],
                           "seq": r["seq"], "already": r["already"]} for r in out["numbered"] + out["already"]]
    paths = [s.register_dir, s.rendered]
    commit = commit_register(project_dir, paths,
                             f"register: numbered {len(out['numbered'])} record(s) merged from {branch} "
                             f"(LOOP-001, AD-033 ADDENDUM 01)")
    payload["commit"] = commit
    if driver is not None:
        payload["projected"] = _project_register(project_dir, config, driver, database, domain_config, session_id)
    S._emit(project_dir, session_id, EVENT_REGISTER_NUMBERED, payload)
    done = ", ".join(f"{r['id']} {r['event']} -> {r['seq']}" for r in out["numbered"])
    click.echo(f"register: numbered {done or 'nothing'}"
               + (f"; {len(out['already'])} already numbered" if out["already"] else ""))
    return payload


def _project_register(project_dir: Path, config: dict, driver, database: str, domain_config, session_id) -> dict:
    """`decisions.project` over the numbered register, REGISTER.md left as numbering rendered it. Never raises."""
    from seldon.core import decisions as dr
    try:
        rep = dr.project(project_dir=Path(project_dir), config=config, driver=driver, database=database,
                         domain_config=domain_config, session_id=session_id, render=False)
    except Exception as exc:                                        # noqa: BLE001 - recorded; the merge stands
        click.echo(f"REGISTER NOT PROJECTED after numbering: {type(exc).__name__}: {exc}; "
                   f"`seldon decision project` retries", err=True)
        return {"error": f"{type(exc).__name__}: {str(exc)[:300]}", "created": 0, "updated": 0}
    click.echo(f"register: projected {rep.created} created, {rep.updated} updated, {rep.unchanged} unchanged")
    return {"error": None, "created": rep.created, "updated": rep.updated, "unchanged": rep.unchanged,
            "transitions": rep.transitions}


#: SEL-058 (AD-033-R15): the pass projected the register because an imported repository's numbered records changed.
EVENT_REGISTER_PROJECTED = "register_projected"
#: Beside the lease (runtime state, ignored with it): the imports fingerprint last projected, and the last error.
REGISTER_IMPORTS_STATE_FILE = "register_imports.json"


@STEPS.timed()
def project_imports(project_dir: Path, config: dict, cfg: dict, *, driver, database: str, domain_config,
                    session_id) -> dict | None:
    """SEL-058 (AD-033-R15), on the pass, in the primary, with no session in flight: project the register when an
    imported repository's numbered records differ from those last projected here. None when nothing changed (or the
    project imports nothing).

    Before this only the merge round projected, and only when the merged branch brought the importer's own pending
    records; a record seldon or squiddy added left hazbrief's `seldon verify` CRITICAL on the primary until a person ran
    `seldon decision project` there (hazbrief's 2026-11-27 filing). The projection is idempotent by record hash
    (AD-033-R11). A failed projection keeps the old fingerprint, so the next pass retries; its `register_projected`
    record is written once per distinct error. Never raises."""
    from seldon.core import decisions as dr
    try:
        now = dr.imports_fingerprint(project_dir, config)
    except (dr.RegisterError, OSError) as exc:
        click.echo(f"register: imports not read ({type(exc).__name__}: {exc})", err=True)
        return None
    if not now:
        return None
    path = D.config_path(project_dir, cfg["lease_file"]).parent / REGISTER_IMPORTS_STATE_FILE
    try:
        prior = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except json.JSONDecodeError:
        prior = {}                          # a corrupt state file projects again: idempotent, never silent
    last = prior.get("fingerprint") or {}
    changed = sorted(r for r in now if last.get(r) != now[r])
    if not changed:
        return None
    out = _project_register(project_dir, config, driver, database, domain_config, session_id)
    payload = {"reason": "imports_changed", "changed": changed, **out}
    state = {"fingerprint": last if out.get("error") else now, "error": out.get("error")}
    if not out.get("error") or out.get("error") != prior.get("error"):
        S._emit(project_dir, session_id, EVENT_REGISTER_PROJECTED, payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def commit_register(project_dir: Path, paths: list, message: str) -> dict:
    """Commit the register directory and REGISTER.md as they stand, deletions included (`D.commit_paths` drops a
    path that no longer exists, and numbering removes the pending files).

    SEL-359 ADDENDUM 01: each git write waits up to `filings.index_lock_wait_s` for an index another writer holds, as
    `commit_paths_on_main` does (squiddy 2026-12-28T04:06:44Z: a filing's commit held it, the add failed at once, and the
    pending files' deletions refused the queue). What still fails is finished by the next pass (`reconcile.classify`)."""
    from seldon.core import filing as F   # here, as `commit_paths_on_main` imports it
    wait_s = F.settings(D._project_config(project_dir))["index_lock_wait_s"]

    def run(*args: str):
        return F.git_index_waiting(project_dir, *args, wait_s=wait_s, git=WT.git)

    added = run("add", "-A", "--", *paths)
    if added.returncode != 0:
        click.echo(f"register: NOT committed (git add): {added.stderr.strip()}", err=True)
        return {"committed": False, "reason": "git_add_failed", "stderr": added.stderr.strip()}
    done = run("commit", "-q", "-m", message, "--", *paths)
    if done.returncode != 0:
        run("reset", "-q", "--", *paths)
        err = (done.stderr or done.stdout).strip()
        click.echo(f"register: NOT committed: {err}", err=True)
        return {"committed": False, "reason": "git_commit_failed", "stderr": err[-500:]}
    return {"committed": True, "commit": WT.rev(project_dir, "HEAD")}


def _undeclared(project_dir: Path, cfg: dict, rel: str, writes: list) -> list:
    """Files the task wrote that its Touches did not declare: an audit, like the Network
    allowlist's (DN-006 ADDENDUM_05 §2), recorded on the finish and not a refusal. The task's
    own RESULT and every `merge=union` file are exempt; append-only files merge by design."""
    conc = _declared(project_dir, cfg, rel)
    globs = D._all_paths(conc, cfg.get("resources") or {})
    exempt = set(WT.union_files(project_dir, writes)) | {
        S.finish_result_rel(Path(rel).stem)}
    return [w for w in writes if w not in exempt
            and not any(D.globs_may_overlap(g, w) for g in globs)]


def carry_ignored_store(project_dir: Path, session_id, task_id: str, worktree: str, branch: str | None) -> dict | None:
    """SEL-323: a merged session's lines in a store git ignores reach main's store before its tree is removed
    (`kept_events.carry_ignored_store`), with the record a kept branch's lines get. None when there were none.

    Returns `{"carried": n}`, with `why` when a line is still only in the tree, which then stays. Never raises: the
    merge is made, and the tree that is kept holds the lines for the next pass to try again."""
    try:
        out = KE.carry_ignored_store(project_dir, worktree)
        if out is None:
            return None
        if out["count"]:
            S._emit(project_dir, session_id, KE.EVENT_RECONCILED,
                    {"task_id": task_id, "worktree": worktree, "branch": branch, "outcome": "merged", **out})
            click.echo(f"reconcile: {out['count']} event line(s) of merged {worktree}'s ignored store -> main's store")
    except Exception as exc:                                        # noqa: BLE001 - on the finish, and the tree stays
        why = f"its ignored store's lines were not carried: {type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"reconcile: {worktree}: {why}", err=True)
        return {"carried": 0, "why": why}
    why = (f"{len(out['malformed'])} line(s) of its ignored store are not JSON and cannot be carried"
           if out["malformed"] else None)
    return {"carried": out["count"], **({"why": why} if why else {})}


@STEPS.timed()
def _finish_merged(project_dir, config, driver, database, domain_config, session_id, cfg,
                   finish, name, extra, merge, removals: list | None = None) -> None:
    """Under the pass lease, after the fast-forward: complete, record, push, and remove or, for a supervisor, claim the
    removals it makes once the lease is given back (`sweep_after_merge`)."""
    task_id = finish["task_id"]
    # SEL-323: first, so that every way a merge can finish has the lines, and before this finish's own events, which may
    # act on what the session created.
    lines = carry_ignored_store(project_dir, session_id, task_id, extra["worktree"], extra.get("branch"))
    if lines is not None:
        merge = {**merge, "event_lines": lines}
    state = S._state_of(driver, database, task_id)
    # SEL-111 Part A (AD-034-R41 as amended by AD-034 ADDENDUM 25): a completion claims the Parts' work is on main, so
    # every declared Part must be recorded by the launch that merged or by an earlier launch whose branch landed.
    # Read before the return: a task whose Parts are not on main has not answered its filings either (Part B).
    parts = parts_reading(project_dir, cfg, finish) if state == "in_progress" else None
    if parts is not None and parts["missing"]:
        return _finish_merged_parts_missing(project_dir, config, driver, database, domain_config, session_id, cfg,
                                            finish, name, merge, state, parts, removals=removals)
    # SEL-013R (AD-036-R16): a task that answers a consumer's filing completes only with its return filed there. The
    # session should have run `seldon cc return`; when it did not, the merged RESULT is what the writer reads.
    returned = file_return_at_merge(project_dir, config, finish)
    if returned is not None:
        merge = {**merge, "return": returned}
        if returned.get("refusal"):
            return _finish_merged_unreturned(project_dir, config, driver, database, domain_config, session_id, cfg,
                                             finish, name, merge, state, returned["refusal"], removals=removals)
    if state == "in_progress":
        stamp = plan_update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                                     properties={"completed_at": S._now(), MERGE_PROPERTY: "merged"},
                                     actor=S.ACTOR, authority="accepted", session_id=session_id)
        # AD-034-R41 as amended (SEL-062): the dispatcher's own completion passes the guard on the merge it made on R26's
        # evidence, which the merge record carries.
        # REVIEW-019 F-01: in one append with its time, and only while the task is still `in_progress`. The merge is on
        # main and is recorded below; a task withdrawn since the read above stays withdrawn.
        try:
            with STEPS.step("completion"):
                walk_to_completed(project_dir=project_dir, driver=driver, database=database,
                                  domain_config=domain_config, artifact_id=task_id,
                                  current_state="in_progress", actor=S.ACTOR, session_id=session_id, before=[stamp],
                                  completion={"by": "merge", "evidence": (merge or {}).get("gate_evidence")},
                                  compare=True)
        except StateMoved as exc:
            click.echo(f"merged, not completed: {exc}", err=True)
    # RECALL-001 Part B: the dispatcher completes a worktree task, so it reads the merged RESULT's `Recall used:`
    # line for the chart. Recorded, never a merge refusal: a missing or refused line is counted as such.
    from seldon.core import recall as RC
    used = RC.used_at_merge(project_dir, task_id, finish["result_path"])
    if used is not None:
        RC.record_used(project_dir, used, actor=S.ACTOR, session_id=session_id)
        if used["missing"] or used.get("refused"):
            click.echo(f"recall: {task_id[:8]}'s RESULT {'has no' if used['missing'] else 'has a refused'} "
                       f"`Recall used:` line{': ' + used['refused'] if used.get('refused') else ''}", err=True)
    # Named before `git worktree remove --force` discards them: committed work is safe (the
    # branch is merged and deleted with `-d`), gitignored output is not, and losing it
    # silently is the one thing the removal may not do.
    merge = {**merge, "discarded_ignored": WT.spelled(WT.ignored_paths(
        project_dir / extra["worktree"], exclude=extra.get("linked") or []))}
    if merge["discarded_ignored"]:
        click.echo(f"removing {extra['worktree']} discards gitignored: "
                   f"{', '.join(merge['discarded_ignored'][:10])}", err=True)
    # DISP-004R (AD-034-R12): the other repositories the Repo line named are pushed with this one, and each reading
    # goes on the finish record.
    pushes = push_named_repos(project_dir, session_id, cfg, finish, name)
    if returned and returned.get("consumer") and returned["consumer"] not in {p["repo"] for p in pushes}:
        # AD-036-R16 with AD-034-R12: the return's commit is in the consumer's repository, so it is pushed with this
        # one, by the same reading and the same refusals. No launch HEAD is known for a repository the Repo line did
        # not name, so the push reads only "ahead of its upstream".
        pushes = pushes + push_named_repos(project_dir, session_id, cfg, {
            **finish, "push_repos": [{"repo": returned["consumer"], "head_at_launch": None}]}, name)
    done = {**finish, "ok": True, "outcome": "merged",
            "graph_state_observed": S._state_of(driver, database, task_id),
            "merge": {k: v for k, v in merge.items() if k != "writes"}, **({"push_repos": pushes} if pushes else {}),
            **({"parts": parts} if parts is not None else {})}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, done)
    GATE.resolve_at_landing(project_dir, driver, database, domain_config, session_id, done)
    if merge["undeclared_writes"]:
        click.echo(f"undeclared writes by {task_id[:8]}: "
                   f"{', '.join(merge['undeclared_writes'])}", err=True)
    click.echo(f"merged {task_id[:8]} {extra['branch']} at {merge['commit'][:8]} "
               f"(attempt {merge['attempts']}, regated={merge['regated']})")
    S._notify(project_dir, session_id, cfg, done, name,
              outcome=BREAKER_MERGED if finish.get("breaker") else "merged")
    # FRICTION-002 Part B: the merged task's worktree is removed by the sweep, which keeps the branch.
    sweep_at_finish(project_dir, session_id, merge, finish, removals)
    S._record_and_push(project_dir, config, cfg)


#: SEL-111 Part A: the outcome, and the block reason's first word, of a merge whose launch did not record every Part.
PARTS_NOT_IN_MERGE = "parts_not_in_merge"


@STEPS.timed()
def parts_reading(project_dir: Path, cfg: dict, finish: dict, events: list | None = None,
                  session_head: str | None = None) -> dict | None:
    """SEL-111 Part A: `stations.parts_in_merge` for the task the merge just landed, read after the fast-forward from
    the primary's task file and store. None when the task declares no `**Parts:**` header, or one that does not parse
    (registration refuses that since SEL-011; the rule does not guess at it), so nothing changes for such a task.

    A branch counts as landed when it still exists and `git merge-base --is-ancestor <branch> <main>` holds, or, SEL-233
    (AD-034 ADDENDUM 42, answering factory filing b155487f), when every commit of it has its patch on main by
    `completion_gate.branch_on_main` (`git cherry`): a resume that cherry-picked a cut-off launch's commits landed that
    launch's Part, as R41 already reads it (SEL-135: one "landed on main" definition). A branch the sweep deleted is
    read by its launch's finish outcome instead (`stations.LANDED_OUTCOMES`).

    SEL-298 (AD-037-R38): the Stop gate asks for the same reading before the merge, with the `events` it already read,
    so the session is told of exactly what this would block on. `session_head` is that session's HEAD: the merge will
    put its commits on main, so a branch it already carries (merged in, or cherry-picked) counts as landed there."""
    from seldon.core import stations as QS
    from seldon.core.completion_gate import branch_on_main
    from seldon.core.events import read_events
    task_path = Path(project_dir) / finish["source_file"]
    if not task_path.is_file():
        return None
    parsed = QS.parse_parts(task_path.read_text(encoding="utf-8", errors="surrogateescape"))
    if not parsed["declared"] or not parsed["parts"]:
        return None
    landed_on = [cfg["branch"], *([session_head] if session_head else [])]

    def contained(branch: str) -> bool:
        if WT.git(project_dir, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").returncode != 0:
            return False
        if any(WT.git(project_dir, "merge-base", "--is-ancestor", f"refs/heads/{branch}", tip).returncode == 0
               for tip in landed_on):
            return True
        # SEL-233: not an ancestor, so read patch equivalence; any `+` commit (no patch on main) keeps the Part out.
        return any(branch_on_main(Path(project_dir), tip, branch)[0] for tip in landed_on)

    events = read_events(project_dir) if events is None else events
    out = QS.parts_in_merge(events, finish["task_id"], finish.get("child_session_id"), parsed["parts"], contained,
                            branch=finish.get("branch"))
    # SEL-386 (AD-037-R39): still missing, and said to be left on purpose. Absent when no missing Part was.
    left = QS.parts_left(events, finish["task_id"], out["launch_child_session_id"])
    left = {name: left[name] for name in out["missing"] if name in left}
    return {**out, **({"left": left} if left else {})}


def _left_on_purpose(parts: dict | None) -> bool:
    """Whether every Part the merge lacks was left on purpose. One that was not keeps the redrive as the remedy."""
    return bool((parts or {}).get("missing")) and all(m in (parts.get("left") or {}) for m in parts["missing"])


def _finish_merged_parts_missing(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name,
                                 merge, state, parts: dict, removals: list | None = None) -> None:
    """SEL-111 Part A: merged, but a declared Part has no `part_complete` in the merging launch or in an earlier launch
    whose branch landed. The merge stands (the RESULT on main is a true record of what the round did); the task is
    blocked `parts_not_in_merge` naming the missing Parts, never completed, and its return is neither filed nor closed
    (Part B: a filing is answered when its answer is on main). The fix is a redrive: the next launch records the
    missing Parts, and this launch's Parts count then, because its finish says it landed.

    SEL-386 (AD-037-R39): when the session recorded every missing Part as left on purpose, a redrive would stop at the
    same place, so the reason names the task that carries the rest, or says that one is owed (`settle_left_parts`)."""
    task_id = finish["task_id"]
    missing = ", ".join(parts["missing"])
    update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                    properties={MERGE_PROPERTY: "merged"}, actor=S.ACTOR, authority="accepted",
                    session_id=session_id)
    reason = (f"{D.BLOCK_REASON_PREFIX}{PARTS_NOT_IN_MERGE} (merged): Part(s) {missing} of the **Parts:** header have "
              f"no part_complete in the merging launch or in any earlier launch whose branch is on main; the merge "
              f"stands and the task is not complete")
    if _left_on_purpose(parts):
        reason = D.left_block_reason(task_id, [
            {"part": m, "reason": parts["left"][m]["reason"], "done": [], "gone": [],
             "open": [c for c in [parts["left"][m]["carried_by"]] if c]} for m in parts["missing"]])
    S._block(project_dir, driver, database, domain_config, session_id, task_id, state, finish.get("exit_code"),
             finish["log_path"], reason=reason)
    done = {**finish, "ok": False, "outcome": PARTS_NOT_IN_MERGE, "parts": parts,
            "graph_state_observed": S._state_of(driver, database, task_id),
            "merge": {k: v for k, v in merge.items() if k != "writes"}}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, done)
    GATE.resolve_at_landing(project_dir, driver, database, domain_config, session_id, done)
    click.echo(f"MERGED {task_id[:8]} {finish.get('branch')} at {merge['commit'][:8]}, but Part(s) {missing} were not "
               f"recorded by the launch that merged, so it is blocked {PARTS_NOT_IN_MERGE}, not completed (SEL-111). "
               + (f"{reason.removeprefix(D.BLOCK_REASON_PREFIX)}" if _left_on_purpose(parts) else
                  f"Fix: `seldon dispatch redrive {task_id[:8]}`"), err=True)
    S._notify(project_dir, session_id, cfg, {**done, "wall_clock_s": done.get("wall_clock_s") or 0}, name,
              outcome=PARTS_NOT_IN_MERGE)
    sweep_at_finish(project_dir, session_id, merge, finish, removals)
    S._record_and_push(project_dir, config, cfg)


def _landing_edges(events: list, task_id: str, since: str) -> list:
    """The tasks a `lands` edge written since `since` joins to `task_id` and that stand unremoved, oldest first. An edge
    of an earlier block belongs to a replay of that block, whose completion says nothing of a Part left since."""
    from seldon.core import filing as F
    out: list = []
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") not in ("link_created", "link_removed") or p.get("rel_type") != F.LANDS_REL \
                or p.get("to_id") != task_id or (e.get("timestamp") or "") < since:
            continue
        if e["event_type"] == "link_removed":
            out = [x for x in out if x != p.get("from_id")]
        elif p.get("from_id") not in out:
            out.append(p.get("from_id"))
    return out


def settle_left_parts(project_dir, driver, database, domain_config, session_id) -> list:
    """SEL-386 (AD-037-R39; factory filing 436c8ed4): for each task this dispatcher merged and blocked for Parts its
    session left on purpose, end the block when the tasks that carry them have completed, else keep its reason true.

    A Part is carried by the task its `part_left` record names, or by one registered or linked since the block with a
    `lands` edge to it (`**Lands:**`). When every missing Part has a completed carrier the task is superseded by it,
    which hands on any filing still open (SEL-342); it is never completed, because its Parts are not in its merges
    (SEL-111). A carrier that was withdrawn, superseded or rejected carries nothing, and the reason says so. The edge of
    a recorded carrier is written here, so the queue (c2, `finished_first`) and the held notice read one relation.

    Only the dispatcher's own block is touched, as in `complete_returned`. Returns `{task_id, ended, by | reason |
    error}` for each task read. Called with the pass lease held."""
    from seldon.core import filing as F
    from seldon.core.artifacts import transition_task
    from seldon.core.completion_gate import blocked_after, newest_finish
    from seldon.core.cross_project import SATISFIED_STATES
    from seldon.core.events import read_events

    with driver.session(database=database) as s:
        rows = [dict(r) for r in s.run(
            "MATCH (t:ResearchTask {state: 'blocked'}) WHERE t.block_reason STARTS WITH $opening "
            "RETURN t.artifact_id AS id, t.block_reason AS reason ORDER BY t.created_at",
            opening=f"{D.BLOCK_REASON_PREFIX}{D.LEFT_OPENING}")]
    out = []
    for row in rows:
        task_id, events = row["id"], read_events(project_dir)
        try:
            finish = newest_finish(events, task_id)
            parts, block = ((finish or {}).get("payload") or {}).get("parts"), RD._last_block_event(events, task_id)
            if not _left_on_purpose(parts) or blocked_after(events, task_id, finish) \
                    or (block or {}).get("actor") != S.ACTOR or RD.held_by_hand(events, task_id):
                continue
            named = {m: (parts["left"][m]["carried_by"] or {}).get("task_id") for m in parts["missing"]}
            edges = _landing_edges(events, task_id, block["timestamp"])
            ids = {i for i in [*named.values(), *edges] if i}
            with driver.session(database=database) as s:
                found = {r["task_id"]: dict(r) for r in s.run(
                    "MATCH (t:ResearchTask) WHERE t.artifact_id IN $ids RETURN t.artifact_id AS task_id, "
                    "t.name AS name, t.state AS state", ids=sorted(ids))}
            readings = []
            for m in parts["missing"]:
                mine = [named[m]] if named[m] else []
                mine += [i for i in edges if i not in named.values()]
                carriers = [found.get(i) or {"task_id": i, "name": None, "state": None} for i in mine]
                done = [c for c in carriers if c["state"] in SATISFIED_STATES]
                gone = [c for c in carriers if c["state"] is None
                        or c["state"] in F.LANDING_ENDED_STATES and c not in done]
                readings.append({"part": m, "reason": parts["left"][m]["reason"], "done": done, "gone": gone,
                                 "open": [c for c in carriers if c not in done and c not in gone]})
            unlinked = {c["task_id"] for r in readings for c in r["open"]} - set(edges)
            for carrier in sorted(unlinked):
                F.write_lands_edges(project_dir=project_dir, driver=driver, database=database,
                                    domain_config=domain_config, task_id=carrier,
                                    targets=[{"task_id": task_id, "via": "part"}], actor=S.ACTOR,
                                    session_id=session_id)
            if all(r["done"] for r in readings):
                by = readings[-1]["done"][0]
                said = "; ".join(f"Part {r['part']} by {D.carrier_words(r['done'][0])}" for r in readings)
                for line in transition_task(
                        project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                        artifact_id=task_id, current_state="blocked", new_state="superseded", actor=S.ACTOR,
                        session_id=session_id, superseded_by=by["task_id"], compare=True,
                        terminal_reason=f"what it left undone on purpose is done: {said} (AD-037-R39)",
                        guard=RD.unless_held(project_dir, task_id)):
                    click.echo(line)
                click.echo(f"ended {task_id[:8]}: what it left undone on purpose is done: {said} (AD-037-R39)")
                out.append({"task_id": task_id, "ended": True, "by": by["task_id"]})
                continue
            reason = D.left_block_reason(task_id, readings).strip()
            if reason != row["reason"]:
                set_block_reason(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                                 current_state="blocked", block_reason=reason, actor=S.ACTOR, session_id=session_id)
                click.echo(f"{task_id[:8]} stays blocked: {reason}", err=True)
            out.append({"task_id": task_id, "ended": False, "reason": reason})
        except Exception as exc:                                    # noqa: BLE001  (said; the next pass reads it again)
            out.append({"task_id": task_id, "ended": False, "error": f"{type(exc).__name__}: {exc}"})
            click.echo(f"{task_id[:8]} is blocked for a Part left on purpose; not settled on this pass: "
                       f"{type(exc).__name__}: {str(exc)[:300]}", err=True)
    return out


#: SEL-114 (AD-037-R29): the paths whose change at a merge in seldon's own checkout ends the pass that made it.
OWN_CODE_PATHS = ("seldon/", "pyproject.toml")
OWN_CONFIG_PATHS = ("seldon.yaml",)


def own_code_moved(project_dir, writes) -> list:
    """The merge's paths that change the code or configuration this process runs, when `project_dir` is the checkout
    its code comes from (seldon's own; a release names it as its source). `[]` in any other project: a consumer's
    `seldon.yaml` is read by the release it runs, which a merge there does not change."""
    from seldon import release as REL
    if Path(project_dir).resolve() != Path(REL.source_checkout()).resolve():
        return []
    return sorted(w for w in writes or [] if w.startswith(OWN_CODE_PATHS) or w in OWN_CONFIG_PATHS)


def sweep_after_merge(project_dir, session_id, merge: dict, finish: dict | None = None,
                      removals: list | None = None) -> list:
    """The sweep after a merge, unless the merge changed the code or configuration this pass runs (AD-037-R29).

    On 2026-11-29 and 11-30 seldon's own pass merged a task that added a `dispatch.stations` key with the code that
    reads it, then loaded the merged `seldon.yaml` here with the code it started with and exited 1 on "unknown
    key(s)". The merge is recorded and pushed by the caller; the sweep, and any further reading of the tree, is the next
    pass's, which starts on the merged code (or, once released, on the release that includes it).

    SEL-313 (AD-034-R76): with `removals`, a supervisor's list, nothing is removed here. The launch's tree and folder are
    claimed, so that a pass leaves them alone, and `remove_after_release` removes them once the pass lease is back: on
    2026-12-25 they were most of the median 147 s a finish held the lease every launch needs. A pass that merged (`removals`
    None) sweeps here as before: the lease is its own, and it holds it until it ends."""
    moved = own_code_moved(project_dir, merge.get("writes"))
    if moved:
        click.echo(f"sweep: not run: this merge changed what this pass runs ({', '.join(moved[:5])}"
                   f"{' ...' if len(moved) > 5 else ''}); the sweep is the next pass's (AD-037-R29)")
        return []
    if removals is not None:
        try:
            removals.append(D.claim_removal(project_dir, D.load_dispatch_config(project_dir),
                                            finish["child_session_id"]))
        except (OSError, D.LeaseHeld) as exc:
            click.echo(f"sweep: the merged tree is left to the next pass: its removal could not be claimed "
                       f"({type(exc).__name__}: {exc})", err=True)
        return []
    swept = sweep(project_dir, session_id)
    sweep_scratch(project_dir, session_id)          # SEL-283: the merged launch's folder goes with its tree
    return swept


def sweep_at_finish(project_dir, session_id, merge: dict, finish: dict, removals: list | None) -> None:
    """`sweep_after_merge`, for a finish that still has its merge to push. SEL-352 (AD-034-R79): when main's settings do
    not load the merge was gated under the session's; the sweep loads main's again, and its error is said here and
    left to the next pass, where raised it would keep recorded work from being pushed."""
    import yaml
    try:
        sweep_after_merge(project_dir, session_id, merge, finish=finish, removals=removals)
    except (D.DispatchConfigError, yaml.YAMLError) as exc:
        click.echo(f"sweep: the merged tree is left to the next pass: main's settings do not load "
                   f"({type(exc).__name__}: {exc})", err=True)


@STEPS.timed("removals")
def remove_after_release(project_dir, config, session_id, removals: list) -> None:
    """SEL-313 (AD-034-R76): what `sweep_after_merge` claimed, removed by the finish that holds no lease any more.

    Only the claimed launch's own tree and folder, by the sweeps' own tests: outside the pass lease another launch's are
    a pass's to judge. Reported, not raised: the merge is recorded and pushed, and the next pass sweeps what stays.

    Where the store is in the tree, the removal records come after the finish's commit and would leave it modified, which
    c7 reads as a dirty tree for the whole queue. They are committed as any line written without the lease is
    (`D.commit_journal_append`): only while nobody holds it, and never by taking it, so the pass just asked for is not
    turned away. A holder's own commit, or the next pass's (AD-038-R1), takes them otherwise; the next push carries them."""
    while removals:
        claim = removals.pop(0)
        child = claim.extra["child_session_id"]
        try:
            sweep(project_dir, session_id, only=child)
            sweep_scratch(project_dir, session_id, only=child)
            D.commit_journal_append(project_dir, config, by="a finish that gave the pass lease back", actor=S.ACTOR)
        except Exception as exc:                                        # noqa: BLE001
            click.echo(f"sweep: the merged tree is left to the next pass: {type(exc).__name__}: {exc}", err=True)
        finally:
            D.release_removal(claim)


@STEPS.timed("return")
def file_return_at_merge(project_dir: Path, config: dict, finish: dict) -> dict | None:
    """The merged task's return (AD-036-R16): None for a task that answers nothing; otherwise
    `{status, rel_path, consumer}` when it is filed (by the session, or here), or `{refusal}` when it cannot be.

    Read from the primary checkout after the fast-forward, so the task file and its RESULT are what main holds. An
    unreadable consumer (its graph down, its checkout gone) is a refusal carrying the error, as c17 reads an
    unreadable cross-project wait as "not ready": the task is blocked with it, never completed on a guess.
    """
    try:
        return _file_return_at_merge(project_dir, config, finish)
    except Exception as exc:                                        # noqa: BLE001  (recorded as the block reason)
        from seldon.core.returns import RETURN_UNFILED
        return {"refusal": f"{RETURN_UNFILED}: the return could not be read or written "
                           f"({type(exc).__name__}: {str(exc)[:300]})"}


def _file_return_at_merge(project_dir: Path, config: dict, finish: dict) -> dict | None:
    from seldon.core import returns as RT
    task_path = project_dir / finish["source_file"]
    if not task_path.is_file():
        return None
    # SEL-342 (filing a5da8238): what the task answers is its header and its record, which holds a filing its session
    # named with `seldon cc return --answers` and one carried from a task it replaced. Read before either is judged
    # absent; a header that does not parse is `completion_refusal`'s to name.
    text = task_path.read_text(encoding="utf-8", errors="replace")
    if RT.answers_nothing(text, config, finish["task_id"]):
        return None
    if RT.completion_refusal(project_dir, config, task_path, finish["task_id"]) is None:
        answered = RT.resolve_answers(text, project_dir, config, task_id=finish["task_id"])
        out = {"status": "filed_by_session", "consumer": str(answered.root)}
        # SEL-111 Part B (AD-036-R17 as amended by AD-036 ADDENDUM 24): the session's return was written on its branch,
        # so the filings it answers waited for this merge; they close now. A closing that fails does not undo a filed
        # return: it is recorded on the finish and said, and `seldon cc return <task>` re-run on main closes them.
        # SEL-135 (REVIEW-012 F-03): any failure, not only a `ReturnError`. A driver or transition error from
        # `_recorded_answers` or `_close_each` reached the outer catch-all, which blocked the merged task
        # `return_unfiled` although its return is filed. The outer refusal stays for reading the return itself.
        try:
            out["filings_closed"] = RT.close_at_merge(project_dir, config, task_path, finish["task_id"],
                                                      actor=S.ACTOR, emit=click.echo)
        except Exception as exc:                                    # noqa: BLE001  (recorded on the finish, and said)
            named = str(exc) if isinstance(exc, RT.ReturnError) else f"{type(exc).__name__}: {exc}"
            out["close_error"] = named[:400]
            click.echo(f"return of {finish['task_id'][:8]} is filed, but its filings did not close at the merge: "
                       f"{named}. Fix: `seldon cc return {finish['source_file']}` on main", err=True)
        return out
    try:
        out = RT.write_return(project_dir, config, task_path, finish["task_id"],
                              result_path=project_dir / finish["result_path"], actor="cc")
    except RT.ReturnError as exc:
        return {"refusal": f"{RT.RETURN_UNFILED}: {exc}"}
    refusal = RT.completion_refusal(project_dir, config, task_path, finish["task_id"])
    result = {"status": out["status"], "rel_path": out["rel_path"], "consumer": out["consumer"],
              "artifact_id": out.get("artifact_id")}
    if refusal:
        result["refusal"] = refusal
    else:
        click.echo(f"return filed for {finish['task_id'][:8]}: {out['consumer']}/{out['rel_path']}")
    return result


def unfiled_block_reason(refusal: str) -> str:
    """SEL-083 (REVIEW-006 F-07): the block reason of a merged task whose return is not filed, written as every other
    dispatcher block reason is: the writer's `D.BLOCK_REASON_PREFIX`, then the outcome (`return_unfiled`), then its
    detail, so `D.held_remedy` reads the outcome first. Before, this site wrote `dispatcher: merged, ...` by hand and
    the ring told the operator to redrive merged work.

    SEL-331 (REVIEW-023 F-01): the text returned is the text stored. Every write of a block's reason strips it
    (`artifacts.set_block_reason`), and a cut ending in a space made `complete_returned` see a change on every pass."""
    from seldon.core import returns as RT
    detail = refusal.removeprefix(f"{RT.RETURN_UNFILED}: ")
    return f"{D.BLOCK_REASON_PREFIX}{RT.RETURN_UNFILED} (merged): {detail[:400]}".strip()


def _finish_merged_unreturned(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name,
                              merge, state, refusal, removals: list | None = None) -> None:
    """Merged, but its return cannot be filed: the task is blocked with the refusal as its reason, never completed.

    The merge stands (main holds it). What is missing is the consumer's half, and `completed` would tell the
    consumer's dispatcher nothing; a blocked task with the reason is what the operator and `seldon go` read. The fix
    is `seldon cc return <task>`; the next pass then completes it (`complete_returned`, SEL-328), or
    `seldon cc complete <task>` does at once (blocked walks to completed)."""
    task_id = finish["task_id"]
    update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                    properties={MERGE_PROPERTY: "merged"}, actor=S.ACTOR, authority="accepted",
                    session_id=session_id)
    S._block(project_dir, driver, database, domain_config, session_id, task_id, state, finish.get("exit_code"),
             finish["log_path"], reason=unfiled_block_reason(refusal))
    done = {**finish, "ok": False, "outcome": "return_unfiled", "graph_state_observed": S._state_of(
        driver, database, task_id), "merge": {k: v for k, v in merge.items() if k != "writes"}}
    S._emit(project_dir, session_id, D.EVENT_FINISHED, done)
    GATE.resolve_at_landing(project_dir, driver, database, domain_config, session_id, done)
    click.echo(f"MERGED {task_id[:8]} but its return is not filed, so it is blocked, not completed: {refusal}. Fix: "
               f"`seldon cc return {finish['source_file']}`; the next pass then completes it, or `seldon cc complete "
               f"{finish['source_file']}` does at once", err=True)
    S._notify(project_dir, session_id, cfg, {**done, "wall_clock_s": done.get("wall_clock_s") or 0}, name,
              outcome="return_unfiled")
    sweep_at_finish(project_dir, session_id, merge, finish, removals)
    S._record_and_push(project_dir, config, cfg)


def complete_returned(project_dir, config, driver, database, domain_config, session_id, cfg) -> list:
    """SEL-328 (AD-034-R41 as amended by ADDENDUM 59; factory filing 454661b4): complete each task this dispatcher
    merged and then blocked `return_unfiled (merged)`, once its return is filed.

    What the finish would have done, by code and with no session: its filings are closed (`returns.close_at_merge`), it
    is walked to `completed` through R41's guard, which records the merge its finish names, and its RESULT's
    `Recall used:` line is read. The filings first: a closing that fails leaves the task held, so the next pass tries
    both again, where a completed task is never looked at again.

    Only the dispatcher's own block is read: its reason is the one `_finish_merged_unreturned` writes, the dispatcher
    made the newest move into `blocked`, and that move is the finish's. When the act is refused, the reason becomes the
    present refusal, written only when it differs. A consumer that cannot be read, its graph down or its checkout not
    there (SEL-331), says nothing new, so nothing is written.

    Returns `{task_id, completed, refusal | error}` for each task read. Called with the pass lease held."""
    from seldon.core import recall as RC
    from seldon.core import returns as RT
    from seldon.core.completion_gate import blocked_after, newest_finish, r41_completion
    from seldon.core.events import read_events
    from seldon.core.redrive import _last_block_event

    with driver.session(database=database) as s:
        rows = [dict(r) for r in s.run(
            "MATCH (t:ResearchTask {state: 'blocked'}) WHERE any(p IN $openings WHERE t.block_reason STARTS WITH p) "
            "RETURN t.artifact_id AS id, t.block_reason AS reason ORDER BY t.created_at",
            openings=[f"{D.BLOCK_REASON_PREFIX}{RT.RETURN_UNFILED} (merged)",
                      f"{D.BLOCK_REASON_PREFIX}{D.BLOCK_REASON_MERGED_LEGACY}{RT.RETURN_UNFILED}"])]
    out = []
    for row in rows:
        task_id, events = row["id"], read_events(project_dir)
        event = newest_finish(events, task_id)
        finish = (event or {}).get("payload") or {}
        if finish.get("outcome") != RT.RETURN_UNFILED or blocked_after(events, task_id, event) \
                or (_last_block_event(events, task_id) or {}).get("actor") != S.ACTOR:
            continue
        task_path = Path(project_dir) / finish["source_file"]
        refusal = None
        try:
            owed = RT.completion_refusal(project_dir, config, task_path, task_id, raise_unreadable=True)
            if owed:
                refusal = unfiled_block_reason(owed)
            else:
                why = r41_completion(project_dir, config, task_id, "blocked", None)[1]
                if why is None:
                    try:
                        RT.close_at_merge(project_dir, config, task_path, task_id, actor=S.ACTOR, emit=click.echo)
                    except RT.ReturnError as exc:
                        why = f"the filing it answers did not close: {exc}"
                if why:
                    refusal = unfiled_block_reason(f"{D.RETURN_IS_FILED}{why}")
            if refusal:
                if refusal != row["reason"]:
                    set_block_reason(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                                     current_state="blocked", block_reason=refusal, actor=S.ACTOR,
                                     session_id=session_id)
                    click.echo(f"{task_id[:8]} stays blocked: {refusal}", err=True)
                out.append({"task_id": task_id, "completed": False, "refusal": refusal})
                continue
            stamp = plan_update_artifact(project_dir=project_dir, driver=driver, database=database,
                                         artifact_id=task_id, properties={"completed_at": S._now()}, actor=S.ACTOR,
                                         authority="accepted", session_id=session_id)
            walk_to_completed(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                              artifact_id=task_id, current_state="blocked", actor=S.ACTOR, session_id=session_id,
                              before=[stamp], compare=True, guard=RD.unless_held(project_dir, task_id))
        except Exception as exc:                                    # noqa: BLE001  (said; the next pass reads it again)
            out.append({"task_id": task_id, "completed": False, "error": f"{type(exc).__name__}: {exc}"})
            click.echo(f"{task_id[:8]} is merged and held for its return; not completed on this pass: "
                       f"{type(exc).__name__}: {str(exc)[:300]}", err=True)
            continue
        out.append({"task_id": task_id, "completed": True})
        click.echo(f"completed {task_id[:8]}: its return is filed, and its finish merged it at "
                   f"{finish['merge']['commit'][:8]} (AD-034-R41 as amended by ADDENDUM 59)")
        used = RC.used_at_merge(project_dir, task_id, finish["result_path"])
        if used is not None:
            RC.record_used(project_dir, used, actor=S.ACTOR, session_id=session_id)
    return out


@STEPS.timed()
def push_named_repos(project_dir, session_id, cfg, finish: dict, name: str) -> list:
    """Push main in each repository the task's Repo line named whose HEAD moved during the session (AD-034-R12).

    Prior art: git-push(1) `--recurse-submodules=on-demand`, which pushes every submodule whose commits the
    superproject's push needs and aborts when one cannot be pushed; here the other repositories are siblings named by
    the task, not submodules, and a refusal there does not undo this repository's merge, which has already happened.
    One line per repository; a refusal (`D.CROSS_REPO_REFUSALS`, a dirty tree among them) alarms through the notify
    channel, once per finish, naming every refused repository.
    """
    out = []
    for entry in finish.get("push_repos") or []:
        res = D.push_cross_repo(entry, cfg["cross_repo_branch"])
        out.append(res)
        repo = Path(res["repo"]).name
        if res["push"] == "pushed":
            click.echo(f"push: {repo} pushed {res['ahead']} commit(s)")
        elif res["push"] in D.CROSS_REPO_REFUSALS:
            detail = (", ".join(res.get("dirty_paths") or []) or res.get("branch") or res.get("stderr")
                      or res.get("error") or "")
            click.echo(f"push REFUSED in {repo} ({res['push']}){': ' + detail if detail else ''}", err=True)
        else:
            click.echo(f"push: {repo} {res['push']}")
    refused = [r for r in out if r["push"] in D.CROSS_REPO_REFUSALS]
    if refused:
        message = (f"cross-repo push refused for {name}: "
                   + "; ".join(f"{Path(r['repo']).name} {r['push']}" for r in refused))
        S._run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": str(finish["task_id"]), "SELDON_NOTIFY_TASK_NAME": str(name),
            "SELDON_NOTIFY_OK": "false", "SELDON_NOTIFY_OUTCOME": CROSS_REPO_PUSH_REFUSED,
            "SELDON_NOTIFY_MESSAGE": message, "SELDON_NOTIFY_RESULT_PATH": finish["result_path"],
            "SELDON_NOTIFY_LOG_PATH": finish["log_path"],
            "SELDON_NOTIFY_WALL_SECONDS": str(finish.get("wall_clock_s") or 0),
        }, task_id=finish["task_id"], label=CROSS_REPO_PUSH_REFUSED)
    return out


def held_cross_repo(entry: dict) -> dict:
    """An unmerged finish pushes nothing elsewhere (the same rule as its own repository's main), and says so with the
    HEAD it would have pushed, so a reader sees a sibling left ahead of its origin."""
    repo = Path(entry["repo"])
    head = WT.rev(repo, "HEAD") if (repo / ".git").exists() else None
    moved = head is not None and head != entry.get("head_at_launch")
    return {"repo": entry["repo"], "head_at_launch": entry.get("head_at_launch"), "head_at_finish": head,
            "push": "held_unmerged" if moved else "unmoved"}


@STEPS.timed()
def _finish_unmerged(project_dir, config, driver, database, domain_config, session_id, cfg,
                     finish, name, outcome, merge=None) -> None:
    """Under the pass lease: a worktree task that will not merge. Blocked, never retried
    (DN-006 decision 4), its worktree left where it is. `merge_blocked` also writes an Issue
    naming the files and sets the task's `dispatch_merge` (decision 3)."""
    task_id = finish["task_id"]
    record = {**finish, "ok": False, "outcome": outcome}
    if finish.get("push_repos"):
        record["push_repos"] = [held_cross_repo(e) for e in finish["push_repos"]]
    if merge is not None:
        record["merge"] = merge
    state = S._state_of(driver, database, task_id)
    if state == "completed":
        # The session ran `seldon cc complete` against the worktree instruction, and
        # `completed` has no edge back to `blocked`: the graph says done for work that is not
        # on main. Recorded on the finish and in the Issue, never left implicit.
        record["graph_completed_unmerged"] = True
    # SEL-042 (AD-034-R25): a hard-stopped task is blocked with the stop's own reason (`hard_stopped: disk_ceiling`).
    label = (f"{HARD_STOPPED}: {', '.join(str(r) for r in finish['hard_stop']['reasons'])}"
             if outcome == HARD_STOPPED else
             f"{SESSION_STOPPED}: {'; '.join(str(r) for r in finish['andon']['reasons'])}"[:300]
             if outcome == SESSION_STOPPED else
             f"{UL.USAGE_LIMIT}: {(finish.get('usage_limit') or {}).get('rate_limit_type')} refused until "
             f"{(finish.get('usage_limit') or {}).get('resets_at')}"
             if outcome == UL.USAGE_LIMIT else outcome)
    # AD-035 ADDENDUM 05: a launch never falls back to another model, so a refused model ends the session, and the block,
    # the kept record and the notification name the model. SEL-373: under any outcome, after the outcome's own words. The
    # outcome stays the first word, because it says what answers the block (a regate, a redrive, a reset).
    refused = (finish.get("model_receipt") or {}).get("refused")
    unavailable = (f"{S.models.UNAVAILABLE}: the vendor refused {refused['model']} ({refused['status']}); "
                   f"no other model was used") if refused else None
    if refused:
        label = f"{label}: {unavailable}"
    S._emit(project_dir, session_id, D.EVENT_FINISHED, record)
    S._block(project_dir, driver, database, domain_config, session_id, task_id, state,
             finish.get("exit_code"), finish["log_path"],
             reason=S.block_reason(label, finish.get("exit_code"), finish["log_path"]))
    reason = (merge or {}).get("reason") or label
    if outcome == "stop_gate_unpassed":
        reason = f"stop_gate_unpassed: {(finish.get('stop_gate') or {}).get('why')}"
    if refused and unavailable not in reason:
        reason = f"{reason}; {unavailable}"
    _record_kept(project_dir, session_id, finish, outcome, reason)
    if outcome == HARD_STOPPED:
        # SEL-170 ADDENDUM 01 section 2: a session stopped at the spend kill point gets one read-only investigation.
        _file_spend_investigation(project_dir, config, cfg, driver, database, session_id, record)
    _reconcile_at_finish(project_dir, config, driver, database, domain_config, session_id, finish, outcome)
    after = S._state_of(driver, database, task_id)
    if state == after == "in_progress":        # moved by another hand meanwhile is not a failed block (`S._block`)
        click.echo(f"BLOCK FAILED for {task_id[:8]}: the task is still {after}; the next "
                   f"pass will find its lease released and try again", err=True)
    if record.get("graph_completed_unmerged"):
        click.echo(f"GRAPH SAYS COMPLETED for {task_id[:8]}, whose branch did not merge",
                   err=True)
    kept = bool(finish.get("worktree")) and (project_dir / finish["worktree"]).exists()
    if outcome == "merge_blocked":
        update_artifact(project_dir=project_dir, driver=driver, database=database,
                        artifact_id=task_id, properties={MERGE_PROPERTY: "merge_blocked"},
                        actor=S.ACTOR, authority="accepted", session_id=session_id)
        issue = _merge_issue(project_dir, driver, database, domain_config, session_id,
                             task_id, name, finish,
                             {**merge, "graph_completed_unmerged":
                              bool(record.get("graph_completed_unmerged"))})
        click.echo(f"MERGE BLOCKED {task_id[:8]} ({merge['reason']}): "
                   f"{', '.join(merge['files']) or '-'}; worktree {finish['worktree']} "
                   f"{'kept' if kept else 'absent'}; "
                   f"issue {issue[:8]}", err=True)
    else:
        click.echo(f"finished {task_id[:8]} {outcome} exit={finish.get('exit_code')} "
                   f"result={finish.get('result_present')} -> {after}; worktree "
                   f"{finish['worktree']} {'kept' if kept else 'never created'}", err=True)
    S._notify(project_dir, session_id, cfg, {**record, "wall_clock_s": record["wall_clock_s"]
                                             or 0}, name, outcome=outcome, message=label if refused else None)
    S._record_and_push(project_dir, config, cfg)


def _file_spend_investigation(project_dir: Path, config: dict, cfg: dict, driver, database: str, session_id,
                              finish: dict) -> dict | None:
    """SEL-170 ADDENDUM 01 section 2: file the investigation of a session stopped at the spend kill point
    (`seldon.core.spend_investigation`), through `filing.file_task` (written, committed and registered under the
    filing lock, actor `dispatcher`), numbered under `DIAG`. Once per stopped session: the store's
    `spend_investigation_filed` and the filed task's own registration property are both read first. A failure is
    printed and recorded as `spend_investigation_refused`, never raised: the finish is already written, and this files
    work, it is not a gate. Returns what was done, or None for a finish that is not a spend kill."""
    from datetime import datetime, timezone

    from seldon.core import filing as F
    from seldon.core import numbering as N
    from seldon.core import qc as QCM
    from seldon.core import spend_investigation as SI
    from seldon.core import stations as QS
    from seldon.core.events import read_events
    if not SI._kill_reasons(finish):
        return None
    child = finish.get("child_session_id")
    try:
        q = (f"MATCH (t:ResearchTask) WHERE t.{SI.PROP_FOR} = $child RETURN t.artifact_id AS id LIMIT 1")
        with driver.session(database=database) as s:
            row = s.run(q, child=child).single()
        if row is not None:
            click.echo(f"spend investigation for {str(finish['task_id'])[:8]} already registered ({row['id'][:8]})",
                       err=True)
            return {"filed": False, "why": "already registered", "investigation_task_id": row["id"]}
        scfg = QS.load_stations_config(cfg)

        def file(content: str, name: str, properties: dict) -> dict:
            try:
                return F.file_task(project_dir, content, name=name, actor="dispatcher", session_id=session_id,
                                   properties=properties)
            except F.FilingError as exc:
                raise SI.FilingRefused(str(exc)) from exc
        out = SI.file_for_finish(
            finish, events=read_events(project_dir), project=QCM.repository_name(Path(project_dir)),
            token=N.allocate(project_dir, driver, database, SI.TOKEN_PREFIX)["token"],
            date=datetime.now(timezone.utc).date().isoformat(), model=scfg["spend_investigation_model"], file=file,
            emit=lambda t, pl: S._emit(project_dir, session_id, t, pl),
            # SEL-225: the investigation's Spend is its class's stored median when `qc.spend_points` holds one.
            points=((config or {}).get("qc") or {}).get(QCM.SPEND_POINTS_KEY))
    except Exception as exc:                                        # noqa: BLE001 - recorded, the finish stands
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"spend investigation NOT filed for {str(finish['task_id'])[:8]}: {error}", err=True)
        try:
            S._emit(project_dir, session_id, SI.EVENT_REFUSED, {"task_id": finish.get("task_id"),
                                                                "child_session_id": child, "reason": error})
        except Exception as rec_exc:                                # noqa: BLE001 - the store itself failed
            click.echo(f"spend_investigation_refused not recorded: {rec_exc}", err=True)
        return {"filed": False, "why": error}
    click.echo(f"spend investigation for {str(finish['task_id'])[:8]}: "
               + (f"filed {out.get('investigation_source_file')}" if out.get("filed") else out.get("why", "")),
               err=True)
    return out


def _merge_issue(project_dir, driver, database, domain_config, session_id, task_id, name,
                 finish, merge) -> str:
    files = merge.get("files") or []
    description = (
        f"Worktree task {name} ({task_id[:8]}) did not merge: {merge['reason']}. "
        + ("The graph shows the task completed, because the session ran `seldon cc "
           "complete`; its work is NOT on main. " if merge.get("graph_completed_unmerged")
           else "") +
        f"Files: {', '.join(files) or 'none named'}. "
        # SEL-163 (AD-034-R42 as amended by ADDENDUM 38): a red gate says whose red it is.
        + (f"The red is classed {merge['red_class'].get('class')}: {merge['red_class'].get('why')}. "
           if isinstance(merge.get("red_class"), dict) else "")
        + (f"Why: {merge['why']}. " if merge.get("why") else "") +
        f"The branch {finish['branch']} and the "
        f"worktree {finish['worktree']} are kept as the session left them; the dispatcher "
        f"resolves nothing (SEL-004 decision 3). To finish by hand: resolve in the worktree, "
        f"run the gate, fast-forward main, `seldon cc complete {finish['source_file']}`, "
        f"then `git worktree remove` and `seldon dispatch lease reap --task "
        f"{Path(finish['worktree']).name}` if the lease is still recorded.")
    issue_id = create_artifact(
        project_dir=project_dir, driver=driver, database=database,
        domain_config=domain_config, artifact_type="Issue",
        properties={"name": f"merge_blocked: {name}", "description": description,
                    "issue_type": "merge_blocked", "importance": "high", "urgency": "high",
                    "detection_method": "automated_check", "target": "content",
                    "files": files, "merge_reason": merge["reason"],
                    "worktree": finish["worktree"], "branch": finish["branch"]},
        actor=S.ACTOR, authority="accepted", session_id=session_id)
    create_link(project_dir=project_dir, driver=driver, database=database,
                domain_config=domain_config, from_id=issue_id, to_id=task_id,
                from_type="Issue", to_type="ResearchTask", rel_type="remediated_by",
                actor=S.ACTOR, authority="accepted", session_id=session_id)
    return issue_id


# ================================================================== kept and removed worktrees (FRICTION-002)

#: How much of a kept task's RESULT `worktree_kept` quotes as the session's own reason.
RESULT_REASON_CHARS = 300


def _result_reason(project_dir: Path, branch: str, result_rel: str) -> str | None:
    """The RESULT's first line of prose on the task's branch (headings and blank lines skipped), or None when the
    branch carries no RESULT: what the session itself said about how it ended."""
    data = WT.show(project_dir, branch, result_rel)
    if data is None:
        return None
    for line in data.decode("utf-8", "replace").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            return s[:RESULT_REASON_CHARS]
    return None


#: Who the reconcile's compensating writes and closures are by.
RECONCILE_ACTOR = "dispatcher"


def _live_nodes(driver, database: str, ids: set) -> dict:
    """`{id: {"state", "type", "props", "links"}}` as the live graph holds each artifact now; an absent id is left out.
    `links` are the node's outgoing `(from, REL, to)` edges to other artifacts, as `kept_events.log_state` keys them."""
    out = {}
    with driver.session(database=database) as s:
        for aid in sorted(ids):
            r = s.run("MATCH (a:Artifact {artifact_id: $id}) "
                      "OPTIONAL MATCH (a)-[r]->(b:Artifact) "
                      "RETURN properties(a) AS props, labels(a) AS labels, "
                      "collect([type(r), b.artifact_id]) AS links", id=aid).single()
            if r is None or r["props"] is None:
                continue
            props = dict(r["props"])
            out[aid] = {"state": props.get("state"),
                        "type": next((x for x in r["labels"] if x != "Artifact"), None),
                        "props": props,
                        "links": {(aid, t, b) for t, b in r["links"] if t and b}}
    return out


def _close_created_issue(project_dir, driver, database, domain_config, session_id, aid: str, node: dict,
                         note: str) -> dict:
    """A created Issue the discard closes: walked to `open` if it must be, then to `wont_fix` with `note`."""
    from seldon.core.artifacts import transition_state
    from seldon.core.kept_events import ISSUE_TO_OPEN
    state, walked = node.get("state"), []
    update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=aid,
                    properties={"resolution_notes": note}, actor=RECONCILE_ACTOR, authority="accepted",
                    session_id=session_id)
    for nxt in ISSUE_TO_OPEN.get(state, []) + ["wont_fix"]:
        transition_state(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                         artifact_id=aid, artifact_type="Issue", current_state=state, new_state=nxt,
                         actor=RECONCILE_ACTOR, authority="accepted", session_id=session_id)
        walked.append(f"{state} -> {nxt}")
        state = nxt
    return {"artifact_id": aid, "path": walked}


def reconcile_kept_events(project_dir: Path, config: dict, driver, database: str, domain_config, session_id,
                          finish: dict, outcome: str) -> dict | None:
    """SEL-034 Part B (AD-038-R25): the kept session's event lines main's store lacks reach it, or are discarded on
    record (`seldon.core.kept_events` states the rule and its prior art). Returns the record written, or None when the
    kept store holds nothing main lacks.

    Called at every kept finish, under the pass lease, before the finish's own record commit; and by
    `seldon dispatch reconcile-kept` for a tree kept before this build. Idempotent: a line main now holds, or one an
    earlier discard named, is not taken again."""
    from seldon.core import kept_events as K
    from seldon.core.events import read_events

    task_id = finish["task_id"]
    if not EV.store_in_tree(project_dir, config):
        return _withdraw_in_store(project_dir, config, driver, database, domain_config, session_id, finish, outcome)
    store = S._store_rel(config)
    lines = K.worktree_lines(project_dir, finish.get("worktree"), finish.get("branch"), store)
    missing = K.missing_from_main(project_dir, lines, store)
    if not missing:
        return None
    state = S._state_of(driver, database, task_id)
    base = {"task_id": task_id, "worktree": finish.get("worktree"), "branch": finish.get("branch"),
            "outcome": outcome, "task_state": state}
    malformed = [raw[:200] for raw, ev in missing if ev is None]
    if state not in K.DISCARD_STATES:
        K.append_raw(project_dir, store, [raw for raw, ev in missing if ev is not None])
        record = {**base, "count": len(missing) - len(malformed),
                  "event_ids": [ev.get("event_id") for _, ev in missing if ev is not None and ev.get("event_id")],
                  "store": store, "malformed": malformed}
        S._emit(project_dir, session_id, K.EVENT_RECONCILED, record)
        click.echo(f"reconcile: {record['count']} event line(s) of kept {finish.get('worktree')} union-merged into "
                   f"{store} ({outcome}; task {state})")
        return record
    parts = K.split(missing)
    K.append_raw(project_dir, store, [raw for raw, _ in parts["carried"]])
    stem = Path(finish.get("source_file") or finish.get("worktree") or task_id).stem
    evidence = K.write_evidence(project_dir, stem, parts["discarded"])
    logged = K.log_state(read_events(project_dir))
    name = _task_name(driver, database, task_id) or stem
    done, unreconciled, closed = _compensate_discard(project_dir, driver, database, domain_config, session_id,
                                                     task_id, name, state, parts, logged)
    committed = commit_paths_on_main(project_dir, [evidence],
                                     f"evidence: {len(parts['discarded'])} event line(s) of {name} discarded "
                                     f"({state}; SEL-034, AD-038-R25)\n\nThe kept worktree {finish.get('worktree')} "
                                     f"wrote them while its task was {state}; `events_discarded` names them.")
    record = {**base, "count": len(parts["discarded"]),
              "event_ids": [(ev or {}).get("event_id") for _, ev in parts["discarded"]],
              "evidence": evidence, "evidence_commit": committed.get("commit"),
              "carried_ids": [ev.get("event_id") for _, ev in parts["carried"]],
              "created": parts["created"], "issues_closed": closed, "compensations": done,
              "unreconciled": unreconciled, "malformed": malformed}
    S._emit(project_dir, session_id, K.EVENT_DISCARDED, record)
    click.echo(f"reconcile: {record['count']} event line(s) of kept {finish.get('worktree')} discarded to {evidence} "
               f"(task {state}); {len(record['carried_ids'])} carried, {len(done)} compensation(s), "
               f"{len(closed)} Issue(s) closed, {len(unreconciled)} unreconciled", err=bool(unreconciled))
    return record


def _withdraw_in_store(project_dir: Path, config: dict, driver, database: str, domain_config, session_id,
                       finish: dict, outcome: str) -> dict | None:
    """SEL-096 Part C (AD-040-R4): the kept finish's reconcile when the store lives in git's common directory.

    The session appended to the one shared store, so there is no branch copy to carry or discard. A task whose work is
    wanted needs nothing: its lines are already in the store. A withdrawn, superseded or rejected task's lines stay
    where they are, and one compensating `events_discarded` record names them (`withdrawn_in_store: true`); replay
    skips their effects (`sync.withdrawn_ids`), and AD-038-R25's compensation of the live graph is kept as it is.
    `events_discarded` is reused rather than a new type: its payload already names the discarded ids, every
    compensation and what was carried, and its replay meaning (those ids are not projected) is unchanged; only where
    the lines are differs, which the flag says.

    The session's lines are the store's lines carrying its `child_session_id` (the dispatcher sets `SELDON_SESSION_ID`
    for the session it launches) that act on an artifact (`kept_events.touched`). Lines on an artifact the session
    created are carried, as under the tracked placement: a node cannot be removed by an event. Idempotent: a line an
    earlier record withdrew is not withdrawn twice."""
    from seldon.core import kept_events as K
    from seldon.core.events import read_events
    from seldon.core.sync import WITHDRAWN_IN_STORE_KEY, withdrawn_ids

    task_id = finish["task_id"]
    state = S._state_of(driver, database, task_id)
    if state not in K.DISCARD_STATES:
        return None
    sid = finish.get("child_session_id")
    if not sid:
        raise ValueError(f"the kept finish of {task_id[:8]} names no child_session_id, so its session's lines in the "
                         f"shared store cannot be told from others' (SEL-096, AD-040-R4)")
    events = read_events(project_dir)
    already = withdrawn_ids(events)
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == K.EVENT_DISCARDED and p.get("task_id") == task_id:
            already.update(p.get("carried_ids") or [])
    mine = [(json.dumps(e, ensure_ascii=False), e) for e in events
            if e.get("session_id") == sid and K.touched(e) and e.get("event_id") not in already]
    if not mine:
        return None
    parts = K.split(mine)
    gone = {ev.get("event_id") for _, ev in parts["discarded"]}
    # What the log projects without the withdrawn lines: the state each compensation walks the live graph back to.
    logged = K.log_state([e for e in events if e.get("event_id") not in gone and e.get("event_id") not in already])
    stem = Path(finish.get("source_file") or finish.get("worktree") or task_id).stem
    name = _task_name(driver, database, task_id) or stem
    done, unreconciled, closed = _compensate_discard(project_dir, driver, database, domain_config, session_id,
                                                     task_id, name, state, parts, logged)
    record = {"task_id": task_id, "worktree": finish.get("worktree"), "branch": finish.get("branch"),
              "outcome": outcome, "task_state": state, "count": len(parts["discarded"]),
              "event_ids": [ev.get("event_id") for _, ev in parts["discarded"]],
              WITHDRAWN_IN_STORE_KEY: True, "placement": EV.PLACEMENT_COMMON_DIR, "child_session_id": sid,
              "evidence": None, "evidence_commit": None,
              "carried_ids": [ev.get("event_id") for _, ev in parts["carried"]],
              "created": parts["created"], "issues_closed": closed, "compensations": done,
              "unreconciled": unreconciled, "malformed": []}
    S._emit(project_dir, session_id, K.EVENT_DISCARDED, record)
    click.echo(f"reconcile: {record['count']} event line(s) of kept {finish.get('worktree')} withdrawn in the store "
               f"(task {state}); {len(record['carried_ids'])} carried, {len(done)} compensation(s), "
               f"{len(closed)} Issue(s) closed, {len(unreconciled)} unreconciled", err=bool(unreconciled))
    return record


def _compensate_discard(project_dir, driver, database, domain_config, session_id, task_id: str, name: str,
                        state: str, parts: dict, logged: dict) -> tuple:
    """AD-038-R25's compensation of the live graph for discarded lines: each effect still standing is walked back to
    the state `logged` (the log without them) holds, and each Issue the session created is closed `premise_false`.
    Returns `(done, unreconciled, closed)`; a compensation that fails is recorded in `unreconciled`, never raised."""
    from seldon.core import kept_events as K
    from seldon.core.artifacts import remove_link, transition_state

    ids = set().union(*(K.touched(ev) for _, ev in parts["discarded"] + parts["carried"] if ev is not None))
    live = _live_nodes(driver, database, ids | set(parts["created"]))
    plan = K.plan_compensations(parts["discarded"], logged, live)
    plan["unlinks"] += K.bridging_links(parts["carried"], parts["created"], live)
    done, unreconciled = [], list(plan["unreconciled"])

    def attempt(kind, row, fn, sink=done):
        try:
            fn()
            sink.append({"kind": kind, **row})
        except Exception as exc:                                    # noqa: BLE001 - recorded on the event, not lost
            unreconciled.append({**row, "kind": kind, "why": f"{type(exc).__name__}: {str(exc)[:300]}"})

    for row in plan["transitions"]:
        attempt("transition", row, lambda r=row: transition_state(
            project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
            artifact_id=r["artifact_id"], artifact_type=r["artifact_type"], current_state=r["from_state"],
            new_state=r["to_state"], actor=RECONCILE_ACTOR, authority="accepted", session_id=session_id))
    for row in plan["updates"]:
        attempt("update", row, lambda r=row: update_artifact(
            project_dir=project_dir, driver=driver, database=database, artifact_id=r["artifact_id"],
            properties=r["properties"], actor=RECONCILE_ACTOR, authority="accepted", session_id=session_id))
    for row in plan["unlinks"]:
        attempt("unlink", row, lambda r=row: remove_link(
            project_dir=project_dir, driver=driver, database=database, from_id=r["from_id"], to_id=r["to_id"],
            rel_type=r["rel_type"], actor=RECONCILE_ACTOR, authority="accepted", session_id=session_id))
    note = (f"{K.PREMISE_FALSE}: created by the dispatched session of task {name} ({task_id[:8]}), which was "
            f"{state} while the session ran; its work is not wanted, so this Issue is closed (SEL-034, AD-038-R25).")
    closed = []
    for aid in parts["created"]:
        node = live.get(aid)
        if not node or node.get("type") != "Issue" or node.get("state") in K.ISSUE_CLOSED_STATES:
            continue
        attempt("close_issue", {"artifact_id": aid},
                lambda a=aid, n=node: closed.append(_close_created_issue(
                    project_dir, driver, database, domain_config, session_id, a, n, note)), sink=[])
    return done, unreconciled, closed


def commit_paths_on_main(project_dir: Path, paths: list, message: str) -> dict:
    """Commit `paths` alone on the primary checkout through its hooks. `{committed, commit}` or `{committed: False,
    reason, stderr}`, shown on stderr: an uncommitted evidence file is c7 dirt the next pass names, never silent.

    SEL-206: the add, the commit and the unstage after a refused commit each run through `filing.git_index_waiting`
    with the project's `filings.index_lock_wait_s`, as `dispatch.commit_paths` does since SEL-153: a write refused only
    because another git writer holds `index.lock` is tried again, backing off, up to that bound; any other failure (a
    hook's refusal) returns at once. Before this, a held index failed the commit at once and left the file STAGED,
    which c7 refuses as edited (DIAG-004 E5, factory 2026-12-05, 653 s). The filing lock is not taken (held ~65 s)."""
    from seldon.core import filing as F   # here, as `dispatch.commit_paths` imports it: `filing` imports `dispatch`
    wait_s = F.settings(D._project_config(project_dir))["index_lock_wait_s"]

    def run(*args: str):
        return F.git_index_waiting(project_dir, *args, wait_s=wait_s, git=WT.git)

    added = run("add", "--", *paths)
    done = added if added.returncode != 0 else run("commit", "-q", "-m", message, "--", *paths)
    if done.returncode != 0:
        if added.returncode == 0:
            # Leave the index as it was found: a staged evidence file is what the reconciler refuses as edited.
            run("reset", "-q", "--", *paths)
        err = (done.stderr or done.stdout).strip()
        click.echo(f"evidence: {', '.join(paths)} NOT committed: {err[-300:]}", err=True)
        return {"committed": False, "commit": None, "reason": "git_failed", "stderr": err[-500:]}
    return {"committed": True, "commit": WT.rev(project_dir, "HEAD")}


def land_kept_registrations(project_dir: Path, driver, database: str, domain_config, session_id, finish: dict,
                            outcome: str) -> dict | None:
    """SEL-307 (AD-038-R25 as amended by ADDENDUM 34): each open task registered from this kept branch reaches main with
    its file, or is withdrawn with its parent. Returns the `kept_registrations` record written, or None when there was
    nothing to do.

    The task file and the addenda of its stem are committed on main byte for byte as the branch holds them, one commit
    per task, through main's hooks. When the parent is withdrawn, superseded or rejected, a task its own session
    registered and whose file main lacks is withdrawn instead. What cannot be brought is named with its reason, and
    what this wrote for it is removed again, so the primary is never left dirty. A task whose step raises is named so too
    (`step_raised`), and the others are still tried: the one record always says what was done (SEL-318).

    Run after `reconcile_kept_events`, under the same pass lease, in both store placements: under `common_dir` the
    registration is on main's store from the start and only its file is behind. Idempotent, and independent of whether
    any event line was left to carry, so `seldon dispatch reconcile-kept` retries a refused commit."""
    from seldon.core.artifacts import transition_task
    from seldon.core.events import read_events
    project_dir, task_id, branch = Path(project_dir), finish["task_id"], finish.get("branch")
    rows = KE.kept_registrations(project_dir, read_events(project_dir), task_id, branch,
                                 finish.get("child_session_id"))
    if not rows:
        return None
    parent_state = S._state_of(driver, database, task_id)
    parent = _task_name(driver, database, task_id) or task_id[:8]
    configured = D.load_dispatch_config(project_dir)["branch"]
    landed, withdrawn, not_landed = [], [], []
    for row in rows:
        tid, rel = row["task_id"], row["source_file"]
        said = {"task_id": tid, "path": rel}
        try:
            state = S._state_of(driver, database, tid)
            if state not in KE.OPEN_TASK_STATES:
                continue
            unwanted = parent_state in KE.DISCARD_STATES and row["own"]
            if unwanted and row["on_main"] and not row["why"]:
                # REVIEW-021 F-02: somebody took the task up, and the addendum main lacks is the unwanted session's.
                # SEL-326 (REVIEW-022 F-04): what stays behind is on the record. `on_main` counts a file git does not
                # track, and `paths` are those HEAD lacks, so only the others are said to be main's.
                holds = (f"the primary's folder holds {rel}, which git does not track" if rel in row["paths"]
                         else f"main holds {rel}")
                click.echo(f"reconcile: task {tid[:8]}, registered on kept {branch}, is left open: {holds}")
                for x in row["paths"] + row["differ"]:
                    tracked = WT.show(project_dir, "HEAD", x) is not None
                    not_landed.append({"task_id": tid, "path": x, "stderr": None,
                                       "why": KE.OTHER_BYTES if tracked else KE.PARENT_DISCARDED})
                continue
            if unwanted and not row["on_main"]:
                why = (f"registered by the dispatched session of {parent} ({task_id[:8]}), which is {parent_state}; its file "
                       f"{rel} is not on main and was not brought there from the kept branch {branch}. File it again if it "
                       f"is still wanted (SEL-307, AD-038-R25).")
                transition_task(project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
                                artifact_id=tid, current_state=state, new_state="withdrawn", actor=RECONCILE_ACTOR,
                                session_id=session_id, terminal_reason=why, compare=True)
                withdrawn.append(said)
                continue
            if row["why"]:
                not_landed.append({**said, "why": row["why"], "stderr": None})
                continue
            not_landed += [{"task_id": tid, "path": x, "why": KE.OTHER_BYTES, "stderr": None} for x in row["differ"]]
            if row["paths"] and D.current_branch(project_dir) != configured:
                not_landed.append({**said, "why": KE.WRONG_BRANCH, "stderr": None})
            elif row["paths"]:
                done = _bring_to_main(project_dir, branch, row["paths"],
                                      f"register: {rel} — task {tid[:8]} brought to main from the kept branch {branch}\n\n"
                                      f"The session of {parent} ({task_id[:8]}) registered it there and was not merged "
                                      f"({outcome}); its registration is on main's store (SEL-307, AD-038-R25).")
                if done["committed"]:
                    landed.append({"task_id": tid, "paths": row["paths"], "commit": done["commit"]})
                else:
                    not_landed.append({**said, "why": KE.COMMIT_REFUSED, "stderr": done["stderr"]})
        except Exception as exc:                                    # noqa: BLE001 - on the record, by task (SEL-318)
            not_landed.append({**said, "why": KE.STEP_RAISED, "stderr": f"{type(exc).__name__}: {str(exc)[:300]}"})
    if not (landed or withdrawn or not_landed):
        return None
    record = {"task_id": task_id, "worktree": finish.get("worktree"), "branch": branch, "outcome": outcome,
              "task_state": parent_state, "landed": landed, "withdrawn": withdrawn, "not_landed": not_landed}
    record = WT.spelled(record)
    S._emit(project_dir, session_id, KE.EVENT_REGISTRATIONS, record)
    for r in landed:
        click.echo(f"reconcile: task {r['task_id'][:8]}, registered on kept {branch}, has its file on main: "
                   f"{', '.join(r['paths'])} -> {r['commit'][:8]}")
    for r in withdrawn:
        click.echo(f"reconcile: task {r['task_id'][:8]}, registered on kept {branch}, withdrawn with its parent "
                   f"(task {parent_state}): {r['path']}")
    for r in not_landed:
        click.echo(f"reconcile: task {r['task_id'][:8]}, registered on kept {branch}, NOT landed ({r['why']}): "
                   f"{r['path']}", err=True)
    return record


def _bring_to_main(project_dir: Path, branch: str, paths: list, message: str) -> dict:
    """Write `paths` as `branch` holds them and commit them alone (`commit_paths_on_main`). A commit refused, or
    one that raises, removes the files this call created: an untracked task file is dirt that stops the whole queue."""
    created = {}
    try:
        for rel in paths:
            path = project_dir / rel
            if not path.exists():
                created[rel] = None
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(WT.show(project_dir, branch, rel))
        done = commit_paths_on_main(project_dir, paths, message)
    except Exception:
        if created:
            WT.put_back(project_dir, created)
        raise
    if created and not done["committed"]:
        WT.put_back(project_dir, created)
    return done


def _reconcile_at_finish(project_dir, config, driver, database, domain_config, session_id, finish, outcome) -> None:
    """The kept finish's call: a reconcile that cannot run is recorded and shown, never allowed to undo the finish. The
    registered tasks' files are a second step, tried whether or not the first one could run (SEL-307)."""
    if driver is None:
        return
    try:
        reconcile_kept_events(project_dir, config, driver, database, domain_config, session_id, finish, outcome)
    except Exception as exc:                                        # noqa: BLE001 - recorded, the finish stands
        S._emit(project_dir, session_id, "kept_events_unreconciled",
                {"task_id": finish["task_id"], "worktree": finish.get("worktree"), "outcome": outcome,
                 "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
        click.echo(f"reconcile: kept {finish.get('worktree')} NOT reconciled: {exc}; "
                   f"`seldon dispatch reconcile-kept {finish['task_id'][:8]}` retries", err=True)
    try:
        land_kept_registrations(project_dir, driver, database, domain_config, session_id, finish, outcome)
    except Exception as exc:                                        # noqa: BLE001 - recorded, the finish stands
        S._emit(project_dir, session_id, KE.EVENT_REGISTRATIONS,
                {"task_id": finish["task_id"], "worktree": finish.get("worktree"), "branch": finish.get("branch"),
                 "outcome": outcome, "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
        click.echo(f"reconcile: the tasks registered on kept {finish.get('branch')} were NOT looked at: {exc}; "
                   f"`seldon dispatch reconcile-kept {finish['task_id'][:8]}` retries", err=True)


def _record_kept(project_dir: Path, session_id, finish: dict, outcome: str, reason: str) -> None:
    """FRICTION-002 Part B step 3: a task that ends unmerged keeps its worktree and branch, and says so. Nothing
    deletes a branch; the worktree goes only when the task is merged (`sweep`)."""
    if not finish.get("worktree") or not (Path(project_dir) / finish["worktree"]).exists():
        return
    S._emit(project_dir, session_id, D.EVENT_WORKTREE_KEPT,
            {"task_id": finish["task_id"], "worktree": finish["worktree"], "branch": finish.get("branch"),
             "outcome": outcome, "reason": reason,
             "result_reason": _result_reason(project_dir, finish.get("branch") or "HEAD",
                                             finish.get("result_path") or "")})


def _live_trees(project_dir: Path, cfg: dict) -> set:
    """The worktrees (resolved paths) a live lease or a live recorded process group names; a sweep never removes one.

    SEL-112. A lease's holder is judged as the reap judges it (`D.worktree_holder_alive`: the flock once supervising,
    the PID before). A lease whose holder is gone can still name a running session: the supervisor records the process
    groups it started (`pgid`, `session_pgid`), and a session that outlived its supervisor is alive until
    `_terminate_orphaned_session` ends it. `os.killpg(pgid, 0)` is the probe (POSIX kill(2), signal 0).

    A lease this process holds (`pid` is ours) is left out: the sweep after a merge runs in the supervisor that holds
    the merged task's lease (`_finish_merged` -> `sweep_after_merge`), after its session ended and its `session_pgid`
    was dropped, so that holder is the caller finishing the task, not someone working in the tree."""
    live = set()
    for lease in D.worktree_leases(project_dir, cfg):
        body = lease["body"]
        if not body.get("worktree") or body.get("pid") == os.getpid():
            continue
        if lease["alive"] or any(_group_alive(body.get(k)) for k in ("pgid", SESSION_PGID_FIELD)):
            live.add((Path(project_dir) / body["worktree"]).resolve())
    return live


def _live_launches(project_dir: Path, cfg: dict) -> set:
    """The launches (child session ids) that may still be running: `_live_trees`' test, for what a launch owns besides
    its tree (SEL-283), and the session an in-place holder recorded (`record_inplace_session`)."""
    live = {lease["body"].get("child_session_id") for lease in D.worktree_leases(project_dir, cfg)
            if lease["body"].get("pid") != os.getpid()
            and (lease["alive"] or any(_group_alive(lease["body"].get(k)) for k in ("pgid", SESSION_PGID_FIELD)))}
    inplace = D.read_lease(inplace_session_path(project_dir, cfg))
    if _group_alive(inplace.get(SESSION_PGID_FIELD)):
        live.add(inplace.get("child_session_id"))
    return live - {None}


def _worked_in(wt: Path) -> str | None:
    """Why a tree whose launch left no finish may still have its session, or None: a process works in it, or the machine
    cannot say. The CLI's own working directory is its worktree, and with the supervisor and the lease gone nothing
    else on the record tells a dead session from a live one."""
    found = D.working_directories()
    if found is None:
        return "the processes' working directories cannot be read, so its session may still run"
    root = str(wt.resolve())
    if any(d == root or d.startswith(root + os.sep) for d in found):
        return "a process works in it"
    return None


@STEPS.timed()
def sweep_scratch(project_dir: Path, session_id=None, dry_run: bool = False, state_of=None, going=(),
                  only: str | None = None) -> list:
    """Remove the scratch folder of each launch whose worktree is gone and whose work is over. Returns the records.

    SEL-283 (AD-034-R68). The folder is the launch's (`dispatch_launched.scratch`), and it goes on its worktree's tests:
    those decided whether the tree went, so the folder goes only when the tree is off the disk. A dry run is told the
    trees that would go in `going`, the tree sweeps' own records.

    Over means the launch landed on main or, with `state_of`, its task ended (`TERMINAL_KEPT_STATES`); the sweep after a
    merge gives no `state_of`. A task that will run again keeps its earlier launches' folders. A launch that may still
    run keeps its own (`_live_launches`), and so does one with no finish and no tree on record, of which nothing says it
    ended.

    Only a path a launch recorded is read, never a name or an age, and `D.scratch_refusal` asks of that path whether it
    is still a plain folder of the scratch home. Run after the tree sweeps, by every pass (`S._sweep_stale_kept`) and
    after each merge (`sweep_after_merge`). `only` (SEL-313): this launch's folder alone, for the finish that claimed it;
    any other caller leaves a claimed one."""
    from seldon.core import stations as QS
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    if not D.scratch_home().is_dir():
        return []
    cfg = D.load_dispatch_config(project_dir)
    launches: dict = {}
    for e in read_events(project_dir):
        p, kind = e.get("payload") or {}, e.get("event_type")
        child = p.get("child_session_id")
        if kind == D.EVENT_LAUNCHED and p.get("scratch"):
            launches[child] = {"task_id": p.get("task_id"), "scratch": p["scratch"]}
        elif child in launches and kind in (EVENT_WORKTREE_NAMED, D.EVENT_FINISHED):
            x = launches[child]
            x["worktree"] = p.get("worktree") or x.get("worktree")
            if kind == D.EVENT_FINISHED:
                x.update(finished=True, landed=x.get("landed") or QS.finish_landed(p))
    going = {r["worktree"] for r in going}
    live, out = None, []
    for child, x in launches.items():
        path, rel = x["scratch"], x.get("worktree")
        if (only and child != only) or not os.path.lexists(path):
            continue
        # The claim, then the disk again: a finish that was removing the folder may have ended since the line above.
        if not only and (D.removal_claimed(project_dir, cfg, child) or not os.path.lexists(path)):
            continue
        state = None
        if not x.get("landed"):
            state = state_of(x["task_id"]) if state_of else None
            if state not in TERMINAL_KEPT_STATES:
                continue
        if rel and rel not in going and (project_dir / rel).exists():
            continue                                    # the tree's sweep said why it stays; its folder stays with it
        live = _live_launches(project_dir, cfg) if live is None else live
        why = ("a live lease or process names its launch" if child in live else
               "its launch has no finish and no worktree on record, so its session is not known to have ended"
               if not x.get("finished") and not rel else None)
        refused = None if why else D.scratch_refusal(path)
        if why or refused:
            click.echo(f"sweep: scratch {path} " + (f"stays ({why})" if why else f"refused ({refused})"), err=True)
            continue
        record = {"task_id": x["task_id"], "child_session_id": child, "worktree": rel, "scratch": path,
                  "reason": "landed" if x.get("landed") else "task_ended", "task_state": state}
        if dry_run:
            click.echo(f"sweep: would remove scratch {path}")
            out.append({**record, "dry_run": True})
            continue
        error = D.remove_scratch(path)
        if error:
            click.echo(f"sweep: scratch {path} NOT removed: {error}", err=True)
            continue
        S._emit(project_dir, session_id, D.EVENT_SCRATCH_REMOVED, record)
        click.echo(f"sweep: removed scratch {path}")
        out.append(record)
    return out


def _group_alive(pgid) -> bool:
    if not isinstance(pgid, int) or pgid <= 0:
        return False
    try:
        os.killpg(pgid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _tree_reading(project_dir: Path, wt: Path, branch: str | None, exclude) -> dict:
    """What decides whether a finished task's directory may go (SEL-112, AD-034-R54): its modified tracked files, its
    untracked files (a session's own links to ignored data and the dispatcher's `exclude` links are clean, as
    `WT.dirty_paths` reads them), and whether its HEAD is on its branch. `git worktree remove` loses no commit only
    while some ref keeps every commit the tree's HEAD holds, so a HEAD its branch does not contain (a detached
    commit, another branch checked out) keeps the tree, whatever else holds."""
    dirt = WT.dirty_paths(wt, exclude=exclude)
    marks = {}
    recs = WT.git(wt, "status", "--porcelain", "-z").stdout.split("\0")
    i = 0
    while i < len(recs):
        rec = recs[i]
        i += 1
        if len(rec) < 4:
            continue
        marks[rec[3:]] = rec[:2]
        if rec[0] in "RC":
            i += 1                                  # a rename's or copy's source record
    untracked = [d for d in dirt if marks.get(d) == "??"]
    tracked = [d for d in dirt if marks.get(d) != "??"]
    head = WT.rev(wt, "HEAD")
    tip = WT.rev(project_dir, f"refs/heads/{branch}") if branch else None
    on_branch = bool(head and tip) and WT.git(project_dir, "merge-base", "--is-ancestor", head, tip).returncode == 0
    return {"tracked": tracked, "untracked": untracked, "head_on_branch": on_branch, "tip": tip}


def _why_it_stays(reading: dict, branch: str | None) -> str | None:
    if reading["tracked"]:
        return "modified: " + ", ".join(reading["tracked"][:5])
    if not reading["tip"]:
        return f"branch {branch} unreadable"
    if not reading["head_on_branch"]:
        return f"HEAD is not on branch {branch}"
    return None


@STEPS.timed()
def sweep(project_dir: Path, session_id=None, dry_run: bool = False, only: str | None = None) -> list:
    """Remove the worktree of every MERGED task that is still on disk; keep its branch. Returns what was removed.

    A worktree is removed when the dispatcher recorded its finish as landed on main (`dispatch_finished.outcome` in
    `stations.LANDED_OUTCOMES`: `merged`, or a merge whose completion waits, `return_unfiled` or `parts_not_in_merge`,
    SEL-135; written by the finish or, for a dead supervisor's green work, by a pass: AD-037-R30), no tracked file in it is modified, its HEAD
    is on its branch, and no live lease or recorded process group names it. Its branch is kept and never deleted here
    (FRICTION-002 Part B step 3): it is the record of the work. SEL-112 (AD-034-R54): before, the tree was kept unless
    main contained its branch, so a merge by rebase left the directory forever; `branch_in_main` now only reports
    that. Untracked and ignored files are named in the record (`discarded_untracked`, `discarded_ignored`). Every
    other worktree, a kept one or one the operator made, is left alone. Each removal is a `worktree_removed` record.
    Run by every pass with no session in flight and after each merge (FRICTION-002 Part B step 4).

    `dry_run`: return the records the sweep would write, each marked `dry_run`, and remove and record nothing.

    `only` (SEL-313, AD-034-R76): the tree of this launch alone, for the finish that claimed its removal. Any other
    caller holds the pass lease and leaves a claimed tree to its finish.
    """
    from seldon.core import stations as QS
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    merged = {}
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        # SEL-135 (REVIEW-012 F-01): every landed finish, not only `merged`. A merge whose completion waits
        # (`return_unfiled`, `parts_not_in_merge`) writes no `worktree_kept`, so no other sweep reaches its tree.
        if e.get("event_type") == D.EVENT_FINISHED and QS.finish_landed(p) and p.get("worktree"):
            merged[p["worktree"]] = p
    if only:
        merged = {rel: p for rel, p in merged.items() if p.get("child_session_id") == only}
    cfg = D.load_dispatch_config(project_dir)
    if not only and not dry_run:
        D.forget_dead_removals(project_dir, cfg)
    main = cfg["branch"]
    live = _live_trees(project_dir, cfg) if merged else set()
    removed = []
    for rel, p in merged.items():
        wt = project_dir / rel
        if not wt.exists():
            continue
        if not only and D.removal_claimed(project_dir, cfg, p.get("child_session_id")):
            click.echo(f"sweep: {rel} kept (its finish is removing it)", err=True)
            continue
        if not wt.exists():                 # its finish was done between the two lines above
            continue
        if wt.resolve() in live:
            click.echo(f"sweep: {rel} kept (a live lease or process names it)", err=True)
            continue
        branch = p.get("branch")
        linked = p.get("linked") or []
        reading = _tree_reading(project_dir, wt, branch, linked)
        why = _why_it_stays(reading, branch)
        if why:
            click.echo(f"sweep: {rel} kept ({why})", err=True)
            continue
        contained = WT.git(project_dir, "merge-base", "--is-ancestor", reading["tip"], main).returncode == 0
        record = {"task_id": p.get("task_id"), "worktree": rel, "branch": branch, "branch_kept": True,
                  "branch_in_main": contained, "discarded_untracked": reading["untracked"],
                  "discarded_ignored": WT.ignored_paths(wt, exclude=linked)}
        record = WT.spelled(record)
        if dry_run:
            click.echo(f"sweep: would remove {rel} (branch {branch} kept)")
            removed.append({**record, "dry_run": True})
            continue
        # SEL-323: the finish carried them; this is for a finish that could not, or that ran before it did.
        left = carry_ignored_store(project_dir, session_id, p.get("task_id"), rel, branch)
        if left and left.get("why"):
            click.echo(f"sweep: {rel} kept ({left['why']})", err=True)
            continue
        out = WT.remove(project_dir, wt)
        if not out["worktree_removed"]:
            click.echo(f"sweep: {rel} NOT removed: {out['stderr']}", err=True)
            continue
        S._emit(project_dir, session_id, D.EVENT_WORKTREE_REMOVED, record)
        click.echo(f"sweep: removed {rel} (branch {branch} kept)")
        removed.append(record)
    return removed


#: Task states in which a kept worktree no longer evidences an open stop (AD-034 ADDENDUM 02, DISP-002 Part B): the
#: task was redriven (it will run again in a new tree) or ended. `blocked` and `in_progress` keep their tree.
STALE_KEPT_STATES = ("proposed", "accepted", "superseded", "withdrawn", "completed")
#: Of those, the states in which the task will never run again, so an untracked file in its tree is the only copy of
#: something nothing will ask for; it is named in the record and removed with the tree. In a redriven task's tree an
#: untracked file keeps the tree. SEL-112 (AD-034-R54): in these states a commit beyond main no longer keeps the
#: tree either; it keeps the branch, which `git branch -d` refuses to delete.
TERMINAL_KEPT_STATES = ("superseded", "withdrawn", "completed")


@STEPS.timed()
def sweep_stale_kept(project_dir: Path, driver, database: str, session_id=None, dry_run: bool = False) -> list:
    """Remove a KEPT worktree whose task is redriven or ended, and delete its branch when git allows. Returns what was
    removed.

    DISP-002 Part B step 2 (AD-034 ADDENDUM 02), amended by SEL-112 (AD-034-R54). A task that ended unmerged keeps
    its tree and branch as evidence for the operator (`_record_kept`). Once the task is redriven or ended
    (`STALE_KEPT_STATES`), the directory and the branch are judged apart:

    - The directory goes when no tracked file in it is modified, its HEAD is on its branch, and no live lease or
      recorded process group names it. For an ended task (`TERMINAL_KEPT_STATES`) that is all: its untracked and
      ignored files are named in the record and removed. A redriven task keeps today's rules: its tree goes only when
      its branch carries no commit beyond main and it holds no untracked file, since it will run again.
    - The branch is deleted with `git branch -d`, which refuses a branch main does not contain, so no commit can be
      lost; when git refuses, the branch is kept and `branch_kept`/`branch_delete_error` say so. Never `-D`.

    Before SEL-112 a commit beyond main kept an ended task's directory as well as its branch, so work that landed by
    another task (an R task, a patch, a rebase) left its tree on disk forever: factory measured 56 of 58 such trees
    (FAC-122R, about 37 GB). Before DISP-002, three empty trees (RECALL-001, MCP-001, DISP-001) waited on an operator
    because a dispatched session's classifier refuses `git worktree remove`.

    SEL-283 (AD-034-R68): a tree a launch named (`dispatch_worktree_named`) that has neither a landed finish nor a
    `worktree_kept` record is read here too, once its task has ended (`TERMINAL_KEPT_STATES`). Nobody decided to keep
    it and nobody recorded what its session left, so it goes only when it holds nothing: a modified tracked file, an
    untracked file, a commit not on main, or a process working in it keeps it, and says so.

    SEL-290 (REVIEW-018 F-04): so is a tree that only an unlanded `dispatch_finished` names. A supervisor that died
    before SEL-290 left that one record: the name was in its memory, and its finish wrote no `worktree_kept`. A tree
    that has the record because its holder died (`LOST_OUTCOMES`) goes in the same states as any kept one, but it too
    must hold nothing, since no session's end was read before it was kept.

    `dry_run`: return the records the sweep would write, each marked `dry_run`, and remove, delete and record
    nothing; `branch_kept` is then what `git branch -d` would do, read as ancestry of main.
    """
    from seldon.core import spend_investigation as SI
    from seldon.core import stations as QS
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    kept, merged, named, finished = {}, set(), {}, {}
    events = read_events(project_dir)
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_WORKTREE_KEPT and p.get("worktree"):
            kept[p["worktree"]] = p
        # SEL-135: a tree whose finish landed is the merged sweep's, which never deletes a branch.
        elif e.get("event_type") == D.EVENT_FINISHED and p.get("worktree"):
            if QS.finish_landed(p):
                merged.add(p["worktree"])
            finished[p["worktree"]] = p
        elif e.get("event_type") == EVENT_WORKTREE_NAMED and p.get("worktree") and not p.get("error"):
            named[p["worktree"]] = p
    # The trees nobody recorded as kept, each with the reason its removal gives.
    unrecorded = {**{rel: "kept_unrecorded" for rel in finished}, **{rel: "no_finish" for rel in named}}
    unrecorded = {rel: why for rel, why in unrecorded.items() if rel not in kept}
    lost = {rel for rel, p in kept.items() if p.get("outcome") in LOST_OUTCOMES}
    kept.update({rel: named.get(rel) or finished[rel] for rel in unrecorded})
    cfg = D.load_dispatch_config(project_dir)
    main = cfg["branch"]
    live = None
    removed = []
    for rel, p in kept.items():
        wt, branch = project_dir / rel, p.get("branch")
        if rel in merged or not wt.exists() or not branch or not p.get("task_id"):
            continue
        state = S._state_of(driver, database, p["task_id"])
        orphan = rel in unrecorded
        unread = orphan or rel in lost              # its session's end was read by nobody: it goes only when empty
        if state not in (TERMINAL_KEPT_STATES if orphan else STALE_KEPT_STATES):
            continue
        if SI.investigation_open(events, p["task_id"]):
            # SEL-170 ADDENDUM 01 section 2 item 3: a session stopped at the spend kill point keeps its tree until
            # its investigation's RESULT lands, whatever its task's state.
            click.echo(f"sweep: kept {rel} stays ({state}; its spend investigation has not landed)", err=True)
            continue
        live = _live_trees(project_dir, cfg) if live is None else live
        if wt.resolve() in live:
            click.echo(f"sweep: kept {rel} stays ({state}; a live lease or process names it)", err=True)
            continue
        ended = state in TERMINAL_KEPT_STATES and not unread
        ahead = WT.git(project_dir, "rev-list", "--count", f"{main}..{branch}")
        if ahead.returncode != 0 or (not ended and ahead.stdout.strip() != "0"):
            click.echo(f"sweep: kept {rel} stays ({state}; branch {branch} "
                       f"{'unreadable' if ahead.returncode else ahead.stdout.strip() + ' commit(s) beyond ' + main})",
                       err=True)
            continue
        reading = _tree_reading(project_dir, wt, branch, ())
        why = _why_it_stays(reading, branch)
        if not why and reading["untracked"] and not ended:
            why = "untracked: " + ", ".join(reading["untracked"][:5])
        if not why and unread:
            why = _worked_in(wt)
        # SEL-323: the kept finish carried or discarded the lines of an ignored store; where it could not, or never ran,
        # the tree is their only copy.
        lines = [] if why else KE.ignored_store_lines(project_dir, rel)
        if lines:
            why = (f"its ignored store holds {len(lines)} line(s) main's store lacks"
                   + ("" if orphan else f"; `seldon dispatch reconcile-kept {p['task_id'][:8]}`"))
        if why:
            click.echo(f"sweep: kept {rel} stays ({state}; {why})", err=True)
            continue
        untracked, ignored = reading["untracked"], WT.ignored_paths(wt)
        record = {"task_id": p["task_id"], "worktree": rel, "branch": branch,
                  "reason": unrecorded.get(rel, "stale_kept"),
                  "task_state": state, "commits_beyond_main": int(ahead.stdout.strip()),
                  "discarded_untracked": untracked, "discarded_ignored": ignored}
        record = WT.spelled(record)
        if dry_run:
            would_keep = record["commits_beyond_main"] != 0
            record.update({"branch_kept": would_keep, "branch_delete_error": None, "dry_run": True})
            click.echo(f"sweep: would remove kept {rel} ({state}; branch {branch} "
                       f"{'kept' if would_keep else 'deleted'})")
            removed.append(record)
            continue
        out = WT.remove(project_dir, wt)
        if not out["worktree_removed"]:
            click.echo(f"sweep: kept {rel} NOT removed: {out['stderr']}", err=True)
            continue
        deleted = WT.git(project_dir, "branch", "-d", branch)
        record.update({"branch_kept": deleted.returncode != 0,
                       "branch_delete_error": ((deleted.stderr or deleted.stdout).strip()[-300:]
                                               if deleted.returncode else None)})
        S._emit(project_dir, session_id, D.EVENT_WORKTREE_REMOVED, record)
        click.echo(f"sweep: removed kept {rel} ({state}; branch {branch} "
                   f"{'kept: ' + record['branch_delete_error'] if record['branch_kept'] else 'deleted'})")
        removed.append(record)
    return removed


# ====================================================== the breaker does not veto green (DISP-002, AD-034 ADDENDUM 02)

#: The notification outcome, and `dispatch_finished.breaker.outcome`, of green work merged over a breaker trip.
BREAKER_MERGED = "breaker_tripped_merged"


#: The session's own evidence that its work is done (exit 0, RESULT committed, a Stop gate that RAN and passed): a
#: rule, in the finish rule since SEL-205; the name stays here for its other readers (`finish_session`,
#: `lost_landing`, `remerge_breaker_green`).
is_green = FR.is_green


def breaker_record(blocks, reasons) -> dict:
    return {"outcome": BREAKER_MERGED, "blocks": blocks, "denials": list(reasons or [])}


def remerge_breaker_green(project_dir, config, driver, database, domain_config, session_id, cfg,
                          run_record: bool = False) -> list:
    """Apply the ruling to a finish recorded before it: merge a task blocked as `classifier_breaker` with green work.

    A task qualifies when it is `blocked`, its last `dispatch_finished` is a worktree finish with outcome
    `classifier_breaker` that `is_green`, and its worktree is still on disk. It is walked `blocked -> in_progress`
    and handed to `_merge`, which rebases, re-gates when main changed a file it changed, fast-forwards, completes and
    sweeps, or blocks it again with a `merge_blocked` Issue. Either way a new `dispatch_finished` is written, so a
    task is reconsidered once. A task redriven in the meantime (`accepted`) is left to its relaunch, and one a person holds
    (`redrive.held_by_hand`) to that person. Called by a pass
    with the pass lease held and no session in flight and, since SEL-276, the filing lock released
    (`dispatch._land_kept_work`, `run_record` True): the round may run a gate. `run_record` False is a caller under the
    lock, as `regate`'s. Returns the task ids attempted.
    """
    from seldon.core.events import read_events
    events = read_events(project_dir)
    last = {}
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_FINISHED and p.get("task_id"):
            last[p["task_id"]] = p
    tried = []
    for task_id, fin in last.items():
        if fin.get("outcome") != "classifier_breaker" or fin.get("mode") != "worktree" or not fin.get("worktree"):
            continue
        if not is_green(fin.get("exit_code"), fin.get("result_present"), fin.get("stop_gate")):
            continue
        wt = Path(project_dir) / fin["worktree"]
        if (not wt.exists() or S._state_of(driver, database, task_id) != "blocked"
                or RD.held_by_hand(events, task_id)):
            continue
        reasons = [(e.get("payload") or {}).get("reason") for e in events
                   if e.get("event_type") == S.QS.EVENT_CLASSIFIER_BLOCK
                   and (e.get("payload") or {}).get("child_session_id") == fin.get("child_session_id")]
        if not run_record and not record_ready_under_lock(project_dir, cfg, wt, task_id, session_id, by="remerge"):
            continue
        if not _reopen(project_dir, driver, database, domain_config, session_id, task_id):
            continue
        finish = {**fin, "breaker": {**breaker_record(fin.get("classifier_blocks"), reasons), "remerged": True}}
        extra = merge_extra(project_dir, task_id, fin, wt.name)
        name = _task_name(driver, database, task_id) or wt.name
        click.echo(f"remerge: {task_id[:8]} blocked by the classifier breaker with green work; merging "
                   f"{fin['branch']} (AD-034 ADDENDUM 02)")
        _merge(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name, extra,
               lease_cm=nullcontext, run_record=run_record, pass_made=True)
        tried.append(task_id)
    return tried


# ================================================= a kept worktree is re-gated in place (DISP-003R, AD-034 ADDENDUM 03)

#: One regate attempt: the checks run, their outcome, and what the next pass compares to decide whether to try again.
EVENT_REGATED = "dispatch_regated"

#: SEL-349: the `reason` of an `EVENT_REGATED` whose candidate could not be read; `error` says why, `error_type` its kind.
REGATE_UNREADABLE = "candidate_unreadable"


class RegateRefused(Exception):
    """The task is not a regate candidate (not blocked `stop_gate_unpassed` with a kept tree and a committed RESULT)."""


def regate_candidates(project_dir: Path, driver, database: str) -> list:
    """The last `dispatch_finished` of every task that may be re-gated: a worktree finish of outcome
    `stop_gate_unpassed`, its worktree on disk, its RESULT committed on its branch, the task still `blocked`."""
    from seldon.core.events import read_events
    last = {}
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_FINISHED and p.get("task_id"):
            last[p["task_id"]] = p
    out = []
    for task_id, fin in last.items():
        if fin.get("outcome") != "stop_gate_unpassed" or fin.get("mode") != "worktree" or not fin.get("worktree"):
            continue
        if not (Path(project_dir) / fin["worktree"]).exists() or not fin.get("branch"):
            continue
        if WT.show(project_dir, fin["branch"], fin.get("result_path") or "") is None:
            continue
        if S._state_of(driver, database, task_id) != "blocked":
            continue
        out.append(fin)
    return out


def task_checks(text: str) -> list:
    """Every `check:` command of every Part the task declares, in order: what its Stop gate runs once all its Parts
    are complete, which a regate requires (a kept task's RESULT says the work is done)."""
    from seldon.core import stations as Q
    return [(part["name"], cmd) for part in Q.task_parts(text)["parts"]
            for cmd in Q.part_criteria(text, part["name"])["checks"]]


def run_task_checks(project_dir: Path, cfg: dict, tree: Path, branch: str | None, text: str,
                    run=None, events: list | None = None, emit=None, task_id: str | None = None) -> dict:
    """Run `task_checks(text)` in `tree` through the stations' own runner, so each check has AD-037-R14's path (the
    tree first on `PYTHONPATH`, `seldon` as `python -m seldon`) and AD-037-R15's interpreter (the project's, when it
    declares one). `{checks, failed, passed}`; a check that is not `pass` (fail or unrunnable) fails the regate:
    nothing unverified is merged.

    SEL-095 (AD-034 ADDENDUM 23): each check runs under its computed limit (`check_limits`), from `events` (read
    here when not given); `emit(event_type, payload)` appends its look and outcome rows."""
    from seldon.core import check_limits as CL
    from seldon.core import stations as Q
    from seldon.core.events import read_events
    scfg = Q.load_stations_config(cfg, project_dir)
    checks = task_checks(text)
    limits = CL.limits_for([cmd for _name, cmd in checks], project_dir=Path(project_dir), scfg=scfg,
                           events=read_events(project_dir) if events is None else events, tree=Path(tree))
    rows = [{"part": name, **Q.run_station_check(cmd, tree, scfg["check_timeout_s"], branch,
                                                 run=run or Q.run_check, limit=limits[cmd],
                                                 on_look=Q.look_rows(emit, task_id=task_id, part=name,
                                                                     call_site="regate"),
                                                 **Q.interpreter_kw(scfg))}
            for name, cmd in checks]
    failed = [r for r in rows if r["outcome"] != "pass"]
    return {"checks": rows, "failed": failed, "passed": bool(rows) and not failed}


def _branch_diff_key(wt: Path, main: str) -> str:
    """What the branch changed, independent of where it is based: a regate that failed is not re-run while this and
    main's non-housekeeping files stay the same (`_regate_unchanged`).

    SEL-349 (arnold's filing 78169979): the hash is of the bytes git printed, never decoded. A diff of UTF-8 text with
    no carriage return keeps the key an earlier release recorded; one with a carriage return, which text mode had
    turned into a newline, gets a new key, and its branch is re-gated once more. A git that fails raises: the hash of
    its empty output would be one key for every branch it failed on."""
    import hashlib

    def printed(*args: str) -> bytes:
        r = WT.git_bytes(wt, *args)
        if r.returncode != 0:
            raise WT.WorktreeError(f"git {args[0]} failed in {wt}: {r.stderr.decode('utf-8', 'replace').strip()[-300:]}")
        return r.stdout

    fork = printed("merge-base", "HEAD", main).decode("ascii").strip()
    return hashlib.sha256(printed("diff", "--binary", fork, "HEAD")).hexdigest()


def _regate_unchanged(project_dir: Path, cfg: dict, wt: Path, last: dict | None, key: str) -> bool:
    """True when the task's last regate failed on this same branch diff and main has since changed only housekeeping
    (the `merge=union` files and `shared_paths`, as `_merge` counts it): running the checks again would read the same
    code. A changed branch or a real change on main is a new reading."""
    if not last or last.get("outcome") != "fail" or last.get("diff_key") != key or not last.get("main"):
        return False
    arrived = WT.changed_files(wt, last["main"], WT.rev(project_dir, cfg["branch"]))
    return MR.housekeeping_only(arrived, WT.union_files(wt, arrived), cfg["shared_paths"])


def _last_regates(events: list) -> dict:
    """task id -> the payload of its newest `dispatch_regated` that read its branch. One that could not
    (`REGATE_UNREADABLE`) says nothing of the branch, so the failed reading before it still stands."""
    return {(e.get("payload") or {}).get("task_id"): e["payload"] for e in events
            if e.get("event_type") == EVENT_REGATED and e["payload"].get("reason") != REGATE_UNREADABLE}


def _unread_records(events: list, fin: dict) -> tuple[bool, set]:
    """SEL-349: `(newest, kinds)` for one kept finish: whether its newest `dispatch_regated` could not read the
    candidate, and the `error_type`s already recorded for it, each of which the pass writes once."""
    mine = [e["payload"] for e in events if e.get("event_type") == EVENT_REGATED
            and (e.get("payload") or {}).get("task_id") == fin["task_id"]
            and e["payload"].get("finish_answered") == fin.get("child_session_id")]
    return (bool(mine) and mine[-1].get("reason") == REGATE_UNREADABLE,
            {p.get("error_type") for p in mine if p.get("reason") == REGATE_UNREADABLE})


def _error_text(exc: Exception) -> str:
    """`Type: message` as the strict UTF-8 event store can hold it: a carried byte (`WT.git`) is spelled out."""
    return WT.spelled(f"{type(exc).__name__}: {exc}")


def regates_awaited(project_dir, cfg, driver, database) -> set:
    """SEL-276: the tasks whose kept branch this pass's `regate` will read anew: a candidate with a clean tree whose
    last failed reading does not still stand. The automatic redrive leaves them to it.

    SEL-349: a candidate that cannot be read is named and is not in the set, nor is one whose newest re-gate could not
    read it: a task left to a re-gate that will not come would be held by nothing anyone sees. The redrive then
    answers its stop by its own rules, as it does after a re-gate whose checks failed."""
    project_dir = Path(project_dir)
    from seldon.core.events import read_events
    cands = regate_candidates(project_dir, driver, database)
    events = read_events(project_dir) if cands else []
    last = _last_regates(events)
    out = set()
    for fin in cands:
        if RD.held_by_hand(events, fin["task_id"]) or _unread_records(events, fin)[0]:
            continue
        wt = project_dir / fin["worktree"]
        try:
            if not WT.dirty_paths(wt, exclude=fin.get("linked") or []) and not _regate_unchanged(
                    project_dir, cfg, wt, last.get(fin["task_id"]), _branch_diff_key(wt, cfg["branch"])):
                out.add(fin["task_id"])
        except Exception as exc:                                        # noqa: BLE001
            click.echo(f"redrive: {fin['task_id'][:8]} is not left to the regate, its kept branch cannot be read: "
                       f"{_error_text(exc)}", err=True)
    return out


def regate(project_dir, config, driver, database, domain_config, session_id, cfg, task_id: str | None = None,
           run=None, run_record: bool = False) -> list:
    """Re-gate kept work in place: DISP-003R Part C, AD-034 ADDENDUM 03 (AD-034-R10).

    For each `regate_candidates` task (or only `task_id`, which must be one, else `RegateRefused`): rebase the kept
    branch onto main in its worktree, run every `check:` line of the task in that tree with AD-037-R14's path, and
    record `dispatch_regated`. On pass, walk the task `blocked -> in_progress` and hand the branch to `_merge`, which
    re-gates when main changed a file it changed, fast-forwards, completes and sweeps, or blocks it again with a
    `merge_blocked` Issue. The checks are not that round's evidence when the session's scoped gate was red
    (`completion_gate.scoped_gate_red`, SEL-392): the round then runs its own gate. On fail the task stays blocked with the failing checks quoted, and the pass does not run
    the same reading again (`_regate_unchanged`); an explicit `task_id` always runs, also over a hold a person set, which
    the pass leaves alone (`redrive.held_by_hand`). Called with the pass lease held and no session in flight. Returns the `dispatch_regated` payloads.

    SEL-349: an error in reading one candidate (its tree, its diff, its rebase, its task file, its checks) is that
    candidate's own `fail`, reason `REGATE_UNREADABLE`, and the others are still read. The pass says it each time and
    writes it once per finish and kind of error, so a lasting fault is not an event a minute.

    `run_record` (AD-034-R18): True from a caller that holds no filing lock, `seldon dispatch regate` and, since SEL-276,
    the pass (`dispatch._land_kept_work`): the checks here and the round's gate can each run for many minutes. False
    leaves a project's declared gate command to the pass's record step.
    """
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    cands = regate_candidates(project_dir, driver, database)
    if task_id is not None:
        cands = [f for f in cands if f["task_id"] == task_id]
        if not cands:
            raise RegateRefused(f"{task_id[:8]} is not a regate candidate: it must be blocked, its last finish "
                                f"stop_gate_unpassed, its worktree kept and its RESULT committed on its branch")
    last_regate = _last_regates(read_events(project_dir))
    out = []
    for fin in cands:
        tid, wt, branch = fin["task_id"], project_dir / fin["worktree"], fin["branch"]
        held = RD.held_by_hand(read_events(project_dir), tid)
        if held and task_id is None:
            continue
        main = cfg["branch"]
        record = {"task_id": tid, "regate_id": str(uuid.uuid4()), "worktree": fin["worktree"], "branch": branch,
                  "finish_answered": fin.get("child_session_id"), "by": "explicit" if task_id else "pass"}
        try:
            dirt = WT.dirty_paths(wt, exclude=fin.get("linked") or [])
            if dirt:
                record.update(outcome="fail", reason="uncommitted_changes", files=dirt[:20], checks=[], failed=[])
            else:
                key = _branch_diff_key(wt, main)
                if task_id is None and _regate_unchanged(project_dir, cfg, wt, last_regate.get(tid), key):
                    continue
                main_sha = WT.rev(project_dir, main)
                rb = WT.rebase(wt, main_sha)
                record.update(diff_key=key, main=main_sha)
                if not rb["ok"]:
                    record.update(outcome="fail", reason="rebase_conflict",
                                  files=rb["conflicts"] or WT.files_named(rb["stderr"]),
                                  stderr=rb["stderr"][-500:], checks=[], failed=[])
                else:
                    text = (wt / fin["source_file"]).read_text(encoding="utf-8", errors="surrogateescape")
                    res = run_task_checks(project_dir, cfg, wt, branch, text, run=run,
                                          emit=lambda t, p: S._emit(project_dir, session_id, t, p), task_id=tid)
                    # SEL-392: a task with no `check:` line whose session failed on the scoped gate alone goes to the
                    # merge round, which runs that gate and classes a red; `no_checks` would leave it to a person.
                    ok = res["passed"] or (not res["checks"] and only_the_scoped_gate_failed(
                        stop_gate_record(read_events(project_dir), fin)))
                    record.update(outcome="pass" if ok else "fail", checks=res["checks"],
                                  failed=[{"command": r["command"], "part": r["part"], "outcome": r["outcome"],
                                           "exit": r.get("exit"), "tail": (r.get("tail") or "")[-300:]}
                                          for r in res["failed"]],
                                  reason=None if ok else ("no_checks" if not res["checks"] else "check_failed"))
        except Exception as exc:                                        # noqa: BLE001
            error = _error_text(exc)
            record.update(outcome="fail", reason=REGATE_UNREADABLE, error=error, error_type=type(exc).__name__,
                          checks=[], failed=[])
            if task_id is None and record["error_type"] in _unread_records(read_events(project_dir), fin)[1]:
                click.echo(f"regate: {tid[:8]} stays blocked ({REGATE_UNREADABLE}): {error}", err=True)
                continue
        record = WT.spelled(record)
        S._emit(project_dir, session_id, EVENT_REGATED, record)
        out.append(record)
        if record["outcome"] != "pass":
            click.echo(f"regate: {tid[:8]} stays blocked ({record['reason']}): "
                       + ("; ".join(f"`{f['command']}` {f['outcome']} exit {f['exit']}" for f in record["failed"])
                          or ", ".join(record.get("files") or []) or record.get("error") or "-"), err=True)
            continue
        if not run_record and not record_ready_under_lock(project_dir, cfg, wt, tid, session_id, by="regate"):
            continue
        # REVIEW-017 F-02: the candidates were read before every check above ran, with the filing lock open.
        state = S._state_of(driver, database, tid)
        if state != "blocked":
            click.echo(f"regate: {tid[:8]} is {state}, not blocked, since its checks started; not merged", err=True)
            continue
        if not _reopen(project_dir, driver, database, domain_config, session_id, tid, held=held):
            continue
        finish = {**fin, "regate": {"regate_id": record["regate_id"],
                                    "checks": [r["command"] for r in record["checks"]]}}
        extra = merge_extra(project_dir, tid, fin, wt.name)
        name = _task_name(driver, database, tid) or wt.name
        click.echo(f"regate: {tid[:8]} blocked stop_gate_unpassed; its {len(record['checks'])} check(s) pass in "
                   f"{fin['worktree']}; merging {branch} (AD-034 ADDENDUM 03)")
        _merge(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name, extra,
               lease_cm=nullcontext, run_record=run_record, pass_made=True)
    return out


class AncestryUnread(RuntimeError):
    """Git gave no answer to whether one commit holds another, which is not the answer no."""


def _ancestry(project_dir: Path):
    """`is_ancestor(a, b)`, git's `merge-base --is-ancestor a b`, for `gate_plan`'s readings (REVIEW-025 F-03).

    Git answers yes with exit 0 and no with exit 1. Any other exit is an error, and one of its causes never ends: a
    commit that is gone from the repository. So after an error `b`'s history is listed. A list that was read to its end
    answers for a commit that is gone as for any other (`b` holds `a` or it does not); one that could not be read raises
    :class:`AncestryUnread`. A list is kept, so many gone commits cost one."""
    held: dict = {}

    def is_ancestor(a: str, b: str) -> bool:
        r = WT.git(project_dir, "merge-base", "--is-ancestor", a, b)
        if r.returncode in (0, 1):
            return r.returncode == 0
        if b not in held:
            listed = WT.git(project_dir, "rev-list", b, "--")
            if listed.returncode != 0:
                raise AncestryUnread(f"whether {str(b)[:12]} holds {str(a)[:12]} could not be read: git merge-base "
                                     f"--is-ancestor exit {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}")
            held[b] = listed.stdout.split()
        return any(commit.startswith(a) for commit in held[b])      # a record may hold a short id
    return is_ancestor


def regate_main_red(project_dir, config, driver, database, domain_config, session_id, cfg,
                    run_record: bool = False) -> list:
    """SEL-163 (AD-034-R42 as amended by ADDENDUM 38): re-gate, once, the kept branch of each task blocked
    `regate_red` on a red that was main's, once main is green (`gate_plan.r42_due`), at once when the branch holds the
    repair of main's red (SEL-339, Amendment 63.1), or, for a block classed `main`, once its red files and every other
    file main was red on have passed on main (SEL-390, Amendment 71.1).

    Each due task gets one `dispatch_main_red_regated` record (the block it answers, the green reading or, under
    `answered`, the event that answered each red file, why), is walked
    `blocked -> in_progress`, and is handed to `_merge`, which rebases onto main and merges only on a gate it runs
    itself (`gate_plan.R42_FINISH_KEY`), or blocks again with a classed red. The record is written first, so a second
    red is never redriven by this rule (factory F-027 item 2). Called with the pass lease held and, since SEL-273, the filing
    lock released (`dispatch._main_red_regate`, `run_record` True): this re-merge always runs a gate. `run_record` False
    is a caller under the lock, as `regate`'s. Returns the records written.

    SEL-339 (Amendment 63.1): the records and main's head are read again after each merge round, so of two branches that hold
    one repair the second is judged after the first one landed. A block whose re-gate can never come (the kept worktree
    is gone, or main no longer holds its base) gets the same record once, with `refused`, and nothing is merged: until
    then it was passed over on every pass without a word. A task a person holds (`redrive.held_by_hand`) gets neither, so
    its one re-gate is still there when the hold is lifted.

    REVIEW-025 F-03: a task whose commits git could not read (`_ancestry`) gets no record either: it is said, the other
    tasks are judged, and the next pass asks again. What ends a block whose base is gone from the repository is the same
    `refused` record: main's whole history was then read, and it does not hold the base."""
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    main = WT.rev(project_dir, cfg["branch"])
    is_ancestor = _ancestry(project_dir)
    events = read_events(project_dir)
    tasks = []
    for e in events:
        p = e.get("payload") or {}
        if (e.get("event_type") == D.EVENT_FINISHED and p.get("outcome") == "merge_blocked"
                and (p.get("merge") or {}).get("reason") == "regate_red" and p.get("task_id") not in tasks):
            tasks.append(p["task_id"])
    ran: dict = {}

    def passed(run: dict) -> set:
        if run["event_id"] not in ran:
            ran[run["event_id"]] = GP.files_passed(run, project_dir)
        return ran[run["event_id"]]

    out = []
    for tid in tasks:
        try:
            due = GP.r42_due(events, tid, is_ancestor=is_ancestor, main=main, passed=passed)
        except AncestryUnread as exc:
            click.echo(f"regate: {tid[:8]} not judged in this pass, the next one asks again: {exc}", err=True)
            continue
        refused, why = due.get("refused"), due["why"]
        if not (due["due"] or due.get("waiting") or refused):
            continue
        fin = due["block"]["payload"]
        if (fin.get("mode") != "worktree" or not fin.get("worktree") or not fin.get("branch")
                or not (project_dir / fin["worktree"]).exists()):
            refused = GP.REFUSED_WORKTREE_GONE
            why = f"the kept worktree {fin.get('worktree')} is gone, so there is nothing to re-gate"
        if not due["due"] and not refused:
            continue
        # Read anew: the record below spends the one re-gate, and `events` is as old as the reading of the runs above.
        if S._state_of(driver, database, tid) != "blocked" or RD.held_by_hand(read_events(project_dir), tid):
            continue
        if refused:
            merge = fin.get("merge") or {}
            record = {"task_id": tid, "answers": due["block"].get("event_id"), "branch": fin.get("branch"),
                      "worktree": fin.get("worktree"), "main": main, "main_red": merge.get("main_red"),
                      "red_class": (merge.get("red_class") or {}).get("class"), "green": None, "refused": refused,
                      "why": f"not re-gated: {why}; the block waits for a person (AD-034-R42 as amended by ADDENDUM 63)"}
            S._emit(project_dir, session_id, GP.EVENT_MAIN_RED_REGATED, record)
            click.echo(f"regate: {tid[:8]} {record['why']}", err=True)
            out.append(record)
            continue
        wt = project_dir / fin["worktree"]
        if not run_record and not record_ready_under_lock(project_dir, cfg, wt, tid, session_id, by="regate"):
            continue
        merge = fin.get("merge") or {}
        record = {"task_id": tid, "answers": due["block"].get("event_id"), "branch": fin["branch"],
                  "worktree": fin["worktree"], "main": main, "main_red": merge.get("main_red"),
                  "red_class": (merge.get("red_class") or {}).get("class"),
                  "green": (due.get("green") or {}).get("event_id"), "why": due["why"]}
        for key in ("repairs", "answered"):
            if due.get(key):
                record[key] = due[key]
        S._emit(project_dir, session_id, GP.EVENT_MAIN_RED_REGATED, record)
        out.append(record)
        if not _reopen(project_dir, driver, database, domain_config, session_id, tid):
            continue
        finish = {**fin, GP.R42_FINISH_KEY: {k: record[k] for k in ("answers", "green", "repairs") if k in record}}
        for stale in ("regate", RD.FINISH_KEY):     # a kept regate's checks are not evidence for this re-gate
            finish.pop(stale, None)
        extra = merge_extra(project_dir, tid, fin, wt.name)
        name = _task_name(driver, database, tid) or wt.name
        click.echo(f"regate: {tid[:8]} blocked regate_red on main's red; {due['why']}; merging {fin['branch']}")
        _merge(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name, extra,
               lease_cm=nullcontext, run_record=run_record, pass_made=True)
        events, main = read_events(project_dir), WT.rev(project_dir, cfg["branch"])
    return out


# ======================================= a redriven merge block goes on from its kept branch (SEL-344, AD-034 ADDENDUM 64)

def merge_redriven(project_dir, config, driver, database, domain_config, session_id, cfg,
                   run_record: bool = False) -> list:
    """Merge the kept branch of each task whose redrive asked for a new gate and no session (`redrive.awaiting_merge`).
    Returns the ids of the tasks taken up.

    Each is walked `blocked -> in_progress` and handed to `_merge`, which rebases onto main, gates, fast-forwards and
    completes, or blocks it again with its own reason. After a red the tip merges only on a gate this round ran
    (`redrive.FINISH_KEY`, as `gate_plan.R42_FINISH_KEY`). Either way a new `dispatch_finished` answers the redrive, so
    one redrive is one round.

    The route is read again here: an addendum filed since the redrive, or a tree that has gone, puts the task back on
    the queue instead, for the session the block now needs. A hold a person set since the redrive withdraws it
    (`redrive.awaiting_merge`), until the next redrive. Called with the pass lease held and the filing lock released
    (`dispatch._main_red_regate`), after R42's own re-gate, whose finish answers the redrive too. `run_record` False is a
    caller under the lock, as `regate`'s."""
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events
    project_dir = Path(project_dir)
    events = read_events(project_dir)
    asked = {(e.get("payload") or {}).get("task_id") for e in events
             if e.get("event_type") == RD.EVENT_REDRIVE and e["payload"].get("route") == RD.ROUTE_MERGE}
    taken = []
    for tid in sorted(asked - {None}):
        redriven = RD.awaiting_merge(events, tid)
        if redriven is None or S._state_of(driver, database, tid) != "blocked":
            continue
        named = RD.ROUTE_MERGE if redriven["payload"].get("asked") else None
        try:
            route = RD.route_of(project_dir, events, tid, ask=named)
        except RD.RedriveRefused:               # `--regate`, and since then an addendum was filed or the tree has gone
            route = RD.route_of(project_dir, events, tid)
        if route["route"] != RD.ROUTE_MERGE:
            try:
                out = RD.redrive(project_dir, driver, database, domain_config, tid, S.ACTOR, session_id, events=events)
            except RD.RedriveRefused as exc:    # SEL-368: held since the reading above, say; the next is still taken up
                click.echo(f"redriven: {tid[:8]} is not put back on the queue: {exc}", err=True)
                continue
            click.echo(RD.redriven_line(tid, out))
            taken.append(tid)
            continue
        fin = next(e["payload"] for e in reversed(events) if e.get("event_id") == route["answers"])
        wt = project_dir / fin["worktree"]
        if not run_record and not record_ready_under_lock(project_dir, cfg, wt, tid, session_id, by="redrive"):
            continue
        if not _reopen(project_dir, driver, database, domain_config, session_id, tid):
            continue
        finish = {**fin, RD.FINISH_KEY: {"redrive": redriven.get("event_id"), "answers": route["answers"],
                                         "reason": route["reason"], "by": redriven["payload"].get("by")}}
        for stale in ("regate", GP.R42_FINISH_KEY):
            finish.pop(stale, None)
        name = _task_name(driver, database, tid) or wt.name
        click.echo(f"redriven: {tid[:8]} blocked {route['reason']}; {route['why']}; merging {fin['branch']} "
                   f"(AD-034 ADDENDUM 64)")
        taken.append(tid)
        _merge(project_dir, config, driver, database, domain_config, session_id, cfg, finish, name,
               merge_extra(project_dir, tid, fin, wt.name), lease_cm=nullcontext, run_record=run_record, pass_made=True)
        events = read_events(project_dir)
    return taken
