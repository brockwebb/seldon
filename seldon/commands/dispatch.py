"""`seldon dispatch` — the standing dispatcher.

Implements `ai-readiness-kg/docs/design/2026-09-15_DN-006_standing_dispatcher.md` decisions 1
to 10 (decision 8, the cadence, landed with `cc_tasks/2026-09-16_cadence_and_enable.md`), and
the rule that the dispatcher commits and pushes every line it writes to the tracked event store
(`cc_tasks/2026-09-16_dispatcher_commits_its_record.md`, DN-006 ADDENDUM_04).

    seldon dispatch once        one evaluation pass, at most one launch, exit
    seldon dispatch status      the live criteria vector for every candidate
    seldon dispatch lease reap  operator-only; refuses while the holder PID is alive

With `dispatch.max_parallel > 1` (SEL-004, AD-034; `seldon.commands.dispatch_worktree`) a pass
may launch several non-exclusive tasks, each in its own git worktree under a detached
supervisor (`seldon dispatch supervise`, hidden) that merges it on green. At the default of 1
nothing here changes, and `tests/test_dispatch_serial_transcript.py` holds that byte for byte.

**There is no daemon.** launchd is the loop and `once` is the pass, which is the pattern
`scripts/jobs/biblio_resume_job.py` already runs under in the project this was built for. A
daemon would add a process to supervise and would not make anything happen sooner than the
poll interval does.

**The pass writes at most one launch and never retries.** A retry is a decision — it belongs to
the OODA that reads the log, not to a loop that cannot see why the last attempt failed
(DN-006 decision 4).

Argument parsing and presentation only; the evaluation, the lease and the config live in
`seldon.core.dispatch` so each criterion is testable against a fixture that fails exactly it.
"""
from __future__ import annotations

import json
import math
import os
import re
import shlex
import signal
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path

import click
import yaml

from seldon import models
from seldon.commands.dispatch_root import ACTOR, dispatch_group
from seldon.config import (
    bind_process_session, get_current_session, get_neo4j_driver, load_project_config,
)
from seldon.core import cadence as C
from seldon.core import qc
from seldon.core import dispatch as D
from seldon.core import instruction_context as IC
from seldon.core import own_processes as OWN
from seldon.core import session_loads as LOADS
from seldon.core import stations as QS
from seldon.core import step_times as STEPS
from seldon.core import workspace_port as WP
from seldon.core import worktree as WT
from seldon.core.artifacts import transition_task
from seldon.core.events import append_event, make_event
from seldon.core.moving import is_future
from seldon.domain.loader import load_domain_config

#: The CC dispatch line `CLAUDE.md` prescribes, verbatim. The prompt is not composed here for
#: taste; it is the protocol's own sentence, and a dispatcher that paraphrased it would be
#: sending a session a different instruction from the one an operator sends.
#:
#: The one addition is `HEADLESS_CLAUSE`, which the operator's line does not carry because it
#: is false of an interactive session: under `claude -p` a turn end is the process end, and
#: the first session on `c609b1e1` (2026-09-16T14:44:47Z) backgrounded its suite, ended its
#: turn to be notified, and died with no RESULT. `ai-readiness-kg` `CLAUDE.md` states the same
#: sentence under "Headless sessions" and a test there asserts the two are byte-identical.
HEADLESS_CLAUSE = (
    "This session is headless: there is no next turn and ending it ends the process. "
    "Poll every detached command to its EXIT line inside this turn; never use "
    "background-task mode or wait to be notified."
)
#: The one path the finish check reads for a task's RESULT (`result_present`), relative to the
#: checkout. SEL-255 (filing 99290a06, factory FAC-03 ask (a)): the launch prompt and every finish
#: site take it from `finish_result_rel`, so the instruction a session is given and the path its
#: finish checks are one value. Not a tunable: it is the protocol's RESULT convention (LESSON-003).
RESULT_REL_TEMPLATE = "cc_tasks/{stem}_RESULT.md"


def finish_result_rel(stem: str) -> str:
    """`cc_tasks/<stem>_RESULT.md`: the path the finish reads, and the path the launch prompt names."""
    return RESULT_REL_TEMPLATE.format(stem=stem)


DISPATCH_LINE = (
    "Read CLAUDE.md, then execute {rel}. Glob and read all sibling {stem}_ADDENDUM*.md files "
    "before starting; an addendum can amend or SUPERSEDE the base task. " + HEADLESS_CLAUSE
)

#: SEL-255: a session whose task file named no RESULT path finished every Part, passed its Stop
#: gate, exited 0 and was recorded `session_failed` because the prompt never named the one path
#: the finish reads (icsp_notebook ICSP-013, `dispatch_finished` 27c30ef1, 2026-12-13T20:53:09Z;
#: factory FAC-01, FAC-02). A clause of its own after the dispatch line, as `HEADLESS_CLAUSE` is,
#: so the operator's line stays verbatim; `result_clause` fills it from `finish_result_rel`.
RESULT_CLAUSE = (
    "Write this task's RESULT at {result} and commit it: the finish reads that path and no other, "
    "whatever name the task file gives it."
)


def result_clause(rel: str) -> str:
    """`RESULT_CLAUSE` for the task file `rel`, naming the path its finish reads."""
    return RESULT_CLAUSE.format(result=finish_result_rel(Path(rel).stem))

#: The mechanical guard under the clause. Claude Code documents
#: `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` as disabling "all background task functionality,
#: including the `run_in_background` parameter on Bash and subagent tools, auto-backgrounding,
#: and the Ctrl+B shortcut" (code.claude.com/docs/en/env-vars; checked against CLI 2.1.273).
#: Not a tunable: a dispatched session with background tasks enabled is the defect.
HEADLESS_ENV = {"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"}

#: `proposed` has no edge to `in_progress` on the ResearchTask state machine
#: (`seldon/domain/research.yaml`: proposed -> [accepted, rejected, superseded, withdrawn]).
#: DN-006 decision 4 calls the claim "the `in_progress` transition"; from `proposed` that is
#: two transitions, and the walk is the same shape `walk_to_completed` already uses for the
#: close path. Recorded in the DN-006 addendum rather than deviated from silently.
CLAIM_PATH = {"proposed": ["accepted", "in_progress"], "accepted": ["in_progress"]}


def _now() -> str:
    return _utcnow().isoformat().replace("+00:00", "Z")


def _utcnow() -> datetime:
    """The pass's clock, as one seam.

    Everything time-dependent in a pass — the cadence's "is this period due", the instance's
    date, the timestamps on the events — reads the clock through here, so a test can freeze it
    at a hand-checked instant and exercise the real calendar rather than whatever today
    happens to be. The scan harness has the same seam for the same reason (`scan/clock.py`):
    a schedule whose behaviour can only be tested during the first week of a month is a
    schedule that is untested for three weeks out of four.
    """
    return datetime.now(timezone.utc)


def _open_project():
    # The dispatcher's own events carry this process's id, never a session file another
    # process left (ai-readiness-kg/cc_tasks/2026-09-16_session_id_names_the_process.md
    # decisions 1(c) and 2). An id inherited from the environment still wins over it.
    bind_process_session()
    config = load_project_config()
    project_dir = Path.cwd()
    driver = get_neo4j_driver(config)
    domain_config = load_domain_config(
        Path(__file__).parent.parent / "domain"
        / f"{config['project'].get('domain', 'research')}.yaml")
    return (project_dir, config, driver, config["neo4j"]["database"], domain_config,
            get_current_session(project_dir))


@STEPS.timed()
def _tasks(driver, database, include_future: bool = False) -> list:
    """Every open ResearchTask, with its `precedes` predecessors' states.

    The graph IS the queue (DN-006 decision 1): there is no separate table to keep in step,
    and a task becomes dispatchable by being registered, not by being enqueued.

    A `FUTURE` task (TRIAGE-001 rule 4) is left out unless `include_future`: it is a parked
    idea, so it is neither a candidate nor a line in the pass's log, its counts or `status`.
    The reconciler (`_registered_files`) reads every registered task's file instead, because a
    registered FUTURE task file still has to be committed or it leaves the tree dirty.
    """
    # SEL-097 (AD-034-R48): each predecessor carries its edge's `kind` (None on an edge with none, read as `order`),
    # and `writes_with` names every task a `writes` edge joins to this one in EITHER direction, so the planner can hold
    # a candidate back from a partner that is running even when the partner is its successor (a running task is
    # `in_progress`, so it is not a row here to carry the edge itself).
    q = ("MATCH (t:ResearchTask) WHERE t.state IN $states "
         "OPTIONAL MATCH (p:ResearchTask)-[e:PRECEDES|precedes]->(t) "
         "WITH t, collect({artifact_id: p.artifact_id, state: p.state, name: p.name, "
         "                 source_file: p.source_file, updated_at: p.updated_at, kind: e.kind}) AS predecessors "
         # SEL-386 (AD-037-R39): the merged tasks whose left Parts this one carries, which c2 does not wait for.
         "OPTIONAL MATCH (t)-[:LANDS]->(b:ResearchTask {state: 'blocked'}) WHERE b.block_reason STARTS WITH $left "
         "WITH t, predecessors, collect(DISTINCT b.artifact_id) AS carries "
         "OPTIONAL MATCH (t)-[w:PRECEDES|precedes]-(o:ResearchTask) WHERE w.kind = $writes "
         "RETURN t.artifact_id AS artifact_id, t.name AS name, t.state AS state, "
         "       t.source_file AS source_file, t.created_at AS created_at, "
         "       t.description AS description, t.waits_on_external AS waits_on_external, "
         # SEL-023 (AD-036-R17, AD-038-R19): what the task is and who launches it, read before its file.
         "       t.task_kind AS task_kind, t.dispatch_mode AS dispatch_mode, "
         "       t.dispatch_launcher AS dispatch_launcher, "
         "       predecessors, carries, collect(DISTINCT o.artifact_id) AS writes_with "
         "ORDER BY created_at")
    from seldon.core.precedence import KIND_WRITES
    with driver.session(database=database) as s:
        rows = [dict(r) for r in s.run(q, states=list(D.DISPATCHABLE_STATES), writes=KIND_WRITES,
                                        left=f"{D.BLOCK_REASON_PREFIX}{D.LEFT_OPENING}")]
    for r in rows:
        carries = set(r.pop("carries"))
        r["predecessors"] = [{**p, "carried_here": True} if p["artifact_id"] in carries else p
                             for p in r["predecessors"] if p.get("artifact_id")]
        r["writes_with"] = sorted(w for w in r["writes_with"] if w)
    if not include_future:
        rows = [r for r in rows if not is_future(r.get("description"))]
    return rows


@STEPS.timed()
def _cross_waits(project_dir: Path, tasks: list) -> dict:
    """c17's input (AD-038-R8): each task's unsatisfied waits on tasks in other projects' graphs, read once per pass.

    A target whose graph cannot be read is unsatisfied, and each one is logged to stderr (the pass's log), so an
    outage in another project is visible where the held task is. The waiting project's config is read here; a
    config that cannot be read is raised, not defaulted, because a pass that guessed would read the wrong graphs.
    """
    from seldon.core import cross_project as X
    return X.unsatisfied_waits(project_dir, tasks, on_error=lambda line: click.echo(line, err=True))


@STEPS.timed()
def _ooda_waits(project_dir: Path, cfg: dict, tasks: list) -> dict:
    """c18's input (AD-038-R17): each chained task's OODA gate, from one read of the ledger per pass. Nothing is read
    when the project's knowledge source is off, so a project that has not opted in pays nothing for it."""
    if not cfg["ooda"]["enabled"]:
        return {}
    from seldon.core.events import read_events
    return D.ooda_waits(project_dir, tasks, cfg, D.ooda_index(read_events(project_dir)), _utcnow())


@STEPS.timed()
def _ooda_fire(project_dir, config, cfg, driver, database, session_id) -> list:
    """AD-038-R16: run the OODAs due now (at most `dispatch.ooda.max_per_pass`) and commit their records. Callers hold
    the pass lease with no session in flight. Nothing is read when the knowledge source is off."""
    if not cfg["ooda"]["enabled"]:
        return []
    from seldon.commands import dispatch_ooda as DO
    records = DO.fire(project_dir, config, cfg, session_id, _tasks(driver, database))
    if records:
        _record_own_lines(project_dir, config, cfg)
    return records


@STEPS.timed("claims_in_flight")
def _claim_in_flight(driver, database) -> dict | None:
    """Any task the dispatcher already holds `in_progress`. c6's graph half.

    Scoped to a dispatcher claim marker: a task a HUMAN took `in_progress` is decision 10's
    territory — the rule that the operator does not hand-dispatch while this is enabled — and
    the dispatcher reports it rather than pretending to guard it.
    """
    q = ("MATCH (t:ResearchTask {state: 'in_progress'}) "
         "RETURN t.artifact_id AS artifact_id, t.claimed_by AS claimed_by, "
         "       t.claimed_at AS claimed_at")
    with driver.session(database=database) as s:
        for r in s.run(q):
            if str(r["claimed_by"] or "").startswith("dispatcher:"):
                return dict(r)
    return None


@STEPS.timed()
def _claims_in_flight(driver, database) -> list:
    """Every task a dispatcher claim holds `in_progress`, with its source file. SEL-004: in
    parallel mode several are in flight at once, one per worktree."""
    q = ("MATCH (t:ResearchTask {state: 'in_progress'}) "
         "WHERE t.claimed_by STARTS WITH 'dispatcher:' "
         "RETURN t.artifact_id AS artifact_id, t.claimed_by AS claimed_by, "
         "       t.claimed_at AS claimed_at, t.source_file AS source_file, t.name AS name "
         "ORDER BY t.claimed_at")
    with driver.session(database=database) as s:
        return [dict(r) for r in s.run(q)]


def live_launches(project_dir, cfg, driver, database, running_ids=None) -> set:
    """SEL-083 (REVIEW-006 F-05): the tasks this pass sees running: every dispatcher claim in flight (the in-place
    task, a worktree task, a lane task), every live worktree lease's task (a lane session that moved its own task still
    holds its slot, `dispatch_lane.unclaimed_lane_leases`), and the caller's `running_ids`. What `disk_reserved` reads
    the store against.

    SEL-086 (REVIEW-007 F-01): and the task the pass lease names while its holder is alive (`D.pass_lease_task`). A
    serial launch writes no per-worktree lease, so a serial session whose task left `in_progress` while it still ran
    was otherwise named stale and reserved nothing. The Kubernetes scheduler releases a pod's request only when the pod
    is observed gone, never because one source missed it."""
    live = {c["artifact_id"] for c in _claims_in_flight(driver, database)}
    live |= {lease["body"].get("worktree_task") for lease in D.worktree_leases(project_dir, cfg) if lease["alive"]}
    live.add(D.pass_lease_task(project_dir, cfg))
    live |= set(running_ids or ())
    return live - {None}


@STEPS.timed()
def disk_reservation(project_dir, cfg, driver, database, running_ids=None) -> dict:
    """`D.disk_reserved` over this project's store, against the launches this pass sees live (SEL-083 F-05)."""
    from seldon.core.events import read_events
    return D.disk_reserved(read_events(project_dir), live_launches(project_dir, cfg, driver, database, running_ids))


@STEPS.timed()
def evaluate_queue(project_dir, cfg, driver, database, tree, claim, lease_body, *,
                   running_ids: list | None = None, lane_running=(), tasks: list | None = None) -> tuple:
    """AD-038-R46 (SEL-062, REVIEW-001 F-15): the one evaluation stage every pass (serial and parallel), the lane's
    look and every status view runs, so a criterion added here reaches all of them. Returns `(band, rows)`.

    The stage: the standing band, c13's premise holds, c15's launch holds, the union state, cross-project waits, the
    OODA's waits, every task through `dispatch.evaluate`, FIFO with the lane first, and the lane's c6 on lane rows.
    The stage does not know its caller: it took a label naming one that nothing read, and SEL-071 (REVIEW-002 F-20)
    dropped it. `running_ids` is the parallel pass's worktree tasks in flight (None in the serial views, where c6 is
    the in-place claim); `lane_running` the lane tasks in flight; `tasks` the lane's look's own candidate list.

    Before this, the serial pass, the parallel pass, the lane's look and the two status views each built the rows by
    hand, and the parallel pass and both status views had drifted: no c13 or c15 in the parallel pass, no lane order or
    lane c6 in either status view (F-13). Prior art: pipes and filters (Shaw and Garlan 1996); the launch policy is
    the variable, the filters are shared."""
    from seldon.commands import dispatch_lane as LANE
    lane = LANE.lane_of(cfg)
    band = D.resolve_standing_band(project_dir, cfg["standing_band_ref"])
    tasks = _tasks(driver, database) if tasks is None else tasks
    holds = _premise_holds(project_dir, driver, database)
    launch_holds = _launch_holds(project_dir)
    union = D.union_state(project_dir)
    cross = _cross_waits(project_dir, tasks)
    ooda = _ooda_waits(project_dir, cfg, tasks)
    running = {} if running_ids is None else {"running": running_ids}
    # SEL-075 (AD-037-R9 as amended, ADDENDUM 10): a launch is admitted against free space less the allowances of every
    # launch still running, read from the store (so an in-place exclusive task and a lane task count as well as the
    # worktree tasks in `running_ids`). SEL-083 (REVIEW-006 F-04): whenever any launch is running, not only when the
    # caller passed `running_ids`; the lane's look passes none and launches beside a running exclusive task. F-05: only
    # the launches this pass sees live reserve; the store's others are named stale. With nothing running and nothing
    # stale the serial reading is unchanged (no `reserved_bytes`).
    reservation = disk_reservation(project_dir, cfg, driver, database, running_ids)
    if running_ids is not None or reservation["by_task"] or reservation["unmeasured"] or reservation["stale"]:
        running["disk_reserved"] = reservation["bytes"]
        running["disk_stale"] = reservation["stale"]
    rows = [D.evaluate(project_dir, t, cfg, band, tree, claim, lease_body, premise_holds=holds,
                       launch_holds=launch_holds, union=union, cross_waits=cross, ooda=ooda, **running) for t in tasks]
    # SEL-162 (AD-034 ADDENDUM 35): fixes for a fault that has recurred go after finished work, before the rest.
    from seldon.core import fix_first as FF
    fixes = FF.annotate(rows, project_dir, cfg.get(FF.KEY))
    first = _redrive_first(project_dir, cfg, driver, database)
    # SEL-295 (AD-034 ADDENDUM 52): work he asked for goes after those and before the rest; `fifo` reads the row's mark.
    from seldon.core import asked_first as AF
    AF.annotate(rows, project_dir, cfg.get(AF.KEY))
    rows = D.fifo(rows, lane, first=first, fixes=fixes)
    # SEL-213 (AD-034 ADDENDUM 36): a class recurring past its count holds the ordinary builds. A filter on `fifo`'s
    # output, after the order is set, not a `fifo` argument (SEL-213 ADDENDUM 01 section 01.3: stubs pin the signature).
    _recurring_hold(project_dir, cfg, rows, exempt=set(first) | set(fixes), lane=lane)
    # SEL-236 (AD-037-R37): a task naming a seldon change the session's release lacks is never launched on it.
    release_holds_change(project_dir, rows)
    LANE.mark_lane_rows(rows, list(lane_running), lane)
    return band, rows


# ------------------------------------------------- SEL-236 (AD-037-R37): a task runs on a release that holds its change

#: The header a task names the seldon change it depends on with: commits and seldon task ids, comma-separated.
HEADER_NEEDS_SELDON = "Needs seldon"
NEEDS_SELDON_GRAMMAR = ("`**Needs seldon:** <ref>[, <ref>...]`, each ref a seldon commit (7 to 40 hex digits) or a "
                        "seldon task id whose merge the dispatcher recorded (`SEL-212`); a parenthesis after a ref is "
                        "prose and is not read")
#: The criterion, numbered after SEL-213's c19, and its refusal reason (`D.first_refusal_reason`).
CRITERION_RELEASE = "c20"
_COMMIT_REF_RE = re.compile(r"^[0-9a-f]{7,40}$")
_TASK_REF_RE = re.compile(r"^[A-Z][A-Z0-9]*-\d+[A-Z0-9]*$")


def parse_needs_seldon(value: str | None) -> dict:
    """The `**Needs seldon:**` header: `{refs, error}`. None or absent is `{refs: [], error: None}`."""
    if value is None:
        return {"refs": [], "error": None}
    bare = re.sub(r"\([^)]*\)", " ", value).replace("`", " ")
    items = [i.strip().rstrip(".").strip() for i in bare.split(",")]
    items = [i for i in items if i]
    bad = [i for i in items if not (_COMMIT_REF_RE.match(i) or _TASK_REF_RE.match(i))]
    if not items or bad:
        what = f"{', '.join(repr(b) for b in bad)} is not a ref" if bad else "it names no ref"
        return {"refs": [], "error": f"`**{HEADER_NEEDS_SELDON}:**` {value!r} does not parse ({what}); expected "
                                     f"{NEEDS_SELDON_GRAMMAR}"}
    return {"refs": list(dict.fromkeys(items)), "error": None}


def _task_file_re(task_ref: str):
    return re.compile(rf"(^|/)\d{{4}}-\d{{2}}-\d{{2}}_{re.escape(task_ref)}_")


def merge_event_of(events: list, task_ref: str) -> dict | None:
    """The newest `dispatch_finished` that landed the task `task_ref` (`SEL-212`) on the branch, and whose task file is
    `<date>_<ref>_...`. Landed is `stations.finish_landed`, so also a merge whose completion waits for its return or a
    Part: the question is what the code holds, not whether the task is complete. None when none is recorded (a task not
    merged yet, or one merged by hand, whose commit the header then names instead)."""
    pat = _task_file_re(task_ref)
    found = None
    for e in events:
        if e.get("event_type") != D.EVENT_FINISHED:
            continue
        p = e.get("payload") or {}
        if QS.finish_landed(p) and (p.get("merge") or {}).get("commit") \
                and pat.search(str(p.get("source_file") or "")):
            found = e
    return found


def merged_commit_of(events: list, task_ref: str) -> str | None:
    """The merge commit seldon's dispatcher recorded for the task `task_ref` (`merge_event_of`), or None."""
    e = merge_event_of(events, task_ref)
    return e["payload"]["merge"]["commit"] if e else None


def _open_task_state(events: list, task_ref: str) -> str | None:
    """The state of the task `task_ref` in seldon's record while it is open, else None (closed, or no such task)."""
    from seldon.core import kept_events as KE
    pat = _task_file_re(task_ref)
    return next((n["state"] for n in KE.log_state(events).values()
                 if n["type"] == "ResearchTask" and n["state"] in KE.OPEN_TASK_STATES
                 and pat.search(str(n["props"].get("source_file") or ""))), None)


def _release_waits(project_dir, rel: dict, c20: dict, events, own_events) -> list | None:
    """SEL-334 (AD-037-R37 as amended): what each ref the release lacks still waits for, or None when the end of one has
    passed: then no later pass clears the hold by itself, and `_stuck_refusals` counts it. A reading that fails is None
    too, and said in `c20["wait_unread"]`."""
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.core.events import read_events
    if not c20["missing"]:
        return None                                              # the header does not parse
    waits = []
    try:
        source = Path(rel["source"])
        events = read_events(source) if events is None else events
        for m in c20["missing"]:
            is_task = bool(_TASK_REF_RE.match(m["ref"]))
            if m["commit"] is None:
                state = _open_task_state(events, m["ref"])
                ahead = f"{m['ref']} to merge ({state})" if state else None
            elif m.get("unknown"):
                ahead = None
            else:
                merge = merge_event_of(events, m["ref"]) if is_task else None
                ahead = RC.release_ahead(
                    project_dir, m["commit"], merged_at=merge["timestamp"] if merge else None, running_sha=rel["sha"],
                    home_dir=REL.home(), seldon_checkout=source, branch=D.load_dispatch_config(source)["branch"],
                    seldon_events=events,
                    own_events=lambda: read_events(Path(project_dir)) if own_events is None else own_events)
                ahead = f"{ahead} ({m['ref']})" if ahead and is_task else ahead
            if ahead is None:
                return None
            waits.append(ahead)
    except Exception as exc:                                    # noqa: BLE001  (recorded on the row, and counted)
        c20["wait_unread"] = f"{type(exc).__name__}: {exc}"
        return None
    return waits


def release_holds_change(project_dir, rows: list, *, release: dict | None = None, seldon_events=None,
                         own_events=None) -> list:
    """Set c20 (not ok) on every candidate row whose `**Needs seldon:**` names a change the session's release lacks, or
    a header that does not parse or a ref that resolves to no commit; return the held task ids (AD-037-R37).

    Adds a criterion and never removes one (SEL-213's `apply` shape). A row without the header is untouched, and
    nothing is read for a pass none of whose rows has one. `release` is `REL.launch_release`'s reading and
    `seldon_events` seldon's own store, both read once and only when needed; tests pass them, and `own_events`, this
    project's store. SEL-334: `c20["waits_for"]` is what the hold still waits for (`_release_waits`), None when its end
    has passed."""
    from seldon import release as REL
    held, rel, events = [], release, seldon_events
    for row in rows:
        if not row.get("candidate") or not row.get("source_file"):
            continue
        path = Path(project_dir) / row["source_file"]
        try:
            value = D._header_value(path.read_text(encoding="utf-8", errors="surrogateescape"), HEADER_NEEDS_SELDON)
        except OSError:
            continue   # c1 already holds a task whose file is not there
        if value is None:
            continue
        parsed = parse_needs_seldon(value)
        if rel is None:
            rel = REL.launch_release(cwd=Path(project_dir))
        c20 = {"needs": parsed["refs"], "release": rel["sha"], "live": rel["live"], "missing": [], "ok": True}
        if parsed["error"]:
            c20["message"] = parsed["error"]
            c20["ok"] = False
        for ref in parsed["refs"]:
            commit = ref
            if _TASK_REF_RE.match(ref):
                if events is None:
                    from seldon.core.events import read_events
                    events = read_events(Path(rel["source"]))
                commit = merged_commit_of(events, ref)
                if commit is None:
                    c20["missing"].append({"ref": ref, "commit": None,
                                           "why": f"seldon's record holds no merge of {ref}; it is not merged yet, or "
                                                  f"was merged by hand, and the header then names its commit"})
                    continue
            try:
                lacks = REL.lacking(rel["source"], commit, rel["sha"], live=rel["live"])
                if lacks is None:
                    continue
                newest = "" if lacks.startswith(commit) else f" (its newest package commit, {lacks[:12]}, is missing)"
                why = (f"the release this pass hands its session ({rel['sha'][:12]}"
                       f"{', the live checkout' if rel['live'] else ''}) does not contain {commit[:12]}{newest}; a pass "
                       f"started on a release that holds it launches it (AD-037-R26: a pass never changes release)"
                       f"{_current_hint(rel, commit)}")
            except REL.ReleaseError as exc:
                c20["missing"].append({"ref": ref, "commit": commit, "unknown": True,
                                       "why": f"{ref} resolves to no commit in seldon's checkout {rel['source']}: "
                                              f"{exc}"})
                continue
            c20["missing"].append({"ref": ref, "commit": commit, "why": why})
        if c20["missing"]:
            c20["ok"] = False
        if c20["ok"]:
            row.setdefault("criteria", {})[CRITERION_RELEASE] = c20
            continue
        if "message" not in c20:
            c20["message"] = "; ".join(f"{m['ref']}: {m['why']}" for m in c20["missing"])
        c20["waits_for"] = _release_waits(project_dir, rel, c20, events, own_events)
        row.setdefault("criteria", {})[CRITERION_RELEASE] = c20
        row["eligible"] = False
        row["failed"] = [*(f for f in row.get("failed") or [] if f != CRITERION_RELEASE), CRITERION_RELEASE]
        held.append(row["task_id"])
    return held


def _current_hint(rel: dict, commit: str) -> str:
    """Where the held task's remedy is, when `current` already holds the change: seldon's own next pass starts on
    `current`, and a pinned repository's link (AD-037-R33) moves at its next trial (R34) or by the operator's hand.
    Empty when `current` lacks it too (seldon's pass has not promoted it yet) or cannot be read."""
    from seldon import release as REL
    try:
        name = REL.current_holding(rel["source"], commit, rel["sha"])
    except REL.ReleaseError:
        return ""
    if name is None:
        return ""
    return (f". `current` ({name[:12]}) holds it: a repository with no link of its own starts its next pass on "
            f"it, and a pinned repository's link moves at its next trial (AD-037-R34) or by "
            f"`python -m seldon release promote {name[:12]} --repository <name>`")


def _recurring_hold(project_dir, cfg, rows, *, exempt: set, lane, repo: str | None = None, now=None) -> list:
    """SEL-213 (AD-034 ADDENDUM 36): c19 on every ordinary candidate while a failure class is held; returns the held
    task ids. Nothing read and nothing changed without `dispatch.recurring_class_hold`. `repo` and `now` default to
    this repository's name (`qc.repository_name`: the primary's directory, from a worktree too) and the clock."""
    from seldon.core import recurring_hold as RH
    hold = cfg.get(RH.KEY)
    if not hold:
        return []
    return RH.apply(rows, _recurring_hold_state(project_dir, cfg, hold, repo, now), hold, exempt, lane)


def _hold_repo(project_dir, hold, repo):
    from seldon.core import recurring_hold as RH
    if repo is None and hold["scope"] == RH.SCOPE_REPOSITORY:
        return qc.repository_name(Path(project_dir))
    return repo


def _recurring_hold_state(project_dir, cfg, hold, repo, now) -> dict:
    """The hold's state, from SEL-162's register reader (one reading of the register, no second reader)."""
    from datetime import datetime, timezone
    from seldon.core import fix_first as FF
    from seldon.core import recurring_hold as RH
    register = FF.read_register(cfg[FF.KEY]["register_path"])
    return RH.evaluate(register, hold, _hold_repo(project_dir, hold, repo), now or datetime.now(timezone.utc))


def _redrive_first(project_dir, cfg, driver, database) -> set:
    """SEL-098 (AD-034-R46): under `dispatch.concurrency: optimistic`, the tasks whose redrive goes first among
    launches (each a kept branch holding paths, `optimistic.redrive_first`), unchanged.

    SEL-142 Part A (AD-034 ADDENDUM 30): under `declared`, finished work waiting to land (`D.finished_first`): a
    redrive whose kept branch exists, and a task carrying a `lands` edge. A project with neither orders as before."""
    from seldon.core import optimistic as OP
    from seldon.core import worktree as WT
    from seldon.core.events import read_events
    if OP.is_optimistic(cfg):
        return OP.redrive_first(project_dir, cfg["branch"], read_events(project_dir),
                                lambda paths: WT.union_files(project_dir, paths))
    from seldon.core import filing as F
    # No driver is a caller that reads no graph (the evaluation's unit harnesses); it has no lands edges to read.
    return D.finished_first(
        read_events(project_dir), F.landing_tasks(driver, database) if driver is not None else set(),
        lambda b: WT.git(project_dir, "rev-parse", "--verify", "-q", f"refs/heads/{b}").returncode == 0)


@STEPS.timed()
def pass_alarms(project_dir, session_id, cfg, rows, tree, claim, driver, database, dry_run) -> None:
    """AD-038-R46: the one alarm stage every pass runs over its evaluated rows: the last-pass record for `seldon go`,
    the stuck streak, and SEL-052's held alarm (a blocked task is not a candidate, so only the held alarm rings for
    it). REVIEW-001 F-07: the held alarm was called by the serial pass alone, so `held_alarm_after_s` never acted in
    a parallel project."""
    _record_last_pass(project_dir, cfg, rows, tree, claim, dry_run)
    line = D.order_line(rows)
    if line:
        click.echo(line)            # SEL-295: which class put a task where it is
    _stuck(project_dir, session_id, cfg, rows, tree, claim, dry_run)
    _unjudged_claim(project_dir, session_id, cfg, claim, dry_run)
    _held(project_dir, session_id, cfg, driver, database, dry_run)
    _fix_first_records(project_dir, session_id, rows, dry_run)
    _recurring_hold_records(project_dir, session_id, cfg, rows, dry_run)


def _unjudged_claim(project_dir, session_id, cfg, claim, dry_run) -> None:
    """SEL-343 (DN-006 ADDENDUM 10): the one wait nothing ends. An in-place holder keeps the pass lease from its claim to
    its finish, so a pass that holds the lease and still finds an in-place claim, after `reap_dead_inplace`, has one it
    may not judge: made under another host name. One Mac has claimed under two (`docs/evidence/waits_in_the_record/`), so
    its holder may be dead here with nothing left to end it, and while a claim is in flight `_stuck` counts nothing. It
    is counted as a standing condition: one `dispatch_stuck` per claim, cleared when the claim is gone. The pass still
    decides as it did."""
    if dry_run:
        return
    if claim is None:
        _standing_cleared(project_dir, cfg, D.WAIT_IN_PLACE_CLAIM)
        return
    task_id, holder = claim.get("artifact_id"), claim.get("claimed_by")
    _standing_streak(project_dir, session_id, cfg, D.WAIT_IN_PLACE_CLAIM, identity=f"{task_id}@{holder}",
                     detail={"claimed_task": task_id, "holder": holder, "claimed_at": claim.get("claimed_at")},
                     remedy=f"task {str(task_id)[:8]} is claimed in place by {holder}, which this host cannot show to be "
                            f"dead; if no session of it runs there, `seldon task update {task_id} --state blocked "
                            f"--reason ...`, then `seldon dispatch redrive {str(task_id)[:8]}`")


def _recurring_hold_records(project_dir, session_id, cfg, rows, dry_run, *, repo: str | None = None,
                            now=None) -> dict | None:
    """SEL-213 (AD-034 ADDENDUM 36): one `dispatch_recurring_class_hold` when the hold starts, ends or changes the
    classes or tasks it holds, and one when the register cannot be read; never one per pass while nothing changes.
    Nothing on a dry run, and nothing read without the key. The register is read again here, after the evaluation,
    because a hold that has ended leaves no c19 on any row to say why it ended."""
    from seldon.core import recurring_hold as RH
    hold = cfg.get(RH.KEY)
    if dry_run or not hold:
        return None
    from seldon.core.events import read_events
    repo = _hold_repo(project_dir, hold, repo)
    state = _recurring_hold_state(project_dir, cfg, hold, repo, now)
    held = [r for r in rows if not (r.get("criteria") or {}).get(RH.CRITERION, {}).get("ok", True)]
    last = None
    for e in read_events(project_dir):
        if e.get("event_type") == RH.EVENT:
            last = e.get("payload") or {}
    payload = RH.record_due(state, hold, held, last, repo)
    if payload is None:
        return None
    _emit(project_dir, session_id, RH.EVENT, payload)
    click.echo(f"recurring class hold: {payload['state']}: {payload['why']}")
    return payload


def _fix_first_records(project_dir, session_id, rows, dry_run) -> list:
    """SEL-162 (AD-034 ADDENDUM 35): one `dispatch_fix_first_ordinary` per task, key and reason for a task whose
    `**Failure class:**` line claims the recurring-fix class but has no register behind it, so it is ordered as
    ordinary work. Nothing on a dry run, and nothing read when no row carries such a claim."""
    from seldon.core import fix_first as FF
    if dry_run or not any((r.get(FF.ROW_KEY) or {}).get("claims") and not r[FF.ROW_KEY]["member"] for r in rows):
        return []
    from seldon.core.events import read_events
    due = FF.records_due(rows, read_events(project_dir))
    for payload in due:
        _emit(project_dir, session_id, FF.EVENT_ORDINARY, payload)
        click.echo(f"fix first: {payload['task_id']} ordered as ordinary work: {payload['reason']}")
    return due


def review_launches(project_dir, config, driver, database, domain_config, session_id, cfg, rows: list, dry_run,
                    *, want: int, refusals: list | None = None) -> tuple:
    """AD-038-R46: station (a)'s premise review (AD-037-R6 (a)) over the rows a pass would launch, in order, until
    `want` pass. Returns `(reviewed, stopped)`: the rows whose premises hold, each with its review, and whether a
    sibling's lease on this project's environment stopped the review (it holds for every task here alike, so the pass
    launches none of them). A row whose own premise is false is refused with its Issue and the next is reviewed.

    SEL-137: `refusals`, when given, collects `(row, kind)` for each row refused on its own premises, `kind`
    `premise_waiting` (AD-038-R47: launch premises that do not hold yet, no Issue) or `premise_false` (an Issue, or a
    wait past its timeout). The parallel pass releases a waiting row's slot by it; both passes record their outcome."""
    reviewed = []
    for row in rows:
        if len(reviewed) >= want:
            break
        with STEPS.step("premise_review", task=row["task_id"]):
            review = _premise_review(project_dir, config, driver, database, domain_config, session_id, cfg, row,
                                     dry_run)
        if review["ok"]:
            row["premises"] = review
            reviewed.append(row)
            continue
        if review["environment"]["outcome"] != "true":
            return [], True
        if refusals is not None:
            # `_premise_review` moves an expired wait and an unrunnable timeout into `false`, so a review with nothing
            # false and something waiting is exactly the one it recorded as `premise_waiting`.
            waits = not review.get("false") and bool(review.get("waiting"))
            refusals.append((row, QS.REFUSED_PREMISE_WAITING if waits else QS.REFUSED_PREMISE_FALSE))
    return reviewed, False


def _survey(project_dir, config, driver, database):
    """Everything a pass needs to decide, gathered once. Shared by `once` and `status` so the
    two can never disagree about what the criteria said."""
    cfg = D.load_dispatch_config(project_dir, config)
    lease_body = D.read_lease(D.config_path(project_dir, cfg["lease_file"]))
    if cfg["max_parallel"] > 1:
        # SEL-004: the parallel pass's own survey, plan included, so `status` shows why a
        # task waits beside the running ones exactly as the next pass would decide it.
        # SEL-113: a pass held to one lane plans at one lane, so status's plan is the held pass's.
        from seldon.commands import dispatch_worktree as W
        lanes = cfg if qc.parallel_opted_in(project_dir, config) else {**cfg, "max_parallel": HELD_LANES}
        survey = W.survey(project_dir, lanes, driver, database, lease_body)
        return cfg, survey["band"], survey["tree"], lease_body, survey["claim"], survey["rows"]
    from seldon.commands import dispatch_lane as LANE
    tree = D.tree_state(project_dir)
    lane_running = []
    if LANE.lane_of(cfg):
        # SEL-062 (F-13): the serial pass's own view of the claim and the lane in flight, with no reap (status writes
        # nothing; a dead lane supervisor is the pass's to mark).
        lane_running, inplace = LANE.split_claims(project_dir, cfg, _claims_in_flight(driver, database))
        claim = ({k: inplace[0].get(k) for k in ("artifact_id", "claimed_by", "claimed_at")} if inplace else None)
    else:
        claim = _claim_in_flight(driver, database)
    band, rows = evaluate_queue(project_dir, cfg, driver, database, tree, claim, lease_body,
                                lane_running=lane_running)
    return cfg, band, tree, lease_body, claim, rows


def _age(seconds) -> str:
    return D.human_age(float(seconds or 0))


def _full_gate_age(project_dir, cfg) -> dict:
    """AD-034-R38 as amended (SEL-062, F-18): the newest full gate's age against the schedule, for `status`."""
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events
    return GP.full_gate_age(read_events(project_dir), cfg.get(GP.CONFIG_KEY))


def _full_gate_line(fg: dict) -> str:
    """The status line of `_full_gate_age`'s reading."""
    if fg["state"] == "no_schedule":
        # SEL-303 (REVIEW-019 F-06): the cause is the gate command, not missing slices (AD-034-R37 as amended).
        return f"  full gate    : no schedule (every gate this project runs is the whole gate command: {fg['unbounded']})"
    if fg["state"] == "never":
        return "  full gate    : NEVER on record (the next idle pass runs it; `seldon gate main` runs it now)"
    return (f"  full gate    : {fg['anchor']} ({fg['outcome']}), {_age(fg['age_s'])} ago, {fg['state']}"
            f" (due after {_age(fg['full_every_s'])}, overdue after {_age(fg['full_overdue_s'])})")


def _main_run(project_dir, cfg) -> dict | None:
    from seldon.commands import dispatch_main_run as MAIN
    return MAIN.state(project_dir, cfg)


def _reach_table_age(project_dir, cfg) -> dict | None:
    """SEL-208: the reach table's recorded commit and its age on main's head,
    for `status`, beside the full gate's; None where the coverage map declares no `record`."""
    from seldon.core import gate_plan as GP
    return GP.reach_age(project_dir, cfg.get(GP.CONFIG_KEY), cfg["branch"])


def _reach_table_line(rt: dict) -> str:
    """`status`'s line for `_reach_table_age`'s reading."""
    limits = f"(a passing run on main draws it whole again after {_age(rt['redraw_s'])})"
    if rt.get("untrusted"):
        return f"  reach table  : {rt['table']} cannot be trusted: {rt['untrusted']} {limits}"
    since = f", {rt['later']} row(s) recorded since, the last on {str(rt['recorded_to'])[:10]}" if rt["later"] else ""
    return (f"  reach table  : {rt['table']} drawn whole on {str(rt['recorded_on'])[:10]}, {_age(rt['age_s'])} before "
            f"main's head {str(rt['head'])[:10]}{since} {limits}")


def _launch_load(project_dir, payload: dict) -> float | None:
    """The `load1` the newest `dispatch_launched` of this finish's session (by `child_session_id`, else `task_id`)
    recorded, or None (a launch recorded before SEL-094, or none found)."""
    from seldon.core.events import read_events
    sid, tid = payload.get("child_session_id"), payload.get("task_id")
    for e in reversed(read_events(project_dir)):
        if e.get("event_type") != D.EVENT_LAUNCHED:
            continue
        q = e.get("payload") or {}
        if (sid and q.get("child_session_id") == sid) or (not sid and tid and q.get("task_id") == tid):
            return q.get("load1")
    return None


def _with_load(project_dir, event_type, payload):
    """SEL-094: a launch records the machine's `load1` and `cpu_count` as its session starts;
    the session's finish records `load1_start` (the launch's reading) and `load1_end` (now). Any other record is
    returned as given. Fields the caller already set are kept."""
    from seldon.core import host_load
    if event_type == D.EVENT_LAUNCHED:
        return {"load1": host_load.load1(), "cpu_count": host_load.cpu_count(), **payload}
    if event_type == D.EVENT_FINISHED:
        return {"load1_start": _launch_load(project_dir, payload), "load1_end": host_load.load1(),
                "cpu_count": host_load.cpu_count(), **payload}
    return payload


#: SEL-287 (AD-038-R60): the task's addenda on main that this finish's session was never given, by path.
ADDENDA_NOT_GIVEN = "addenda_not_given"


def _addenda_reading(project_dir, payload) -> dict:
    """SEL-287: `{addenda_not_given: [path]}` for every finish, by whichever of its writers; `[]` when there are none.
    It changes no outcome. A reading that fails is None with its error beside it, never raised: the finish must still
    be written, and an empty list would say that nothing was missed."""
    from seldon.core.events import read_events
    try:
        late = D.addenda_not_given(Path(project_dir), read_events(project_dir), payload,
                                   D.load_dispatch_config(Path(project_dir))["branch"])
    except Exception as exc:                                        # noqa: BLE001 - recorded on the finish, and said
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"addenda: could not read which addenda the session was not given: {error}", err=True)
        return {ADDENDA_NOT_GIVEN: None, f"{ADDENDA_NOT_GIVEN}_error": error}
    if late:
        click.echo(f"addenda: the session of {str(payload.get('task_id'))[:8]} was never given: {', '.join(late)}",
                   err=True)
    return {ADDENDA_NOT_GIVEN: late}


def _tests_reading(project_dir, payload) -> dict:
    """SEL-363: `{tests_removed_unsaid: [{test, how}]}` for every finish, by whichever of its writers: the tests its
    branch removed or newly skips that its task's texts do not say by name; `[]` when there are none. It changes no
    outcome. A branch that could not be compared is None with the reason beside it, never raised."""
    from seldon.core import removed_tests as RT
    try:
        rows = RT.of_finish(Path(project_dir), payload, D.load_dispatch_config(Path(project_dir))["branch"])
    except Exception as exc:                                        # noqa: BLE001 - recorded on the finish, and said
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"tests: could not compare the branch's tests with main's: {error}", err=True)
        return {RT.FIELD: None, f"{RT.FIELD}_error": error}
    if rows:
        click.echo(f"tests: {str(payload.get('task_id'))[:8]}: {RT.line(rows)}", err=True)
    return {RT.FIELD: rows}


def _loads_reading(project_dir, payload) -> dict:
    """SEL-367 (AD-034-R82): `{session_loads: {plugins_undeclared, plugins_missing, account_servers_undeclared}}` for a
    finish whose launch declared what its session loads; nothing for any other. It changes no outcome. A reading that
    fails is None with the reason beside it, never raised."""
    from seldon.core.events import read_events
    try:
        reading = LOADS.of_finish(Path(project_dir), read_events(project_dir), payload)
    except Exception as exc:                                        # noqa: BLE001 - recorded on the finish, and said
        error = f"{type(exc).__name__}: {str(exc)[:300]}"
        click.echo(f"plugins: could not read what the session loaded: {error}", err=True)
        return {LOADS.FIELD: None, LOADS.ERROR_FIELD: error}
    if reading is None:
        return {}
    if said := LOADS.line(reading):
        click.echo(f"plugins: the session of {str(payload.get('task_id'))[:8]}: {said}", err=True)
    return {LOADS.FIELD: reading}


@STEPS.timed()
def _emit(project_dir, session_id, event_type, payload):
    payload = _with_load(project_dir, event_type, payload)
    reading = None
    if event_type == D.EVENT_FINISHED:
        # SEL-167: every finish, by whichever of its writers, carries what the launch's last Stop gate could not run.
        reading = _unrunnable_reading(project_dir, payload.get("child_session_id"))
        payload = {"checks_unrunnable": reading["checks_unrunnable"],
                   "parts_with_no_check_run": reading["parts_with_no_check_run"],
                   **_addenda_reading(project_dir, payload), **_tests_reading(project_dir, payload),
                   **_loads_reading(project_dir, payload),
                   # SEL-364 (AD-034-R81): what the session left running, read as it ended.
                   **OWN.finish_fields(payload.get("child_session_id")), **payload}
    append_event(project_dir, make_event(event_type=event_type, actor=ACTOR,
                                         authority="accepted", payload=payload,
                                         session_id=session_id))
    if reading is not None:
        from seldon.commands import dispatch_next_pass as NEXT
        NEXT.note_finish(payload)
        _announce_unrunnable(project_dir, session_id, payload, reading)


def _store_rel(config) -> str:
    """The tracked store's path relative to the project (`working_tree` placement only: under `common_dir` the store
    is not in the tree, and callers ask `events.store_in_tree` before using this)."""
    from seldon.core.events import store_relpath
    return store_relpath(config)


def _registered_files(driver, database) -> set:
    """The `source_file` of every registered ResearchTask, in any state: what qualifies an untracked task file or
    addendum as registration output for the reconciler (AD-038-R1)."""
    q = "MATCH (t:ResearchTask) WHERE t.source_file IS NOT NULL RETURN DISTINCT t.source_file AS f"
    with driver.session(database=database) as s:
        return {r["f"] for r in s.run(q)}


def _declare_union(project_dir, config) -> None:
    """AD-034 ADDENDUM 05, by AD-038-R1 (the machine reconciles its own state): declare the project's append-only
    logs `merge=union` when git does not merge them so, and commit `.gitattributes` alone, as `seldon hooks install`
    does. Without it every worktree task whose main gained a line meanwhile ends `rebase_conflict` (squiddy SQ-021).

    Called by `_reconcile`, so under the lease, with no claim in flight and on the configured branch. A
    `.gitattributes` with uncommitted edits is someone's work in progress and is left alone; so is any failure to
    write or commit, which is printed. In both cases c16 then refuses every launch and names the files."""
    from seldon.core import hooks as H
    if D.git(project_dir, "status", "--porcelain", "--", H.GITATTRIBUTES).stdout.strip():
        click.echo(f"union: {H.GITATTRIBUTES} has uncommitted edits; not declaring (c16 names what is missing)",
                   err=True)
        return
    try:
        out = H.declare_union(project_dir, config)
    except H.HookError as exc:
        click.echo(f"union: NOT declared: {exc}", err=True)
        return
    if out["committed"]:
        click.echo(f"union: {H.GITATTRIBUTES} declares {', '.join(out['added'])} merge=union -> {out['commit']} "
                   f"(AD-034 ADDENDUM 05)")


@STEPS.timed()
def _reconcile(project_dir, config, cfg, driver, database) -> dict:
    """AD-038-R1: commit every dirty path of machine-written governed state, one commit per class, before c7.

    Replaces the per-writer sweeps this pass used to run (`_record_own_lines` over `COMMITTABLE_ACTORS`, the
    prior-art leftovers, `_commit_registered` and its registration-record sweep): 797 refused passes in a week were
    all dirt the system wrote itself (`docs/design/AD-038_the_machine_reconciles_its_own_state.md` §1). What
    qualifies a path is its class and its change (`seldon.core.reconcile`), never its writer.

    **Callers hold the lease and have no claim in flight**, so nothing else is working in the checkout. Nothing is
    committed on a branch other than the configured one. Returns `{commits, unreconciled}`; each commit is printed,
    and `unreconciled` is what c7 names when it refuses.
    """
    from seldon.core import reconcile as R
    if D.current_branch(project_dir) != cfg["branch"]:
        return {"commits": [], "unreconciled": [], "skipped": "wrong_branch"}
    _declare_union(project_dir, config)
    try:
        out = R.reconcile(project_dir, config, _registered_files(driver, database))
    except R.ReconcileConfigError as exc:
        # AD-038-R50 (SEL-069): a malformed `reconcile:` block is never replaced by a default. Nothing is committed,
        # and a dirty tree stays on c7.
        click.echo(f"reconcile: NOT run: {exc}", err=True)
        return {"commits": [], "unreconciled": [], "skipped": "config_invalid"}
    except RuntimeError as exc:
        # git status failed: c7's own read reports it as tree_unreadable.
        click.echo(f"reconcile: NOT run: {exc}", err=True)
        return {"commits": [], "unreconciled": [], "skipped": "git_failed"}
    for c in out["commits"]:
        if c.get("committed") and c["class"] == "filing":
            # AD-038-R23 (SEL-025): named on the pass line as its own outcome, so the log shows which report the
            # pass took in rather than one more `record:` line.
            click.echo(f"filing_committed: {', '.join(c['paths'])} -> {c['commit']} ({c['message']})")
        elif c.get("committed") and c["class"] == "desktop_write":
            # AD-038-R50 (SEL-069): a Desktop session's write it left uncommitted, taken in once quiet.
            click.echo(f"desktop_write_committed: {', '.join(c['paths'])} -> {c['commit']} ({c['message']})")
            # SEL-073 (REVIEW-003 F-16): a committed base task file is registered under this lease (AD-038-R20), or
            # its refusal is named here: committed and unregistered, it is otherwise a clean tree nothing reports.
            for r in c.get("registered") or []:
                click.echo(f"desktop_write_registered: {r['path']} (task {r['artifact_id'][:8]}; AD-038-R20)")
            for r in c.get("unregistered") or []:
                click.echo(f"desktop_write_unregistered: {r['path']} is committed and NOT registered: "
                           f"{r['refusal']} (register it with `seldon cc register {r['path']}` once the cause is "
                           f"gone; AD-038-R20)", err=True)
        elif c.get("committed"):
            click.echo(f"record: {c['message']} -> {c['commit']}")
        else:
            click.echo(f"record: {', '.join(c['paths'])} NOT committed ({c['class']}, {c.get('reason')}): "
                       f"{c.get('stderr', '')}", err=True)
    # A governed path the reconciler refused (a ledger edited in place, a register record rewritten) is
    # printed here as well as by c7: a pass with no candidate prints no refusal line, and this one must
    # not go unseen. Ordinary dirt (a source file) is c7's alone to name.
    for u in out["unreconciled"]:
        if not u["why"].startswith("not machine-written"):
            click.echo(f"record: {u['path']} NOT committed: {u['why']}", err=True)
    from seldon.core.events import store_in_tree
    if not store_in_tree(project_dir, config):
        # SEL-096 (AD-040-R2): the reconcile has no `event_store` class under `common_dir`; the seal stands in its place.
        _seal_store(project_dir, config)
    return out


@STEPS.timed()
def _unreconciled(project_dir, config, driver, database, done: dict | None) -> list:
    """What c7 names for a dirty tree: the reconciler's leftovers, or, when it did not run (a dry run, a claim in
    flight), the paths it would not commit.

    SEL-073 (REVIEW-003 F-08): a malformed `reconcile:` block (`ReconcileConfigError`) used to return [] here, so c7
    refused a dirty tree naming no reason. Each dirty path is now named with the configuration error: nothing was
    reconciled because the block does not parse, and that is what clears it. A git failure still returns []: c7's own
    read reports an unreadable tree."""
    from seldon.core import reconcile as R
    if done is not None and "skipped" not in done:
        return done["unreconciled"] + _written_after(project_dir, config, driver, database, done)
    try:
        return R.classify(project_dir, config, _registered_files(driver, database))["unreconciled"]
    except R.ReconcileConfigError as exc:
        try:
            entries = R.dirty_entries(project_dir)
        except RuntimeError:
            return []
        return [{"path": e["path"], "why": f"not reconciled: {exc}"} for e in entries]
    except RuntimeError:
        return []


def _written_after(project_dir, config, driver, database, done: dict) -> list:
    """SEL-066 (factory b4951088 item 2): the dirty paths of a governed class that this pass's reconcile did not see,
    because they were written after it ran, each named with that reason.

    hazbrief HB-230 (2026-11-25): the reconciler committed register record 00580 at 14:03:29Z; a Desktop session's
    `seldon decision` then rendered `REGISTER.md` (and wrote 00581, 00582), and c7 read the tree at 14:03:34Z and named
    `REGISTER.md` with no reason, which read as a class the reconciler does not admit. It does: the next pass committed
    all three (`1f1a20c7`, 14:08:42Z). Named here, the refusal says it clears itself."""
    from seldon.core import reconcile as R
    seen = {u["path"] for u in done.get("unreconciled") or []}
    try:
        now = R.classify(project_dir, config, _registered_files(driver, database))
    except RuntimeError:
        return []
    return [{"path": p, "why": f"written after this pass reconciled (class {cls}); the next pass commits it "
                               f"(AD-038-R1)"}
            for cls, entry in now["classes"].items() for p in entry["paths"] if p not in seen]


@STEPS.timed()
def _sweep_stale_kept(project_dir, driver, database, session_id) -> None:
    """DISP-002 Part B (AD-034 ADDENDUM 02), run by a pass with no session in flight, under the filing lock: remove each
    kept worktree that holds nothing (`dispatch_worktree.sweep_stale_kept`), then the scratch folder of each launch that
    is over (SEL-283, `dispatch_worktree.sweep_scratch`). It runs no gate and no check. Reported, not raised: the pass
    that launches the queue must not die on a housekeeping step, and the next pass tries again."""
    from seldon.commands import dispatch_worktree as W
    try:
        W.sweep_stale_kept(project_dir, driver, database, session_id)
        W.sweep_scratch(project_dir, session_id, state_of=lambda task_id: _state_of(driver, database, task_id))
    except Exception as exc:                                            # noqa: BLE001
        click.echo(f"stale kept sweep: NOT done: {type(exc).__name__}: {exc}", err=True)


@STEPS.timed()
def _land_kept_work(project_dir, config, driver, database, domain_config, session_id, cfg, *, landings=(),
                    kept: bool = True) -> None:
    """Every merge a pass makes itself, except R42's (`_main_red_regate`, which follows it), run after `_release_filing`.

    SEL-276 (filing cee8e866, AD-034-R18 as amended by ADDENDUM 46): each of these can run the project's gate, for
    minutes or hours, and a filer waits two minutes. They ran under the filing lock until then. In order: `landings`, a
    dead supervisor's green work this pass found (`dispatch_worktree._end_dead_holder`, AD-037-R30); then, with `kept`
    (no session in place), the breaker's re-merge (AD-034 ADDENDUM 02), the regate and its checks (ADDENDUM 03) and the
    landings an earlier release left pending on a gate record. With the lock released a round runs a declared gate
    record itself (`run_record`), so nothing is left for a later pass.

    What the lock gave them is kept: the queue was evaluated before any of it, so a successor is launched by the next
    pass; the merge round commits the journals and holds the store's lock at its fast-forward, as a supervisor's, which
    never held the filing lock, does; and the lines written here are committed now, so the launch below starts clean.
    Reported, not raised, one step at a time, except `OwnCodeMerged`, which ends the pass (AD-037-R29)."""
    from seldon.commands import dispatch_worktree as W
    args = (project_dir, config, driver, database, domain_config, session_id, cfg)
    steps = [("supervisor_lost", land) for land in landings]
    if kept:
        steps += [("remerge", lambda: W.remerge_breaker_green(*args, run_record=True)),
                  ("regate", lambda: W.regate(*args, run_record=True)),
                  ("supervisor_lost", lambda: W.land_lost_pending(*args))]
    wrote = bool(landings)
    for step, call in steps:
        try:
            wrote = bool(call()) or wrote
        except OwnCodeMerged:
            # AD-037-R29 (SEL-127): not a failure of the step; the pass ends.
            raise
        except Exception as exc:                                        # noqa: BLE001
            wrote = True
            click.echo(f"{step}: NOT done: {type(exc).__name__}: {exc}", err=True)
    if wrote:
        _record_own_lines(project_dir, config, cfg)


@STEPS.timed()
def _main_red_regate(project_dir, config, driver, database, domain_config, session_id, cfg) -> None:
    """SEL-163 (AD-034-R42 as amended by ADDENDUM 38): re-gate kept work blocked `regate_red` on a red that was main's,
    once main is green (`dispatch_worktree.regate_main_red`).

    SEL-273 (REVIEW-016 F-06, AD-034-R18): both passes call it after `_release_filing`, before `_record_pending`. An R42
    re-merge always runs a gate (old evidence is never used for it), a gate may take two hours, and a filer waits two
    minutes; run under the lock, it timed every filing out for the length of the gate. With
    the lock released the round may also run a declared gate record itself (`run_record`). Its lines are committed now,
    as `_record_pending`'s are, so the launch below starts clean. Reported, not raised, as `_land_kept_work` is,
    except `OwnCodeMerged`, which ends the pass (AD-037-R29).

    SEL-344 (AD-034 ADDENDUM 64): then the kept branch of each task a person redrove for a new gate
    (`dispatch_worktree.merge_redriven`). R42 goes first, so a block both would take is gated once."""
    from seldon.commands import dispatch_worktree as W
    for step, call in (("main_red_regate", W.regate_main_red), ("merge_redriven", W.merge_redriven)):
        try:
            if call(project_dir, config, driver, database, domain_config, session_id, cfg, run_record=True):
                _record_own_lines(project_dir, config, cfg)
        except OwnCodeMerged:
            raise
        except Exception as exc:                                        # noqa: BLE001
            click.echo(f"{step}: NOT done: {type(exc).__name__}: {exc}", err=True)


@STEPS.timed()
def _record_pending(project_dir, config, driver, database, session_id, cfg) -> None:
    """AD-034-R18 (SEL-024): after the filing lock is released and before any launch, run the declared gate command
    for each kept worktree a caller holding the lock left `gate_record_pending`; the next pass merges on the record.
    Since SEL-276 the pass has no such caller, so this answers records an earlier release left. Reported, not raised, as
    `_land_kept_work` is."""
    from seldon.commands import dispatch_worktree as W
    try:
        if W.record_pending(project_dir, config, driver, database, session_id, cfg):
            # Its `gate_recorded` lines are committed now, as a finish's are, so the launch below starts clean.
            _record_own_lines(project_dir, config, cfg)
    except Exception as exc:                                            # noqa: BLE001
        click.echo(f"gate record: NOT done: {type(exc).__name__}: {exc}", err=True)


@STEPS.timed()
def _auto_redrive(project_dir, driver, database, domain_config, session_id, cfg: dict | None = None) -> list:
    """Redrive the blocked tasks whose stop was the dispatcher's own defect (AD-038-R2;
    `seldon.core.redrive.AUTO_REDRIVE_REASONS`). Each is printed; a failure is reported, not raised, since
    the pass's other work does not depend on it and the next pass tries again. An `interrupted` task is redriven
    only once its API host answers the probe (SEL-040, AD-034-R21), read from `cfg`'s `interruption` block.

    SEL-276: this runs before the regate, which moved behind the filing lock's release, so a task whose kept branch this
    pass is about to regate is left to it. If its checks fail, the next pass redrives it."""
    from seldon.commands import dispatch_worktree as W
    from seldon.core import interruption as INT
    from seldon.core import redrive as RD
    probe = (lambda: INT.probe(cfg[INT.CONFIG_KEY])) if cfg and cfg.get(INT.CONFIG_KEY) else None
    try:
        awaited = W.regates_awaited(project_dir, cfg, driver, database) if cfg else set()
        done = RD.auto_redrive(project_dir, driver, database, domain_config, session_id, probe=probe,
                               leave=awaited)
    except (RD.RedriveRefused, ValueError) as exc:
        click.echo(f"redrive: automatic redrive NOT done: {exc}", err=True)
        return []
    for r in done:
        if r.get("route"):                      # SEL-344: a lifted block of a task whose merge was blocked
            click.echo(RD.redriven_line(r["task_id"], r))
            continue
        click.echo(f"redrive: {r['task_id'][:8]} {r['source_file']} -> accepted "
                   f"(answers {r['stop_event_type']} {r['stop_reason']})")
    return done


@STEPS.timed()
def _complete_returned(project_dir, config, driver, database, domain_config, session_id, cfg) -> None:
    """SEL-328 (AD-034-R41 as amended by ADDENDUM 59): end the hold of each task merged and blocked for its unfiled
    return, once the return is filed (`dispatch_worktree.complete_returned`). Both passes call it beside the automatic
    redrive, before the reconcile, so its lines are committed and the queue is evaluated with those tasks completed.
    Reported, not raised, as the steps beside it are."""
    from seldon.commands import dispatch_worktree as W
    try:
        W.complete_returned(project_dir, config, driver, database, domain_config, session_id, cfg)
    except Exception as exc:                                            # noqa: BLE001
        click.echo(f"complete returned: NOT done: {type(exc).__name__}: {exc}", err=True)


@STEPS.timed()
def _settle_left(project_dir, config, driver, database, domain_config, session_id, cfg) -> None:
    """SEL-386 (AD-037-R39): end the block of each merged task whose left Parts another task has done, and keep the
    others' reasons true (`dispatch_worktree.settle_left_parts`). Before the queue is evaluated, so a carrying task is
    read with its edge. Reported, not raised, as the steps beside it are."""
    from seldon.commands import dispatch_worktree as W
    try:
        W.settle_left_parts(project_dir, driver, database, domain_config, session_id)
    except Exception as exc:                                            # noqa: BLE001
        click.echo(f"left Parts: NOT settled: {type(exc).__name__}: {exc}", err=True)


@STEPS.timed("record")
def _record_own_lines(project_dir, config, cfg) -> dict:
    """Commit the lines appended to the tracked event store, whoever wrote them (AD-038-R1).

    `ai-readiness-kg/cc_tasks/2026-09-16_dispatcher_commits_its_record.md` decision 1, closing
    DN-006 ADDENDUM_03 §4: `dispatch_finished` is appended AFTER the dispatched session has
    committed and pushed, so before this every completed dispatch left the store modified by a
    line only the dispatcher wrote.

    **Callers hold the lease.** A held lease is how a pass knows no dispatched session is
    working in the checkout; a `git commit` beside a working session is DD-019's class and an
    `index.lock` collision besides. The lines written WITHOUT the lease (`lease_held`,
    `dispatch_observed_stop`, a dead holder's `dispatch_stuck`) are therefore never committed where they are
    written, and the next pass that holds the lease commits them first (`_pass`). `api_key_present`'s once-per-outage
    lines (SEL-022) are committed where they are written by `commit_journal_append`, which probes the lease and
    defers to a live holder: an outage has no pass under the lease, so they would otherwise stay dirty for its length.

    **The actor allowlist is gone** (AD-038-R1, FRICTION-001 Part A). It admitted `dispatcher`
    and `desktop` lines and refused `cc`, `governed_sync` and every other writer, which turned the
    system's own writes into c7 dirt for the whole queue. The DD-019 guard it stood for is the
    lease: every caller holds it with no session working. What still refuses is a store that is not
    append-only against HEAD, or a line that does not parse; c7 names it.
    """
    from seldon.core import reconcile as R
    from seldon.core.events import store_in_tree
    if not store_in_tree(project_dir, config):
        # SEL-096 (AD-040-R2): the store is not in the tree, so there is nothing to commit; its lines go to
        # `refs/seldon/events` by the seal, at the same points a tracked store was committed.
        return _seal_store(project_dir, config)
    store = _store_rel(config)
    if D.current_branch(project_dir) != cfg["branch"]:
        return {"committed": False, "reason": "wrong_branch"}
    try:
        out = R.reconcile(project_dir, config, set(), classes=("event_store",))
    except RuntimeError as exc:
        click.echo(f"record: {store} NOT committed: {exc}", err=True)
        return {"committed": False, "reason": "git_failed"}
    if not out["commits"]:
        why = R.appended_rows(project_dir, store)
        if not why["ok"] and why["why"] != "deleted" and _store_dirty(project_dir, store):
            click.echo(f"record: {store} NOT committed: {why['why']}", err=True)
            return {"committed": False, "reason": why["why"]}
        return {"committed": False, "reason": "clean"}
    c = out["commits"][0]
    if c.get("committed"):
        click.echo(f"record: {c['message']} -> {c['commit']}")
    else:
        click.echo(f"record: {store} NOT committed ({c.get('reason')}): {c.get('stderr', '')}", err=True)
    return c


@STEPS.timed("seal")
def _seal_store(project_dir, config) -> dict:
    """SEL-096 (AD-040-R2): seal a `common_dir` store's new lines to `refs/seldon/events`. Never commits, so it needs no
    branch and no clean tree. A refusal (not an append, the compare-and-swap lost every attempt) is printed and
    returned, never raised, as a refused record commit is: the lines stay in the store and the next seal takes them."""
    from seldon.core import event_ref as ER
    try:
        out = ER.seal(project_dir, config=config)
    except ER.SealRefused as exc:
        click.echo(f"seal: {ER.REF} NOT sealed: {exc}", err=True)
        return {"committed": False, "reason": "seal_refused", "error": str(exc)}
    if out["sealed"]:
        click.echo(f"seal: {out['lines']} line(s) -> {ER.REF} {out['commit'][:12]}"
                   + (f" (attempt {out['attempts']})" if out["attempts"] > 1 else ""))
    return {"committed": False, "reason": "sealed" if out["sealed"] else out["reason"], "seal": out}


@STEPS.timed("push")
def _push_store_ref(project_dir) -> dict | None:
    """SEL-096 (AD-040-R2): push `refs/seldon/events` when the store lives in the common directory and the ref differs
    from the remote's copy as last seen. A failure is printed and retried by the next pass, as a failed push of main
    is."""
    from seldon.core import event_ref as ER
    from seldon.core.events import store_in_tree
    if store_in_tree(project_dir):
        return None
    out = ER.push(project_dir)
    if out["pushed"]:
        click.echo(f"push: {ER.REF} {out['commit'][:12]}")
    elif out["reason"] in ("push_failed", "no_remote"):
        click.echo(f"push: {ER.REF} NOT pushed ({out['reason']}; retried next pass): {out.get('stderr', '')}")
    return out


@STEPS.timed("record")
def _record_journals(project_dir, config, cfg) -> list:
    """AD-034-R19 (SEL-038): commit every system-written append-only journal (`reconcile.JOURNAL_CLASSES`), the event
    store through `_record_own_lines` and each other journal class in one commit of its own, as a pass's reconcile
    would. The merge round calls this under the lease before its fast-forward: a journal left dirty in main makes git
    refuse to fast-forward over a branch that appended to it too (hazbrief HB-155, `state/prior_art_queries.jsonl`).

    **Callers hold the lease**, as `_record_own_lines`'s do. Returns the commit records, the event store's first;
    a refused commit is printed and returned, never raised, so the fast-forward that follows names what is left.
    """
    from seldon.core import reconcile as R
    out = [_record_own_lines(project_dir, config, cfg)]
    rest = tuple(c for c in R.JOURNAL_CLASSES if c != "event_store")
    if not rest or D.current_branch(project_dir) != cfg["branch"]:
        return out
    try:
        got = R.reconcile(project_dir, config, set(), classes=rest)
    except RuntimeError as exc:
        click.echo(f"record: {', '.join(rest)} NOT committed: {exc}", err=True)
        return out
    for c in got["commits"]:
        if c.get("committed"):
            click.echo(f"record: {c['message']} -> {c['commit']}")
        else:
            click.echo(f"record: {', '.join(c['paths'])} NOT committed ({c['class']}, {c.get('reason')}): "
                       f"{c.get('stderr', '')}", err=True)
        out.append(c)
    return out


def _store_dirty(project_dir, store) -> bool:
    return bool(D.git(project_dir, "status", "--porcelain", "--", store).stdout.strip())


@STEPS.timed("push")
def _push(project_dir, cfg) -> dict:
    """Decision 2: push whatever the branch is ahead by. A failure is reported on stdout, where
    the wrapper's log carries it, and is NOT a refusal and NOT an event — the next pass under
    the lease retries it because the branch is still ahead, and git records the beginning."""
    if D.current_branch(project_dir) != cfg["branch"]:
        return {"pushed": False, "reason": "wrong_branch"}
    _PUSH_TRIED_AT[str(project_dir)] = _head(project_dir)
    out = D.push_if_ahead(project_dir)
    if out["pushed"]:
        click.echo(f"push: pushed {out['ahead']} commit(s)")
    elif out["reason"] == "push_failed":
        click.echo(f"push FAILED ({out['ahead']} commit(s) ahead; retried next pass): "
                   f"{out.get('stderr', '')}")
    elif out["reason"] == "no_upstream":
        click.echo(f"push: branch {cfg['branch']} has no upstream; nothing pushed")
    _push_store_ref(project_dir)
    return out


def _record_and_push(project_dir, config, cfg) -> None:
    _record_own_lines(project_dir, config, cfg)
    _push(project_dir, cfg)


@contextmanager
def _filing_guard(project_dir, config, dry_run):
    """AD-038-R20: hold the project's filing lock while the pass reads the tree (reconcile, cadence, c7, candidacy).

    Yields None on a dry run (it observes; it commits and launches nothing), `{"skipped": <line>}` when the lock is
    still held past `filings.lock_wait_s` (a filer is mid-write; the next pass runs), else `{"release": fn}`. The pass
    calls `release` once it has evaluated the queue, before it launches, so a filer never waits on a session.
    """
    if dry_run:
        yield None
        return
    from seldon.core import filing as F
    held = F.filing_lock(project_dir, config, holder="seldon dispatch once (the pass reads the tree)")
    try:
        with STEPS.step("filing_lock_wait"):
            held.__enter__()
    except F.FilingError as exc:
        yield {"skipped": f"filing lock: {exc}; this pass evaluated nothing (AD-038-R20)"}
        return
    state = {"released": False}

    def release() -> None:
        if not state["released"]:
            state["released"] = True
            held.__exit__(None, None, None)
    try:
        yield {"release": release}
    finally:
        release()


def _release_filing(filing) -> None:
    if filing and filing.get("release"):
        filing["release"]()


#: SEL-023 Part D (AD-038-R21): the HEAD each project's push was last tried at, IN THIS PASS. Reset when a pass begins
#: (`_push_reset`), so the next pass retries a failed push as decision 2 requires; read by `_push_unless_tried` so
#: the push every pass now ends with does not repeat one this pass already made (or print its outcome twice).
_PUSH_TRIED_AT: dict = {}


def _head(project_dir) -> str | None:
    r = D.git(project_dir, "rev-parse", "HEAD")
    return r.stdout.strip() if r.returncode == 0 else None


def _push_reset(project_dir) -> None:
    _PUSH_TRIED_AT.pop(str(project_dir), None)


def _pushing(inspector, project_dir, cfg):
    """AD-038-R21: the holder's inspection tick, then a push. launchd starts no pass while the holder's job instance
    runs its session, so this tick is the only pass that runs; without the push a Desktop commit made during an
    hour's session would wait the hour."""
    def tick() -> dict:
        out = inspector()
        _push_unless_tried(project_dir, cfg)
        return out
    return tick


@STEPS.timed("push")
def _push_unless_tried(project_dir, cfg) -> dict | None:
    """AD-038-R21: push what the branch is ahead by unless this pass already tried at this HEAD.

    Every pass ends with this, whatever it found (a claim in flight, the graph down, nothing eligible), and so does
    a pass that finds the lease held, and so does each of the holder's inspection ticks while a session runs: a
    Desktop commit then reaches origin within one poll interval in any repository with a dispatcher, rather than
    at whatever merge happens next (squiddy's filing, observation 6). `git push` touches no working tree and takes
    no index lock, so it is safe beside a session working in its own worktree."""
    if _PUSH_TRIED_AT.get(str(project_dir)) == _head(project_dir):
        # SEL-096: a seal moves the ref without moving HEAD, so the ref is pushed whatever main did.
        _push_store_ref(project_dir)
        return None
    return _push(project_dir, cfg)


@dispatch_group.command("status")
@click.option("--json", "as_json", is_flag=True, help="machine-readable, the whole survey")
def dispatch_status(as_json):
    """The live criteria vector for every open task, the lease holder, launches in flight.

    Writes NO event. `status` is the operator's eye; the log records assertions the dispatcher
    made, and looking is not one (DN-006 decision 7).
    """
    from seldon.core import asked_first as AF
    project_dir, config, driver, database, _dc, _sid = _open_project()
    try:
        cfg, band, tree, lease_body, claim, rows = _survey(project_dir, config, driver, database)
    finally:
        driver.close()
    cadence_rows = _cadence_rows(project_dir, cfg)
    # SEL-043 (AD-037-R17): the producers' leases as station (a) reads them now, with phase and gate progress.
    environment = _stations_mod().environment_now(project_dir, config, cfg)
    # AD-034 ADDENDUM 05: a fact about the checkout, reported once at the top as well as per task (c16).
    union = D.union_state(project_dir)
    machine_stop = D.machine_stop_path()
    payload = {"enabled": cfg["enabled"], "branch": tree["branch"],
               "union_attribute_missing": None if union["ok"] else (union["missing"] or union.get("read_error")),
               "configured_branch": cfg["branch"], "tree_dirty": tree["dirty"],
               "tree_dirty_count": tree["dirty_count"],
               "tree_read_error": tree.get("read_error"),
               "stuck_state_file": str(D.stuck_state_path(project_dir, cfg)),
               "stuck_due": _stuck_due(project_dir, cfg, rows, tree, claim),
               "stop_file": str(cfg["stop_file"]),
               "stop_file_present": D.config_path(project_dir, cfg["stop_file"]).exists(),
               # SEL-237 (AD-038 ADDENDUM 28): the machine's one stop file, which stops every dispatcher.
               "machine_stop_file": str(machine_stop) if machine_stop is not None else None,
               "machine_stop_file_present": bool(machine_stop is not None and machine_stop.exists()),
               "machine_stop_unread": D.machine_stop_unread(),
               "standing_band": band, "standing_band_ref": cfg["standing_band_ref"],
               "permission_mode": cfg["permission_mode"],
               "lease": lease_body or None, "claim_in_flight": claim,
               "lease_gate": QS.gate_progress((lease_body or {}).get("gate")),
               "environment": environment,
               "open_tasks": len(rows),
               "candidates": sum(1 for r in rows if r["candidate"]),
               "eligible": [r["task_id"] for r in rows if r["eligible"]],
               "cadence": cadence_rows,
               "max_parallel": cfg["max_parallel"],
               "one_at_a_time": cfg["one_at_a_time"],     # SEL-310 (AD-034-R75)
               "worktree_leases": D.worktree_leases(project_dir, cfg),
               # QC-002: station (a)'s outcome on the last pass that reviewed premises, and open huddles (d).
               "last_premise_review": _stations_mod().last_premise_review(project_dir, cfg),
               # SEL-065 (AD-038-R47): tasks waiting on a launch premise, each with the date it names.
               "premise_waits": _open_premise_waits(project_dir, rows),
               # SEL-065 (factory 5cf5bdaf items 2, 3): what holds parallel dispatch, named.
               "parallel": parallel_hold(project_dir, config),
               # SEL-098 (AD-034-R45): the concurrency in force and, under `optimistic`, R45's reading against the
               # opt-in record's baseline.
               "concurrency": concurrency_state(project_dir, config, cfg),
               "open_huddles": _open_huddles(project_dir),
               # SEL-062 (AD-034-R38 amended, F-18): the schedule's age is shown when no pass runs to act on it.
               "full_gate": _full_gate_age(project_dir, cfg),
               # SEL-294 (AD-034-R72): main's whole run, recording or release trial in flight beside the queue.
               "main_run": _main_run(project_dir, cfg),
               # SEL-208 (AD-034-R38 as amended by ADDENDUM 35): the reach table's recorded commit and age beside it.
               "reach_table": _reach_table_age(project_dir, cfg),
               # SEL-062 (AD-037 erratum 01, F-20): the thresholds this project's alarms run on, defaults included.
               "stuck_thresholds": {"default": cfg["stuck_after_passes"],
                                    **cfg["stuck_after_passes_by_criterion"]},
               "tasks": rows}
    if as_json:
        click.echo(json.dumps(payload, indent=1, default=str))
        return
    click.echo(f"dispatch: enabled={cfg['enabled']}  branch={tree['branch']}"
               f" (configured {cfg['branch']})  dirty={tree['dirty']}"
               f" ({tree['dirty_count']} path(s))")
    if not union["ok"]:
        click.echo(f"  union_attribute_missing: "
                   f"{', '.join(union['missing']) or union.get('read_error')} "
                   f"(not merge=union; run `seldon hooks install`, AD-034 ADDENDUM 05)")
    click.echo(f"  stop file   : {cfg['stop_file']} "
               f"{'PRESENT' if payload['stop_file_present'] else 'absent'}")
    if payload["machine_stop_unread"]:
        click.echo(f"  machine stop : NOT READ: {D.machine_stop_unread_line(payload['machine_stop_unread'])}")
    else:
        click.echo(f"  machine stop : {payload['machine_stop_file']} "
                   f"{'PRESENT' if payload['machine_stop_file_present'] else 'absent'}")
    click.echo(f"  standing band: {band:,} tokens  <- {cfg['standing_band_ref']}")
    held = (lease_body or {}).get("holder")
    click.echo(f"  lease        : {held or 'free'}"
               + (f" (released {lease_body['released_at']})"
                  if not held and (lease_body or {}).get("released_at") else "")
               + (f", phase {lease_body.get('phase') or 'unrecorded'} since {lease_body.get('phase_since')}"
                  if held else ""))
    if held and payload["lease_gate"]:
        for line in environment_lines({"this project": {**lease_body, "gate": payload["lease_gate"],
                                                        "why": "its own gate"}}, "holds"):
            click.echo(f"                 {line}")
    for line in environment_lines(environment["held"], "holds"):
        click.echo(f"  environment  : HOLDS this project: {line}")
    for line in environment_lines(environment["not_holding"], "holds"):
        click.echo(f"  environment  : not holding: {line}")
    click.echo(f"  claim        : {claim['artifact_id'][:8] + ' by ' + claim['claimed_by'] if claim else 'none'}")
    click.echo(f"  max_parallel : {cfg['max_parallel']}  (every task in a worktree under "
               f"{D.CLI_WORKTREE_DIR}/, gate: {cfg['gate_command']})")
    if cfg["one_at_a_time"]:
        click.echo(f"  one at a time: {', '.join(cfg['one_at_a_time'])} (two tasks whose Touches both reach into one "
                   f"never run at once, AD-034-R75)")
    click.echo(f"  parallel     : {payload['parallel']['line']}")
    click.echo(f"  concurrency  : {payload['concurrency']['line']}")
    for tid, w in payload["premise_waits"].items():
        for r in w.get("waiting") or []:
            click.echo(f"  waiting      : {tid[:8]} " + (f"until {r['until']}" if r.get("until") else "until it holds")
                       + f" (since {w.get('since')}): line {r.get('line')}: {r.get('statement')} "
                         f"[premise_waiting, AD-038-R47; run again every pass, no Issue]")
    for wl in payload["worktree_leases"]:
        b = wl["body"]
        held = (f"{b.get('holder')} ({'alive' if wl['alive'] else 'GONE — `seldon dispatch '}"
                f"{'' if wl['alive'] else 'lease reap --task ' + wl['stem'] + '`'})"
                if wl["held"] else f"released {b.get('released_at')}")
        click.echo(f"  worktree     : {wl['stem']}  {b.get('worktree')} on {b.get('branch')}  "
                   f"lease {held}")
    click.echo(_full_gate_line(payload["full_gate"]))
    if payload["main_run"] is not None:
        from seldon.commands import dispatch_main_run as MAIN
        click.echo(f"  main's run   : {MAIN._line(payload['main_run'])}")
        if payload["main_run"]["gate"]:
            click.echo(f"                 {payload['main_run']['gate']['lines']} line(s), last: "
                       f"{payload['main_run']['gate']['last_line']}")
    if payload["reach_table"] is not None:
        click.echo(_reach_table_line(payload["reach_table"]))
    th = payload["stuck_thresholds"]
    click.echo(f"  alarms       : stuck after {th['default']} pass(es); "
               + ", ".join(f"{k} {v}" for k, v in sorted(th.items()) if k != "default"))
    click.echo(f"  open tasks   : {len(rows)}  candidates: {payload['candidates']}  "
               f"eligible: {len(payload['eligible'])}")
    for cr in cadence_rows:
        if cr["before_start"]:
            served = f"not due (before start_period {cr['start_period']})"
        else:
            served = cr["instance"] or ("DUE, no instance" if cr["due"] else "not due")
        click.echo(f"  cadence      : {cr['cadence']} {cr['period']} due {cr['due_at']} "
                   f"-> {served}")
        click.echo(f"                 next: {', '.join(cr['next_due'])}")
    click.echo("")
    for r in rows:
        head = f"  {(r['task_id'] or '?')[:8]}  {r['state']:9s}"
        if not r["candidate"]:
            click.echo(f"{head}  NOT A CANDIDATE ({r['not_a_candidate_reason']})  "
                       f"{r['source_file'] or ''}")
            if r.get("not_a_candidate_message"):
                click.echo(f"      {r['not_a_candidate_message']}")
            continue
        verdict = "ELIGIBLE" if r["eligible"] else f"ineligible on {','.join(r['failed'])}"
        click.echo(f"{head}  {verdict}  {r['source_file']}")
        # SEL-295 (AD-034 ADDENDUM 52): the class that put it here, and the author line that made it work he asked for.
        said = (r.get(AF.ROW_KEY) or {}).get("value") if r.get(D.ORDER_KEY) == D.ORDER_ASKED else None
        click.echo(f"      order: {r.get(D.ORDER_KEY)}" + (f" ({said[:80]})" if said else ""))
        for key in sorted(r["criteria"]):
            c = r["criteria"][key]
            mark = "ok " if c["ok"] else "NO "
            detail = {k: v for k, v in c.items() if k != "ok"}
            click.echo(f"      {mark}{key}: {json.dumps(detail, default=str)}")
        # SEL-130 (AD-036-R44, R45): a governing note without a passing verdict is shown, and holds nothing.
        for u in r.get("governing_unverified") or []:
            click.echo(f"      listed (not a hold): {u['note'] or '(gate)'}: {u['why']}")


@dispatch_group.command("once")
@click.option("--dry-run", is_flag=True,
              help="evaluate and report the chosen task; claim nothing and launch nothing")
def dispatch_once(dry_run):
    """One evaluation pass: at most one launch, then exit (up to max_parallel worktree
    launches when `dispatch.max_parallel > 1`).

    Exit code is 0 in every ordinary outcome, including "nothing eligible", "lease held",
    "disabled" and "STOP file present" — the same contract the burn's cap exhaustion has, so
    launchd does not learn to treat a healthy no-op as a failure.
    """
    # SEL-192 (AD-041 seam 3): the whole pass runs inside the workspace port's pass scope, so a path's repository
    # facts (its common directory, its top level) are asked of git once per pass, not once per state file resolved.
    with WP.pass_scope():
        return _dispatch_once(dry_run)


def _dispatch_once(dry_run):
    """The body of `dispatch once`, run inside `workspace_port.pass_scope()`."""
    from seldon.commands import dispatch_next_pass as NEXT
    NEXT.forget()
    project_dir, config, driver, database, domain_config, session_id = _open_project()
    try:
        # SEL-176 (AD-037-R32): a value only a newer release reads is recorded, and seldon's own pass promotes that
        # release before it gives up; the pass ends 0 only when it promoted, so a value no release reads stays rc=1.
        try:
            cfg = D.load_dispatch_config(project_dir, config)
        except D.DispatchConfigError as exc:
            if _config_unreadable(project_dir, config, session_id, exc, dry_run):
                return
            raise
        if not dry_run:
            _config_readable_again(project_dir, cfg)
        started = _now()

        # DD-007, BEFORE any claim and before the lease: an inherited API key means a
        # dispatched session would spend against a credential nobody declared. The refusal
        # carries no task id because no task was chosen.
        #
        # SEL-022: a STANDING condition, so it is written once per outage and rings the stuck alarm once
        # (`_api_key_present`); it used to append a refusal on every pass and reach no alarm at all.
        key = D.api_key_present()
        if key:
            _api_key_present(project_dir, config, session_id, cfg, key, dry_run)
            _record_outcome(project_dir, cfg, "refused", detail="api_key_present", dry_run=dry_run)
            return
        if not dry_run:
            _standing_cleared(project_dir, cfg, "api_key_present", _api_key_state_path(project_dir, cfg))

        # SEL-237 (AD-038 ADDENDUM 28): the machine's one stop file, beside the usage-limit record, stops this pass as
        # the project's own does, with the same line followed by the file's path.
        present = D.present_stop(project_dir, cfg)
        if not cfg["enabled"] or present is not None:
            # The kill switch, read on this pass and never cached. A STOP file gets its own
            # event ONCE per appearance so the log shows when the operator stopped the world,
            # without a line every five minutes for as long as it stays stopped.
            reason = "stop_file" if present is not None else "disabled"
            if reason == "stop_file" and not _stop_already_observed(project_dir, present):
                _emit(project_dir, session_id, D.EVENT_OBSERVED_STOP,
                      {"stop_file": str(present), "observed_at": _now(),
                       "stop_mtime": present.stat().st_mtime})
            click.echo(f"dispatch is {reason}; nothing evaluated" + (f" ({present})" if present is not None else ""))
            _record_outcome(project_dir, cfg, "stopped" if reason == "stop_file" else "disabled",
                            detail=reason, dry_run=dry_run)
            return
        # REVIEW-016 F-01: whether he stopped the machine cannot be told, so nothing runs, and the streak rings.
        unread = D.machine_stop_unread()
        if unread:
            click.echo(f"refused: {D.machine_stop_unread_line(unread)}", err=True)
            if not dry_run:
                _standing_streak(project_dir, session_id, cfg, D.MACHINE_STOP_UNREAD, identity=unread,
                                 detail={"error": unread}, remedy="repair models/registry.yaml (`seldon models` names "
                                                                  "the bad key), then the next pass runs")
            _record_outcome(project_dir, cfg, "refused", detail=D.MACHINE_STOP_UNREAD, dry_run=dry_run)
            return
        if not dry_run:
            _standing_cleared(project_dir, cfg, D.MACHINE_STOP_UNREAD)

        # HOOK-001: a dispatched session commits through the same gate as everyone else. The
        # hook is tracked, so every checkout and worktree carries it; this points git at it when
        # the repository's config does not (a fresh clone, a moved checkout). A checkout without
        # the hook launches nothing: a standing condition, so it is printed, not logged.
        from seldon.core import hooks as H
        gate = H.ensure_installed(project_dir)
        if not gate["ok"]:
            click.echo(f"refused: the commit gate is not installed: {gate['error']} "
                       f"(run `seldon hooks install`)", err=True)
            _record_outcome(project_dir, cfg, "refused", detail="commit_gate_not_installed", dry_run=dry_run)
            return

        try:
            lease = D.Lease(D.config_path(project_dir, cfg["lease_file"]), kind=D.LOCK_PASS_LEASE,
                            journal=D.lock_journal_path(project_dir, cfg)).__enter__()
        except D.LeaseHeld as held:
            # ONE event per lease ACQUISITION, and never one per pass — the STOP file's
            # treatment three lines above, for the STOP file's reason. A held lease is a
            # STANDING CONDITION: it lasts for as long as the dispatched session it belongs to
            # runs, and a five-minute poll wrote THREE identical refusals for one acquisition
            # inside the first session this dispatcher ever launched
            # (`ai-readiness-kg/cc_tasks/2026-09-16_publication_guards_RESULT.md` §0; the
            # three are still on that project's log, at 04:27:49Z, 04:36:55Z and 04:38:55Z,
            # all naming holder `dispatcher:HexagonMBP.local:71841`).
            #
            # It earns its ONE event rather than the silence `dirty_tree` and `disabled` get,
            # and the difference is the rule DN-006 ADDENDUM_03 states: a standing condition is
            # recorded here only when its beginning is recorded NOWHERE ELSE a reader can
            # reach. `.seldon/dispatch.lock` is gitignored runtime state that the next
            # acquisition overwrites, so an acquisition leaves no other trace unless the pass
            # that took it went on to launch something. A dirty tree, a disabled flag and an
            # over-band header are all facts about tracked files, and git already says when
            # each began.
            if not _lease_acquisition_already_refused(project_dir, held.body):
                _emit(project_dir, session_id, D.EVENT_REFUSED,
                      {"task_id": None, "reason": "lease_held",
                       "holder": held.body.get("holder"),
                       "acquired_at": held.body.get("acquired_at"),
                       "task_in_flight": held.body.get("task")})
            click.echo(f"lease held by {held.body.get('holder')}; exiting")
            _record_outcome(project_dir, cfg, "lease_held", detail=held.body.get("holder"), dry_run=dry_run)
            # SEL-022: a live holder is a healthy long run and is left alone; a DEAD holder whose flock is still
            # held (an orphan inherited it) never clears by itself, so it joins the stuck streak and names the
            # remedy. Nothing reaps automatically (DD-022: the operator reaps, PID-gated).
            if not dry_run:
                _lease_holder_streak(project_dir, session_id, cfg, held.body)
                # AD-038-R21: a holder may run a session for an hour; what a Desktop committed meanwhile is pushed now.
                _push_reset(project_dir)
                _push_unless_tried(project_dir, cfg)
            # QC-002: a holder from before the stations does not inspect the session it waits on, so this pass
            # does, and reaps nothing (the session and the lease are the holder's, DN-006 decision 6).
            from seldon.commands import dispatch_stations as ST
            inspected = ST.inspect_for_held_lease(project_dir, cfg, held.body)
            if inspected is not None:
                click.echo(f"inspected {str(held.body.get('task'))[:8]} for its holder: "
                           f"{len(inspected.get('milestones') or [])} milestone(s), "
                           f"{len(inspected.get('first_articles') or [])} first article(s), "
                           f"{len(inspected.get('stops') or [])} stop(s), "
                           f"{len(inspected.get('huddles') or [])} huddle(s)"
                           + (f" ({inspected['skipped']})" if inspected.get("skipped") else ""))
            return
        if not dry_run:
            _standing_cleared(project_dir, cfg, "lease_held")
        _push_reset(project_dir)
        # SEL-314: how long each step of this pass takes, one row a step in the lock journal, from here to the release.
        steps = STEPS.open_recording(lease.step, "pass")
        try:
            if not dry_run:
                # SEL-114 (AD-037-R26, R27): under the pass lease and before anything is launched. SEL-127 (REVIEW-011
                # F-03): inside this `try`, so the `finally` pushes and releases the lease whatever it raises, and
                # contained (Nygard's bulkhead), so its failure is printed and the pass goes on to its work.
                try:
                    _release_step(project_dir, session_id, cfg)
                except Exception as exc:                                # noqa: BLE001  (printed every pass it lasts)
                    click.echo(f"release: step NOT done: {type(exc).__name__}: {exc}", err=True)
            # AD-038-R20: the pass reads the tree only while it holds the filing lock, so it never sees a task file
            # between its write and its registration; it releases the lock before it launches anything.
            # SEL-062 (F-17): the event store is parsed once per pass while it is unchanged, and an append is read as its
            # tail (`events.pass_scope`).
            from seldon.core.events import pass_scope
            with _filing_guard(project_dir, config, dry_run) as filing, pass_scope():
                if filing is not None and filing.get("skipped"):
                    click.echo(filing["skipped"])
                    _record_outcome(project_dir, cfg, "refused", detail="filing_lock", dry_run=dry_run)
                else:
                    _pass(project_dir, config, driver, database, domain_config, session_id, cfg,
                          lease, dry_run, filing=filing)
        except OwnCodeMerged as merged:
            # AD-037-R29 (SEL-127, REVIEW-011 F-02): the merge is recorded and pushed; the rest is the next pass's.
            click.echo(f"pass ended after merging {merged.task_id[:8]}: it changed what this pass runs "
                       f"({', '.join(merged.moved[:5])}{' ...' if len(merged.moved) > 5 else ''}); the sweep, the "
                       f"reconcile and any launch are the next pass's (AD-037-R29)")
            # SEL-137: an in-place session's merge may raise this after the pass recorded `launched`; that stands.
            _record_outcome(project_dir, cfg, "stopped", detail="own_code_merged", dry_run=dry_run,
                            unless_recorded_since=started)
        except DATABASE_UNAVAILABLE as exc:
            _database_unavailable(project_dir, session_id, cfg, exc, dry_run)
            _record_outcome(project_dir, cfg, "refused", detail="database_unavailable", dry_run=dry_run,
                            unless_recorded_since=started)
        else:
            if not dry_run:
                _database_back(project_dir, cfg)
        finally:
            # AD-038-R21: every pass ends by pushing what the branch is ahead by, whatever it found.
            if not dry_run:
                with pass_stretch(project_dir, cfg, D.STRETCH_LAUNCH):
                    _push_unless_tried(project_dir, cfg)
            STEPS.close_recording(steps)
            lease.__exit__(None, None, None)
        # SEL-296: a pass that finished a task asks launchd for the next one; any other waits for the tick.
        NEXT.request(project_dir, cfg)
    finally:
        driver.close()


class OwnCodeMerged(BaseException):
    """AD-037-R29 (SEL-127, REVIEW-011 F-02): a merge this pass made itself (R30's landing of a dead supervisor's
    branch, the breaker's re-merge, the regate) changed `seldon/`, `pyproject.toml` or `seldon.yaml` in seldon's own
    checkout. Raised by the merge round (`dispatch_worktree._merge` with `pass_made=True`) after the finish has
    recorded and pushed the merge, and caught by `dispatch once`, whose `finally` pushes and releases the lease: the
    sweep after the merge and every launch are the next pass's, which starts on the merged code (SEL-276: the pass's own
    sweep, reconcile and cadence ran before the merge, on the code it started with); and by
    `dispatch regate`, which commits its lines and returns. One signal, so no step of the pass checks for it.

    SEL-145 (REVIEW-013 F-01): a `BaseException`, as `SystemExit` and `KeyboardInterrupt` are (Python docs,
    "Built-in Exceptions"): it is a control signal, not a failure, so no bulkhead (`except Exception`, Nygard,
    *Release It!*) on its path can contain it. As an `Exception` it reached `dispatch once` only because
    `_breaker_and_stale` (`_land_kept_work` since SEL-276) re-raised it before its broad catch; any `except Exception`
    added in between would have swallowed it. Every `except BaseException` in `seldon/commands/` and `seldon/core/` re-raises (SEL-145 RESULT)."""

    def __init__(self, task_id: str, moved: list):
        self.task_id, self.moved = task_id, list(moved)
        super().__init__(f"{task_id[:8]}'s merge changed what this pass runs: {', '.join(self.moved[:5])}")


#: SEL-114: the standing-condition file of a pass that runs the live checkout (beside the lease, gitignored runtime state).
RELEASE_UNPINNED_STATE_FILE = "release_unpinned.json"


@STEPS.timed()
def _release_step(project_dir, session_id, cfg) -> None:
    """SEL-114 (AD-037-R26, R27), a pass's two release duties.

    1. A pass that runs the live checkout says so: `repin()` printed `release: unpinned (<why>)` and left the why in
       the environment; the first pass of each why writes one `release_unpinned` record, later passes write nothing
       (a standing condition, DN-006 ADDENDUM_03's rule, as `_api_key_present` does), and a pass that runs a release
       clears it.
    2. Seldon's own pass (this project is the checkout this code comes from) builds, smokes and promotes the branch's
       newest package commit when `current` is not it (`seldon.commands.release.promote_if_due`).
    """
    from seldon import release as REL
    state_path = D.config_path(project_dir, cfg["lease_file"]).parent / RELEASE_UNPINNED_STATE_FILE
    why = os.environ.get(REL.UNPINNED_ENV)
    if why:
        if _read_state(state_path).get("why") != why:
            _emit(project_dir, session_id, REL.EVENT_RELEASE_UNPINNED,
                  {"why": why, "code": str(REL.package_root())})
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps({"why": why, "first_seen": _now()}) + "\n", encoding="utf-8")
    elif REL.running() and state_path.is_file():
        state_path.unlink()
        click.echo(f"release: running {REL.running()['sha'][:12]}; the unpinned condition is cleared")
    if Path(project_dir).resolve() == Path(REL.source_checkout()).resolve():
        _promote_release(project_dir, session_id, cfg)


def _config_unreadable(project_dir, config, session_id, exc, dry_run: bool) -> bool:
    """SEL-176 (AD-037-R32): the running release cannot read this project's `dispatch:` block. True when this pass
    promoted a release (it ends 0: the next pass starts on that release, AD-037-R26); False when the caller re-raises.

    1. One line names the key(s) and the release, every pass the condition lasts.
    2. The first pass of each condition (key, release, message) writes one `dispatch_config_unreadable` record; later
       passes write nothing (a standing condition, DN-006 ADDENDUM_03's rule, as `_api_key_present` does). The record
       is the sensor; nothing rings (the task: no stop, alert or check-in).
    3. In seldon's own checkout, with the kill switch off, under the pass lease, the release step runs on
       `D.release_view` (the four keys it reads) instead of the full block. Both occurrences (SEL-171, SEL-175) were a
       value merged with the code that reads it while an older release ran; this pass promotes that code.

    Nothing else of a pass runs on the view: no sweep, no reconcile, no launch. A dry run prints the line only."""
    from seldon import release as REL
    message = " ".join(str(exc).split())
    keys = D.unreadable_keys(message)
    running = REL.running()
    release = running["sha"][:12] if running else "live checkout"
    click.echo(f"dispatch: release {release} cannot read the configuration: {', '.join(keys)}: {message} "
               f"(AD-037-R32)", err=True)
    if dry_run:
        return False
    view, why = D.release_view(config)
    state_path = (D.config_path(project_dir, view["lease_file"]).parent / D.CONFIG_UNREADABLE_STATE_FILE
                  if view is not None else None)
    condition = {"keys": keys, "release": release, "message": message[:600]}
    prior = _read_state(state_path) if state_path is not None else {}
    if {k: prior.get(k) for k in condition} != condition:
        try:
            _emit(project_dir, session_id, D.EVENT_CONFIG_UNREADABLE,
                  {"key": keys[0], **condition, "release_sha": running["sha"] if running else None,
                   "code": str(REL.package_root())})
        except Exception as rec_exc:                            # noqa: BLE001  (printed; the next pass writes it)
            # A bulkhead (Nygard, *Release It!*): a store that cannot take the record must not also stop the
            # promotion. No state is written, so the next pass tries the record again. Seen in the SEL-176 replay,
            # whose first clone had no `refs/seldon/events`.
            click.echo(f"dispatch: the {D.EVENT_CONFIG_UNREADABLE} record NOT written: "
                       f"{type(rec_exc).__name__}: {' '.join(str(rec_exc).split())[:300]}", err=True)
            state_path = None
        if state_path is not None:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps({**condition, "first_seen": _now()}) + "\n", encoding="utf-8")
    if view is None:
        click.echo(f"release: step not run: {why}", err=True)
        return False
    promoted = False
    try:
        if not view["enabled"] or D.present_stop(project_dir, view) is not None:
            click.echo("release: step not run: dispatch is disabled or its STOP file is present", err=True)
        elif D.machine_stop_unread():
            click.echo(f"release: step not run: {D.machine_stop_unread_line(D.machine_stop_unread())}", err=True)
        elif Path(project_dir).resolve() != Path(REL.source_checkout()).resolve():
            # SEL-161 (AD-037-R35): a pinned consumer's main already asks for a newer seldon than its link; it moves
            # to `current`, and its next fire starts there. Nothing else of the pass runs (R32).
            from seldon.commands import release as RC
            moved = RC.follow_current(REL.home(), project_dir, lambda t, p: _emit(project_dir, session_id, t, p),
                                      message)
            if moved is not None:
                click.echo(f"release: this repository's link moved {moved['from'][:12]} -> {moved['to'][:12]} "
                           f"(current), whose code may read the configuration; the next pass starts on it "
                           f"(AD-037-R35)", err=True)
            else:
                click.echo("release: nothing to promote from this project's pass; seldon's own pass promotes the "
                           "release it runs (AD-037-R27)", err=True)
        else:
            promoted = _promote_under_lease(project_dir, session_id, view)
    finally:
        _record_outcome(project_dir, view, "refused", detail=D.CONFIG_UNREADABLE_DETAIL)
    if promoted:
        click.echo("dispatch: this pass ends after the promotion; the next starts on the promoted release, which "
                   "reads the configuration or says why not (AD-037-R32)")
    return promoted


def _promote_under_lease(project_dir, session_id, view) -> bool:
    """SEL-176: `_promote_release` under the pass lease, as `dispatch once` runs it (AD-037-R27). True if promoted."""
    try:
        lease = D.Lease(D.config_path(project_dir, view["lease_file"]), kind=D.LOCK_PASS_LEASE,
                        journal=D.lock_journal_path(project_dir, view)).__enter__()
    except D.LeaseHeld as held:
        click.echo(f"release: step not run: the pass lease is held by {held.body.get('holder')}", err=True)
        return False
    try:
        out = _promote_release(project_dir, session_id, view)
    except Exception as exc:                                    # noqa: BLE001  (printed; the config error is re-raised)
        click.echo(f"release: step NOT done: {type(exc).__name__}: {exc}", err=True)
        return False
    finally:
        lease.__exit__(None, None, None)
    return bool(out) and out.get("outcome") == "promoted"


def _config_readable_again(project_dir, cfg) -> None:
    """SEL-176: the first pass that reads the configuration ends the unreadable condition: its file goes and one line
    says so. No record: the condition's record and this pass's ordinary records already bound it."""
    path = D.config_path(project_dir, cfg["lease_file"]).parent / D.CONFIG_UNREADABLE_STATE_FILE
    if not path.is_file():
        return
    prior = _read_state(path)
    path.unlink()
    from seldon import release as REL
    running = REL.running()
    click.echo(f"dispatch: the configuration is readable again by release "
               f"{running['sha'][:12] if running else 'live checkout'} (unreadable since {prior.get('first_seen')}: "
               f"{', '.join(prior.get('keys') or [])}); the condition is cleared")


def _trial_tried(project_dir):
    """Whether this project's store holds a release trial for a slot."""
    from seldon import release as REL
    from seldon.core.events import read_events
    return lambda slot: any(e.get("event_type") == REL.EVENT_RELEASE_TRIAL
                            and (e.get("payload") or {}).get("slot") == slot for e in read_events(project_dir))


def release_trial_due(project_dir, now=None) -> dict | None:
    """SEL-294 (AD-034-R72): `release.trial_due` for this project, which a pass asks before it starts main's child."""
    from seldon import release as REL
    from seldon.commands import release as RC
    return RC.trial_due(project_dir, home_dir=REL.home(), seldon_checkout=REL.source_checkout(),
                        now=now or datetime.now(timezone.utc), tried=_trial_tried(project_dir))


def _release_trial(project_dir, session_id, cfg, now=None, extra=None) -> dict | None:
    """SEL-161 (AD-037-R34): `seldon.commands.release.trial_if_due` for main's child (SEL-294), its records in this
    project's store. Returns the trial's record, or None when none ran. Never raises (a bulkhead, as the release step
    is): a trial that cannot start is said on stderr and the next pass asks again."""
    from seldon import release as REL
    from seldon.commands import dispatch_gate as GATE
    from seldon.commands import release as RC

    def notify(trial: dict) -> None:
        files = trial.get("failed_files") or []
        message = (f"release trial in {trial['repository']}: seldon {trial['candidate'][:12]} {trial['outcome']} at "
                   f"its {trial['step']}" + (f" ({', '.join(files[:10])})" if files else
                                             f": {trial.get('last_line') or 'no line'}")
                   + f"; it stays on {trial['from'][:12]}; seldon commits in the candidate: {len(trial['commits'])}")
        click.echo(f"release: {message}", err=True)
        _run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": f"release:{trial['candidate'][:12]}", "SELDON_NOTIFY_TASK_NAME": "release trial",
            "SELDON_NOTIFY_OK": "false", "SELDON_NOTIFY_OUTCOME": REL.EVENT_RELEASE_TRIAL,
            "SELDON_NOTIFY_MESSAGE": message, "SELDON_NOTIFY_RESULT_PATH": "",
            "SELDON_NOTIFY_LOG_PATH": trial.get("log_path") or "",
            "SELDON_NOTIFY_WALL_SECONDS": str(int(trial.get("seconds") or 0))},
            task_id=f"release:{trial['candidate'][:12]}", label=REL.EVENT_RELEASE_TRIAL)
    try:
        out = RC.trial_if_due(project_dir, cfg, home_dir=REL.home(), seldon_checkout=REL.source_checkout(),
                              now=now or datetime.now(timezone.utc),
                              record=lambda t, p: _emit(project_dir, session_id, t, p),
                              tried=_trial_tried(project_dir), notify=notify, extra=extra)
    except GATE.ScheduledBusy as exc:
        click.echo(f"release trial: not run: {exc}", err=True)
        return None
    except Exception as exc:                                    # noqa: BLE001  (printed every pass it lasts)
        click.echo(f"release trial: NOT run: {type(exc).__name__}: {exc}", err=True)
        return None
    if out is not None:
        click.echo(f"release trial: {out['repository']} {out['outcome']} on seldon {out['candidate'][:12]} "
                   f"(from {out['from'][:12]}, slot {out['slot']})")
    return out


def _promote_release(project_dir, session_id, cfg) -> dict | None:
    """The promotion step (AD-037-R27). Returns `promote_if_due`'s result, or None when it raised a ReleaseError."""
    from seldon import release as REL
    from seldon.commands import release as RC
    from seldon.core.events import read_events

    def held_before(sha: str) -> bool:
        return any(e.get("event_type") == REL.EVENT_RELEASE_HELD and (e.get("payload") or {}).get("sha") == sha
                   for e in read_events(project_dir))

    def notify(payload: dict) -> None:
        message = (f"release {payload['sha'][:12]} held: {payload['repository']}: {payload['last_line']}; "
                   f"consumers stay on {payload['current'] or 'the live checkout'}")
        click.echo(f"release: HELD {message}", err=True)
        _run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": f"release:{payload['sha'][:12]}", "SELDON_NOTIFY_TASK_NAME": "seldon release",
            "SELDON_NOTIFY_OK": "false", "SELDON_NOTIFY_OUTCOME": REL.EVENT_RELEASE_HELD,
            "SELDON_NOTIFY_MESSAGE": message, "SELDON_NOTIFY_RESULT_PATH": "", "SELDON_NOTIFY_LOG_PATH": "",
            "SELDON_NOTIFY_WALL_SECONDS": "0"}, task_id=f"release:{payload['sha'][:12]}",
            label=REL.EVENT_RELEASE_HELD)
    # SEL-218 (AD-037 ADDENDUM 16, Amendment 16.2 of AD-037-R17): the step writes the releases home and `current`, not
    # this checkout, so the lease names the stretch and a consumer pinned to a release is not held for it (the smoke ran
    # 932 s and 1,545 s on 2026-12-09). Both callers hold the pass lease: `_release_step` and `_promote_under_lease`.
    stretch = (D.in_stretch(D.config_path(project_dir, cfg["lease_file"]), D.STRETCH_RELEASE)
               if cfg.get("lease_file") else nullcontext())
    try:
        with stretch:
            out = RC.promote_if_due(project_dir, cfg["branch"], REL.home(),
                                    lambda t, p: _emit(project_dir, session_id, t, p), notify, held_before)
    except REL.ReleaseError as exc:
        # Printed every pass while it lasts (it names a defect in the checkout or the releases home); the
        # consumers keep running what `current` names, or the live checkout, as before.
        click.echo(f"release: NOT promoted: {exc}", err=True)
        return None
    if out["outcome"] == "promoted":
        click.echo(f"release: promoted {out['from'] or '(none)'} -> {out['to']} (release_promoted)")
        click.echo(RC.retention_line(out["retention"]), err=bool(out["retention"].get("skipped")))
    elif out["outcome"] == "held_before":
        click.echo(f"release: {out['sha'][:12]} was held; current stays (`seldon release status`)")
    elif out["outcome"] == "rolled_back":
        click.echo(f"release: {out['sha'][:12]} was rolled back by hand; current stays until a newer package commit or "
                   f"`seldon release promote {out['sha'][:12]}`")
    return out


@dispatch_group.command("usage-limit")
@click.option("--lift", is_flag=True, default=False,
              help="retire the record: rename it beside itself (`.lifted_<UTC>_by_<actor>`) and write "
                   "`usage_limit_lifted` with --reason to this repository's store")
@click.option("--reason", default=None, help="why it is lifted (required with --lift), written on the event")
@click.option("--actor", default=None,
              help="who lifts: human, cc or desktop; default SELDON_ACTOR, else cc in a Claude Code session, else human")
def dispatch_usage_limit(lift, reason, actor):
    """Show the machine's usage-limit record, or retire it with --lift --reason (SEL-237, AD-038 ADDENDUM 28).

    The record (`usage_limit.json` beside the model registry's `refresh.holds_dir`) holds every dispatcher on this
    machine; a served trial retires it on its own once an interval. This is the supported hand: it retires the record
    by the same function, says so on the record (the renamed file and the event), and the tasks the record refused are
    redriven on each repository's next pass. It is not a pause: the machine's stop file beside it is (`seldon dispatch
    status` names it). Renaming the file by hand leaves no event.
    """
    from seldon.config import resolve_cli_actor
    from seldon.core import usage_limit as UL
    if lift and not (reason or "").strip():
        raise click.UsageError("--lift needs --reason <text>: the retire's event says why the record was lifted")
    try:
        path = UL.record_path()
        rec = UL.read_record(path)
    except UL.UsageLimitError as exc:
        raise click.ClickException(str(exc))
    stop = UL.stop_path()
    if rec is None:
        click.echo(f"no usage-limit record at {path}: nothing is held")
        click.echo(f"machine stop file: {stop} {'PRESENT' if stop.exists() else 'absent'}")
        return
    src = rec.get("source") or {}
    try:
        every = UL.trial_every_s()
        nxt = UL.next_trial_at(rec, every).strftime("%Y-%m-%dT%H:%M:%SZ")
    except UL.UsageLimitError as exc:
        every, nxt = None, f"none ({exc})"
    live = UL.in_force(path) is not None
    click.echo(f"usage-limit record: {path}")
    click.echo(f"  {rec.get('rate_limit_type')} refused until {rec.get('resets_at')} "
               f"({'in force' if live else 'NOT in force: its reset has come'})")
    click.echo(f"  read by     : {Path(str(src.get('project') or '?')).name} {str(src.get('task_id') or '')[:8]} "
               f"at {rec.get('recorded_at')} (first refusal of this hold {rec.get('first_recorded_at') or rec.get('recorded_at')})")
    click.echo(f"  trials: {int(rec.get('trials') or 0)} (void {int(rec.get('void_trials') or 0)}), last refused "
               f"{rec.get('last_refused_trial_at') or 'never'}; next trial at {nxt}"
               + (f" (every {every} s)" if every else ""))
    if rec.get("trial"):
        t = rec["trial"]
        click.echo(f"  open trial  : claimed {t.get('claimed_at')} by {Path(str(t.get('project') or '?')).name}"
                   + (f", launched as {str(t.get('task_id'))[:8]}" if t.get("task_id") else ", not launched yet"))
    click.echo(f"machine stop file: {stop} {'PRESENT' if stop.exists() else 'absent'}")
    if not lift:
        return
    actor = actor or resolve_cli_actor()
    try:
        out = UL.retire(path, by=actor, reason=reason.strip())
    except (UL.UsageLimitError, OSError) as exc:
        raise click.ClickException(f"the record was not retired: {type(exc).__name__}: {exc}")
    if out is None:
        click.echo(f"no usage-limit record at {path}: another hand or trial retired it first")
        return
    from seldon.config import bind_process_session, get_current_session
    project_dir = Path.cwd()
    bind_process_session()
    append_event(project_dir, make_event(event_type=UL.EVENT_LIFTED, actor=actor, authority="accepted",
                                         payload={"task_id": None, **out},
                                         session_id=get_current_session(project_dir)))
    click.echo(f"retired: {path} -> {out['lifted_to']} by {out['by']} ({out['reason']}); held {out['held_s']} s, "
               f"{out['trials']} trial(s); `{UL.EVENT_LIFTED}` written to {project_dir.name}'s store. The tasks it "
               f"refused are redriven on each repository's next pass.")


@dispatch_group.command("redrive")
@click.argument("task")
@click.option("--actor", default=None,
              help="who redrives: human, cc or desktop (`seldon qc chart` counts each as an operator intervention); "
                   "default SELDON_ACTOR, else cc in a Claude Code session, else human (SEL-142)")
@click.option("--regate", "ask", flag_value="merge",
              help="a merge block only: gate and merge the kept branch as it is, whatever the block's reason; for a "
                   "cause that was fixed elsewhere")
@click.option("--fresh", "ask", flag_value="fresh",
              help="a merge block only: start again in a new tree off main; the kept tree and branch stay")
def dispatch_redrive(task, actor, ask):
    """Put a blocked task back on the queue: blocked -> accepted, claim cleared (AD-038-R2).

    TASK is an artifact id, a unique id prefix, or the task file's stem. The task keeps its file, id
    and history; `dispatch_redrive` records the stop it answers. Refuses a task that is not blocked
    (exit 1). Like the dead-letter redrive of a message queue, this is the one way back; a new task
    file for the same work is what it replaces.

    A task whose merge was blocked goes on from its kept branch (AD-034 ADDENDUM 64), and the reply says which way. With
    no new addendum and a block a new gate can answer, it stays blocked and the next pass merges the branch; no session
    starts. Otherwise a session goes on in the kept tree. File an addendum only when the session has something to do.
    """
    from seldon.config import resolve_cli_actor
    from seldon.core import redrive as RD
    actor = actor or resolve_cli_actor()        # SEL-142 Part C: not a literal `human`
    project_dir, config, driver, database, domain_config, session_id = _open_project()
    try:
        task_id = _resolve_task(driver, database, task)
        if task_id is None:
            raise click.ClickException(f"no ResearchTask matches {task!r}")
        try:
            out = RD.redrive(project_dir, driver, database, domain_config, task_id, actor, session_id, ask=ask)
        except RD.RedriveRefused as exc:
            raise click.ClickException(f"redrive refused: {exc}")
    finally:
        driver.close()
    click.echo(RD.redriven_line(task_id, out))
    # The redrive's own lines, committed the way an MCP tool commits its append (deferred while a
    # lease is held; the next pass reconciles them, AD-038-R1).
    committed = D.commit_journal_append(project_dir, config, by="seldon dispatch redrive", actor=actor)
    if committed.get("committed"):
        click.echo(f"committed {committed['commit']}")


@dispatch_group.command("adopt")
@click.option("--project", "project", type=click.Path(file_okay=False, path_type=Path), default=".",
              show_default=True, help="the project to adopt the dispatcher in")
@click.option("--standing-band-ref", default=None, help="<file>#<key path> of the machine's token cap")
@click.option("--branch", default=None, help="the branch a pass may dispatch on")
@click.option("--label", "launchd_label", default=None, help="the launchd label")
@click.option("--gate-command", default=None, help="the re-gate command (the project's test suite); optional")
@click.option("--ooda-grace-s", type=float, default=None, help="c18's grace in seconds (0, the default, never waits)")
@click.option("--yes", is_flag=True, help="take every default without asking (headless)")
@click.option("--dry-run", is_flag=True, help="print what would be written and write nothing")
def dispatch_adopt(project, standing_band_ref, branch, launchd_label, gate_command, ooda_grace_s, yes, dry_run):
    """Opt a project into the standing dispatcher in one step (AD-038-R11).

    Adds the `dispatch:` block's missing keys (from the project's own config where it has them, the kit's block for
    the machine-wide ones, and the answers for the rest), the wrapper's `jobs.dispatch` log caps, the gitignore lines
    for the dispatcher's runtime state, and the launchd plist, at a path it prints. Written `enabled: false`; a key
    the project already has is never rewritten. Needs no database.
    """
    from seldon.core import adopt as A
    project_dir = project.resolve()
    try:
        config = yaml.safe_load((project_dir / "seldon.yaml").read_text(encoding="utf-8")) or {}
        kit = A.kit_config()
    except (OSError, yaml.YAMLError, A.AdoptError) as exc:
        raise click.ClickException(str(exc))
    given = {"standing_band_ref": standing_band_ref, "branch": branch, "launchd_label": launchd_label,
             "gate_command": gate_command}
    answers = {}
    for key, prompt, default in A.questions(project_dir, config, kit):
        if given.get(key):
            answers[key] = given[key]
        elif yes:
            answers[key] = default
        else:
            answers[key] = click.prompt(prompt, default=default)
    if gate_command:
        answers["gate_command"] = gate_command
    if ooda_grace_s is not None:
        answers["ooda_grace_s"] = int(ooda_grace_s) if float(ooda_grace_s).is_integer() else ooda_grace_s
    try:
        out = A.adoption(project_dir, answers)
    except A.AdoptError as exc:
        raise click.ClickException(str(exc))
    added = out["added"]
    # SEL-232 (AD-034-R67): a block with no merge gate is said here, in one line, before any task is written for it.
    no_gate = D.no_merge_gate_line(out["block"])
    if no_gate:
        click.echo(no_gate)
    # SEL-248 (DIAG-011 condition 2): every pass will refuse (a key name in `.env`, a stuck standing streak) is said
    # here too, before the steps that would enable a dispatcher able to launch nothing. A line, never a refusal.
    refuses = D.every_pass_refuses_line(project_dir, out["block"])
    if refuses:
        click.echo(refuses)
    if not (out["seldon_yaml"] or out["plist"] or out["gitignore_add"]):
        click.echo(f"adopt: {project_dir} already carries the dispatch block, the log caps, the ignores and its plist")
        return
    click.echo(f"adopt: {project_dir}" + (" (dry run: nothing written)" if dry_run else ""))
    if added["dispatch"]:
        click.echo(f"  seldon.yaml dispatch: + {', '.join(added['dispatch'])}")
    if added["jobs_dispatch"]:
        click.echo(f"  seldon.yaml jobs.dispatch: + {', '.join(added['jobs_dispatch'])}")
    if out["gitignore_add"]:
        click.echo(f"  .gitignore: + {', '.join(out['gitignore_add'])}")
    if out["plist"]:
        click.echo(f"  plist: {out['plist_path']}")
    if dry_run:
        if out["seldon_yaml"]:
            click.echo("--- seldon.yaml as it would be written ---")
            click.echo(out["seldon_yaml"], nl=False)
        if out["plist"]:
            click.echo(f"--- {out['plist_path']} ---")
            click.echo(out["plist"], nl=False)
        return
    written = A.write_adoption(project_dir, out)
    click.echo(f"wrote: {', '.join(written)}")
    label = out["block"].get("launchd_label")
    click.echo("next, in a shell, in this order:")
    click.echo(f"  1. cd {project_dir} && git add {' '.join(written)} && git commit -m 'dispatch: adopt (AD-038-R11)'")
    click.echo("  2. seldon hooks install")
    if label:
        click.echo(f"  3. ln -s {out['plist_path']} ~/Library/LaunchAgents/{label}.plist && "
                   f"launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/{label}.plist")
    click.echo("  4. set dispatch.enabled to true in seldon.yaml and commit it, when the first task file is ready")


@dispatch_group.group("ooda")
def ooda_group():
    """The OODA between chained tasks (AD-038-R16, R17, criterion c18): the blocks a person answers, and the record
    that answers one."""


@ooda_group.command("pending")
@click.option("--json", "as_json", is_flag=True, help="print the rows as JSON")
def ooda_pending(as_json):
    """Every open task an `ooda_blocked` record holds (AD-038-R17): the question, the note that would answer it, the
    RESULT and the successor. The knowledge source (R16) reads every other RESULT; this is the only OODA a person
    reads (docs/conventions/desktop_ooda.md). Empty output means nothing is blocked."""
    project_dir, config, driver, database, _dc, _sid = _open_project()
    try:
        cfg = D.load_dispatch_config(project_dir, config)
        tasks = _tasks(driver, database)
    finally:
        driver.close()
    from seldon.core.events import read_events
    rows = D.ooda_pending(project_dir, tasks, cfg, D.ooda_index(read_events(project_dir)), _utcnow())
    if as_json:
        click.echo(json.dumps(rows, indent=1, default=str))
        return
    for line in D.ooda_pending_lines(rows):
        click.echo(line)


@ooda_group.command("record")
@click.argument("task")
@click.option("--note", default=None, help="one line: what the OODA found (the file form carries the full reading)")
@click.option("--actor", default="desktop", show_default=True, help="who oriented: desktop, human or cc")
def ooda_record(task, note, actor):
    """Record that the OODA on completed TASK is done: one `ooda_recorded` event, which releases every successor c18
    holds on it, and answers an `ooda_blocked` record on it (AD-038-R17). TASK is an id, a unique prefix or a task file stem. Refuses a task that is not completed or verified
    (exit 1): there is no RESULT to have read."""
    project_dir, config, driver, database, _dc, session_id = _open_project()
    try:
        task_id = _resolve_task(driver, database, task)
        if task_id is None:
            raise click.ClickException(f"no ResearchTask matches {task!r}")
        with driver.session(database=database) as s:
            state = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS state",
                          id=task_id).single()["state"]
    finally:
        driver.close()
    try:
        payload = D.ooda_record_event(task_id, state, actor, note)
    except ValueError as exc:
        raise click.ClickException(str(exc))
    append_event(project_dir, make_event(event_type=D.EVENT_OODA_RECORDED, actor=actor, authority="accepted",
                                         payload=payload, session_id=session_id))
    click.echo(f"ooda recorded: {task_id[:8]} ({actor})")
    # Committed the way `redrive` commits its line (deferred while a lease is held; the next pass reconciles it).
    committed = D.commit_journal_append(project_dir, config, by="seldon dispatch ooda record", actor=actor)
    if committed.get("committed"):
        click.echo(f"committed {committed['commit']}")


@dispatch_group.command("regate")
@click.argument("task")
def dispatch_regate(task):
    """Re-gate a task blocked `stop_gate_unpassed` in its kept worktree, and merge it on pass (AD-034 ADDENDUM 03).

    TASK is an artifact id, a unique id prefix, or the task file's stem. The task must be blocked, its last finish
    `stop_gate_unpassed`, its worktree kept and its RESULT committed on its branch. The branch is rebased onto main,
    every `check:` line of the task runs in the worktree with the tree's own code (AD-037-R14), and on pass the
    branch goes to the merge path (merge on green, complete, sweep). On fail the task stays blocked and the failing
    checks are printed (exit 1). Takes the pass lease; the dispatcher runs the same step on every pass.
    """
    from seldon.commands import dispatch_worktree as W
    project_dir, config, driver, database, domain_config, session_id = _open_project()
    cfg = D.load_dispatch_config(project_dir)
    try:
        task_id = _resolve_task(driver, database, task)
        if task_id is None:
            raise click.ClickException(f"no ResearchTask matches {task!r}")
        try:
            with W._pass_lease(project_dir, cfg):
                try:
                    # SEL-114 (AD-037-R30): a task blocked when its supervisor died, before the pass landed such
                    # tasks itself, is landed under the same conditions; any one missing is refused, naming it.
                    lost = [c for c in W.lost_candidates(project_dir, driver, database, cfg, pending_only=False)
                            if c["task_id"] == task_id]
                    if lost:
                        landing = lost[0]["landing"]
                        if not landing["landable"]:
                            raise W.RegateRefused(f"{task_id[:8]} was blocked {lost[0]['finish']['outcome']} and "
                                                  f"cannot be landed: {'; '.join(landing['missing'])}")
                        W.land_lost(project_dir, driver, database, domain_config, session_id, cfg, task_id,
                                    W._task_name(driver, database, task_id) or landing["stem"], landing,
                                    under_lock=False, held=lost[0]["held"])
                        _record_and_push(project_dir, config, cfg)
                        click.echo(f"landed {task_id[:8]}: its supervisor died after its session finished green; "
                                   f"handed to the merge path (AD-037-R30)")
                        return
                    # AD-034-R18: no filing lock is held here, so the merge round may run the declared gate command.
                    out = W.regate(project_dir, config, driver, database, domain_config, session_id, cfg,
                                   task_id=task_id, run_record=True)
                except OwnCodeMerged as merged:
                    # AD-037-R29 (SEL-127): the merge is recorded and pushed. SEL-145 (REVIEW-013 F-01): this
                    # command's own lines are committed under the lease as on every other route, and it returns:
                    # there is no regate record to report (falling through to `(rec,) = out` raised
                    # UnboundLocalError, exit 1, after a merge that succeeded).
                    _record_and_push(project_dir, config, cfg)
                    click.echo(f"merged {merged.task_id[:8]}; it changed seldon's own code or configuration "
                               f"({', '.join(merged.moved[:5])}), so the sweep is the next pass's (AD-037-R29)")
                    return
                _record_and_push(project_dir, config, cfg)
        except W.RegateRefused as exc:
            raise click.ClickException(f"regate refused: {exc}")
        except D.LeaseHeld as held:
            raise click.ClickException(f"the pass lease is held by {held.body.get('holder')}; the dispatcher's "
                                       f"next pass regates {task_id[:8]} itself")
    finally:
        driver.close()
    (rec,) = out
    if rec["outcome"] != "pass":
        raise click.ClickException(f"{task_id[:8]} stays blocked ({rec['reason']}): "
                                   + ("; ".join(f"`{f['command']}` {f['outcome']} exit {f['exit']}"
                                                for f in rec["failed"]) or ", ".join(rec.get("files") or [])
                                      or rec.get("error") or ""))
    click.echo(f"regated {task_id[:8]}: {len(rec['checks'])} check(s) pass; handed to the merge path")


@dispatch_group.command("reconcile-kept")
@click.argument("task")
@click.option("--dry-run", is_flag=True, help="Report what main's store lacks and which branch applies; write nothing.")
def dispatch_reconcile_kept(task, dry_run):
    """Reconcile a kept worktree's events with main's store (SEL-034 Part B, AD-038-R25).

    TASK is an artifact id, a unique id prefix, or the task file's stem. Reads the task's newest `worktree_kept`
    record, takes the lines its tree's `seldon_events.jsonl` (on disk, and on its branch) holds that main's store
    lacks, and union-merges them into main's store, or, when the task is withdrawn, superseded or rejected, writes
    them to `docs/evidence/<task stem>/discarded_events.jsonl`, compensates their effects in the live graph and closes
    the Issues the session created. Every kept finish runs the same step; this is for a tree kept before it existed,
    or one whose reconcile failed (`kept_events_unreconciled`). Takes the pass lease.

    It also brings main the file of each task registered from the kept branch, or withdraws that task with an unwanted
    parent (SEL-307, `kept_registrations`).
    """
    from seldon.commands import dispatch_worktree as W
    from seldon.core import kept_events as K
    from seldon.core.events import read_events
    project_dir, config, driver, database, domain_config, session_id = _open_project()
    cfg = D.load_dispatch_config(project_dir)
    try:
        task_id = _resolve_task(driver, database, task)
        if task_id is None:
            raise click.ClickException(f"no ResearchTask matches {task!r}")
        kept = [e["payload"] for e in read_events(project_dir)
                if e.get("event_type") == D.EVENT_WORKTREE_KEPT and (e.get("payload") or {}).get("task_id") == task_id]
        if not kept:
            raise click.ClickException(f"{task_id[:8]} has no `worktree_kept` record: nothing was kept")
        k = kept[-1]
        launch = next((e["payload"] for e in reversed(read_events(project_dir))
                       if e.get("event_type") == D.EVENT_LAUNCHED and (e.get("payload") or {}).get("task_id") == task_id),
                      {})
        finish = {"task_id": task_id, "worktree": k.get("worktree"), "branch": k.get("branch"),
                  "source_file": launch.get("source_file"),
                  # SEL-096 (AD-040-R4): under `common_dir` the session's lines are told apart by its session id.
                  "child_session_id": launch.get("child_session_id")}
        from seldon.core.events import store_in_tree
        if dry_run and not store_in_tree(project_dir, config):
            state = _state_of(driver, database, task_id)
            click.echo(json.dumps({"task_id": task_id, "task_state": state, "worktree": k.get("worktree"),
                                   "branch": k.get("branch"), "placement": "common_dir",
                                   "branch_taken": "withdraw_in_store" if state in K.DISCARD_STATES else "none",
                                   "child_session_id": finish["child_session_id"]}, indent=1))
            return
        if dry_run:
            store = _store_rel(config)
            missing = K.missing_from_main(project_dir, K.worktree_lines(project_dir, k.get("worktree"),
                                                                        k.get("branch"), store), store)
            state = _state_of(driver, database, task_id)
            click.echo(json.dumps({"task_id": task_id, "task_state": state, "worktree": k.get("worktree"),
                                   "branch": k.get("branch"),
                                   "branch_taken": "discard" if state in K.DISCARD_STATES else "union",
                                   "missing": [((ev or {}).get("event_id"), (ev or {}).get("event_type"))
                                               for _, ev in missing]}, indent=1))
            return
        try:
            with W._pass_lease(project_dir, cfg):
                out = W.reconcile_kept_events(project_dir, config, driver, database, domain_config, session_id,
                                              finish, k.get("outcome") or "kept")
                brought = W.land_kept_registrations(project_dir, driver, database, domain_config, session_id, finish,
                                                    k.get("outcome") or "kept")
                _record_and_push(project_dir, config, cfg)
        except D.LeaseHeld as held:
            raise click.ClickException(f"the pass lease is held by {held.body.get('holder')}; run again when it is "
                                       f"free")
    finally:
        driver.close()
    if out is None:
        click.echo(f"{task_id[:8]}: the kept store holds nothing main's store lacks")
    else:
        click.echo(json.dumps(out, indent=1, default=str))
    if brought is not None:
        click.echo(json.dumps(brought, indent=1, default=str))


def _resolve_task(driver, database, ref: str) -> str | None:
    """A full id, a unique prefix, or a task file stem (`cc_tasks/<stem>.md`)."""
    q = ("MATCH (t:ResearchTask) WHERE t.artifact_id STARTS WITH $ref "
         "OR t.source_file = $rel OR t.source_file = $ref RETURN DISTINCT t.artifact_id AS id")
    stem = Path(ref).stem if ref.endswith(".md") else ref
    with driver.session(database=database) as s:
        ids = [r["id"] for r in s.run(q, ref=ref, rel=f"cc_tasks/{stem}.md")]
    if len(ids) > 1:
        raise click.ClickException(f"{ref!r} is ambiguous: {', '.join(i[:8] for i in ids)}")
    return ids[0] if ids else None


#: What "the database is unavailable" means to a pass (Issue 59b2db84): Neo4j refusing the database
#: (`DatabaseUnavailable`, the 2026-10-15 lock-file outage) or the server unreachable
#: (`ServiceUnavailable`, the connection-refused tracebacks in the same log).
from neo4j.exceptions import DatabaseUnavailable as _DatabaseUnavailable  # noqa: E402
from neo4j.exceptions import ServiceUnavailable as _ServiceUnavailable  # noqa: E402

DATABASE_UNAVAILABLE = (_DatabaseUnavailable, _ServiceUnavailable)


def _outage_path(project_dir, cfg) -> Path:
    return D.config_path(project_dir, cfg["lease_file"]).parent / D.OUTAGE_STATE_FILE


def _database_unavailable(project_dir, session_id, cfg, exc, dry_run) -> None:
    """AD-038-R6 for Issue 59b2db84: a pass that cannot reach Neo4j is a handled refusal, exit 0.

    From 16:11Z on 2026-10-15 every pass crashed with a `DatabaseUnavailable` traceback (rc=1) and no
    alert reached the operator for five hours. Now the FIRST pass of an outage writes one
    `dispatch_refused` (reason `database_unavailable`) and raises the notifier once, as a stuck alarm;
    later passes of the same outage only print a line (DN-006 decision 7: a standing condition is not
    re-logged per pass). The pass that reaches the database again removes the outage file.
    """
    error = f"{type(exc).__name__}: {str(exc).splitlines()[0][:300] if str(exc) else ''}"
    path = _outage_path(project_dir, cfg)
    state = {}
    if path.is_file():
        try:
            state = json.loads(path.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            state = {}          # a corrupt file re-arms the alarm: "tell them again", never "stay quiet"
    first = not state
    state = {"first_seen": state.get("first_seen") or _now(), "passes": int(state.get("passes", 0)) + 1,
             "error": error}
    click.echo(f"refused: database_unavailable ({error}); pass {state['passes']} of this outage since "
               f"{state['first_seen']}", err=True)
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    if not first:
        return
    _emit(project_dir, session_id, D.EVENT_REFUSED,
          {"task_id": None, "reason": "database_unavailable", "error": error, "first_seen": state["first_seen"]})
    click.echo(f"STUCK: database_unavailable since {state['first_seen']}: {error}", err=True)
    _run_notifier(project_dir, session_id, cfg, {
        "SELDON_NOTIFY_TASK_ID": "", "SELDON_NOTIFY_TASK_NAME": "dispatcher",
        "SELDON_NOTIFY_OK": "false", "SELDON_NOTIFY_OUTCOME": "stuck",
        "SELDON_NOTIFY_CRITERION": "database_unavailable", "SELDON_NOTIFY_PASSES": "1",
        "SELDON_NOTIFY_DIRTY_PATHS": "",
        "SELDON_NOTIFY_MESSAGE": f"stuck: database_unavailable: {error}",
        "SELDON_NOTIFY_RESULT_PATH": "", "SELDON_NOTIFY_LOG_PATH": "", "SELDON_NOTIFY_WALL_SECONDS": "0",
    }, task_id="-", label="stuck")


def _database_back(project_dir, cfg) -> None:
    """The first pass that reached the database ends the outage: the next one alarms afresh."""
    path = _outage_path(project_dir, cfg)
    if path.is_file():
        try:
            passes = json.loads(path.read_text(encoding="utf-8") or "{}").get("passes")
        except json.JSONDecodeError:
            passes = None
        path.unlink()
        click.echo(f"database available again after {passes} refused pass(es)")


def _api_key_state_path(project_dir, cfg) -> Path:
    return D.config_path(project_dir, cfg["lease_file"]).parent / D.API_KEY_STATE_FILE


def _api_key_present(project_dir, config, session_id, cfg, variable: str, dry_run: bool) -> None:
    """SEL-022: DD-007's refusal as a standing condition, AD-038-R6's outage-once pattern (`_database_unavailable`).

    hazbrief-mcp refused every pass on this from 2026-10-31 07:42 to 2026-11-01 00:57 and nothing reached the
    operator: the refusal sat before the lease and outside the stuck streak, and it appended a `dispatch_refused` to
    the tracked store on every pass. Now the FIRST pass of an outage writes one `dispatch_refused`; the streak (key
    `dispatcher:api_key_present`, threshold `api_key_present: 1` by default) writes one `dispatch_stuck` and runs
    `notify` once; later passes print a line and write nothing. The variable's name is recorded, never its value.

    The lines are committed the way an MCP write commits its own (`commit_journal_append`): the lease is PROBED and
    never taken, so this check stays before any lease and any claim, and a live holder defers the commit to the next
    pass that holds the lease (AD-038-R1). Nothing on a dry run, which observes on another's behalf.
    """
    path = _api_key_state_path(project_dir, cfg)
    state = _read_state(path)
    new_outage = not state or state.get("variable") != variable
    now = _now()
    state = {"first_seen": now if new_outage else (state.get("first_seen") or now),
             "passes": 1 if new_outage else int(state.get("passes", 0)) + 1, "variable": variable}
    click.echo(f"refused: {variable} is set; dispatch is Max OAuth only (DD-007); pass {state['passes']} "
               f"since {state['first_seen']}", err=True)
    if dry_run:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    wrote = False
    if new_outage:
        _emit(project_dir, session_id, D.EVENT_REFUSED,
              {"task_id": None, "reason": "api_key_present", "variable": variable,
               "first_seen": state["first_seen"]})
        wrote = True
    remedy = D.api_key_remedy(variable)   # SEL-248: the same words `seldon go` and adoption say
    wrote = _standing_streak(project_dir, session_id, cfg, "api_key_present", identity=variable,
                             detail={"variable": variable}, remedy=remedy, now=now) or wrote
    if not wrote:
        return
    committed = D.commit_journal_append(project_dir, config, by="seldon dispatch once (api_key_present)",
                                        actor="dispatcher")
    if committed.get("committed"):
        click.echo(f"record: api_key_present -> {committed['commit']}")
    else:
        click.echo(f"record: api_key_present line(s) not committed here ({committed.get('reason')}); the next "
                   f"pass that holds the lease commits them (AD-038-R1)")


def _lease_holder_streak(project_dir, session_id, cfg, body: dict) -> None:
    """SEL-022 Part A step 3: a held lease whose holder PID is dead counts in the stuck streak, once per acquisition;
    a live holder clears it. `lease_held`'s own refusal is unchanged."""
    pid = body.get("pid")
    if not isinstance(pid, int) or D.pid_alive(pid):
        _standing_cleared(project_dir, cfg, "lease_held")
        return
    _standing_streak(project_dir, session_id, cfg, "lease_held",
                     identity=f"{body.get('holder')}@{body.get('acquired_at')}",
                     detail={"holder": body.get("holder"), "pid": pid, "acquired_at": body.get("acquired_at")},
                     remedy="the holder PID is dead and its lock is still held: run `seldon dispatch lease reap` "
                            "and end the process that inherited the lock")


def _standing_streak(project_dir, session_id, cfg, reason: str, identity: str, detail: dict, remedy: str,
                     now: str | None = None) -> bool:
    """Count one pass of a dispatcher-level standing refusal in the stuck streak; at its threshold write one
    `dispatch_stuck` and run `notify` once (SEL-022). Returns whether a line was written.

    The same `advance_stuck` the task streaks use, under the key `dispatcher:<reason>`. A changed `identity` (another
    variable, another lease acquisition) starts a new streak. Task streaks in the same file are neither advanced nor
    cleared: a pass refused before the lease has not observed the queue.
    """
    key = D.standing_key(reason)
    state = D.read_stuck_state(project_dir, cfg)
    prior = state.get(key) or {}
    if prior.get("identity") != identity:
        prior = {}
    advanced, alarms = D.advance_stuck({key: prior} if prior else {}, {key: {"criterion": reason}},
                                       lambda criterion: D.stuck_threshold(cfg, criterion), now or _now())
    entry = {**advanced[key], "identity": identity}
    state[key] = entry
    D.write_stuck_state(project_dir, cfg, state)
    if not alarms:
        return False
    payload = {"task_id": None, "name": "dispatcher", "criterion": reason, "passes": entry["passes"],
               "threshold": D.stuck_threshold(cfg, reason), "first_seen": entry["first_seen"],
               **detail, "remedy": remedy, "poll_interval_s": cfg.get("poll_interval_s")}
    _emit(project_dir, session_id, D.EVENT_STUCK, payload)
    message = f"stuck: {reason} for {entry['passes']} pass(es) since {entry['first_seen']}; {remedy}"
    click.echo(f"STUCK: dispatcher refused as {reason} for {entry['passes']} consecutive passes since "
               f"{entry['first_seen']}; {remedy}", err=True)
    _run_notifier(project_dir, session_id, cfg, {
        "SELDON_NOTIFY_TASK_ID": "", "SELDON_NOTIFY_TASK_NAME": "dispatcher",
        "SELDON_NOTIFY_OK": "false", "SELDON_NOTIFY_OUTCOME": "stuck",
        "SELDON_NOTIFY_CRITERION": reason, "SELDON_NOTIFY_PASSES": str(entry["passes"]),
        "SELDON_NOTIFY_DIRTY_PATHS": "", "SELDON_NOTIFY_MESSAGE": message,
        "SELDON_NOTIFY_RESULT_PATH": "", "SELDON_NOTIFY_LOG_PATH": "", "SELDON_NOTIFY_WALL_SECONDS": "0",
    }, task_id="-", label="stuck")
    return True


def _standing_cleared(project_dir, cfg, reason: str, state_path: Path | None = None) -> None:
    """The first pass without the condition ends it: its state file and its streak go, so the next one rings afresh."""
    passes = None
    if state_path is not None and state_path.is_file():
        passes = _read_state(state_path).get("passes")
        state_path.unlink()
    key = D.standing_key(reason)
    state = D.read_stuck_state(project_dir, cfg)
    if key in state:
        passes = passes if passes is not None else state[key].get("passes")
        del state[key]
        D.write_stuck_state(project_dir, cfg, state)
    if passes is not None:
        click.echo(f"{reason} cleared after {passes} refused pass(es)")


def _read_state(path: Path) -> dict:
    """A standing condition's state file, or {}. A corrupt file re-arms the alarm ("tell them again", never "stay
    quiet"), as `_database_unavailable` and the streak file do."""
    if not path.is_file():
        return {}
    try:
        body = json.loads(path.read_text(encoding="utf-8") or "{}")
    except json.JSONDecodeError:
        return {}
    return body if isinstance(body, dict) else {}


def _last_payload(project_dir: Path, event_type: str, where=None) -> dict | None:
    """The payload of the most recent event of this type, or None.

    The single read behind both once-per-appearance suppressions below. LAST rather than ANY,
    because the question each of them asks is "is the condition on the log the one in front of
    me now" — a condition that ended and began again is a new assertion and gets a new line.
    """
    from seldon.core.events import read_events
    last = None
    for ev in read_events(project_dir):
        if ev.get("event_type") != event_type:
            continue
        payload = ev.get("payload") or {}
        if where is not None and not where(payload):
            continue
        last = payload
    return last


def _stop_already_observed(project_dir: Path, stop: Path) -> bool:
    """Has this STOP-file appearance already been recorded? Compares the file's mtime with the
    last `dispatch_observed_stop`, so removing and re-creating the file is a new appearance and
    a file left in place for a week is one."""
    last = _last_payload(project_dir, D.EVENT_OBSERVED_STOP)
    mtime = stop.stat().st_mtime
    return (last is not None and last.get("stop_mtime") is not None
            and abs(float(last["stop_mtime"]) - mtime) < 1e-6)


def _lease_acquisition_already_refused(project_dir: Path, body: dict) -> bool:
    """Has THIS lease acquisition already been refused once? The STOP file's mtime comparison,
    against the acquisition's identity instead.

    `acquired_at` and not the holder alone: `dispatcher:<host>:<pid>` recycles, and a suppression
    keyed on it would swallow a genuinely new collision taken by a reused PID — silence about
    the one event in this whole branch that is worth a line.
    """
    holder, acquired = body.get("holder"), body.get("acquired_at")
    if holder is None and acquired is None:
        # A lease file with no body at all. Nothing to key on, so nothing is suppressed: an
        # unreadable lease that blocks a pass is exactly the state an operator must see.
        return False
    last = _last_payload(project_dir, D.EVENT_REFUSED,
                         where=lambda p: p.get("reason") == "lease_held")
    if last is None:
        return False
    return (last.get("holder"), last.get("acquired_at")) == (holder, acquired)


def _cadence_rows(project_dir, cfg, now=None) -> list:
    """Every cadence entry evaluated, whether or not anything is due. Writes nothing."""
    now = now or _utcnow()
    return [C.evaluate_entry(project_dir, e, now) for e in (cfg.get("cadence") or [])]


@STEPS.timed()
def _cadence(project_dir, config, driver, database, domain_config, session_id, cfg, tree,
             claim, dry_run) -> list:
    """DN-006 decision 8, evaluated BEFORE candidacy: a due period with no instance on disk
    gets one, and the instance then flows through decision 2 like any other task.

    The gate on creating anything is deliberately the same shape as c6, c7 and c8 — enabled
    (already checked by the caller), no claim in flight, clean tree on the configured branch.
    The dispatcher writes a file and a commit here, and it must not do that to a checkout
    somebody or something else is editing: that is the batch-identity class (DD-019) in the one
    place this design can still reach it.

    A cadence that creates nothing writes **no event**, for decision 7's reason. `status` and
    `seldon go` compute the same rows live, so a due-but-blocked schedule is visible to an
    operator without a line in the log every five minutes for as long as it stays that way.
    """
    rows = _cadence_rows(project_dir, cfg)
    for row in rows:
        row["created"] = None
        if not row["due"] or row["instance"]:
            continue
        blocked = None
        if claim is not None:
            blocked = "claim_in_flight"
        elif tree.get("read_error"):
            blocked = "tree_unreadable"
        elif tree["branch"] != cfg["branch"]:
            blocked = "wrong_branch"
        elif tree["dirty"]:
            blocked = "dirty_tree"
        if blocked:
            row["created"] = False
            row["blocked_on"] = blocked
            # The reason AND its evidence, so a blocked tick is readable from the wrapper's
            # log alone (decision 3 of the dispatcher-commits-its-record task): after the
            # dispatcher commits its own lines, the paths are the operator's or a session's.
            evidence = {"dirty_tree": f": {', '.join(tree['dirty_paths'])}"
                                      + (f" (+{tree['dirty_count'] - len(tree['dirty_paths'])}"
                                         f" more)" if tree["dirty_count"]
                                         > len(tree["dirty_paths"]) else ""),
                        "wrong_branch": f": on {tree['branch']}, configured {cfg['branch']}",
                        "tree_unreadable": f": {tree.get('read_error')}",
                        "claim_in_flight": f": {claim['artifact_id'][:8]} by "
                                           f"{claim['claimed_by']}" if claim else ""}
            row["blocked_evidence"] = evidence[blocked].lstrip(": ")
            click.echo(f"cadence {row['cadence']} {row['period']} is due and NOT created "
                       f"({blocked}){evidence[blocked]}", err=True)
            continue
        if dry_run:
            row["created"] = False
            row["blocked_on"] = "dry_run"
            continue
        entry = next(e for e in cfg["cadence"] if e["name"] == row["cadence"])
        row.update(_create_instance(project_dir, config, driver, database, domain_config,
                                    session_id, cfg, entry, row["period"]))
    return rows


def _create_instance(project_dir, config, driver, database, domain_config, session_id, cfg,
                     entry, period) -> dict:
    """Render the template, register it through `seldon cc register`'s own code path, record
    `last_instance`, commit, and put the whole thing on the log as one `cadence_created`.

    Order matters and is not arbitrary: the file is **staged before registration** because
    `register_task_file` refuses a task file git cannot recover, and the index is what makes it
    recoverable; the commit comes **after** the event so the commit contains the event line
    too, and a reader of the log finds the commit that carries its own record.

    Any failure removes the file it wrote and leaves nothing half-created: the next pass
    re-renders. Nothing is retried inside one pass (DN-006 decision 4's rule, applied one level
    down).
    """
    from seldon.commands.cc import register_task_file

    now = _utcnow()
    created_at = _now()
    template = project_dir / entry["template"]
    if not template.is_file():
        click.echo(f"cadence {entry['name']}: template {entry['template']} does not exist; "
                   f"nothing created", err=True)
        return {"created": False, "blocked_on": "template_missing"}
    text = template.read_text(encoding="utf-8")
    unknown = C.unknown_placeholders(text)
    cycle_name = C.cycle_name_for(entry, now)
    path = C.instance_path(project_dir, entry, period, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    rel = str(path.relative_to(project_dir))
    path.write_text(C.render(text, cycle_name=cycle_name, period=period,
                             cadence_name=entry["name"], created_at=created_at,
                             instance_stem=C.instance_stem(entry, period, now)),
                    encoding="utf-8")
    staged = D.stage(project_dir, [rel])
    if staged.returncode != 0:
        path.unlink(missing_ok=True)
        click.echo(f"cadence {entry['name']}: git add failed: {staged.stderr.strip()}",
                   err=True)
        return {"created": False, "blocked_on": "git_add_failed"}
    try:
        outcome = register_task_file(
            project_dir=project_dir, config=config, driver=driver, database=database,
            domain_config=domain_config, session_id=session_id, task_path=path,
            actor=ACTOR, emit=lambda m: click.echo(f"  {m}") if m else None)
    except Exception as exc:                                        # noqa: BLE001
        # Reported, never swallowed, and the file goes with it: a rendered task file that is
        # not in the graph is a task nothing will ever run and a file the next pass would see
        # as "this period is already served".
        D.git(project_dir, "rm", "--cached", "-q", "--", rel)
        path.unlink(missing_ok=True)
        click.echo(f"cadence {entry['name']}: registration failed, instance removed: "
                   f"{type(exc).__name__}: {exc}", err=True)
        return {"created": False, "blocked_on": "register_failed",
                "error": f"{type(exc).__name__}: {exc}"}

    wrote_back = C.write_last_instance(project_dir / "seldon.yaml", entry["name"], rel)
    if not wrote_back:
        click.echo(f"cadence {entry['name']}: could not record last_instance in seldon.yaml; "
                   f"the instance file is the guard and it exists", err=True)
    payload = {"cadence": entry["name"], "period": period, "rule": entry["rule"],
               "task_id": outcome["artifact_id"], "task_file": rel,
               "cycle_name": cycle_name, "template": entry["template"],
               "already_registered": outcome["existing"],
               "last_instance_written": wrote_back,
               "unknown_placeholders": unknown, "created_at": created_at,
               "next_due": C.next_due_instants(entry["rule"], now, 3)[0]
                           .isoformat().replace("+00:00", "Z")}
    _emit(project_dir, session_id, D.EVENT_CADENCE_CREATED, payload)
    from seldon.core.events import store_in_tree
    # SEL-096 (AD-040-R5): under `common_dir` the store is not a path of this commit.
    paths = [rel, *([_store_rel(config)] if store_in_tree(project_dir, config) else []), "seldon.yaml"]
    commit = D.commit_paths(project_dir, paths,
                            f"chore(cadence): {entry['name']} {period} — "
                            f"{rel} created by the standing dispatcher")
    if not commit["committed"]:
        click.echo(f"cadence {entry['name']}: commit failed ({commit['reason']}): "
                   f"{commit.get('stderr', '')}", err=True)
    click.echo(f"cadence {entry['name']} {period}: created {rel} "
               f"({outcome['artifact_id'][:8]}), commit {commit.get('commit', 'NONE')}")
    return {"created": True, "task_id": outcome["artifact_id"], "instance": rel,
            "cycle_name": cycle_name, "commit": commit.get("commit"),
            "last_instance_written": wrote_back}


#: SEL-113: the lanes a pass runs at while its parallel opt-in does not count (AD-037-R9: "stays at 1").
HELD_LANES = qc.MAX_PARALLEL_DEFAULT


@STEPS.timed()
def _held_to_one_lane(project_dir, config, session_id, cfg) -> dict:
    """SEL-113: write the one `parallel_held_to_one` of a held pass and say it on stderr; return the hold.

    The event carries the configured `max_parallel`, what holds it (`parallel_hold`) and the `parallel_findings`
    over this project's `seldon.yaml`, each naming a record that does not count or the opt-in that is missing."""
    hold = parallel_hold(project_dir, config)
    readings = qc.parallel_readings(qc.parallel_records(project_dir, config))
    findings = qc.parallel_findings(Path(project_dir) / "seldon.yaml", readings, config=config or {})
    _emit(project_dir, session_id, qc.EVENT_PARALLEL_HELD_TO_ONE,
          {"task_id": None, "max_parallel": cfg["max_parallel"], "lanes": HELD_LANES, "held_by": hold["held_by"],
           "stations_not_live": hold["stations_not_live"], "parallel_findings": findings})
    click.echo(f"dispatch.max_parallel is {cfg['max_parallel']}: {hold['line']} "
               f"(project {qc.repository_name(project_dir)!r}; AD-037-R9: parallel dispatch stays at 1)", err=True)
    for f in findings:
        click.echo(f"  {f}", err=True)
    return hold


def pass_stretch(project_dir, cfg, stretch: str):
    """SEL-375 (AD-037 ADDENDUM 23): name a stretch of this pass on its lease for the block, so another project's
    station (a) does not hold its launches for it. What may run inside one is stated at `D.STRETCH_OPENING`. A
    configuration that names no lease file has no lease to mark, as `dispatch_worktree._mark` has it."""
    if not cfg.get("lease_file"):
        return nullcontext()
    return D.in_stretch(D.config_path(project_dir, cfg["lease_file"]), stretch)


def _before_the_queue(project_dir, config, driver, database, domain_config, session_id, cfg,
                      after_reconcile=None):
    """What a pass does from its sweep to its OODA step, in this order, for the serial pass and the parallel one alike.
    Returns the reconcile's outcome, which `_unreconciled` reads. Callers hold the lease with no in-place claim in flight.

    One function, because two copies drifted twice: SEL-155 found `_auto_redrive` missing from the parallel pass, and
    REVIEW-031 F-01 `_settle_left` (SEL-389). `evaluate_queue` and `pass_alarms` were joined for the same reason
    (AD-038-R46). `after_reconcile` is the parallel pass's own step."""
    from seldon.commands import dispatch_main_run as MAIN
    from seldon.commands import dispatch_worktree as W
    # FRICTION-002 Part B: a merged task's worktree is removed (its branch kept), before the reconcile so
    # the `worktree_removed` lines are committed in this pass.
    with pass_stretch(project_dir, cfg, D.STRETCH_SWEEP):
        W.sweep(project_dir, session_id)
    # SEL-294 (AD-034-R72): what main's child left for a pass to commit, or that it died.
    MAIN.take_in(project_dir, cfg, session_id)
    # DISP-002 (AD-034 ADDENDUM 02): a kept tree that holds nothing is removed with its branch, before the
    # reconcile so its lines are committed in this pass.
    with pass_stretch(project_dir, cfg, D.STRETCH_SWEEP):
        _sweep_stale_kept(project_dir, driver, database, session_id)
    # AD-038-R2: a task blocked by one of the dispatcher's own recorded defects goes back on the
    # queue by itself, before the reconcile so its lines are committed in this pass.
    _auto_redrive(project_dir, driver, database, domain_config, session_id, cfg)
    _complete_returned(project_dir, config, driver, database, domain_config, session_id, cfg)
    _settle_left(project_dir, config, driver, database, domain_config, session_id, cfg)
    # AD-038-R1: before anything reads the tree.
    done = _reconcile(project_dir, config, cfg, driver, database)
    if after_reconcile is not None:
        after_reconcile()
    # AD-038-R16 (SEL-014R): the OODA knowledge source fires on the board's state, under this pass's lease and
    # before candidacy, so no successor is evaluated ahead of its predecessor's OODA; its records and any
    # addendum are committed before the tree is read.
    _ooda_fire(project_dir, config, cfg, driver, database, session_id)
    return done


def _pass(project_dir, config, driver, database, domain_config, session_id, cfg, lease,
          dry_run, filing=None):
    with pass_stretch(project_dir, cfg, D.STRETCH_OPENING):
        # It reads two decision registers: 9.5 s of seldon's median pass and 12.3 s of squiddy's (SEL-375).
        held_to_one = cfg["max_parallel"] > 1 and not qc.parallel_opted_in(project_dir, config)
    if held_to_one:
        # AD-037-R9: parallel dispatch stays at 1 until R6's stations and the disk preflight are live; a project
        # opts in only by an accepted record anchored at AD-037-R9 naming it.
        # SEL-113 (AD-037-R9 as amended, filing a16f4a24): R9 says parallel dispatch *stays at 1*, not that the
        # dispatcher stops. The pass refused here before, and factory lost all dispatch, its check-ins included, for
        # 57 minutes on 2026-12-01. It now runs at one lane, the state R9 names as safe (Saltzer and Schroeder 1975,
        # fail-safe defaults: a failed check does not widen what is allowed and does not remove the base service), and
        # says so once per pass. It is the parallel pass with a launch cap of 1 (ADDENDUM 01 amendment 1), not the
        # serial code: worktree tasks earlier counting passes launched may be in flight, and only the parallel pass
        # classifies them (a live one is not an in-place claim) and reaps a dead supervisor's (R30 landing included).
        from seldon.commands import dispatch_worktree as W
        _held_to_one_lane(project_dir, config, session_id, cfg)
        return W.pass_parallel(project_dir, config, driver, database, domain_config,
                               session_id, {**cfg, "max_parallel": HELD_LANES}, lease, dry_run, filing=filing)
    if cfg["max_parallel"] > 1:
        # SEL-004 (AD-034): worktree per task. Opt-in; at the default of 1 the code below is
        # the pass, unchanged, and `tests/test_dispatch_serial_transcript.py` holds it to the
        # recorded transcript of the pre-SEL-004 dispatcher.
        from seldon.commands import dispatch_worktree as W
        return W.pass_parallel(project_dir, config, driver, database, domain_config,
                               session_id, cfg, lease, dry_run, filing=filing)
    # SEL-054 (AD-038-R40): with a coordination lane, a lane task running under its own supervisor is not the claim in
    # flight (c6 is the in-place claim's), and one whose supervisor died is blocked here as a worktree task's is.
    from seldon.commands import dispatch_lane as LANE
    lane = LANE.lane_of(cfg)
    lane_running = []
    landings: list = []         # SEL-276: a dead supervisor's green work, landed once the filing lock is released
    if lane:
        lane_running, inplace = LANE.split_claims(project_dir, cfg, _claims_in_flight(driver, database))
        if not dry_run and lane_running:
            from seldon.commands import dispatch_worktree as W
            lane_running = W._reap_stale(project_dir, driver, database, domain_config, session_id, cfg, lane_running,
                                         later=landings)
        if not dry_run and inplace:
            # SEL-211: an in-place claim whose holder is gone is ended here too (see the branch below).
            from seldon.commands import dispatch_worktree as W
            inplace = W.reap_dead_inplace(project_dir, driver, database, domain_config, session_id, cfg, lease,
                                          inplace, later=landings)
        claim = ({k: inplace[0].get(k) for k in ("artifact_id", "claimed_by", "claimed_at")} if inplace else None)
    else:
        claim = _claim_in_flight(driver, database)
        if claim is not None and not dry_run:
            # SEL-211 (DN-006 decision 7, AD-037-R30): a claim is in flight only while its holder lives. An in-place
            # holder holds this pass lease from its claim to its finish, so this pass, holding it, knows by the flock
            # whether the claimant still does; one that does not is gone, and its task is ended as `_reap_stale` ends
            # a worktree task's (blocked `holder_gone`, or landed under R30). Before this a dead claim was the claim in
            # flight for ever: squiddy, 2026-12-09, refused 55 passes `dirty_tree` until a person blocked the task.
            from seldon.commands import dispatch_worktree as W
            live = W.reap_dead_inplace(project_dir, driver, database, domain_config, session_id, cfg, lease,
                                       _claims_in_flight(driver, database), later=landings)
            # The claims the reap left, not a second read of the graph: a dead claim whose landing waits for the filing
            # lock is still `in_progress` there, and it holds nothing (SEL-276).
            claim = ({k: live[0].get(k) for k in ("artifact_id", "claimed_by", "claimed_at")} if live else None)
    # AD-038-R1: reconcile FIRST, before anything reads the tree. Every dirty path of machine-written
    # governed state (the event store, the prior-art logs, the decision register, the cadence's
    # write-back, registered task files and their addenda) is committed, one commit per class,
    # whoever wrote it. With no claim in flight and the lease held, nothing else is working in the
    # checkout. Before the cadence too: it gates creation on a clean tree.
    done = None
    if claim is None and not dry_run:
        done = _before_the_queue(project_dir, config, driver, database, domain_config, session_id, cfg)
    tree = D.tree_state(project_dir)
    # Cadence BEFORE candidacy (DN-006 decision 8): a task this pass creates is a task this
    # pass may then launch, so the queue it evaluates is the queue as it stands after the
    # calendar has had its say.
    if cfg.get("cadence"):
        _cadence(project_dir, config, driver, database, domain_config, session_id, cfg, tree,
                 claim, dry_run)
        tree = D.tree_state(project_dir)
    if tree["dirty"]:
        # c7 names what the reconciler could not or may not commit, and why (FRICTION-001 Part A step 3).
        tree["unreconciled"] = _unreconciled(project_dir, config, driver, database, done)
    lease_body = D.read_lease(D.config_path(project_dir, cfg["lease_file"]))
    # AD-038-R46: the one evaluation stage and the one alarm stage, shared with the parallel pass and the status views.
    with pass_stretch(project_dir, cfg, D.STRETCH_QUEUE):
        band, rows = evaluate_queue(project_dir, cfg, driver, database, tree, claim, lease_body,
                                    lane_running=lane_running)
        # The staleness alarm, before the eligible/ineligible split so a candidate that has been
        # refused for hours is heard about whether or not some OTHER task launched this pass.
        # SEL-052: a blocked task is not a candidate, so the stuck alarm never counts it; the held alarm rings for it.
        pass_alarms(project_dir, session_id, cfg, rows, tree, claim, driver, database, dry_run)
    # AD-038-R20: the queue is evaluated; a filer may write now. Nothing below reads the tree for candidacy.
    _release_filing(filing)
    if not dry_run:
        # SEL-276 (AD-034-R18): every other merge the pass makes itself, outside the filing lock.
        _land_kept_work(project_dir, config, driver, database, domain_config, session_id, cfg, landings=landings,
                        kept=claim is None)
    if claim is None and not dry_run:
        # SEL-273 (AD-034-R18, R42): the re-gate of work main's red blocked, outside the filing lock.
        _main_red_regate(project_dir, config, driver, database, domain_config, session_id, cfg)
        # AD-034-R18: the records an earlier release left `gate_record_pending`, outside the filing lock.
        _record_pending(project_dir, config, driver, database, session_id, cfg)
    if claim is None:
        # SEL-088 (AD-036-R38): a task c14 holds gets the work that produces its note's verdict filed, outside the
        # filing lock (the filing takes it) and before any launch.
        _verdict_work(project_dir, session_id, cfg, rows, driver, database, dry_run=dry_run)

    eligible = [r for r in rows if r["eligible"]]
    if claim is None and not dry_run:
        # SEL-294 (AD-034-R72): the whole suite on main (R38) and a release trial (AD-037-R34), when due, in a child
        # this pass does not wait for, whatever session is in flight.
        from seldon.commands import dispatch_main_run as MAIN
        MAIN.maybe_start(project_dir, cfg, idle=not eligible)
    if claim is None and not dry_run:
        # SEL-058 (AD-033-R15): an imported register's new records reach this project's graph on the pass.
        from seldon.commands import dispatch_worktree as W
        if W.project_imports(project_dir, config, cfg, driver=driver, database=database,
                             domain_config=domain_config, session_id=session_id) is not None:
            _record_and_push(project_dir, config, cfg)
    # SEL-295 (AD-034 ADDENDUM 52): a claim that finds a new order launches nothing, and the queue is evaluated again
    # here, in this pass. Each round needs an edge written since the last, so it ends.
    again = None
    with pass_stretch(project_dir, cfg, D.STRETCH_LAUNCH):
        while True:
            again = _launch_first(project_dir, config, driver, database, domain_config, session_id, cfg, lease, dry_run,
                                  rows, tree, claim, again)
            if again is None:
                return
            tree, claim, rows = _evaluated_again(project_dir, config, cfg, driver, database)


def _evaluated_again(project_dir, config, cfg, driver, database) -> tuple:
    """SEL-295: `(tree, claim, rows)`, the serial pass's evaluation made again after a claim found a new order. The
    store's new lines (the edge's, this pass's own) are committed first, so c7 reads the tree the pass did."""
    _record_and_push(project_dir, config, cfg)
    from seldon.commands import dispatch_lane as LANE
    lane_running, inplace = LANE.split_claims(project_dir, cfg, _claims_in_flight(driver, database))
    claim = ({k: inplace[0].get(k) for k in ("artifact_id", "claimed_by", "claimed_at")} if inplace else None)
    tree = D.tree_state(project_dir)
    _band, rows = evaluate_queue(project_dir, cfg, driver, database, tree, claim,
                                 D.read_lease(D.config_path(project_dir, cfg["lease_file"])),
                                 lane_running=lane_running)
    return tree, claim, rows


def _launch_first(project_dir, config, driver, database, domain_config, session_id, cfg, lease, dry_run, rows, tree,
                  claim, again: dict | None) -> dict | None:
    """The serial pass from its evaluated rows to its launch. None when the pass is over; else what the next round
    needs, because the claim found an order written since the evaluation (SEL-295): `refusals`, the rows this pass
    refused on their premises, which are not reviewed twice. SEL-290: not the usage limit's trial, which a claim that
    launched nothing gives back (`_unclaimed`), so each round asks for it again."""
    from seldon.commands import dispatch_lane as LANE
    refusals = again["refusals"] if again else []
    eligible = [r for r in rows if r["eligible"]]
    if not eligible:
        # DN-006 decision 7, taken literally: **a pass in which nothing is eligible writes NO
        # event.** The log records assertions, and "nothing to do" is not one.
        #
        # This branch used to emit one `dispatch_refused` per blocked candidate, and it was
        # wrong in the way only a path that has never run can be wrong. Every reason reachable
        # from here — `dirty_tree`, `above_band`, `network_undeclared`, `disabled`,
        # `stop_file` — is a STANDING CONDITION, re-evaluated every five minutes and unchanged
        # until somebody edits a file. A working tree is dirty for as long as a session is
        # working in it, so the first enabled pass over a two-candidate queue would have
        # written two events, and the next 5-minute pass two more, for hours: the poll logging
        # its own silence, which is the exact thing the comment above it forbade. Worse, the
        # event store is a TRACKED file here, so writing to it keeps the tree dirty, which
        # keeps the refusal true — a loop that feeds itself.
        #
        # Nothing is lost. Every one of those reasons is a live property of a task file or of
        # the checkout, and `seldon dispatch status` computes all of them on demand with their
        # values. The refusals that DO reach the log are the ones that are occurrences rather
        # than states: `lease_held` (once per acquisition) and `claim_failed`, each emitted at its
        # own site above, and `api_key_present` (once per outage, SEL-022).
        click.echo(f"nothing eligible ({len(rows)} open, "
                   f"{sum(1 for r in rows if r['candidate'])} candidate(s))")
        _echo_refusals(rows, tree)
        waits = D.concurrency_waits(rows)
        _echo_waits(waits)
        _record_waits(project_dir, cfg, waits, dry_run)
        _record_outcome(project_dir, cfg, "nothing_eligible", dry_run=dry_run)
        # Decision 2's retry: whatever this pass or an earlier one committed and could not
        # push is pushed now. A no-op when the branch is level with its upstream.
        if not dry_run and claim is None:
            _push(project_dir, cfg)
        return

    # AD-037-R6 (a): premise review, BEFORE the claim, over the eligible tasks in FIFO order. A false premise
    # refuses that task (an Issue names it) and the next eligible task is reviewed; a sibling's lease on this
    # project's environment refuses the pass, since it holds for every task here alike.
    # SEL-155 (AD-038-R54): first, nothing is launched into the account's refused usage limit.
    if _usage_limit_holds(project_dir, cfg, dry_run):
        if not dry_run:
            _push(project_dir, cfg)
        return
    # SEL-054 (AD-038-R42, R45): then the project's own conditions, which hold for every task here alike.
    if not _launch_gates(project_dir, config, session_id, cfg, dry_run):
        _record_outcome(project_dir, cfg, "refused", detail=LAUNCH_GATES_DETAIL, dry_run=dry_run)
        if not dry_run:
            _push(project_dir, cfg)
        return
    refused = {r["task_id"] for r, _kind in refusals}
    reviewed, stopped = review_launches(project_dir, config, driver, database, domain_config, session_id, cfg,
                                        [r for r in eligible if r["task_id"] not in refused], dry_run, want=1,
                                        refusals=refusals)
    if stopped:
        _record_outcome(project_dir, cfg, "refused", detail=QS.REFUSED_ENVIRONMENT_IN_FLIGHT, dry_run=dry_run)
        if not dry_run:
            _push(project_dir, cfg)
        return
    chosen = reviewed[0] if reviewed else None
    if chosen is None:
        click.echo("nothing launched: every eligible task has a false premise")
        _echo_held_behind_predecessor(rows, tree)
        waits = D.concurrency_waits(rows)
        _echo_waits(waits)
        _record_waits(project_dir, cfg, waits, dry_run)
        _record_outcome(project_dir, cfg, _premise_outcome(refusals), waited=_waited(refusals), dry_run=dry_run)
        if not dry_run:
            _record_and_push(project_dir, config, cfg)
        return
    if dry_run:
        click.echo(json.dumps({"would_launch": chosen["task_id"],
                               "source_file": chosen["source_file"],
                               "criteria": chosen["criteria"],
                               "premises": chosen["premises"]}, indent=1, default=str))
        return
    # SEL-273 (AD-038-R56): the hold's trial is claimed here, once the gates and the review have passed.
    if not _usage_limit_claimed(project_dir, cfg):
        _record_and_push(project_dir, config, cfg)          # the premise review may have written records
        return
    waited = _waited(refusals)
    _echo_waits(D.concurrency_waits(rows))
    if chosen.get("lane"):
        # AD-038-R40: a lane task runs under its own supervisor and takes no build's place, so this pass launches it
        # and then the first eligible build beside it, in place (SEL-217). Before SEL-217 the pass ended here and the
        # build waited one StartInterval: factory, 2026-12-08T22:56Z to 2026-12-10T03:32Z, 19 such passes, median
        # 386 s to the next fire (docs/evidence/diag007/checkins_since_lift.md).
        lane_task = chosen
        got = LANE.launch(project_dir, config, driver, database, domain_config, session_id, cfg, lane_task)
        if got == HELD_BY_ORDER:
            return {"refusals": refusals}
        # SEL-290: a lane task whose claim was refused is no launch, and the pass goes on to the build.
        lane_outcome = NOTHING_LAUNCHED if got else "launched"
        _record_outcome(project_dir, cfg, lane_outcome, waited=waited)
        while True:
            chosen = _build_beside_lane(project_dir, config, driver, database, domain_config, session_id, cfg,
                                        lane_task, refusals)
            if chosen is None:
                if not got:
                    # The pass launched its lane task whatever became of the build; a gate that refused the build wrote
                    # `refused`, so the outcome is written again.
                    _record_outcome(project_dir, cfg, "launched", waited=_waited(refusals))
                return
            built = _launch_inplace(project_dir, config, driver, database, domain_config, session_id, cfg, lease,
                                    chosen, waited=_waited(refusals))
            if not built:
                return
            _record_outcome(project_dir, cfg, lane_outcome, waited=_waited(refusals))
            if built != HELD_BY_ORDER:
                return
            _record_and_push(project_dir, config, cfg)
    _record_waits(project_dir, cfg, _serial_waits(rows, chosen, {r["task_id"] for r, _kind in refusals}))
    got = _launch_inplace(project_dir, config, driver, database, domain_config, session_id, cfg, lease, chosen,
                          waited=waited)
    if got == HELD_BY_ORDER:
        return {"refusals": refusals}
    if got:
        _record_outcome(project_dir, cfg, got, waited=waited)


def _build_beside_lane(project_dir, config, driver, database, domain_config, session_id, cfg, lane_task,
                       refusals: list) -> dict | None:
    """SEL-217 (AD-038-R40): after the serial pass launches a lane task, the first eligible build to launch in place
    beside it, or None. The same stages as the pass's own launch: the queue evaluated again (the lane task is now in
    flight, its claim and disk allowance counted, its records committed), then the usage limit, the project's launch
    gates and station (a)'s premise review, `want=1`, over the eligible rows that are not lane tasks. A refusal is
    printed and recorded where each stage records its own; the lane task stays launched.

    The lease is this pass's, phase `pass`, as the holder's look marks it while it writes (AD-037-R17); the build's
    `_launch_inplace` marks `session`. Prior art is the dispatcher's own: the parallel pass and the holder's look
    (`dispatch_lane.launch_beside`) already launch a lane task beside a build in one pass."""
    from seldon.commands import dispatch_lane as LANE
    lane_running, inplace = LANE.split_claims(project_dir, cfg, _claims_in_flight(driver, database))
    if inplace:
        # This pass holds the lease and had no claim in flight; an in-place claim now is another's, and a build
        # launched beside it would be a second session in place.
        click.echo(f"lane: no build beside {lane_task['task_id'][:8]}: an in-place claim is in flight "
                   f"({str(inplace[0].get('artifact_id'))[:8]})")
        return None
    tree = D.tree_state(project_dir)
    lease_body = D.read_lease(D.config_path(project_dir, cfg["lease_file"]))
    _band, rows = evaluate_queue(project_dir, cfg, driver, database, tree, None, lease_body,
                                 lane_running=lane_running)
    waits = D.concurrency_waits(rows)       # SEL-343: a lane task now waits behind the one just launched
    _echo_waits(waits)

    def no_build() -> None:
        _record_waits(project_dir, cfg, waits)

    refused = {r["task_id"] for r, _kind in refusals}      # SEL-295: refused in this pass, so not reviewed twice
    builds = [r for r in rows if r["eligible"] and not r.get("lane") and r["task_id"] not in refused]
    if not builds:
        click.echo(f"lane: no eligible build beside {lane_task['task_id'][:8]}")
        return no_build()
    if _usage_limit_holds(project_dir, cfg, dry_run=False):
        return no_build()
    if not _launch_gates(project_dir, config, session_id, cfg, dry_run=False):
        return no_build()
    reviewed, stopped = review_launches(project_dir, config, driver, database, domain_config, session_id, cfg,
                                        builds, False, want=1, refusals=refusals)
    if stopped:
        click.echo(f"lane: no build beside {lane_task['task_id'][:8]}: {QS.REFUSED_ENVIRONMENT_IN_FLIGHT}")
        return no_build()
    if not reviewed:
        click.echo(f"lane: no build beside {lane_task['task_id'][:8]}: every eligible build has a false premise")
        _record_and_push(project_dir, config, cfg)
        return no_build()
    if not _usage_limit_claimed(project_dir, cfg):
        return no_build()
    click.echo(f"lane: launching {reviewed[0]['task_id'][:8]} in place beside {lane_task['task_id'][:8]} "
               f"(AD-038-R40, SEL-217)")
    _record_waits(project_dir, cfg, _serial_waits(rows, reviewed[0], {r["task_id"] for r, _kind in refusals}))
    return reviewed[0]


@STEPS.timed("launch")
def _launch_inplace(project_dir, config, driver, database, domain_config, session_id, cfg,
                    lease, chosen, waited=()) -> str | None:
    """Claim, cut the task's worktree, launch the CLI into it, wait, merge on green: DN-006 decisions 4 and 5
    with AD-034-R5/R6's finish, under the pass lease held for the whole run.

    FRICTION-002 Part B (AD-034 ADDENDUM 01): every task runs in its own worktree, which turns on the CLI's hard
    isolation: Edit/Write and git aimed at the primary checkout are refused. DISP-001R Part A: the CLI names and
    cuts it (`--worktree` with no name: `.claude/worktrees/<generated>` on `worktree-<generated>`, from main's HEAD
    after the claim's records are committed); the dispatcher reads the path from the session's `init` record,
    links `dispatch.worktree_links` in and records `dispatch_worktree_named`. A session that ends before its first
    model turn is `launch_failed` (`dispatch_worktree.finish_session`). The primary is then
    touched only by the dispatcher's own commits, merges on green and Desktop's governed commits. The name says
    where the session's LEASE is held (in place, by this pass, for the whole run), not where it works; the
    parallel mode's exclusive tasks use it too.

    Returns None for a launch, else what `_unclaimed` says of the claim that was not made. The pass's outcome
    `launched` is written here, once the claim is made (SEL-290) and before the session, which may run for hours
    (SEL-137); `waited` is that record's.

    The finish is the worktree supervisor's (`dispatch_worktree.finish_session`): a session that exited 0 with its
    RESULT committed on its branch, on the requested model, is rebased, checked and fast-forwarded into main and
    then completed by the dispatcher; anything else is blocked and its worktree and branch are kept, with a
    `worktree_kept` record. This pass already holds the pass lease, so the finish takes no second one.
    """
    from contextlib import nullcontext
    from seldon.commands import dispatch_worktree as W
    rel = chosen["source_file"]
    stem = Path(rel).stem
    log_dir = D.config_path(project_dir, cfg["log_dir"])
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"{stem}.log"
    log_rel = D.config_rel(project_dir, log_path)
    held = nullcontext

    # THE CLAIM, and it is the compare-and-set: a transition that fails launches nothing.
    claimed = _claim(project_dir, driver, database, domain_config, session_id, chosen, cfg)
    if not claimed["ok"]:
        return _unclaimed(project_dir, config, session_id, cfg, chosen, claimed)
    _record_outcome(project_dir, cfg, "launched", waited=waited)

    lease.heartbeat(task=chosen["task_id"])
    # QC-002: this holder inspects the session while it waits (`_run`), so a later pass need not.
    from seldon.commands import dispatch_stations as ST
    lease.write({**D.read_lease(lease.path), ST.LEASE_STATIONS_FIELD: ST.LEASE_STATIONS_VERSION,
                 **_release_fields()})
    # AD-035 R2 and R7: the lock is refreshed (cached for the day) BEFORE the run, and this
    # run keeps the spec it starts with to the end.
    refresh_note = models.ensure_fresh("dispatch")
    spec = _session_spec(project_dir, rel)
    # SEL-040 (AD-034-R21): an interrupted task the dispatcher redrove reopens its kept worktree.
    plan = W.resume_for(project_dir, chosen["task_id"], rel)
    hook_limit = _stop_hook_limit(project_dir, cfg, rel)
    _emit_hook_limit(project_dir, session_id, chosen["task_id"], hook_limit)
    # The child's root session id, minted here and handed down through the environment, so a
    # reader can join the session's `cc` events to this launch (decision 2). SEL-246: minted before the
    # prompt, because the context manager's per-launch directory is named by it.
    child_session_id = str(uuid.uuid4())
    from seldon.core import recall as RC
    context = _context_for_launch(project_dir, config, cfg, rel, child_session_id)
    cmd = _launch_cmd(cfg, W.resume_prompt(W.worktree_prompt(rel, project_dir, chosen["task_id"], context=context),
                                           plan), spec,
                      worktree=plan["name"] if plan else True,
                      settings=_session_settings(project_dir, cfg, hook_limit,
                                                 reader_command=RC.reader_argv(context)))
    # DISP-004R (AD-034-R12): the other repositories the Repo line says to push, with their HEADs before the session.
    push_repos = D.cross_repo_launch(project_dir, cfg, (project_dir / rel).read_text(encoding="utf-8",
                                                                                     errors="surrogateescape"))
    # SEL-283 (AD-034-R68): this launch's own temporary folder; the sweep removes it with the launch's worktree.
    scratch = D.make_scratch(stem, child_session_id)
    _emit(project_dir, session_id, D.EVENT_LAUNCHED,
          {"task_id": chosen["task_id"], "source_file": rel,
           "child_session_id": child_session_id,
           "claimed_by": claimed["claimed_by"], "transitions": claimed["transitions"],
           "criteria": chosen["criteria"], "framework_layer": chosen["framework_layer"],
           "network_allowlist": chosen["criteria"]["c5"]["network_allowlist"],
           "log_path": log_rel,
           "command": " ".join(shlex.quote(p) for p in cmd),
           "permission_mode": cfg["permission_mode"], "launched_at": _now(),
           "mode": "worktree", "worktree": None, "branch": None, "worktree_named_by": "cli", "stem": stem,
           # SEL-246: the context manager's call: its command (or `unset`), exit and the source ids it printed.
           "context": RC.context_event_fields(context),
           **({"push_repos": push_repos} if push_repos else {}),
           **W.resume_fields(project_dir, chosen["task_id"], plan), **scratch,
           **_station_fields(project_dir, cfg, chosen),
           **_model_fields(spec, refresh_note),
           **LOADS.launch_fields(cfg),
           **_release_fields(),
           # PRUNE-002 Part B: the instruction context this session receives, for `qc chart`'s toil reading.
           IC.PAYLOAD_KEY: IC.measure(project_dir)})
    # The claim's transitions and `dispatch_launched` are committed and pushed BEFORE the CLI
    # cuts the worktree, so the task's branch starts from a main that already carries its own claim.
    _record_and_push(project_dir, config, cfg)
    base = WT.rev(project_dir, "HEAD")
    # `worktree`, `branch` and `linked` are filled by `name_worktree` at the session's `init` record.
    extra = {"worktree_task": chosen["task_id"], "stem": stem, "source_file": rel, "worktree": None,
             "branch": None, "base": plan["base"] if plan else base, "child_session_id": child_session_id,
             "linked": [], "model_spec": spec, "push_repos": push_repos, "resume": plan, "context": context,
             "scratch": scratch["scratch"]}
    click.echo(f"launching {chosen['task_id'][:8]} {rel} in a worktree the CLI names -> {log_rel}")
    click.echo(f"  order: {chosen.get(D.ORDER_KEY)}")

    # SEL-043 (AD-037-R17): while the session runs, this pass writes nothing to its primary checkout, so the lease says
    # so; another project's station (a) then holds its tasks only when this task writes, by path, a repository they
    # read (`writes`: the Repo line's other repositories, DISP-004R).
    D.mark_phase(lease.path, D.PHASE_SESSION, task=chosen["task_id"], writes=[x["repo"] for x in push_repos])
    started = time.monotonic()
    offset = _log_offset(log_path)
    # SEL-054 (AD-038-R43): the session's board identity, minted by this process, in the session's environment only.
    hive_env = _hive_env(project_dir, config, cfg, session_id, chosen["task_id"], chosen.get("name"),
                         child_session_id)
    inspector = _pushing(ST.holder_inspector(project_dir, cfg, chosen["task_id"]), project_dir, cfg)
    from seldon.commands import dispatch_lane as LANE
    if LANE.lane_of(cfg):
        # SEL-054 (AD-038-R40): this holder is the only pass awake while its session runs; each tick it looks for a
        # lane task to launch beside it.
        inspector = LANE.beside(inspector, project_dir, config, driver, database, domain_config, session_id, cfg,
                                lease, chosen["task_id"])
    # SEL-237 (AD-038 ADDENDUM 28): when this pass claimed the usage-limit hold's trial, this launch is it; each tick
    # reads whether a model has served it, and a served trial retires the record within one poll.
    _bind_usage_limit_trial(project_dir, chosen["task_id"], child_session_id)
    inspector = _trial_watch(inspector, project_dir, session_id, chosen["task_id"], child_session_id, log_path,
                             offset)
    # The CLI is started in the PRIMARY checkout: `--worktree <stem>` resolves `.claude/worktrees/<stem>` against
    # the repository it starts in, and enters it.
    code = _run(cmd, project_dir, log_path, child_session_id,
                network_allowlist=chosen["criteria"]["c5"]["network_allowlist"],
                extra_env={**_worktree_env(project_dir, spec, cfg), **hive_env, **_scratch_env(extra)},
                inspector=inspector,
                inspect_every_s=cfg["poll_interval_s"],
                on_reap=lambda reap, pid, sig: ST.record_reap(project_dir, chosen["task_id"], reap, pid, sig),
                on_init=lambda init: W.name_worktree(project_dir, session_id, extra, init, cfg["worktree_links"]),
                # REVIEW-016 F-04: which process the session is, for the pass that finds this holder gone.
                on_spawn=lambda proc: W.record_inplace_session(project_dir, cfg, child_session_id, proc.pid),
                # SEL-204 (AD-037-R36): the launch's reading, after its session exits and before the merge round.
                on_exit=lambda: W.SUPERVISOR_EXIT_INSPECTOR(project_dir, cfg, chosen["task_id"]),
                # SEL-254: the `.env` names this project passes to its sessions on purpose; the rest are withheld.
                env_keep=cfg.get(D.SESSION_ENV_KEEP_KEY, ()), env_withhold=cfg.get(D.SESSION_ENV_WITHHOLD_KEY))
    W.drop_inplace_session(project_dir, cfg)   # `_run` waited for it: its pid is the kernel's to reuse
    wall = round(time.monotonic() - started, 3)
    W.finish_session(project_dir, config, driver, database, domain_config, session_id, cfg,
                     chosen["task_id"], extra, code, wall, log_path, offset, spec,
                     name=chosen.get("name") or stem, lease_cm=held)


def _worktree_env(project_dir: Path, spec: dict, cfg: dict) -> dict:
    """What a worktree session's environment adds: the model lock's ids (AD-035 R3), where the primary checkout
    is (AD-034-R8) and, when the project declares one, its interpreter's `bin` first on `PATH` with `VIRTUAL_ENV`
    (AD-037-R15), so a bare `pytest` or `python` the session types is the project's and not the launchd job's; and the
    default time limit of its shell calls, when the project declares one (SEL-353). No Stop-hook block cap: LOOP-001
    (AD-034 ADDENDUM 04) withdrew FRICTION-002's, so the gate's no-progress rule lets a stuck session go and the CLI's
    own default cap is only the backstop."""
    env = {**spec["env"], WT.PRIMARY_CHECKOUT_ENV: str(project_dir)}
    interpreter = QS.load_stations_config(cfg)["interpreter"]
    if interpreter:
        env.update(QS.interpreter_env(interpreter, dict(os.environ)))
    # SEL-353: laid over whatever the operator's environment says, and only when the project declares it.
    if limit := cfg.get(D.SESSION_SHELL_TIMEOUT_KEY):
        env[D.SHELL_TIMEOUT_ENV] = str(limit * 1000)
    return env


def _scratch_env(extra: dict) -> dict:
    """SEL-283 (AD-034-R68): `TMPDIR` for a launch that has a folder of its own; nothing for one that has none (it could
    not be made, or an older pass launched it), whose session inherits the dispatcher's."""
    return {"TMPDIR": extra["scratch"]} if extra.get("scratch") else {}


def _classifier_reading(project_dir: Path, child_session_id: str, log_path: Path, offset: int) -> dict:
    """FRICTION-002 Part D: how many actions the auto-mode classifier blocked in this launch (its
    `classifier_block` records), the last block's reason, and whether the CLI's breaker ended the session.

    SEL-165 (filing dc4c5ad8): the breaker is read line by line from `offset`, and only from the CLI's own records
    (`stations.breaker_in_cli_record`; `breaker_from` names which). It was the text anywhere in the log, so a session
    that read `stations.py` and was then cut off by the network (SEL-110) was recorded `classifier_breaker`."""
    from seldon.core.events import read_events
    blocks = [e for e in read_events(project_dir)
              if e.get("event_type") == QS.EVENT_CLASSIFIER_BLOCK
              and (e.get("payload") or {}).get("child_session_id") == child_session_id]
    found = None
    if log_path.is_file():
        with log_path.open("r", encoding="utf-8", errors="replace") as fh:
            fh.seek(offset)
            found = QS.breaker_in_cli_record(line.rstrip("\n") for line in fh)
    reasons = [(b.get("payload") or {}).get("reason") for b in blocks]
    return {"blocks": len(blocks), "reasons": reasons,
            "last_reason": reasons[-1] if reasons else None,
            "breaker": found is not None, "breaker_from": found}


def _gate_reading(project_dir: Path, task_id: str, child_session_id: str, evidential=None,
                  cwd: Path | None = None, env_names: tuple | None = None) -> dict:
    """FRICTION-002 Part C at the finish: did the session's Stop gate pass when it ended?

    `passed` is True when the last `stop_gate` record of this launch says `pass`, or when the session declared no
    Part and no gate record exists (nothing to gate). It is False when the last verdict is `no_progress` (two
    consecutive refused rounds with the same check output, LOOP-001), `block` (the CLI's own block cap ended the
    session over the hook, observed at 9 consecutive refusals on CLI 2.1.302; now only the backstop) or `ceiling`, and
    when the session declared a Part but no gate ran (a hook that never ran is not a pass)."""
    from seldon.commands import dispatch_worktree as W
    from seldon.core.events import read_events
    gates, declared, last_id = [], False, None
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if e.get("event_type") == QS.EVENT_STOP_GATE and p.get("child_session_id") == child_session_id:
            gates.append(p)
            last_id = e.get("event_id")
        elif e.get("event_type") == QS.EVENT_PART_COMPLETE and p.get("task_id") == task_id:
            declared = True
    if gates:
        last = gates[-1]
        # SEL-042 (AD-034-R26): how many checks the last gate ran. A pass that ran none verified nothing, and the
        # merge does not count it as evidence (`dispatch_worktree.gate_evidence`). SEL-062 (F-08): nor does one whose
        # only check is that the task's own RESULT exists, which the finish already requires.
        checks = [c for p in (last.get("parts") or []) if isinstance(p, dict) for c in (p.get("checks") or [])]
        checks_run = len(checks)
        # SEL-076 (REVIEW-004 F-01): `evidential` is the project's `dispatch.evidence_commands` (None: the default),
        # the allow-list a check's executed argv must begin with. SEL-072 (REVIEW-003 F-02): only a check that ran and
        # passed counts. An `unrunnable` check never blocks the Stop gate (`stations.stop_gate`), so a gate whose only
        # check never ran passes, and it proved nothing.
        # SEL-107 (REVIEW-009 F-03): `cwd` is the tree the checks ran in, where a `dotenv run` check's file is read;
        # None leaves every dotenv check no evidence. SEL-128 (REVIEW-011 F-04): `env_names` is the project's
        # `dispatch.evidence_env_names` (None: the default), the variables a launcher may set and the check count.
        counted = sum(1 for c in checks if (c or {}).get("outcome") == "pass"
                      and W.evidential_check(str((c or {}).get("command") or ""), evidential, cwd=cwd,
                                             env_names=env_names))
        # SEL-072 (REVIEW-003 F-15): `event_id` names the `stop_gate` event read, so a merge on this gate's evidence
        # records which gate (`completion_gate`, kind `stop_gate`).
        return {"passed": last["verdict"] == "pass", "verdict": last["verdict"], "runs": len(gates),
                "event_id": last_id, "checks_run": checks_run, "checks_evidential": counted,
                "why": None if last["verdict"] == "pass" else f"{last['verdict']}: {', '.join(last['failed'])}"}
    if declared:
        return {"passed": False, "verdict": None, "runs": 0, "why": "Parts declared and no stop gate ran"}
    return {"passed": True, "verdict": None, "runs": 0, "why": None}


def _unrunnable_reading(project_dir: Path, child_session_id: str | None) -> dict:
    """SEL-167 (filing 61723744): what the launch's last `stop_gate` record could not run, read at the finish.

    `checks_unrunnable` is `[{part, command, exit, reason}]`, one row per check recorded `unrunnable`; `reason` is the
    row's own (`check_unrunnable_missing_file`, ...) or else the last line of its output. `parts_with_no_check_run`
    names each Part of that gate none of whose checks ran (no `pass` and no `fail`), the case the filing says matters
    most. `parts_declared_no_check_run` is the subset of those that declared at least one check (SEL-224): a Part
    with no check at all (a return's Part A, whose evidence is the gate under AD-034-R26) is named in
    `parts_with_no_check_run` on the finish, as SEL-167 recorded it, and is not in this subset. All are empty when the
    launch ran no gate. An unrunnable check never blocks the Stop gate
    (`stations.stop_gate`) and is not merge evidence (SEL-072, `_gate_reading`); this reading changes neither the
    verdict nor the merge (ruling, `docs/evidence/filing_rulings_2026_12_05/rulings.md` filing 8). It is the signal
    `stations.py`'s rule for an unrunnable check promises, made reachable after the session has exited."""
    from seldon.core.events import read_events
    last, last_id = None, None
    if child_session_id:
        for e in read_events(project_dir):
            p = e.get("payload") or {}
            if e.get("event_type") == QS.EVENT_STOP_GATE and p.get("child_session_id") == child_session_id:
                last, last_id = p, e.get("event_id")
    rows, idle, declared_idle = [], [], []
    for part in ((last or {}).get("parts") or []):
        if not isinstance(part, dict):
            continue
        checks = [c for c in (part.get("checks") or []) if isinstance(c, dict)]
        for c in checks:
            if c.get("outcome") == "unrunnable":
                tail = [ln for ln in str(c.get("tail") or "").splitlines() if ln.strip()]
                rows.append({"part": part.get("part"), "command": c.get("command"), "exit": c.get("exit"),
                             "reason": c.get("reason") or (tail[-1].strip()[:300] if tail else None)})
        if not any(c.get("outcome") in ("pass", "fail") for c in checks):
            idle.append(part.get("part"))
            if checks:
                declared_idle.append(part.get("part"))
    return {"stop_gate_event_id": last_id, "checks_unrunnable": rows, "parts_with_no_check_run": idle,
            "parts_declared_no_check_run": declared_idle}


def _announce_unrunnable(project_dir: Path, session_id, finish: dict, reading: dict) -> None:
    """SEL-167: open one `check_unrunnable` huddle for a launch whose last Stop gate could not run a check, or ran no
    check of some Part that declared checks (SEL-224), through the same payload and event the milestone station's huddle uses
    (`stations.huddle_payload`). Once per launch: a later finish of the same launch (a merge after a block) finds the
    huddle keyed by its `stop_gate_event_id` and opens none. The session has exited, so this is the first reader of
    the record that is not a count made days later (filing 61723744, item 2)."""
    from seldon.core.events import read_events
    rows, idle = reading["checks_unrunnable"], reading["parts_with_no_check_run"]
    gate_id = reading["stop_gate_event_id"]
    # SEL-224: only a declared check that did not run opens the huddle. A Part that declared none had nothing to run;
    # four of the five huddles that started SEL-213's hold on 2026-12-10 were that and no failure
    # (docs/evidence/part_checks_read/observed.md). Its name stays on the finish (`parts_with_no_check_run`).
    if not (rows or reading.get("parts_declared_no_check_run")) or gate_id is None:
        return
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if (e.get("event_type") == QS.EVENT_HUDDLE and p.get("opened_by") == "check_unrunnable"
                and p.get("stop_gate_event_id") == gate_id):
            return
    text = (f"{len(rows)} check(s) could not run in the last Stop gate of launch "
            f"{str(finish.get('child_session_id'))[:8]}, which does not fail the gate: "
            + "; ".join(f"Part {r['part']}: `{r['command']}` exit {r['exit']}"
                        + (f" ({r['reason']})" if r.get("reason") else "") for r in rows[:10])
            + (f" (+{len(rows) - 10} more)" if len(rows) > 10 else "")
            + (f"; no check of Part {', '.join(str(x) for x in idle)} ran" if idle else ""))
    payload = QS.huddle_payload(finish.get("task_id"), text, "check_unrunnable",
                                child_session_id=finish.get("child_session_id"), stop_gate_event_id=gate_id,
                                checks_unrunnable=rows, parts_with_no_check_run=idle)
    append_event(project_dir, make_event(event_type=QS.EVENT_HUDDLE, actor=ACTOR, authority="accepted",
                                         payload=payload, session_id=session_id))
    click.echo(f"huddle: {str(finish.get('task_id'))[:8]} {text}", err=True)


def _classifier_stop(project_dir: Path, session_id, task_id: str, reading: dict) -> None:
    """FRICTION-002 Part D: the CLI's breaker (3 consecutive or 20 total blocks) aborted a headless session. That is a
    `line` stop with the classifier's reason, answered by a redrive from the operator or Desktop (AD-038-R2), never
    by the dispatcher's automatic redrive."""
    _emit(project_dir, session_id, QS.EVENT_SESSION_STOP,
          {"task_id": task_id, "station": "classifier", "kind": "line", "reason": "classifier_breaker",
           "classifier_reason": reading["last_reason"], "blocks": reading["blocks"], "by": "dispatcher"})


#: How many dirty paths a refusal line and a stuck alarm name. Ten is ADDENDUM_01's own
#: number ("the dirty paths (`git status --short`, first ten)"); `tree_state` already caps its
#: list at twenty and reports the true count beside it, so nothing is hidden by either.
STUCK_DIRTY_PATHS_SHOWN = 10


def _refusal_lines(rows: list, tree: dict) -> list:
    """One line per refused candidate and per non-candidate (SEL-011 Part B), with the evidence an
    operator acts on (indented detail lines after it). The text `_echo_refusals` prints and `seldon go` shows from the last pass
    (DESK-001 Part B step 5), so the log and the orientation read the same."""
    out = []
    for r in rows:
        if not r.get("candidate"):
            # SEL-011 Part B (Issue 9965fbed): a non-candidate gets its line too. A pass that printed only
            # "0 candidates" left squiddy SQ-088 and SQ-091 `proposed` for two days with no reason anywhere.
            out.append(f"  {(r.get('task_id') or '?')[:8]} not_a_candidate: {r.get('not_a_candidate_reason')}  "
                       f"{r.get('source_file') or ''}")
            if r.get("not_a_candidate_message"):
                out.append(f"      {r['not_a_candidate_message']}")
            continue
        reason = D.first_refusal_reason(r)
        if reason:
            out.append(f"  {(r['task_id'] or '?')[:8]} {reason}: "
                       f"{','.join(r['failed'])}  {r['source_file']}")
            if reason == "spend_unreadable":
                out.append(f"      {r['criteria']['c4'].get('message', '')}")
            if reason == "network_undeclared":
                out.append(f"      {r['criteria']['c5'].get('message', '')}")
            if reason == "predecessor_unfinished":
                # SEL-241 (DN-006 ADDENDUM 09): each predecessor waited on, by short id, code and state.
                for p in r.get("predecessors_unfinished") or []:
                    code = f" {p['code']}" if p.get("code") else ""
                    out.append(f"      waits on {(p.get('id') or '?')[:8]}{code} ({p.get('state')})")
            if reason == "release_lacks_change":
                # SEL-334 (AD-037-R37 as amended): what the hold waits for, or, when that has passed, c20's message.
                c20 = r["criteria"][CRITERION_RELEASE]
                out.extend(f"      waits for {w}" for w in c20.get("waits_for") or [])
                if not c20.get("waits_for"):
                    out.append(f"      {c20.get('message', '')}")
                if c20.get("wait_unread"):
                    out.append(f"      whether it still waits could not be read: {c20['wait_unread']}")
            if reason == "concurrency_undeclared":
                out.append(f"      {r['criteria']['c10'].get('message', '')}")
            if reason == "worktree_unavailable":
                out.append(f"      {json.dumps(r['criteria']['c11'])}")
            if reason == "dirty_tree":
                # ADDENDUM_01 decision 6b: name the DIRT, not only the task. The task file
                # is not why c7 failed and printing only it sent seven hours of log lines
                # pointing at the wrong file.
                out.append(f"      dirty: {', '.join(_dirty_paths(tree))}")
                # AD-038-R1: each path the reconciler could not or may not commit, with its reason.
                for u in (tree.get("unreconciled") or [])[:STUCK_DIRTY_PATHS_SHOWN]:
                    out.append(f"      unreconciled: {u['path']}: {u['why']}")
            if reason == "union_attribute_missing":
                # AD-034 ADDENDUM 05: name the files and the command that declares them.
                u = r["criteria"]["c16"]
                if u.get("read_error"):
                    out.append(f"      append-only logs unreadable: {u['read_error']}")
                else:
                    out.append(f"      not merge=union: {', '.join(u['missing'])} "
                               f"(run `seldon hooks install`)")
            if reason == "wrong_branch":
                out.append(f"      branch: {tree.get('branch') or '(none)'}, configured "
                           f"{r['criteria']['c7'].get('configured_branch')}")
            if reason == "tree_unreadable":
                out.append(f"      git: {tree.get('read_error')}")
            if reason == "disk_short":
                # SQ-010 ADDENDUM 02 D3.4: the need, the free space and where, so the operator knows what to free
                d = r["criteria"]["c12"]
                out.append(f"      disk: need {d['need_bytes']:,} bytes ({d['factor']} x the {d['launch']} "
                           f"launch's {d['footprint_bytes']:,}-byte tree at {d['ref']}), free "
                           f"{d['free_bytes']:,} bytes at {d['path']} ({d['probe']})")
            if reason == "disk_unmeasured":
                out.append(f"      disk: the launch's footprint could not be measured: "
                           f"{r['criteria']['c12'].get('read_error')}")
            if reason in ("ooda_pending", "ooda_blocked"):
                # AD-038-R17: which predecessor's OODA is due (the knowledge source runs on it) or blocked (its
                # question, and the line that answers it).
                for w in r["criteria"]["c18"]["predecessors"]:
                    if w["released_by"]:
                        continue
                    who = f"{(w['predecessor'] or '?')[:8]} {w['name'] or ''}"
                    if w.get("held") == "blocked":
                        out.append(f"      OODA on {who} blocked: {w.get('question')} (answer in "
                                   f"{w.get('answering_note')}); then `seldon dispatch ooda record "
                                   f"{(w['predecessor'] or '?')[:8]}`")
                    else:
                        out.append(f"      OODA on {who} due: the knowledge source runs it at a pass "
                                   f"(dispatch.ooda.max_per_pass per pass, oldest completion first)")
    return out


def _held_behind_predecessor_lines(rows: list, tree: dict) -> list:
    """`_refusal_lines` for the candidates that only wait: refused `predecessor_unfinished`, or held for a seldon release
    that is still on its way (SEL-334), each with what it waits on.

    SEL-258 (factory filing 6321c318, DIAG-028): a pass that launched nothing because every eligible task's premise
    waited printed only the `premise_waiting` lines, so factory FAC-433 and FAC-434, held behind a dated wait, went
    unnamed in the log for seven hours while the pass record listed them."""
    held = [r for r in rows if r.get("candidate")
            and (D.first_refusal_reason(r) == "predecessor_unfinished" or _waits_for_release(r))]
    return _refusal_lines(held, tree)


def _echo_held_behind_predecessor(rows: list, tree: dict) -> None:
    """Print `_held_behind_predecessor_lines`: the serial and the parallel pass's early `nothing launched` returns."""
    for line in _held_behind_predecessor_lines(rows, tree):
        click.echo(line)


def _echo_refusals(rows: list, tree: dict) -> None:
    """One line per refused candidate. Shared by the serial pass and the parallel one (SEL-004),
    so both logs read the same."""
    for line in _refusal_lines(rows, tree):
        click.echo(line)


def _record_last_pass(project_dir, cfg, rows, tree, claim, dry_run) -> None:
    """Write what this pass refused, for `seldon go`'s Dispatcher section (DESK-001 Part B step 5).

    A file, not an event: the refusals are standing conditions, and DN-006 decision 7 forbids
    logging them per pass. A file overwritten each pass is the dead man's switch's display, not a
    record. Nothing on a dry run, which observes on another's behalf.

    SEL-343: written before the pass plans, so the last plan's waits (`_record_waits`) are carried over."""
    if dry_run:
        return
    before = _last_pass_body(project_dir, cfg)
    refused = []
    for r in rows:
        reason = D.first_refusal_reason(r) if r.get("candidate") else None
        if reason:
            refused.append({"task_id": r.get("task_id"), "criterion": reason,
                            "failed": r.get("failed"), "source_file": r.get("source_file")})
    D.write_last_pass(project_dir, cfg, {
        "at": _now(), "open": len(rows),
        "candidates": sum(1 for r in rows if r.get("candidate")),
        "claim_in_flight": claim is not None, "refused": refused,
        "dirty_paths": _dirty_paths(tree) if tree.get("dirty") else [],
        "lines": _refusal_lines(rows, tree),
        **{k: before[k] for k in ("deferred", "deferred_at") if k in before}})


def _last_pass_body(project_dir, cfg) -> dict:
    """The last-pass record to rewrite, `{}` when there is none. It is a display overwritten each pass, so an unreadable
    one is replaced, and said."""
    try:
        return D.read_last_pass(project_dir, cfg) or {}
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        click.echo(f"last-pass record unreadable ({type(exc).__name__}: {exc}); rewritten with this pass's outcome",
                   err=True)
        return {}


@STEPS.timed()
def _record_waits(project_dir, cfg, waits: list, dry_run: bool = False) -> None:
    """SEL-343 (DN-006 ADDENDUM 10): write which ready tasks this pass's plan left waiting, and on what, into the
    last-pass record: `deferred`, a list of `{task_id, source_file, reason, with, overlap, since}` (`D.wait_entry`,
    `D.waits_since`), and `deferred_at`, when the plan was made.

    Called once per plan, when the plan is final and before any launch, because an in-place launch holds this pass for
    its session's hours and this record is what is read meanwhile. A pass that ends before that (stopped, lease held,
    refused as a whole) leaves the last plan's list with its own `deferred_at`. A standing condition, so a field of a
    file overwritten each pass and never an event (DN-006 decision 7). Nothing on a dry run."""
    if dry_run:
        return
    body, now = _last_pass_body(project_dir, cfg), _now()
    body.update({"deferred": D.waits_since(waits, body.get("deferred"), now), "deferred_at": now})
    D.write_last_pass(project_dir, cfg, body)


def _echo_waits(waits: list) -> None:
    for w in waits:
        click.echo(D.wait_line(w))


def _serial_waits(rows: list, chosen: dict, refused: set) -> list:
    """The serial pass's waits once it has chosen what to launch: c6's, and each other eligible task, which waits for
    the one slot (`max_parallel`, the parallel plan's word for it). A task refused on its premises is in
    `premise_waits` or has its Issue; an eligible lane task takes no build's slot, and the holder launches it."""
    behind = [D.wait_entry(r, "max_parallel", [chosen["task_id"]]) for r in rows
              if r["eligible"] and not r.get("lane") and r["task_id"] not in refused | {chosen["task_id"]}]
    return D.concurrency_waits(rows) + behind


#: SEL-137 (factory filings 0cb59fb7 question 3, de4c18d2 item 4): what a pass did, as one closed field of the
#: last-pass record, so a reader needs none of the nine line forms DIAG-004 counted. `launched`: the pass reached a
#: launch; `nothing_eligible`: no task was eligible; `nothing_launched`: eligible tasks all waited on the plan
#: (overlap, exclusivity, slots), or every claim the pass made was refused (SEL-290); `premise_waiting` /
#: `premise_false`: every task the pass reviewed was refused on its premises (`premise_false` when at least one was
#: false, so an Issue names it); `stopped`: the STOP file, or a merge of seldon's own code ended the pass (AD-037-R29);
#: `disabled`: `dispatch.enabled` is false; `lease_held`: another pass holds the lease; `refused`: a condition on every
#: launch refused the pass (`outcome_detail` names it). Structured logging's practice: one event with a closed
#: `outcome` field, not free-form lines.
PASS_OUTCOMES = ("launched", "nothing_eligible", "nothing_launched", "premise_waiting", "premise_false",
                 "stopped", "disabled", "lease_held", "refused")
#: SEL-137: `outcome_detail` of a pass `refused` by SEL-054's conditions on any launch (the project's own premises or
#: its planted controls, AD-038-R42, R45); the pass's `refused:` line names which.
LAUNCH_GATES_DETAIL = "launch_gates"


@STEPS.timed()
def _record_outcome(project_dir, cfg, outcome: str, *, waited=(), detail: str | None = None,
                    dry_run: bool = False, unless_recorded_since: str | None = None,
                    usage_limit: dict | None = None) -> None:
    """SEL-137: write this pass's `outcome` (one of `PASS_OUTCOMES`), `outcome_at`, `outcome_detail` and
    `premise_waits` into the last-pass record, after the review (a launch's is written before the launch, which may
    run a session for hours). Every field `_record_last_pass` wrote is kept. A pass that ended before it evaluated the
    queue (stopped, disabled, lease held, refused before the evaluation) keeps the newest evaluation's fields, `at`
    included, so `outcome_at` is when this pass ended and `at` when the queue was last evaluated.

    `premise_waits` is `{task_id: payload}` for the tasks whose premise waited this pass, each payload as
    `seldon dispatch status --json` shows it (`premise_waits`: the waiting premises, each `until` date, `since`).
    Nothing on a dry run, which observes on another's behalf. `unless_recorded_since` (the pass's start): an ending
    that may come after this pass already recorded its outcome (an in-place session's merge of seldon's own code, the
    graph lost mid-session) leaves that outcome standing."""
    if outcome not in PASS_OUTCOMES:
        raise ValueError(f"pass outcome {outcome!r} is not one of {PASS_OUTCOMES}")
    if dry_run:
        return
    from seldon.core.events import fold
    body = _last_pass_body(project_dir, cfg)
    if unless_recorded_since is not None:
        from seldon.core.timestamps import parse_ts
        prior, since = parse_ts(body.get("outcome_at")), parse_ts(unless_recorded_since)
        if prior is not None and since is not None and prior >= since:
            return
    ids = list(dict.fromkeys(waited))
    known = fold(project_dir, premise_waits) if ids else {}
    body.update({"outcome": outcome, "outcome_at": _now(), "outcome_detail": detail,
                 "premise_waits": {t: known.get(t) or {} for t in ids}})
    # SEL-155: the refused usage limit a held pass names (its type and reset time); gone from any other outcome.
    body.pop("usage_limit", None)
    if usage_limit is not None:
        body["usage_limit"] = usage_limit
    D.write_last_pass(project_dir, cfg, body)


def _premise_outcome(refusals: list) -> str:
    """SEL-137: a pass that reviewed premises and launched nothing: `premise_false` when any reviewed task's premise
    was false (its Issue holds it), else `premise_waiting`."""
    false = any(kind == QS.REFUSED_PREMISE_FALSE for _row, kind in refusals)
    return QS.REFUSED_PREMISE_FALSE if false else QS.REFUSED_PREMISE_WAITING


def _waited(refusals: list) -> list:
    """The task ids `review_launches` refused as `premise_waiting` this pass, in review order."""
    return [row["task_id"] for row, kind in refusals if kind == QS.REFUSED_PREMISE_WAITING]


def _dirty_paths(tree: dict) -> list:
    paths = list(tree.get("dirty_paths") or [])[:STUCK_DIRTY_PATHS_SHOWN]
    extra = tree.get("dirty_count", len(paths)) - len(paths)
    return paths + ([f"(+{extra} more)"] if extra > 0 else [])


def _stuck(project_dir, session_id, cfg, rows, tree, claim, dry_run) -> list:
    """ADDENDUM_01 decision 6b: a candidate refused on the same criterion for N consecutive
    passes raises the notifier ONCE, writes one `dispatch_stuck`, and re-arms when the
    criterion changes or clears.

    **Why this is not the per-pass refusal logging decision 7 forbids.** Decision 7's argument
    is that a standing condition re-logged every five minutes buries the assertions in the
    log — and it is right. This writes one event per STREAK, not one per pass: 84 passes over
    seven hours produce exactly one `dispatch_stuck`, and a 85th produces none. The thing
    decision 7 removed was a record of silence; this is a record of a queue that has stopped,
    which is the opposite fact.

    Writes nothing on a dry run, and nothing while a claim is in flight — a session working in
    the checkout makes the tree dirty by design, and alarming on that would train the operator
    to ignore the alarm, which is the only way a staleness alarm can fail.
    """
    if dry_run or claim is not None:
        return []
    if tree.get("read_error"):
        # A pass that could not read the tree has not observed the queue, so it neither
        # advances a streak nor clears one: the streak file is not read or written
        # (ai-readiness-kg/cc_tasks/2026-10-09_main_green_dispatch_stuck_without_a_path.md
        # decision 3). The line is the trace; the next pass that can read decides.
        click.echo(f"stuck: not counted; the tree could not be read ({tree['read_error']})")
        return []
    refusals = _stuck_refusals(rows, _live_trees_of(project_dir, cfg))
    previous = D.read_stuck_state(project_dir, cfg)
    state, alarms = D.advance_stuck(
        previous, {k: {"criterion": v["criterion"]} for k, v in refusals.items()},
        lambda criterion: D.stuck_threshold(cfg, criterion), _now())
    # SEL-058: the standing streaks (`dispatcher:<reason>`) are counted and cleared by their own conditions, after
    # this runs; rewriting the file from task refusals alone restarted them every pass, so none above 1 ever rang.
    state = {**{k: v for k, v in previous.items() if str(k).startswith(D.STANDING_KEY_PREFIX)}, **state}
    D.write_stuck_state(project_dir, cfg, state)
    for task_id in alarms:
        row = refusals[task_id]["row"]
        entry = state[task_id]
        dirty = _dirty_paths(tree)
        payload = {"task_id": task_id, "name": row.get("name"),
                   "source_file": row.get("source_file"),
                   "criterion": entry["criterion"], "failed": row.get("failed"),
                   "passes": entry["passes"],
                   "threshold": D.stuck_threshold(cfg, entry["criterion"]),
                   "first_seen": entry["first_seen"], "dirty_paths": dirty,
                   "dirty_count": tree.get("dirty_count"),
                   # SEL-066 (b4951088 item 2): why each path was left, so a reader of the record (factory's
                   # lessons recount) need not guess whether the reconciler admits it.
                   "unreconciled": list(tree.get("unreconciled") or [])[:STUCK_DIRTY_PATHS_SHOWN],
                   "branch": tree.get("branch"), "configured_branch": cfg["branch"],
                   "poll_interval_s": cfg.get("poll_interval_s")}
        c4 = (row.get("criteria") or {}).get("c4") or {}
        if entry["criterion"] == "above_band":
            # SEL-140 (filing b33fcbdd item 3): what c4 held, so the alarm says by how much without a second read.
            payload.update(declared_tokens=c4.get("declared_tokens"), standing_band=c4.get("standing_band"),
                           band_ref=c4.get("band_ref"))
        c20 = (row.get("criteria") or {}).get(CRITERION_RELEASE) or {}
        if entry["criterion"] == "release_lacks_change":
            # SEL-334: what c20 read. No other record keeps it once the next pass has run.
            payload.update(needs=c20.get("needs"), release=c20.get("release"), message=c20.get("message"))
        _emit(project_dir, session_id, D.EVENT_STUCK, payload)
        if entry["criterion"] == "wrong_branch":
            evidence = f"branch: {tree.get('branch') or '(none)'}, configured {cfg['branch']}"
        elif entry["criterion"] == "above_band" and c4.get("declared_tokens") is not None:
            evidence = D.above_band_message(c4["declared_tokens"], c4["standing_band"], c4["band_ref"])
        elif entry["criterion"] == "release_lacks_change":
            evidence = c20.get("message") or "c20 gave no message"
        elif entry["criterion"] == D.SOURCE_FILE_MISSING:
            evidence = (f"{row.get('source_file')} is not on {cfg['branch']}; when a kept branch holds it, `seldon "
                        f"dispatch reconcile-kept <the kept task>` brings it, else commit it or withdraw the task")
        elif not row.get("candidate"):
            evidence = f"{row.get('source_file')}: {row.get('not_a_candidate_message') or 'no message'}"
        else:
            evidence = f"dirty: {', '.join(dirty) or '(none)'}"
        click.echo(f"STUCK: {str(task_id)[:8]} refused as {entry['criterion']} for "
                   f"{entry['passes']} consecutive passes since {entry['first_seen']}; "
                   f"{evidence}", err=True)
        _run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": str(task_id),
            "SELDON_NOTIFY_TASK_NAME": str(row.get("name") or row.get("source_file") or "?"),
            "SELDON_NOTIFY_OK": "false",
            "SELDON_NOTIFY_OUTCOME": "stuck",
            "SELDON_NOTIFY_CRITERION": entry["criterion"],
            "SELDON_NOTIFY_PASSES": str(entry["passes"]),
            "SELDON_NOTIFY_DIRTY_PATHS": ", ".join(dirty),
            # DESK-001 Part B step 6: the body names the evidence, so the banner alone says what
            # to commit. `notify` templates that predate it keep working on the other variables.
            "SELDON_NOTIFY_MESSAGE": (f"stuck: {entry['criterion']} for {entry['passes']} pass(es); "
                                      f"{evidence}"),
            "SELDON_NOTIFY_RESULT_PATH": "",
            "SELDON_NOTIFY_LOG_PATH": "",
            "SELDON_NOTIFY_WALL_SECONDS": "0",
        }, task_id=task_id, label="stuck")
    return alarms


def _blocked_tasks(project_dir, driver, database) -> dict:
    """`{task_id: {"blocked_at", "reason", "name", "source_file"}}` for every `blocked` ResearchTask (SEL-052).

    `blocked_at` is the timestamp of the task's last move into `blocked` in the event store (the record), and None
    when the store has none (a block written before the store existed); `advance_held` then ages it from the pass
    that first saw it."""
    from seldon.core.events import read_events
    q = ("MATCH (t:ResearchTask {state: 'blocked'}) "
         "RETURN t.artifact_id AS id, t.name AS name, t.source_file AS source_file, t.block_reason AS reason")
    with driver.session(database=database) as s:
        rows = {r["id"]: dict(r) for r in s.run(q)}
    if not rows:
        return {}
    at = {}
    for ev in read_events(project_dir):
        p = ev.get("payload") or {}
        if ev.get("event_type") == "artifact_state_changed" and p.get("to_state") == "blocked" \
                and p.get("artifact_id") in rows:
            at[p["artifact_id"]] = ev.get("timestamp")
    return {tid: {"blocked_at": at.get(tid), "reason": r.get("reason"), "name": r.get("name"),
                  "source_file": r.get("source_file")} for tid, r in rows.items()}


def _held(project_dir, session_id, cfg, driver, database, dry_run) -> list:
    """SEL-052: a task blocked on something only a person can do rings `notify` with its reason, its age and what
    clears it, once it has waited `held_alarm_after_s`, and again every `held_repeat_s` while it waits.

    Read after `_auto_redrive`, so the dispatcher's own defects (AD-038-R2) are already back on the queue and what is
    still blocked is waiting on a person. Independent of the tree and of a claim in flight: a block does not stop
    waiting because another task is running. One `dispatch_held` per ring, never one per pass (DN-006 decision 7).
    Nothing on a dry run. A failure to read the graph is printed and the pass goes on: this is an alarm, not a gate.

    A coordination-lane task's rings are the coordinator's (AD-038-R52), save the one ring that escalates to the
    operator (`held_coordinator_escalate_ring`, AD-038 ADDENDUM 23, SEL-083).
    """
    if dry_run:
        return []
    try:
        blocked = _blocked_tasks(project_dir, driver, database)
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"held: not read; the blocked tasks could not be listed ({exc})", err=True)
        return []
    now = _utcnow()
    after_s = cfg.get("held_alarm_after_s", D.HELD_ALARM_AFTER_S_DEFAULT)
    repeat_s = cfg.get("held_repeat_s", D.HELD_REPEAT_S_DEFAULT)
    state, rings = D.advance_held(D.read_held_state(project_dir, cfg), blocked, now, after_s, repeat_s)
    D.write_held_state(project_dir, cfg, state)
    from seldon.core import lane as LN
    lane = cfg.get(LN.LANE_KEY)
    landed = _landed_by(driver, database, [t for t, _ in rings])
    # SEL-232 Part B (AD-034-R67): the merge's own reason, from the finish that set each block; the stored block reason
    # carries the outcome and not this, so an `ungated` hold could not be told from a conflict.
    from seldon.core.events import read_events
    merge_reasons = D.finish_merge_reasons(read_events(project_dir), [t for t, _ in rings]) if rings else {}
    for task_id, age in rings:
        row, entry = blocked[task_id], state[task_id]
        remedy = D.held_remedy(task_id, row.get("reason"), row.get("source_file"),
                               merge_reason=merge_reasons.get(task_id),
                               evidence_commands=cfg.get(D.EVIDENCE_COMMANDS_KEY))
        # SEL-142 Part B (factory filing 4584424b item 3): a blocked task that a registered open task lands (a `lands`
        # edge) waits on that task, which launches first (AD-034 ADDENDUM 30), not on a person. Its ring names the
        # replay, is the coordinator's, and is not sent to the operator; a redrive is what the replay says would block
        # the same way, so the remedy names the replay instead.
        landers = landed.get(task_id) or []
        # SEL-386: a block for Parts left on purpose already says what carries them, and the pass ends it.
        if landers and not str(row.get("reason") or "").startswith(f"{D.BLOCK_REASON_PREFIX}{D.LEFT_OPENING}"):
            remedy = D.landed_remedy(landers)
        # SEL-074 (factory b5456536, AD-038-R36 as amended by AD-038 ADDENDUM 22): a coordination-lane task waits on
        # the coordinator that owns the lane, not on a person. Its ring is the recorded event, which the coordinator
        # reads; the operator's notifier is not run for it: a page its reader cannot act on is noise (Google SRE book
        # ch. 6, "every page should be actionable").
        owner = (D.HELD_OWNER_COORDINATOR if landers or LN.is_lane(row.get("name"), lane)
                 else D.HELD_OWNER_PERSON)
        # SEL-083 (REVIEW-006 F-03, AD-038-R52 as amended by AD-038 ADDENDUM 23): a coordinator's hold that reaches
        # `held_coordinator_escalate_ring` (one ring of one block, so once) escalates to the operator's notifier, an
        # escalation policy's next receiver, so a coordinator that is down or stuck is not a silence. Only a block the
        # dispatcher wrote (`BLOCK_REASON_PREFIX`): a declared hold was placed on purpose and is lifted by whoever
        # placed it (factory's coordinator settles it so, FAC-132 `held_ooda_fact`), so paging it is noise.
        escalate = cfg.get("held_coordinator_escalate_ring", D.HELD_COORDINATOR_ESCALATE_RING_DEFAULT)
        escalated = (owner == D.HELD_OWNER_COORDINATOR and not landers and bool(escalate)
                     and entry["rings"] == escalate and str(row.get("reason") or "").startswith(D.BLOCK_REASON_PREFIX))
        payload = {"task_id": task_id, "name": row.get("name"), "source_file": row.get("source_file"),
                   "reason": row.get("reason"), "blocked_at": entry["blocked_at"], "age_s": int(age),
                   "ring": entry["rings"], "remedy": remedy, "owner": owner,
                   "held_alarm_after_s": after_s, "held_repeat_s": repeat_s}
        if merge_reasons.get(task_id):
            payload["merge_reason"] = merge_reasons[task_id]
        if owner == D.HELD_OWNER_COORDINATOR:
            payload.update(escalated=escalated, escalate_ring=escalate)
        if landers:
            payload["landed_by"] = landers
        _emit(project_dir, session_id, D.EVENT_HELD, payload)
        message = f"held {D.human_age(age)}: {row.get('reason') or 'blocked'}; clears when: {remedy}"
        if owner == D.HELD_OWNER_COORDINATOR and not escalated:
            click.echo(f"HELD (the coordinator's, not notified): {str(task_id)[:8]} {message}", err=True)
            continue
        if escalated:
            message = (f"the coordinator has not cleared this coordination-lane task after {entry['rings']} rings "
                       f"(is it running?); {message}")
        click.echo(f"HELD{' (escalated from the coordinator)' if escalated else ''}: {str(task_id)[:8]} {message}",
                   err=True)
        _run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": str(task_id),
            "SELDON_NOTIFY_TASK_NAME": str(row.get("name") or row.get("source_file") or "?"),
            "SELDON_NOTIFY_OK": "false",
            "SELDON_NOTIFY_OUTCOME": "held",
            "SELDON_NOTIFY_CRITERION": str(row.get("reason") or ""),
            "SELDON_NOTIFY_AGE_SECONDS": str(int(age)),
            "SELDON_NOTIFY_MESSAGE": message,
            "SELDON_NOTIFY_RESULT_PATH": "",
            "SELDON_NOTIFY_LOG_PATH": "",
            "SELDON_NOTIFY_WALL_SECONDS": "0",
        # The outcome stays `held` for an escalation, so a `notify` template keyed on it needs no new branch; the
        # message says it was escalated and the label names it in the dispatcher's log.
        }, task_id=task_id, label="held_escalated" if escalated else "held")
    return [t for t, _ in rings]


def _landed_by(driver, database, task_ids) -> dict:
    """SEL-142 Part B: `filing.landed_by` for the held alarm. A failure to read the graph is printed and reads as no
    lander (every ring then keeps its pre-SEL-142 owner): this is an alarm, not a gate, as `_held` says."""
    if not task_ids or driver is None:
        return {}
    from seldon.core import filing as F
    try:
        return F.landed_by(driver, database, task_ids)
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"held: the lands edges were not read ({exc}); each ring keeps its owner", err=True)
        return {}


@STEPS.timed()
def _verdict_work(project_dir, session_id, cfg, rows, driver, database, *, dry_run) -> dict:
    """SEL-088 (AD-036-R38): file the verdict work for every unverified note a candidate cites, bounded per note, and
    escalate a note whose filings ran out to a person. The rule is `seldon.core.verdict_work`; this wires its side
    effects: `filing.file_task` (the call `seldon cc file` makes, under the filing lock, written, committed and
    registered), the event store, the numbering allocator and the notifier.

    Nothing on a dry run (it observes on another's behalf). A failure to read or file is printed and the pass goes on:
    this files work, it is not a gate (as `_held`). A filing registration refuses is recorded once per note bytes."""
    from seldon.config import load_project_config
    from seldon.core import filing as F
    from seldon.core import numbering as N
    from seldon.core import verdict_work as VW
    from seldon.core.events import read_events

    settings = cfg.get(VW.CONFIG_KEY) or VW.load_settings(None)
    empty = {"file": [], "open": [], "exhausted": [], "refused": [], "filed": []}
    if dry_run or not settings["enabled"] or not VW.any_held(rows):
        # Off by default since SEL-130 (AD-036-R45), or no candidate cites an unverified note: nothing is read or printed.
        return empty

    def states(ids: list) -> dict:
        q = "MATCH (t:ResearchTask) WHERE t.artifact_id IN $ids RETURN t.artifact_id AS id, t.state AS state"
        with driver.session(database=database) as s:
            return {r["id"]: r["state"] for r in s.run(q, ids=ids)}

    def filings_in_graph() -> list:
        # SEL-100 (REVIEW-008 F-05): every filing is on its task's own registration, so it is read even when its
        # `prior_art_work_filed` event never landed.
        q = (f"MATCH (t:ResearchTask) WHERE t.{VW.PROP_FOR} IS NOT NULL "
             f"RETURN t.artifact_id AS task_id, t.{VW.PROP_FOR} AS note, t.{VW.PROP_SHA} AS sha256, "
             f"t.state AS state, t.created_at AS created_at")
        with driver.session(database=database) as s:
            return [dict(r) for r in s.run(q)]

    def file(content: str, name: str, properties: dict) -> dict:
        try:
            return F.file_task(project_dir, content, name=name, actor="dispatcher", session_id=session_id,
                               properties=properties)
        except F.FilingError as exc:
            raise VW.FilingRefused(str(exc)) from exc

    def escalate(payload: dict) -> None:
        first = str(payload["held_tasks"][0]) if payload["held_tasks"] else ""
        tasks = ", ".join(str(t)[:8] for t in payload["held_tasks"])
        _run_notifier(project_dir, session_id, cfg, {
            "SELDON_NOTIFY_TASK_ID": first,
            "SELDON_NOTIFY_TASK_NAME": payload["note"],
            "SELDON_NOTIFY_OK": "false",
            "SELDON_NOTIFY_OUTCOME": "held",
            "SELDON_NOTIFY_CRITERION": "governing_unverified",
            "SELDON_NOTIFY_MESSAGE": (f"{payload['note']} still holds {tasks} after {len(payload['filed'])} verdict "
                                      f"task(s) ended without a pass; the retry budget is spent (AD-036-R38)"),
            "SELDON_NOTIFY_RESULT_PATH": "",
            "SELDON_NOTIFY_LOG_PATH": "",
            "SELDON_NOTIFY_WALL_SECONDS": "0",
        }, task_id=first, label="prior_art_work_exhausted")

    try:
        return VW.act(Path(project_dir), load_project_config(Path(project_dir)), settings, rows,
                      events=read_events(project_dir), states=states,
                      allocate=lambda prefix: N.allocate(project_dir, driver, database, prefix)["token"],
                      prefix=lambda: VW.prefix_from_graph(driver, database),
                      file=file, filings_in_graph=filings_in_graph,
                      emit=lambda t, p: _emit(project_dir, session_id, t, p),
                      escalate=escalate, say=lambda line: click.echo(line, err=True))
    except Exception as exc:                                        # noqa: BLE001
        # As `_held`: this files work and is not a gate, so a graph or store read that failed is printed and the pass
        # goes on to launch what is eligible; the next pass tries again.
        click.echo(f"verdict work: not run; {type(exc).__name__}: {exc}", err=True)
        return empty


def _live_trees_of(project_dir, cfg):
    """`_stuck_refusals`' `live_trees` for this project."""
    def read():
        from seldon.commands import dispatch_worktree as W
        return W._live_trees(Path(project_dir), cfg)
    return read


def _waits_for_release(row: dict) -> bool:
    """SEL-334: held for a seldon release only, and the event that ends the hold is still ahead."""
    return (D.first_refusal_reason(row) == "release_lacks_change"
            and bool(row["criteria"][CRITERION_RELEASE].get("waits_for")))


#: SEL-343: the reasons a task is meant to be no candidate, so its waiting is nobody's fault: a report, a parked idea, a
#: task a person launches, a task with no file. Any other reason is a file the dispatcher cannot run.
NOT_A_CANDIDATE_BY_INTENT = (D.FILING_REASON, "future", D.DISPATCH_HAND_REASON, "no_source_file")


def _stuck_refusals(rows: list, live_trees=tuple) -> dict:
    """`{task_id: {"criterion", "row"}}` for every refused candidate: what a pass counts, and
    what `status` reads to say which candidates the next pass would alarm on.

    SEL-307 (filing cb542863 ask 3): and for every task whose file main lacks, which is no candidate and which no later
    pass can clear by itself. Not while a live session's tree holds the file: it is on its way. `live_trees` gives those
    trees, and is called only when such a task is there.

    SEL-343 (filing 8d5a7a97 ask 2): and for every task whose file fails a static check (`no_header`, a model the lock
    does not hold). Registration refuses such a file, but one can come to it later (the project's header list or its
    lock changed, or it was registered before the project had a dispatcher), and no pass clears it."""
    refusals = {}
    trees = None
    for row in rows:
        if row.get("not_a_candidate_reason") == D.SOURCE_FILE_MISSING:
            trees = live_trees() if trees is None else trees
            if not any((t / row["source_file"]).is_file() for t in trees):
                refusals[row["task_id"]] = {"criterion": D.SOURCE_FILE_MISSING, "row": row}
            continue
        if not row.get("candidate"):
            why = row.get("not_a_candidate_reason")
            if why and why not in NOT_A_CANDIDATE_BY_INTENT:
                # `no_header:Spend,Network` is one criterion whichever headers are missing.
                refusals[row["task_id"]] = {"criterion": why.partition(":")[0], "row": row}
            continue
        reason = D.first_refusal_reason(row)
        # SEL-213 (AD-034 ADDENDUM 36): a task the recurring-class hold alone holds is not stuck. The hold writes its
        # own record once per change; a streak per held task would be the per-pass line again.
        # SEL-241 (DN-006 ADDENDUM 09): nor is a task waiting on its predecessor; the predecessor's own state is the
        # signal, and the refusal line names it.
        # SEL-334 (AD-037-R37 as amended): nor is a task held for a seldon release that is still on its way. Once the
        # event that ends that wait has passed, the hold counts as any other.
        if reason and reason not in ("recurring_class_hold", "predecessor_unfinished") and not _waits_for_release(row):
            refusals[row["task_id"]] = {"criterion": reason, "row": row}
    return refusals


def _stuck_due(project_dir, cfg, rows, tree, claim) -> list:
    """The candidates the NEXT pass would raise `dispatch_stuck` for, computed without writing:
    the same refusals `_stuck` would count, advanced against the same streak file with the pure
    `advance_stuck`. Empty whenever `_stuck` would count nothing (claim in flight, unreadable
    tree). A pass that writes an event is a pass with something to assert, and this is how a
    reader of `status` knows one is coming (decision 4 of the task above)."""
    if claim is not None or tree.get("read_error"):
        return []
    refusals = _stuck_refusals(rows, _live_trees_of(project_dir, cfg))
    _state, alarms = D.advance_stuck(
        D.read_stuck_state(project_dir, cfg),
        {k: {"criterion": v["criterion"]} for k, v in refusals.items()},
        lambda criterion: D.stuck_threshold(cfg, criterion), _now())
    return alarms


@STEPS.timed()
def _notify(project_dir, session_id, cfg, finish: dict, task_name: str,
            outcome: str | None = None, message: str | None = None) -> None:
    """Run `dispatch.notify`, the operator's finish signal, once per finished task.

    `ai-readiness-kg/cc_tasks/2026-09-17_dispatcher_notifies.md` decision 1. Prior art: cron's
    `MAILTO`, systemd's `OnSuccess=`/`OnFailure=`, a CI runner's status post — the runner owns
    the notification and configuration names the channel, so a desktop banner and a phone push
    are the same code path with a different string in `seldon.yaml`.

    The outcome reaches the command through `SELDON_NOTIFY_*` ENVIRONMENT variables and never by
    substitution into the command text, which is how git hooks and systemd units hand a command
    its context: a task name is data, and data interpolated into a shell line is an injection.

    Run through `/bin/sh -c` in its own process group with stdin closed, and killed as a group
    at `notify_timeout_s`. **Nothing here may alter the dispatch record or raise**: a missing,
    failing or hanging notifier is one `dispatch_notify_failed` event and the pass goes on.
    """
    # SEL-167: the count of checks the launch's last Stop gate could not run is named on the message and the label.
    unrunnable = finish.get("checks_unrunnable")
    if unrunnable is None:
        unrunnable = _unrunnable_reading(project_dir, finish.get("child_session_id"))["checks_unrunnable"]
    said = f" ({len(unrunnable)} check(s) could not run)" if unrunnable else ""
    _run_notifier(project_dir, session_id, cfg, {
        "SELDON_NOTIFY_CHECKS_UNRUNNABLE": str(len(unrunnable)),
        "SELDON_NOTIFY_TASK_ID": str(finish["task_id"]),
        "SELDON_NOTIFY_TASK_NAME": str(task_name),
        "SELDON_NOTIFY_OK": "true" if finish["ok"] else "false",
        # The word a notification body wants, so a template needs no shell conditional.
        "SELDON_NOTIFY_OUTCOME": outcome or ("ok" if finish["ok"] else "blocked"),
        # DESK-001: the body text, set on every notification so one template serves both kinds.
        # DISP-001R: `message` carries a launch failure's stderr line.
        "SELDON_NOTIFY_MESSAGE": (message or outcome or ("ok" if finish["ok"] else "blocked")) + said,
        "SELDON_NOTIFY_RESULT_PATH": finish["result_path"],
        "SELDON_NOTIFY_LOG_PATH": finish["log_path"],
        "SELDON_NOTIFY_WALL_SECONDS": str(finish["wall_clock_s"]),
    }, task_id=finish["task_id"],
        label=(outcome or ("ok" if finish["ok"] else "blocked")) + said)


def _run_notifier(project_dir, session_id, cfg, env_updates: dict, task_id: str,
                  label: str) -> None:
    """The notify channel itself, shared by the finish signal and the stuck alarm.

    One code path, because a stuck alarm that went out by a second mechanism would be a second
    thing to configure, a second thing to time out, and a second thing that can silently not
    exist.
    """
    command = cfg.get("notify")
    if not command:
        return
    env = dict(os.environ)
    env.update(env_updates)
    timeout = cfg["notify_timeout_s"]
    failure = None
    try:
        proc = subprocess.Popen(["/bin/sh", "-c", command], cwd=project_dir, env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, start_new_session=True, text=True)
        try:
            output, _ = proc.communicate(timeout=timeout)
            if proc.returncode != 0:
                failure = {"reason": "nonzero_exit", "exit_code": proc.returncode,
                           "output_tail": (output or "")[-500:]}
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            output, _ = proc.communicate()
            failure = {"reason": "timeout", "timeout_s": timeout,
                       "output_tail": (output or "")[-500:]}
    except Exception as exc:                                        # noqa: BLE001
        # Reported on the log, never swallowed and never raised: the finish is recorded and the
        # lease must still be released by the caller.
        failure = {"reason": "error", "error": f"{type(exc).__name__}: {exc}"}
    if failure is None:
        click.echo(f"notify: sent ({str(task_id)[:8]} {label})")
        return
    _emit(project_dir, session_id, D.EVENT_NOTIFY_FAILED,
          {"task_id": task_id, "command": command, "label": label, **failure})
    click.echo(f"notify FAILED ({failure['reason']}) for {str(task_id)[:8]}", err=True)


#: AD-035 R6: the session's output is the CLI's event stream, one JSON object per line, ending
#: in the `result` object whose `modelUsage` is the served-model receipt. `--verbose` is what
#: `-p` requires for `stream-json`. The log keeps every message the session wrote.
SESSION_OUTPUT_ARGS = ["--output-format", "stream-json", "--verbose"]


def _session_spec(project_dir: Path, rel: str) -> dict:
    """The launch block for a task (AD-035 R3): its `**Model:**` role or id, else `primary`.

    Candidacy has already refused a header that names an id outside the lock (R5), so what is
    read here is a role or a current id.
    """
    text = (project_dir / rel).read_text(encoding="utf-8", errors="surrogateescape")
    check = models.check_task_models(text)
    return models.launch_spec_for(check["role"] or check["model"] or MODEL_ROLE_DEFAULT)


#: The role a task with no `**Model:**` header runs as.
MODEL_ROLE_DEFAULT = "primary"


def _stop_hook_limit(project_dir: Path, cfg: dict, rel: str | None) -> dict:
    """SEL-095 (AD-034 ADDENDUM 23, factory DN-013 4.4): the Stop hook's timeout for the task at `rel`, never below
    the sum of the computed stops of its checks and the scoped gate's timeout (`check_limits.stop_hook_limit`).
    `rel` None, or a task file that is not there, is the configured `stop_gate_timeout_s`."""
    from seldon.core import check_limits as CL
    from seldon.core import gate_plan as GP
    from seldon.core.events import read_events
    scfg = QS.load_stations_config(cfg)
    f = Path(project_dir) / rel if rel else None
    text = f.read_text(encoding="utf-8", errors="surrogateescape") if f is not None and f.is_file() else ""
    stops = QS.task_check_stops(project_dir, scfg, text, read_events(project_dir)) if text else []
    gate_s = QS.scoped_gate_timeout(cfg["gate_timeout_s"], scfg["stop_gate_timeout_s"]) \
        if GP.declared(cfg.get(GP.CONFIG_KEY)) else None
    return CL.stop_hook_limit(scfg["stop_gate_timeout_s"], stops, gate_s)


def _emit_hook_limit(project_dir: Path, session_id, task_id: str, hook_limit: dict) -> None:
    """SEL-095: a raised Stop-hook limit is recorded with its reason (`stop_hook_limit_raised`); an unraised one
    is the configured value and writes nothing."""
    if hook_limit.get("raised"):
        _emit(project_dir, session_id, EVENT_STOP_HOOK_LIMIT_RAISED, {"task_id": task_id, **hook_limit})


#: SEL-095: the Stop hook's timeout was raised above `stop_gate_timeout_s` to the sum of the stops it runs.
EVENT_STOP_HOOK_LIMIT_RAISED = "stop_hook_limit_raised"


def _session_settings(project_dir: Path, cfg: dict, hook_limit: dict | None = None,
                      reader_command: list | None = None) -> dict:
    """The per-launch `--settings` every dispatched session gets (FRICTION-002), merged under the model lock's.

    * `worktree.baseRef: head`: the CLI enters the worktree the dispatcher cut from main's HEAD (which carries the
      task's own claim) and never branches from `origin/<default>` instead (the CLI's default, `fresh`).
    * a `Stop` hook, `seldon dispatch stop-gate` (Part C): the completion gate.
    * a `PermissionDenied` hook, `seldon dispatch classifier-denied` (Part D): one record per classifier block.

    Each hook runs `python -P -m seldon`: `-P` keeps the session's worktree (the hook's cwd) off `sys.path`, so the
    gate is the dispatcher's installed code and never the branch the session is editing. SEL-114 (AD-037-R26): a pass
    that runs a release names it on each line (`env PYTHONPATH=<release root> ...`), so a hook runs the release its
    session was launched with, not whatever the live checkout holds when the session stops.

    SEL-246 (factory DN-029 task 4): when this launch's call to `recall.context_command` returned a `reader_command`
    (`seldon.core.recall.reader_argv`), it is placed as a `PostToolUseFailure` command hook, the event factory's
    FAC-420 found a failed call fires; the line is the unit's, verbatim. None places nothing.
    """
    from seldon import release as REL
    scfg = QS.load_stations_config(cfg)
    head = REL.hook_argv(sys.executable)

    def hook(sub: str, timeout: int | None = None, extra: tuple = ()) -> dict:
        h = {"type": "command", "command": " ".join(shlex.quote(a) for a in (
            *head, "dispatch", sub, "--project", str(Path(project_dir).resolve()), *extra))}
        if timeout:
            h["timeout"] = timeout
        return h
    # SEL-054 (AD-038-R44): the session guard's paths ride on the tool gate's own command line, so the launch line says
    # what it guards and the planted controls (`try_limits`) try exactly the command a session runs.
    from seldon.core import controls as CT
    # SEL-115 (AD-038-R44 as amended by ADDENDUM 24): the gate holds the Network header, which `_run` puts in the
    # session's `SELDON_NETWORK_ALLOWLIST` (or strips, for `none`). The flag comes first, so the line reads what it holds.
    guard = (CT.NETWORK_HELD_FLAG,) + tuple(a for path in CT.guard_paths(cfg) for a in ("--deny-path", path))
    # SEL-095: `hook_limit` (`_stop_hook_limit`) raises the hook's timeout to the sum of the stops it runs.
    stop_timeout = int(hook_limit["timeout_s"]) if hook_limit else int(scfg["stop_gate_timeout_s"])
    hooks = {"Stop": [{"hooks": [hook("stop-gate", stop_timeout)]}],
             "PermissionDenied": [{"hooks": [hook("classifier-denied")]}],
             # DISP-001R Part B step 2: a hard stop is delivered at the session's next tool boundary.
             "PreToolUse": [{"matcher": "*", "hooks": [hook("tool-gate", extra=guard)]}]}
    notices = (cfg.get("hive") or {}).get("notices_hook")
    if notices:
        # SEL-054 (AD-038-R43): the board's notices hook on every project's sessions, from the one launch line,
        # rather than in each repository's own settings. The command is the board's; seldon only places it.
        hooks["PostToolUse"] = [{"matcher": "*", "hooks": [{"type": "command", "command": notices}]}]
    if reader_command:
        hooks["PostToolUseFailure"] = [{"matcher": "*", "hooks": [{"type": "command",
                                                                   "command": shlex.join(reader_command)}]}]
    return {"worktree": {"baseRef": "head"}, "hooks": hooks}


@STEPS.timed()
def _context_for_launch(project_dir: Path, config: dict, cfg: dict, rel: str, child_session_id: str) -> dict:
    """SEL-246 (factory DN-029 section 2, task 4): this launch's one call to `recall.context_command`.

    The unit writes its index, and the session's reader its push file, in a directory of this launch's own under the
    dispatch log directory (`<log_dir>/context/<child session id>/`). It never raises: an unset key, or a command that
    fails, is the record `dispatch_launched.context` carries, and the session launches without the section. A failure
    is said on stderr too, so the pass's own log shows it.
    """
    from seldon.core import qc as QC
    from seldon.core import recall as RC
    log_dir = D.config_path(project_dir, cfg["log_dir"]) / RC.CONTEXT_LOG_SUBDIR / child_session_id
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        block = (config or {}).get("recall")
        ctx = {"context_command": (block.get(RC.CONTEXT_COMMAND_KEY) if isinstance(block, dict) else None)
               or RC.CONTEXT_UNSET,
               "exit": None, "error": f"the per-launch directory {log_dir} cannot be made: {exc}"}
    else:
        ctx = RC.context_launch(config, task_file=Path(project_dir) / rel,
                                repository=QC.repository_name(Path(project_dir)), session_log_dir=log_dir,
                                cwd=Path(project_dir))
    if ctx.get("error"):
        click.echo(f"context manager gave no section for {rel}: {ctx['error']}"
                   + (f" ({ctx['stderr']})" if ctx.get("stderr") else ""), err=True)
    return ctx


def _release_fields() -> dict:
    """SEL-114 (AD-037-R26): `{release: <sha>}` for a lease and a `dispatch_launched` record when this process runs a
    release, `{}` when it runs a live checkout or a worktree (a record from before the first promotion reads as
    before; the pass's `release_unpinned` record says why)."""
    from seldon import release as REL
    running = REL.running()
    return {"release": running["sha"]} if running else {}


def _session_env(environ) -> dict:
    """SEL-114 (AD-037-R26): the environment a dispatched session starts from. It never carries PYTHONPATH or the
    release pin's markers (a seldon worktree's tests and checks import the worktree, AD-037-R14), and it names the
    pass's own release in `SELDON_RELEASE` when the pass runs one, so the session's own `seldon` calls resolve to the
    release it was launched with (`seldon.release.repin`)."""
    from seldon import release as REL
    return REL.session_env(environ)


def _launch_cmd(cfg: dict, prompt: str, spec: dict, worktree: bool | str = False,
                settings: dict | None = None) -> list:
    """The lock's CLI, `-p "<the dispatch line>"`, the permission mode, and the model block.

    The prompt is the protocol's own sentence. The permission mode comes from `seldon.yaml`
    with its reason beside it, never from the plist alone (DN-006 decision 5), so the one
    setting that decides what a dispatched session may do to the checkout is in the file an
    operator reads to answer that question. The executable, `--model <id>` and the
    `switchModelsOnFlag: false` settings come from the model lock (AD-035 R3, R6), never from
    this project's config: `dispatch.cli` and `dispatch.model` are refused at load.
    """
    cmd = [spec["cli_path"], "-p", prompt, *SESSION_OUTPUT_ARGS]
    mode = cfg["permission_mode"]
    if mode:
        cmd += ["--permission-mode", mode]
    # AD-035 ADDENDUM 05: nobody is there to answer a prompt, so a call that would ask is denied and the turn goes on. The
    # mode above still decides every other call.
    cmd += ["--permission-prompts", "none"]
    args = list(spec["args"])
    if settings and cfg.get("allow"):
        # DISP-002 Part B (AD-034 ADDENDUM 02): the command shapes a task may legitimately run, each with the task-file
        # instruction that needs it beside it in seldon.yaml (`dispatch.allow`). Everything else, secrets writes
        # included, stays with the auto-mode classifier.
        settings = {**settings, "permissions": {"allow": [a["rule"] for a in cfg["allow"]]}}
    # SEL-367 (AD-034-R82): every installed plugin the project does not name is off for this launch alone, and the
    # account's servers when it says so. Neither key set, `loads` is empty and the CLI is not asked.
    loads, unread = LOADS.launch_settings(cfg, spec["cli_path"])
    if unread:
        click.echo(f"plugins: the CLI's list could not be read, so none is turned off for this launch: {unread}", err=True)
    settings = {**(settings or {}), **loads}
    if settings:
        # One `--settings`: the lock's own keys (AD-035 R6) merged over this launch's.
        i = args.index("--settings")
        args[i + 1] = models.settings_json({**settings, **json.loads(args[i + 1])})
    if worktree:
        # DISP-001R Part A (AD-034 ADDENDUM 01): `--worktree` with NO name, so the CLI names the worktree ("If you
        # omit the name, Claude generates one such as `bright-running-fox`", code.claude.com/docs/en/worktrees),
        # cuts `.claude/worktrees/<name>` on `worktree-<name>` from HEAD (`worktree.baseRef: head`), enters it and
        # turns on its hard isolation. A name the dispatcher made up hit the CLI's 64-character limit twice
        # (RECALL-001, MCP-001). Last on the line because the flag's value is optional: nothing may follow it
        # that the CLI could read as the name.
        # SEL-040 (AD-034-R21): a resumed launch NAMES its kept worktree. "If a worktree with the name you pass to
        # `--worktree` already exists, Claude Code opens it instead of creating a new one", and with
        # `worktree.baseRef: head` it "reopens the worktree at its old tip" (code.claude.com/docs/en/worktrees).
        args = args + (["--worktree", worktree] if isinstance(worktree, str) else ["--worktree"])
    return cmd + args


def _model_receipt(log_path: Path, offset: int, spec: dict) -> dict:
    """R6: requested and served model for the session whose output starts at `offset` in the log.

    `ok` is False when the stream carried no result object, or when any of the session's own turns was served by a
    model that is not the requested one; either way the task is not counted as done (`model_substituted`). A
    subagent's model is a side model and decides nothing (AD-035 ADDENDUM 04). `refused` is there only when the vendor
    refused the requested model: `{model, status}` (ADDENDUM 05).
    """
    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        text = fh.read()
    envelope = models.last_result_envelope(text) or {}
    r = models.receipt(spec["model"], envelope, effort=spec["effort"], own_turns=models.own_turn_models(text))
    r.update({"role": spec["role"], "cli_version": spec["cli_version"],
              "lock_resolved_on": spec["resolved_on"]})
    if refusal := models.model_refusal(text):
        r["refused"] = {"model": spec["model"], **refusal}
    return r


def _model_fields(spec: dict, refresh_note: str | None) -> dict:
    """What `dispatch_launched` records about the model, so a reader need not open the lock."""
    out = {"model": {"role": spec["role"], "family": spec["family"], "requested": spec["model"],
                     "effort": spec["effort"], "cli_path": spec["cli_path"],
                     "cli_version": spec["cli_version"],
                     "lock_resolved_on": spec["resolved_on"], "lock_evidence": spec["evidence"]}}
    if refresh_note:
        out["model"]["refresh"] = refresh_note
    return out


#: How long a reaped session's process group has, after SIGTERM, before SIGKILL. ASSUMPTION: the CLI flushes its
#: transcript and exits well inside this; a session still running after it is not going to halt.
REAP_GRACE_S = 30


#: DISP-001R Part A: how long `_run` watches a new session's log for the CLI's `init` record (the worktree it named)
#: before it stops watching and leaves the name to the finish. ASSUMPTION: the probe of CLI 2.1.303 wrote `init`
#: within two seconds of start (docs/evidence/disp001r/), after the operator's SessionStart hooks, which can run
#: for tens of seconds; two minutes bounds both. A session past it is named from its log when it ends.
INIT_WAIT_S = 120
#: The watch's read interval. Small, because the worktree's links (`dispatch.worktree_links`) are made at `init`
#: and the session's first tool call can follow its first model turn by a few seconds.
INIT_POLL_S = 0.2


@STEPS.timed("session", whole=True)
def _run(cmd: list, project_dir: Path, log_path: Path, child_session_id: str,
         network_allowlist: list | None = None, extra_env: dict | None = None,
         inspector=None, inspect_every_s: float | None = None, on_reap=None, on_init=None,
         on_spawn=None, on_exit=None, env_keep=(), env_withhold=None) -> int:
    """Detached, logged, `EXIT=$?` appended.

    Working directory is the PROJECT ROOT, so `CLAUDE.md` loads — the exact inverse of
    `kg/extraction/model_stub.py`'s hermetic cwd, which exists to stop a JSON-only call
    narrating. Here the narration is the point.

    `ANTHROPIC_API_KEY` is stripped from the child's environment as well as refused in the
    parent's: the pass could have started before a shell exported one. `HEADLESS_ENV` is laid
    over the result so an inherited value cannot re-enable background tasks.

    `SELDON_SESSION_ID` is set to `child_session_id`, overriding anything inherited: it is the
    first entry of the session resolution order, so every event the child writes carries it.

    `SELDON_NETWORK_ALLOWLIST` carries the task's parsed allowlist, comma-separated
    (ai-readiness-kg/cc_tasks/2026-09-18_network_allowlist.md decision 2). It is stripped
    whenever the task declared no allowlist, so an inherited list can never license a `none`
    task's fetches: the helper that reads it refuses to run when it is unset.

    SEL-204 (AD-037-R36): `on_exit`, when given, is called once after the session has exited
    and before `_run` returns, so before the caller's `finish_session` (the merge round). It is
    the stations' inspection after exit (`dispatch_stations.inspect_after_exit`), which is total.

    SEL-364 (AD-034-R81): the wait also looks at what the session runs (`own_processes.Watch`), so that a reap reaches
    all of it and the finish names what a session that ended by itself left going. Nothing is stopped for that.
    """
    # SEL-054 (AD-038-R43): a board token in the dispatcher's own environment is no session's identity; a session gets
    # only the one minted for it (`extra_env`).
    from seldon.core import hive as HV
    # SEL-254 (filing 531b869c): every name the project's `.env` set and every key-shaped name is withheld unless the
    # project's `dispatch.session_env_keep` names it; `env_keep` defaults to nothing, so a caller that forgets it
    # withholds rather than passes. Names only, written to the session log below; never a value.
    reading = D.session_env_withheld(os.environ, project_dir, env_keep,
                                     D.compile_withhold(D.SESSION_ENV_WITHHOLD_DEFAULT if env_withhold is None
                                                        else env_withhold))
    env = {k: v for k, v in _session_env(os.environ).items()
           if k not in D.API_KEY_VARS and k != D.NETWORK_ALLOWLIST_ENV and k not in HV.INHERITED_STRIP
           and k not in reading["withheld"]}
    env.update(HEADLESS_ENV)
    env["SELDON_SESSION_ID"] = child_session_id
    if network_allowlist:
        env[D.NETWORK_ALLOWLIST_ENV] = ",".join(network_allowlist)
    # SEL-004: a worktree session is run with `project_dir` = its worktree and is told where
    # the primary checkout is (`seldon.core.worktree.PRIMARY_CHECKOUT_ENV`). AD-035 R3: the
    # caller's extra env carries the lock's four `ANTHROPIC_DEFAULT_*_MODEL` ids.
    env.update(extra_env or {})
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"=== {_now()} | dispatch | {' '.join(shlex.quote(p) for p in cmd)}\n")
        # SEL-254: not a `=== ... |` header (the session-segment readers split on those) and not JSON (the stream
        # readers skip it). Names only. Written only when there is a name to say, so a project with no `.env` keeps its
        # session log as before (tests/test_dispatch_serial_transcript.py holds one byte for byte).
        if reading["withheld"] or reading["kept"]:
            fh.write(f"seldon session_env: withheld {', '.join(reading['withheld']) or 'nothing'} (the project's .env or "
                     f"a key-shaped name); passed on purpose by dispatch.{D.SESSION_ENV_KEEP_KEY}: "
                     f"{', '.join(reading['kept']) or 'nothing'}\n")
        fh.flush()
        # QC-002 (AD-037-R6): the holder waits in slices of `inspect_every_s` and inspects the session between them.
        # An inspected session gets its own process group, so a reap (a hard stop the session did not answer within
        # the reap interval) ends its children too; the holder is the only process that reaps (DN-006 decision 6).
        # An uninspected one stays in its caller's group. Since SEL-068 the worktree supervisor inspects its session
        # too, so it records the new group through `on_spawn` for `dispatch_worktree._terminate_orphaned_session`.
        start = fh.tell()
        own = OWN.Watch(child_session_id, own_processes_path(log_path.parent, child_session_id))
        proc = subprocess.Popen(cmd, cwd=project_dir, stdout=fh, stderr=subprocess.STDOUT, env=env,
                                start_new_session=inspector is not None)
        try:
            # REVIEW-029 F-03: the record a pass ends an orphan by comes first; the reading below takes a tenth of a second.
            if on_spawn is not None:
                on_spawn(proc)
            _in_the_wait("noting the session's process", own.add, proc.pid)
            if on_init is not None:
                # DISP-001R Part A: the CLI names the worktree, so the dispatcher learns it from the session's `init`
                # record and hands it to `on_init` (link, record) while the session runs.
                from seldon.commands import dispatch_worktree as W
                deadline = time.monotonic() + INIT_WAIT_S
                while True:
                    init = W.cli_init(log_path, start)
                    if init is not None:
                        on_init(init)
                        break
                    if proc.poll() is not None or time.monotonic() >= deadline:
                        break
                    time.sleep(INIT_POLL_S)
            every = inspect_every_s if inspector and inspect_every_s is not None else math.inf
            inspect_at = time.monotonic() + every
            while True:
                try:
                    returncode = proc.wait(timeout=max(0.0, min(OWN.LOOK_EVERY_S, inspect_at - time.monotonic())))
                    break
                except subprocess.TimeoutExpired:
                    # SEL-290: neither what reads the session nor what records its reap may end the wait.
                    _in_the_wait("the look at the session's processes", own.look)
                    if time.monotonic() < inspect_at:
                        continue
                    reap = (_in_the_wait("the inspection", inspector) or {}).get("reap")
                    if reap:
                        sig = _reap_group(proc, own)
                        if on_reap:
                            _in_the_wait("the reap's record", on_reap, reap, proc.pid, sig)
                    inspect_at = time.monotonic() + every
        except BaseException:
            _end_unwaited(proc, own)
            raise
        fh.write(f"\nEXIT={returncode}\n")
    _note_left_running(child_session_id, own)
    # SEL-115 Part B: the Bash egress the tool gate cannot read, read from this session's log against its header.
    _read_egress(project_dir, log_path, start, child_session_id, network_allowlist)
    if on_exit is not None:
        on_exit()
    return returncode


#: SEL-364: how long `stop-own` gives a run to end after SIGTERM. Below the shell's default limit of 120 s for one call,
#: with the SIGKILL wait added.
STOP_OWN_GRACE_S = 10.0


@dispatch_group.command("stop-own")
@click.argument("pid", type=int, required=False)
def stop_own(pid):
    """Stop the runs this dispatched session started: PID with every child of it, or all of them.

    Deepest first: SIGTERM, a wait, SIGKILL, then a last look; exits 1 and names what still runs. It never signals
    another session's process, its own ancestors, or the CLI's own helpers (a PID that is one of these is refused).
    Without PID it leaves alone what is in the process group of its own shell call (`| tail` is), and names that and the
    helpers it left. A run in its own shell call is stopped when PID names it. A run made of the system's own programs only (`sh -c 'sleep 60'`) cannot be told
    to be this session's once the call that started it has ended: stop that one by its group, `kill -- -PID`."""
    session = os.environ.get("SELDON_SESSION_ID")
    if not session:
        raise click.ClickException("SELDON_SESSION_ID is not set: this stops a dispatched session's own runs only")
    primary = Path(os.environ.get(WT.PRIMARY_CHECKOUT_ENV) or WT.anchor(Path.cwd()))
    path = None
    try:
        path = own_processes_path(D.config_path(primary, D.load_dispatch_config(primary)["log_dir"]), session)
    except Exception as exc:                                        # noqa: BLE001 - said; the table still says most
        click.echo(f"the dispatcher's list for this session was not found ({type(exc).__name__}: {str(exc)[:200]}); "
                   f"going by the process table alone", err=True)
    try:
        own = OWN.Watch(session, path, keep=False)
        now = own.divide()
        if pid is None:
            out = own.stop(STOP_OWN_GRACE_S, among=own.runs)
        elif any(p.pid == pid for p in now.runs + now.call):
            def stoppable():
                again = own.divide()
                return again.runs + again.call
            out = own.stop(STOP_OWN_GRACE_S, target=pid, among=stoppable)
        elif any(p.pid == pid for p in now.helpers):
            named = OWN.line([p.row() for p in now.helpers if p.pid == pid])
            raise click.ClickException(f"{named} is one of the Claude CLI's own helpers and not a run of this session, "
                                       f"so it was not signalled")
        elif pid in now.above:
            raise click.ClickException(f"{pid} is this command's own process or one it runs under, so it was not "
                                       f"signalled")
        else:
            raise click.ClickException(
                f"{pid} is not shown to be a run of this session, so it was not signalled. If you started it, and it is "
                f"the pid the start line printed, stop its group: kill -- -{pid}")
    except OWN.TableUnread as exc:
        raise click.ClickException(f"nothing more was signalled: {exc}") from exc
    left = {p.key for p in out.left}
    stopped = OWN.line([p.row() for p in out.signalled if p.key not in left])
    spared = {"the CLI's own helpers": now.helpers, "in this command's own shell call": now.call} if pid is None else {}
    click.echo(f"stopped: {stopped or ('none' if left or any(spared.values()) else 'nothing was running')}")
    for what, procs in spared.items():
        if procs:
            click.echo(f"left alone, {what}: {OWN.line([p.row() for p in procs])}")
    if out.left:
        raise click.ClickException(f"still running: {OWN.line([p.row() for p in out.left])}")


def own_processes_path(log_dir: Path, child_session_id: str) -> Path:
    """SEL-364: where the process that waits on a session keeps what it saw of the session's processes."""
    return Path(log_dir) / OWN.SUBDIR / f"{child_session_id}.json"


def _note_left_running(child_session_id: str, own) -> None:
    """SEL-364 (AD-034-R81): a session has ended; name what it started and still runs, for its finish and in one line of
    this log. Nothing is stopped: in each of the five cases counted the run did useful work to its end. Total."""
    said = OWN.note_end(child_session_id, own.left)
    if said.get(OWN.ERROR_FIELD):
        click.echo(f"left running: could not read what session {child_session_id[:8]} left: {said[OWN.ERROR_FIELD]}",
                   err=True)
    elif said[OWN.FIELD]:
        click.echo(f"left running: session {child_session_id[:8]} ended and these runs of its go on, not stopped: "
                   f"{OWN.line(said[OWN.FIELD])}")
    _in_the_wait("removing the session's process list", own.forget)


def _read_egress(project_dir: Path, log_path: Path, offset: int, child_session_id: str,
                 network_allowlist: list | None) -> list:
    """SEL-115 Part B (AD-038 ADDENDUM 24): read the session's log from `offset` against its Network header and
    record one `network_outside_header` per Bash command naming a host off it (`controls.egress_outside`).

    Only a session the dispatcher launched is read: its `dispatch_launched` names the task, and `network_allowlist` is
    the list `_run` put in the session's environment (empty is `none`). A reading that fails records
    `network_read_failed`, so a missing reading is visible rather than read as a clean one.

    SEL-135 (REVIEW-012 F-02): total. `_run` calls this after the session's `EXIT=` line, and before, only the log
    open was guarded: a `StoreLockTimeout` from `read_events` or `_emit` raised out of `_run`, so the worktree
    supervisor skipped its `session_pgid` drop and `finish_session`, and a pass reaped the task as a dead supervisor.
    Now any failure is a `network_read_failed` row naming the error (CLAUDE.md section 15.7: failures are rows, not
    crashes), said on stderr when even that record cannot be written, and the reading returns `[]`."""
    from seldon.core import controls as CT
    base = {"task_id": None, "child_session_id": child_session_id, "log_path": str(log_path)}
    try:
        return _read_egress_of(project_dir, log_path, offset, child_session_id, network_allowlist, base)
    except Exception as exc:                                        # noqa: BLE001  (recorded below, and said)
        error = f"{type(exc).__name__}: {str(exc)[:400]}"
        try:
            _emit(project_dir, None, CT.EVENT_NETWORK_READ_FAILED, {**base, "error": error})
        except Exception as again:                                  # noqa: BLE001  (the store itself failed: said)
            click.echo(f"{CT.EVENT_NETWORK_READ_FAILED}: session {child_session_id}'s egress was not read ({error}), "
                       f"and the record could not be written ({type(again).__name__}: {str(again)[:300]})", err=True)
        return []


def _read_egress_of(project_dir: Path, log_path: Path, offset: int, child_session_id: str,
                    network_allowlist: list | None, base: dict) -> list:
    """`_read_egress`'s reading; it fills `base` with what it learns, so a failure is recorded with all of it."""
    from seldon.core import controls as CT
    from seldon.core.events import read_events
    launch = QS.launch_for_session(read_events(project_dir), child_session_id)
    if launch is None:
        return []
    allow = list(network_allowlist or [])
    base.update({"task_id": launch["payload"]["task_id"], "allowlist": allow,
                 "network_kind": "allowlist" if allow else "none"})
    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        text = fh.read()
    found = CT.egress_outside(text, allow)
    for f in found:
        _emit(project_dir, None, CT.EVENT_NETWORK_OUTSIDE_HEADER, {**base, **f})
    return found


def _in_the_wait(what: str, step, *args):
    """SEL-290 (REVIEW-018 F-02): `step(*args)` from inside `_run`'s wait, total. A failure is said on stderr and is
    None; the wait goes on and the next tick inspects again.

    The holder's inspection, the supervisor's and the lane's look each write a record, and a write can fail (a
    `StoreLockTimeout` while a merge round holds the store, a full disk). Raised out of the wait, that ended the
    session (`_end_unwaited`): paid work lost because a line about it could not be written. Prior art: a supervisor
    whose bookkeeping cannot fail its child (Armstrong 2003)."""
    try:
        return step(*args)
    except Exception as exc:                                        # noqa: BLE001 - said; the wait goes on
        try:
            click.echo(f"{what} failed ({type(exc).__name__}: {str(exc)[:300]}); the session goes on", err=True)
        except OSError:
            pass        # stderr is a file on the same full disk: nowhere is left to say it, and the session outranks it
        return None


def _end_unwaited(proc, own) -> None:
    """REVIEW-017 F-04: end a session whose holder is failing out of its wait, before the failure is raised on. With no
    holder nothing inspects it, bounds it or records its end, and the next pass may launch another beside it."""
    if proc.poll() is not None:
        return
    sig = _reap_group(proc, own)
    click.echo(f"the session (pid {proc.pid}) was ended with {sig}: the process that waited on it failed", err=True)


def _reap_group(proc, own) -> str:
    """Stop the session and every process it started (`own`, its `own_processes.Watch`): SIGTERM, then SIGKILL after
    `REAP_GRACE_S`. Returns the signal that ended the session itself.

    SEL-364 (AD-034-R81): until then only the session's process group was signalled, and each run it had started has a
    group of its own. When the process table cannot be read, the session alone is stopped, and that is said."""
    if proc.poll() is not None:
        return "none (already exited)"
    try:
        out = own.stop(REAP_GRACE_S)
    except (OWN.TableUnread, OSError) as exc:
        click.echo(f"the processes of session {own.session_id[:8]} could not all be found ({exc}); stopping the session "
                   f"itself (pid {proc.pid}), and a run it started may go on", err=True)
        return _reap_alone(proc)
    if out.left:
        click.echo(f"still running after SIGKILL: {OWN.line([p.row() for p in out.left])}", err=True)
    if proc.poll() is None and not any(p.pid == proc.pid for p in out.left):
        return _reap_alone(proc)                # the stop did not know the session's own process: it was never noted
    proc.wait()
    return "SIGKILL" if any(p.pid == proc.pid for p in out.killed) else "SIGTERM"


def _reap_alone(proc) -> str:
    """End the session's own process, unreaped and so still its pid: with its group when it has one of its own."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            if os.getpgid(proc.pid) == proc.pid:
                os.killpg(proc.pid, sig)
            else:
                proc.send_signal(sig)
        except (ProcessLookupError, PermissionError):
            pass                    # it has just exited: macOS answers EPERM for a group of zombies. The wait reaps it
        try:
            proc.wait(timeout=REAP_GRACE_S)
            break
        except subprocess.TimeoutExpired:
            continue
    return sig.name


def _log_offset(log_path: Path) -> int:
    """Where the next session's output will start in its (appended) log."""
    return log_path.stat().st_size if log_path.exists() else 0


def _claim_refusal(project_dir, driver, database, row, cfg) -> str | None:
    """REVIEW-017 F-01, F-03: why the row a pass evaluated may not be claimed now, or None.

    The queue is evaluated under the filing lock, and the pass's gates run after it is released (AD-034-R18), for up to
    hours. What a person did in between is read here, at the claim: the stop files (AD-038-R57), and the task's state.
    `transition_task` checks the edge from the state it is given, not that the graph still holds it, so a task withdrawn
    or blocked meanwhile was written back to `in_progress`. Prior art: the validation step of optimistic concurrency
    control (Kung and Robinson 1981). A state that moves after this read is refused by the write itself (`compare`,
    REVIEW-018 F-01)."""
    present = D.present_stop(project_dir, cfg)
    if present is not None:
        return f"the stop file {present} appeared after the queue was evaluated"
    unread = D.machine_stop_unread()
    if unread:
        return D.machine_stop_unread_line(unread)
    now = _state_of(driver, database, row["task_id"])
    if now != row["state"]:
        return f"the task is {now}; it was {row['state']} when the queue was evaluated"
    return None


#: SEL-295 (AD-034 ADDENDUM 52): what a launch returns when its claim found that the task now waits on another.
HELD_BY_ORDER = "held_by_order"
#: SEL-290: what a launch returns when it launched nothing for any other reason, and the pass's outcome then. A launch
#: that was made returns None.
NOTHING_LAUNCHED = "nothing_launched"


def _new_predecessors(driver, database, task_id) -> list:
    """SEL-295 (AD-034 ADDENDUM 52): the predecessors c2 waits on now, read again at the claim. The task had none when
    the queue was evaluated, or it would not have been eligible, so any here came since. Read by `_tasks` and judged by
    `D.c2_criterion`, so the claim and the queue cannot differ on what holds a task."""
    preds = next((t["predecessors"] for t in _tasks(driver, database) if t["artifact_id"] == task_id), [])
    return D.predecessors_unfinished(preds, D.c2_criterion(preds))


def _unclaimed(project_dir, config, session_id, cfg, chosen, claimed) -> str:
    """What both launchers do with a claim that was not made. A new order (SEL-295) is not a failure: one line, no
    `dispatch_refused`, and `HELD_BY_ORDER` tells the pass to evaluate the queue again. Any other refusal is recorded
    and is `NOTHING_LAUNCHED`. SEL-290: either way the usage limit's trial claimed for this launch is given back."""
    _give_back_usage_limit_trial(project_dir)
    if claimed.get("held_by"):
        waits = ", ".join(f"{p['id'][:8]}{' ' + p['code'] if p['code'] else ''} ({p['state']})"
                          for p in claimed["held_by"])
        click.echo(f"not claimed: {chosen['task_id'][:8]} was put behind {waits} after this pass read its queue; the "
                   f"queue is evaluated again  {chosen['source_file']}")
        return HELD_BY_ORDER
    _emit(project_dir, session_id, D.EVENT_REFUSED,
          {"task_id": chosen["task_id"], "reason": "claim_failed", "error": claimed["error"],
           "from_state": chosen["state"]})
    click.echo(f"claim failed for {chosen['task_id'][:8]}: {claimed['error']}", err=True)
    _record_and_push(project_dir, config, cfg)
    return NOTHING_LAUNCHED


@STEPS.timed()
def _claim(project_dir, driver, database, domain_config, session_id, row, cfg) -> dict:
    """Walk the chosen task to `in_progress`, recording `claimed_by = dispatcher:<host>:<pid>`, unless what the pass
    evaluated no longer holds (`_claim_refusal`) or the task now waits on another (`_new_predecessors`, `held_by`).

    `proposed -> in_progress` is not an edge on the ResearchTask state machine, so from
    `proposed` the claim is `proposed -> accepted -> in_progress`; the claim marker lands on
    the second transition, which is where the machine puts it.
    """
    who = D.holder_id()
    state = row["state"]
    done = []
    try:
        stale = _claim_refusal(project_dir, driver, database, row, cfg)
        held_by = [] if stale else _new_predecessors(driver, database, row["task_id"])
    except Exception:
        _give_back_usage_limit_trial(project_dir)       # SEL-290: a fault here leaves the pass, and nothing launched
        raise
    if stale:
        return {"ok": False, "error": stale, "transitions": done, "claimed_by": who}
    if held_by:
        return {"ok": False, "error": HELD_BY_ORDER, "held_by": held_by, "transitions": done, "claimed_by": who}
    try:
        for target in CLAIM_PATH[state]:
            transition_task(project_dir=project_dir, driver=driver, database=database,
                            domain_config=domain_config, artifact_id=row["task_id"],
                            current_state=state, new_state=target, actor=ACTOR,
                            authority="accepted", session_id=session_id,
                            claimed_by=who if target == "in_progress" else None, compare=True)
            done.append(f"{state} -> {target}")
            state = target
    except Exception as exc:                                        # noqa: BLE001
        # Reported, never swallowed. `transition_task` validates every precondition before its
        # first write, so a failure on the first hop left the graph untouched; a failure on the
        # second leaves the task `accepted`, which is an open state the next pass re-evaluates.
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "transitions": done,
                "claimed_by": who}
    return {"ok": True, "error": None, "transitions": done, "claimed_by": who}


def _state_of(driver, database, task_id) -> str | None:
    with driver.session(database=database) as s:
        r = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS state",
                  id=task_id).single()
    return r["state"] if r else None


def block_reason(outcome: str, code, log_rel) -> str:
    """The reason a dispatcher block stores (AD-038-R7): the finish's outcome, its exit code and its log, so the
    task says why it stopped without a reader opening the event store."""
    return f"{D.BLOCK_REASON_PREFIX}{outcome} (exit {code}; log {log_rel})"


def _block(project_dir, driver, database, domain_config, session_id, task_id, state, code,
           log_rel, *, reason: str):
    """Block the task a finish read as `in_progress`. REVIEW-019 F-01: only while it still is. The finish's own records
    wait for the store's lock before this, and `blocked` is what the redrive and the regate take work up from, so a
    withdrawal that landed in between is kept, and said."""
    if state != "in_progress":
        return
    try:
        transition_task(project_dir=project_dir, driver=driver, database=database,
                        domain_config=domain_config, artifact_id=task_id,
                        current_state="in_progress", new_state="blocked", actor=ACTOR,
                        authority="accepted", session_id=session_id, block_reason=reason, compare=True)
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"could not block {task_id[:8]}: {exc}", err=True)


def _stations_mod():
    from seldon.commands import dispatch_stations as ST
    return ST


def _open_huddles(project_dir: Path) -> list:
    from seldon.core import stations as S
    from seldon.core.events import read_events
    return S.open_huddles(read_events(project_dir))


def _station_fields(project_dir: Path, cfg: dict, chosen: dict, events: list | None = None) -> dict:
    """What `dispatch_launched` records for the stations: the premise review (a), R7's inspection reserve and, when
    the session launches with no spend ceiling, `ceiling_absent` with its reason (SEL-116, SEL-105's ruling on factory
    filing `56b7439a`: no event marked such a launch, and 33 ran unseen). The ceiling is the one the stop gate and the
    inspector apply (`stations.spend_ceiling` over the measured floor); it is recorded only when absent."""
    from seldon.core import stations as S
    from seldon.core.events import read_events
    scfg = S.load_stations_config(cfg)
    tokens = (chosen.get("criteria") or {}).get("c4", {}).get("declared_tokens")
    out = {"premises": chosen.get("premises"),
           "inspection_reserve": {"share": scfg["inspection_reserve_share"],
                                  "tokens": int((tokens or 0) * scfg["inspection_reserve_share"])}}
    floor = None
    if tokens is not None:
        floor = S.spend_floor(project_dir, read_events(project_dir) if events is None else events,
                              cfg["poll_interval_s"], scfg["floor_launches"])
    limit = S.spend_ceiling(tokens, scfg["spend_ceiling_factor"], floor)
    if "ceiling_absent" in limit:
        out["ceiling_absent"] = limit["ceiling_absent"]
    return out


@STEPS.timed()
def _premise_holds(project_dir: Path, driver, database) -> dict:
    """Tasks held by an open `premise_false` Issue (c13), read from the event store and the Issue's graph state."""
    from seldon.core.events import read_events

    from seldon.core import stations as S

    def issue_state(issue_id):
        with driver.session(database=database) as s:
            r = s.run("MATCH (i:Issue {artifact_id: $id}) RETURN i.state AS state", id=issue_id).single()
        return r["state"] if r else None

    def premises_of(rel):
        # SEL-065 (AD-038-R47): the task file's premises as they read now; a file gone reads as none, so it holds.
        path = Path(project_dir) / rel
        if not path.is_file():
            return []
        return S.parse_premises(path.read_text(encoding="utf-8", errors="surrogateescape"))["premises"]
    return _stations_mod().premise_holds(read_events(project_dir), issue_state, premises_of)


def _open_premise_waits(project_dir: Path, rows: list) -> dict:
    """`premise_waits` for the tasks still open in `rows`, so a wait of a task since completed is not shown."""
    from seldon.core.events import read_events
    open_ids = {r.get("task_id") for r in rows}
    return {k: v for k, v in premise_waits(read_events(project_dir)).items() if k in open_ids}


def parallel_hold(project_dir: Path, config: dict) -> dict:
    """SEL-065 (factory 5cf5bdaf items 2 and 3): what holds this project's parallel dispatch, as AD-037-R9 reads it.

    `{held_by, stations_not_live, opted_in, line}`: `stations` when a station R9 needs is not live (named), `opt_in`
    when the stations are live and no accepted record opts this project in, `None` when it is opted in. Before this, a
    consumer found the station hold only by reading `stations_live`; an opt-in record written meanwhile is ignored.

    SEL-319 (filing 247702c1): at one lane the loader is asked whether this block would load at the first opt-in's
    count (`dispatch.lanes_refusal`). `two_lanes_refused` is its answer, and the line then carries it whatever else
    holds the project: squiddy was told an opt-in record was all it lacked while the loader refused its count."""
    from seldon.core import qc, stations
    from seldon.core.events import read_events
    live = stations.stations_live()
    # SEL-072 (REVIEW-003 F-14): `stations_live()['worktree']` reads the supervisor's code path (a binding), not a run;
    # the newest `supervisor_inspected` record is the run on record, shown beside it, or said to be absent.
    seen = next((e for e in reversed(read_events(project_dir))
                 if e.get("event_type") == stations.EVENT_SUPERVISOR_INSPECTED), None)
    inspection = None if seen is None else {"event_id": seen.get("event_id"), "timestamp": seen.get("timestamp"),
                                            **{k: (seen.get("payload") or {}).get(k)
                                               for k in ("task_id", "child_session_id", "error")}}
    said = ("no supervisor inspection on record (the worktree station is live by its code path only)"
            if inspection is None else
            f"last supervisor inspection {inspection['timestamp']} ({str(inspection['task_id'] or '')[:8]}"
            + (f", error: {inspection['error']}" if inspection["error"] else "") + ")")
    refused = (D.lanes_refusal(project_dir, config, qc.PARALLEL_FIRST_MAX)
               if qc.configured_max_parallel(config) == HELD_LANES else None)
    if refused:
        said = (f"seldon's loader refuses this project's block at max_parallel: {qc.PARALLEL_FIRST_MAX}, and a refused "
                f"block ends every pass, so do not set it yet: {refused}; {said}")
    down = [k for k, v in live.items() if k != "all" and not v]
    if down:
        return _held_line(config, {
            "two_lanes_refused": refused, "held_by": "stations", "stations_not_live": down, "opted_in": False, "supervisor_inspection": inspection,
            "line": (f"held by the station(s) not live: {', '.join(down)} (AD-037-R9: no opt-in record takes "
                     f"effect until every station is live; `seldon.core.stations.stations_live`); {said}")})
    opted = qc.parallel_opted_in(project_dir, config)
    # SEL-075 (AD-037-R9 as amended, ADDENDUM 10): the demand condition is withdrawn. An opt-in record states this
    # baseline, sets `max_parallel: 2`, and the first window at 2 is compared with it; status shows it both ways.
    base = qc.parallel_baseline(read_events(project_dir))
    measured = qc.baseline_words(base)
    if not opted and qc.repository_name(project_dir) in qc.parallel_opt_ins(qc.parallel_records(project_dir, config)):
        # SEL-083 (REVIEW-006 F-06): opted in, but above the first opt-in's `max_parallel` with no comparison record.
        # SEL-086 (REVIEW-007 F-03): the line leads with what `_pass` then does; SEL-113: it runs at one lane.
        return _held_line(config, {
            "two_lanes_refused": refused, "held_by": "first_max", "stations_not_live": [], "opted_in": False, "supervisor_inspection": inspection,
            "baseline": base,
            "line": (f"the pass runs at one lane until max_parallel is at most {qc.PARALLEL_FIRST_MAX} or "
                     f"a comparison record exists; "
                     f"opted in (AD-037-R9) at max_parallel: {qc.PARALLEL_FIRST_MAX} until a comparison record "
                     f"exists: the same reading recorded {qc.PARALLEL_BASELINE_DAYS} days after the opt-in "
                     f"(AD-037 ADDENDUM 10); configured {qc.configured_max_parallel(config)}; {measured}; {said}")})
    if not opted:
        return _held_line(config, {
            "two_lanes_refused": refused, "held_by": "opt_in", "stations_not_live": [], "opted_in": False,
            "supervisor_inspection": inspection, "baseline": base,
            "line": (("every station is live; held only by the absence of an accepted record anchored at "
                      "AD-037-R9 naming this project (one written now takes effect; " if not refused else
                      "every station is live; held by the loader's refusal below and by the absence of an accepted "
                      "record anchored at AD-037-R9 naming this project (") +
                     "AD-037 ADDENDUM 10: the "
                     "record's statement carries this baseline line as printed here, which SEL-083 checks, and "
                     f"sets max_parallel: {qc.PARALLEL_FIRST_MAX}); "
                     f"{measured}; {said}")})
    return {"two_lanes_refused": refused, "held_by": None, "held_to_one": False, "stations_not_live": [], "opted_in": True,
            "supervisor_inspection": inspection, "baseline": base,
            "line": ("opted in (AD-037-R9); " + ("max_parallel above 1 takes effect; " if not refused else "")
                     + f"compare with the record's baseline "
                     f"(AD-037 ADDENDUM 10): {measured}; {said}")}


def _held_line(config: dict, hold: dict) -> dict:
    """SEL-113: a hold over a configured `max_parallel` above 1 runs the pass at one lane (`_pass`), and its line, the
    one `seldon dispatch status` prints, leads with that. At `max_parallel: 1` nothing is held and the line is as
    before."""
    held = qc.configured_max_parallel(config) > HELD_LANES
    return {**hold, "held_to_one": held,
            "line": (f"held to one lane (the pass runs at max_parallel {HELD_LANES}; AD-037-R9 as amended by SEL-113): "
                     + hold["line"]) if held else hold["line"]}


def concurrency_state(project_dir: Path, config: dict, cfg: dict) -> dict:
    """SEL-098 (AD-034-R45): `optimistic.state` for `seldon dispatch status`. The register is read only under
    `optimistic`, where the opt-in record's baseline is what the reading is compared with."""
    from seldon.core import optimistic as OP
    from seldon.core import qc
    from seldon.core.events import read_events
    if not OP.is_optimistic(cfg):
        return OP.state(project_dir, cfg, [], [])
    return OP.state(project_dir, cfg, read_events(project_dir), qc.parallel_records(project_dir, config))


def premise_waits(events: list) -> dict:
    """SEL-065 (AD-038-R47): `{task_id: payload}` of each task's newest `premise_waiting` refusal not followed by a
    launch or a `premise_false` refusal of it: the waits `seldon dispatch status` shows, with the date each expects to
    end, and the episode station (a) compares a new wait with (one record per episode, as R42's project premises)."""
    from seldon.core import stations as S
    last = {}
    for e in events:
        p = e.get("payload") or {}
        tid = p.get("task_id")
        if not tid:
            continue
        if e.get("event_type") == D.EVENT_REFUSED and p.get("reason") in (S.REFUSED_PREMISE_WAITING,
                                                                          S.REFUSED_PREMISE_FALSE):
            last[tid] = {**p, "since": e.get("timestamp")} if p.get("reason") == S.REFUSED_PREMISE_WAITING else None
        elif e.get("event_type") == D.EVENT_LAUNCHED:
            last[tid] = None
    return {k: v for k, v in last.items() if v}


def launcher_fingerprint(project_dir: Path, rel: str) -> dict:
    """What a launch failure's stderr line can depend on (DISP-001R Part A step 2): the CLI the lock names, the
    dispatcher's own code (the last commit touching the installed `seldon/` package) and the task file's bytes.

    A `launch_failed` task is held while all three are unchanged, because the same launcher given the same task
    writes the same stderr line; any change can make the line differ, so the task is launched again.
    """
    import hashlib

    pkg_root = Path(__file__).resolve().parent.parent.parent
    code = D.git(pkg_root, "log", "-1", "--format=%H", "--", "seldon")
    path = Path(project_dir) / rel
    return {"cli_version": _session_spec(project_dir, rel)["cli_version"],
            "dispatcher_code": code.stdout.strip() if code.returncode == 0 else None,
            "task_file_sha256": hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None}


@STEPS.timed()
def _launch_holds(project_dir: Path) -> dict:
    """Tasks whose newest finish is `launch_failed` with the launcher unchanged since (c15, DISP-001R Part A).

    `{task_id: {stderr_line, finished_at, fingerprint}}`. The hold clears by itself when `launcher_fingerprint`
    differs from the one the failure recorded, so a repeating launcher defect is noticed once and does not loop.
    """
    from seldon.core.events import read_events

    newest: dict[str, dict] = {}
    for e in read_events(project_dir):
        if e.get("event_type") == D.EVENT_FINISHED:
            newest[(e.get("payload") or {}).get("task_id")] = e
    holds = {}
    for task_id, e in newest.items():
        p = e.get("payload") or {}
        if p.get("outcome") != "launch_failed" or not p.get("source_file"):
            continue
        now = launcher_fingerprint(project_dir, p["source_file"])
        if now == p.get("fingerprint"):
            holds[task_id] = {"stderr_line": p.get("stderr_line"), "finished_at": e.get("timestamp"),
                              "fingerprint": now}
    return holds


def environment_lines(leases: dict, verb: str) -> list:
    """One line per producer lease for a person (SEL-043, AD-037-R17): who holds it, on which task, in which phase,
    since when, why it holds this project or not, and the running gate's progress (wall time, AD-037-R21)."""
    out = []
    for name in sorted(leases):
        h = leases[name]
        line = (f"{name}: {h.get('holder')} {verb} it, task {str(h.get('task') or 'none')[:8]}, phase "
                f"{h.get('phase') or 'unrecorded'} since {h.get('phase_since') or h.get('acquired_at')}; {h.get('why')}")
        g = h.get("gate")
        if g:
            wall, age = g.get("elapsed_wall_s"), g.get("last_output_age_s")
            ran = "?" if wall is None else f"{wall / 60:.0f} min"
            last = "never" if age is None else f"{age:.0f} s ago"
            state = "finished" if g.get("finished") else "running"
            line += (f"; gate {g.get('call_site')} {state} {ran} (wall), {g.get('lines')} line(s) in {g.get('log')}, "
                     f"last output {last}" + (f": {g['last_line']}" if g.get("last_line") else ""))
        out.append(line)
    return out


def _premise_review(project_dir, config, driver, database, domain_config, session_id, cfg, row, dry_run) -> dict:
    """Station (a) for one eligible task, with its refusal: `environment_in_flight` once per sibling lease
    acquisition (a standing condition, recorded where it begins), `premise_false` with an Issue naming the
    premise. A dry run reviews and records nothing."""
    from seldon.core import stations as S
    review = _stations_mod().premise_review(project_dir, config, cfg, row)
    if not dry_run and (review.get("environment") or {}).get("outcome") == "true":
        _environment_cleared(project_dir, cfg)
    if review["ok"] or dry_run:
        if not review["ok"]:
            click.echo(f"dry run: {row['task_id'][:8]} would be refused on its premises", err=True)
        return review
    env = review["environment"]
    if env["outcome"] != "true":
        acquisitions = {n: h.get("acquired_at") for n, h in env["held"].items()}
        # SEL-043 (AD-037-R17): once per holding WINDOW, not per acquisition: a serial producer's one lease holds in
        # its pass and again in its merge, with its session and gate between, and each window is a refusal of its own.
        windows = {n: h.get("phase_since") for n, h in env["held"].items()}
        seen = _last_payload(project_dir, D.EVENT_REFUSED,
                             where=lambda p: p.get("reason") == S.REFUSED_ENVIRONMENT_IN_FLIGHT
                             and p.get("acquisitions") == acquisitions and p.get("windows") == windows)
        if seen is None:
            _emit(project_dir, session_id, D.EVENT_REFUSED,
                  {"task_id": row["task_id"], "reason": S.REFUSED_ENVIRONMENT_IN_FLIGHT, "held": env["held"],
                   "acquisitions": acquisitions, "windows": windows})
            _record_and_push(project_dir, config, cfg)
        for line in environment_lines(env["held"], "holds"):
            click.echo(f"refused: {S.REFUSED_ENVIRONMENT_IN_FLIGHT}: {line}", err=True)
        _environment_wait(project_dir, session_id, cfg, env["held"])
        return review
    review = _premise_timeouts(project_dir, session_id, cfg, row, review)
    false = review["false"]
    if not false and review.get("waiting"):
        expired = _premise_wait_expired(project_dir, cfg, row, review["waiting"])
        if expired is None:
            _premise_wait(project_dir, config, session_id, cfg, row, review["waiting"])
            return review
        # SEL-070 (REVIEW-002 F-02, AD-038-R27 as amended by ADDENDUM 20): the wait passed its timeout, so its premises
        # are false now, with the Issue R6 (a) requires; c13 holds the task on it until a person resolves it.
        false = [{**w, "outcome": S.WAIT_EXPIRED, "waited_since": expired} for w in review["waiting"]]
        review = {**review, "false": false}
    names = "; ".join(f"line {f.get('line')}: {f.get('statement')} ({f.get('outcome')})" for f in false)
    held = _open_premise_issue(project_dir, driver, database, row["task_id"], false)
    if held is not None:
        # SEL-070 (REVIEW-002 F-03): one Issue per premise episode. The same premises are false since the last
        # refusal, no launch came between, and its Issue is open: that Issue still names them, so none is filed again.
        click.echo(f"refused {row['task_id'][:8]}: {S.REFUSED_PREMISE_FALSE}: {names} (held on open Issue "
                   f"{str(held)[:8]})", err=True)
        return review
    issue_id = _file_premise_issue(project_dir, driver, database, domain_config, session_id, row, names)
    _emit(project_dir, session_id, D.EVENT_REFUSED,
          {"task_id": row["task_id"], "reason": S.REFUSED_PREMISE_FALSE, "issue_id": issue_id,
           "false": [{k: f.get(k) for k in ("line", "statement", "kind", "command", "outcome")} for f in false],
           "source_file": row["source_file"]})
    click.echo(f"refused {row['task_id'][:8]}: {S.REFUSED_PREMISE_FALSE}: {names} (Issue {str(issue_id)[:8]})",
               err=True)
    return review


def _premise_timeouts(project_dir, session_id, cfg, row, review: dict) -> dict:
    """SEL-072 (REVIEW-003 F-20, AD-038-R27 as amended by AD-038 ADDENDUM 21): a premise whose check timed out gave no
    reading. Since SEL-070 it was `unrunnable` at once (an Issue, and c13's hold), so one slow pass under load needed a
    person. Now each pass's timeouts are recorded with their consecutive count (`premise_timed_out`), and a premise is
    `unrunnable` only at `dispatch.stations.premise_timeouts_before_unrunnable` consecutive timeouts in one episode;
    before that it waits as a launch premise that does not hold yet waits (no Issue, run again next pass). A pass on
    which every check gave a reading ends the streaks (recorded once, with empty `counts`). Prior art: Kubernetes'
    probe `failureThreshold` (a probe is failed only after that many consecutive failures)."""
    from seldon.core import stations as S
    from seldon.core.events import fold
    prior = fold(project_dir, S.all_premise_timeout_streaks).get(row["task_id"], {})
    timed = [r for r in review["false"] if S.timed_out_premise(r)]
    if not timed:
        if prior:
            _emit(project_dir, session_id, S.EVENT_PREMISE_TIMED_OUT, {"task_id": row["task_id"], "counts": {}})
        return review
    counts = {S.premise_key(r): prior.get(S.premise_key(r), 0) + 1 for r in timed}
    _emit(project_dir, session_id, S.EVENT_PREMISE_TIMED_OUT,
          {"task_id": row["task_id"], "counts": counts, "source_file": row["source_file"]})
    limit = S.load_stations_config(cfg)["premise_timeouts_before_unrunnable"]
    unrunnable = [{**r, "timeouts": counts[S.premise_key(r)]} for r in timed if counts[S.premise_key(r)] >= limit]
    waiting = [{**r, "outcome": S.WAITING, "until": S.premise_until(r), "timeouts": counts[S.premise_key(r)]}
               for r in timed if counts[S.premise_key(r)] < limit]
    for w in waiting:
        click.echo(f"waiting {row['task_id'][:8]}: line {w.get('line')}: {w.get('statement')} timed out "
                   f"({w['timeouts']} of {limit} consecutive before it is unrunnable)", err=True)
    return {**review, "false": [r for r in review["false"] if not S.timed_out_premise(r)] + unrunnable,
            "waiting": (review.get("waiting") or []) + waiting}


def _premise_wait(project_dir, config, session_id, cfg, row, waiting: list) -> None:
    """SEL-065 (factory 009d7ff2, AD-038-R47 amending R27): a task whose only unmet premises are launch premises that do
    not hold yet waits. One `dispatch_refused` (reason `premise_waiting`) per episode of the same premises waiting, no
    Issue and no stuck streak; station (a) runs the premises again on every pass and the task launches on the first
    pass where they hold. Prior art: Airflow's sensors in `mode="reschedule"` (a condition not yet true releases its
    slot and is poked again; it fails only at its timeout) and SQL-92 deferred constraints (R27's own)."""
    from seldon.core import stations as S
    from seldon.core.events import fold
    rows = [{k: w.get(k) for k in ("line", "statement", "kind", "command", "at", "until")} for w in waiting]
    shown = "; ".join(f"line {w['line']}: {w['statement']}" + (f" (until {w['until']})" if w.get("until") else "")
                      for w in rows)
    prior = fold(project_dir, premise_waits).get(row["task_id"])
    if prior is None or [(w.get("line"), w.get("statement")) for w in prior.get("waiting") or []] != \
            [(w["line"], w["statement"]) for w in rows]:
        _emit(project_dir, session_id, D.EVENT_REFUSED,
              {"task_id": row["task_id"], "reason": S.REFUSED_PREMISE_WAITING, "waiting": rows,
               "source_file": row["source_file"]})
        _record_and_push(project_dir, config, cfg)
    click.echo(f"waiting {row['task_id'][:8]}: {S.REFUSED_PREMISE_WAITING}: {shown}; run again next pass "
               f"(AD-038-R47, no Issue)", err=True)


def _premise_wait_expired(project_dir, cfg, row, waiting: list) -> str | None:
    """SEL-070 (REVIEW-002 F-02): the start of this task's wait when the same premises have waited past
    `dispatch.stations.premise_wait_timeout_s` (from the later of the episode's first record and the date a premise
    names), else None. A changed set of waiting premises is a new episode, so its clock starts again."""
    from datetime import datetime, timezone

    from seldon.core import stations as S
    from seldon.core.events import fold
    prior = fold(project_dir, premise_waits).get(row["task_id"])
    if prior is None or [(w.get("line"), w.get("statement")) for w in prior.get("waiting") or []] != \
            [(w.get("line"), w.get("statement")) for w in waiting]:
        return None
    timeout = S.load_stations_config(cfg)["premise_wait_timeout_s"]
    now = datetime.now(timezone.utc)
    if all(not S.premise_wait_expired(prior.get("since"), w.get("until"), timeout, now) for w in waiting):
        return None
    return prior.get("since")


def _open_premise_issue(project_dir, driver, database, task_id: str, false: list) -> str | None:
    """SEL-070 (REVIEW-002 F-03): the open Issue of this task's newest `premise_false` refusal, when that refusal named
    the same premises with the same outcomes and no launch came after it; else None (a new episode files its own)."""
    from seldon.core import stations as S
    from seldon.core.events import read_events
    last = None
    for e in read_events(project_dir):
        p = e.get("payload") or {}
        if p.get("task_id") != task_id:
            continue
        if e.get("event_type") == D.EVENT_REFUSED and p.get("reason") == S.REFUSED_PREMISE_FALSE:
            last = p
        elif e.get("event_type") == D.EVENT_LAUNCHED:
            last = None
    if not last or not last.get("issue_id"):
        return None

    def key(rows):
        return [(f.get("line"), f.get("statement"), f.get("outcome")) for f in rows or []]
    if key(last.get("false")) != key(false):
        return None
    with driver.session(database=database) as s:
        rec = s.run("MATCH (i:Issue {artifact_id: $id}) RETURN i.state AS state", id=last["issue_id"]).single()
    return last["issue_id"] if rec and rec["state"] in S.ISSUE_OPEN_STATES else None


def _environment_wait(project_dir, session_id, cfg, held: dict) -> bool:
    """SEL-058 (AD-037-R23): count one pass of a wait on producer leases in the stuck streak, as a standing condition
    of the project (`dispatcher:environment_in_flight`), one streak per holding window. At its threshold
    (`ENVIRONMENT_WAIT_PASSES_DEFAULT` unless the project names the criterion) it writes one `dispatch_stuck` and runs
    `notify` once. hazbrief's queue waited about 100 minutes on seldon's lease on 2026-11-24 and nothing told a person;
    the one `dispatch_refused` per window is a record, not a bell."""
    windows = {n: h.get("phase_since") or h.get("acquired_at") for n, h in held.items()}
    detail = {"held": {n: {k: h.get(k) for k in ("holder", "task", "phase", "phase_since", "acquired_at")}
                       for n, h in held.items()}}
    lines = "; ".join(environment_lines(held, "holds"))
    return _standing_streak(project_dir, session_id, cfg, QS.REFUSED_ENVIRONMENT_IN_FLIGHT,
                            json.dumps(windows, sort_keys=True), detail,
                            remedy=f"this project's launches wait on {lines}. It clears when the holder's window "
                                   f"ends; a holder that is stuck is that project's to clear")


def _environment_cleared(project_dir, cfg) -> None:
    """The first reviewed pass with no producer lease in its way ends the wait's streak (AD-037-R23)."""
    _standing_cleared(project_dir, cfg, QS.REFUSED_ENVIRONMENT_IN_FLIGHT)


def _file_premise_issue(project_dir, driver, database, domain_config, session_id, row, names) -> str | None:
    """The Issue AD-037-R6 (a) requires: it names the false premise, and while it is open the task waits (c13)."""
    from seldon.core.artifacts import create_artifact
    return create_artifact(
        project_dir=project_dir, driver=driver, database=database, domain_config=domain_config,
        artifact_type="Issue",
        properties={"name": f"premise_false: {Path(row['source_file']).stem}"[:200],
                    "description": (f"Station (a) refused {row['source_file']} ({row['task_id']}) before launch: "
                                    f"{names}. Correct the premise (or the task) and resolve this Issue; the task "
                                    f"waits while it is open (AD-037-R6 a, QC-002)."),
                    "issue_type": "factual_error", "importance": "high", "urgency": "high",
                    "detection_method": "automated_check", "target": "data"},
        actor=ACTOR, authority="accepted", session_id=session_id)


@dispatch_group.group("lease")
def lease_group():
    """The single-instance lease."""


@lease_group.command("reap")
@click.option("--task", "task_stem", default=None,
              help="reap a worktree task's lease (`<lease_dir>/<stem>.lock`, SEL-004) instead "
                   "of the pass lease")
def lease_reap(task_stem):
    """Release a lease whose holder is gone. **Refuses while the holder PID is alive.**

    Operator-only and PID-gated, never age-gated: DD-022's orphan-reap rule adopted unchanged.
    An age threshold releases a lease a healthy long-running holder still needs, and two
    dispatchers believing they are one is the defect the lease exists for.
    """
    project_dir, config, driver, database, _dc, _sid = _open_project()
    driver.close()
    cfg = D.load_dispatch_config(project_dir, config)
    path = (D.worktree_lease_path(project_dir, cfg, task_stem) if task_stem
            else D.config_path(project_dir, cfg["lease_file"]))
    out = D.reap_lease(path)
    click.echo(json.dumps(out, indent=1))
    if not out["reaped"] and out["reason"] == "holder_alive":
        raise SystemExit(1)


@lease_group.command("show")
def lease_show():
    """The lease body, as it stands. Takes no lock."""
    project_dir, config, driver, database, _dc, _sid = _open_project()
    driver.close()
    cfg = D.load_dispatch_config(project_dir, config)
    click.echo(json.dumps(D.read_lease(D.config_path(project_dir, cfg["lease_file"])) or
                          {"lease": "free"}, indent=1))


# The worktree supervisor (`seldon dispatch supervise`, SEL-004) registers itself on
# `dispatch_group` when its module is imported; imported last because it imports this module.
from seldon.commands import dispatch_worktree as _dispatch_worktree  # noqa: E402,F401
from seldon.commands import dispatch_main_run as _dispatch_main_run  # noqa: E402,F401
from seldon.commands import dispatch_next_pass as _dispatch_next_pass  # noqa: E402,F401
# The stations' commands (QC-002, AD-037-R6), so that the group holds them whenever this module is loaded.
from seldon.commands import dispatch_stations as _dispatch_stations  # noqa: E402,F401


# =============================================================================== SEL-054: gates before every launch

#: The project-premise episode's state, beside the lease as the other standing conditions' are (gitignored).
PROJECT_PREMISE_STATE_FILE = "dispatch_project_premise.json"


def _limits_spec(project_dir: Path, cfg: dict) -> tuple:
    """The limits this project's launch line sets, as the controls try them, and the stations config they read."""
    from seldon.core import controls as CT
    scfg = QS.load_stations_config(cfg)
    hook = _session_settings(project_dir, cfg)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    return CT.limits_spec(hook, CT.guard_paths(cfg), scfg), scfg


def try_limits(project_dir: Path, cfg: dict) -> dict:
    """Every limit this project's launch line sets, tried by its planted request (AD-038-R45), through the sessions port
    as a pass tries them: the real probe, unless a test's scaffold installed the stand-in (SEL-320)."""
    from seldon.core import sessions_port as SP
    spec, scfg = _limits_spec(project_dir, cfg)
    return SP.for_project(project_dir).try_limits(spec, scfg, Path(project_dir))


def _controls_state_path(project_dir, cfg) -> Path:
    from seldon.core import controls as CT
    return D.config_path(project_dir, cfg["lease_file"]).parent / CT.STATE_FILE


def _record_limits(project_dir, session_id, cfg, spec: dict, out: dict, by: str) -> dict:
    """Write the controls' state a pass reads, and one `limits_tried` per fingerprint and outcome (AD-038-R45 as amended
    by ADDENDUM 17). Shared by the pass's gate and `seldon dispatch controls`, so the command's result is the state the
    next pass reads (REVIEW-001 F-05: the command wrote nothing, so running it cleared nothing)."""
    from seldon.core import controls as CT
    path = _controls_state_path(project_dir, cfg)
    prior = _read_state(path)
    state = {"fingerprint": out["fingerprint"], "ok": out["ok"], "retry": out["retry"], "tried_at": _now(),
             "by": by, "failed": out["failed"], "untried": out["untried"],
             # SEL-070 (REVIEW-002 F-04): the reach the guard is known not to have, said beside its `ok`.
             "known_gaps": [{k: r.get(k) for k in ("path", "spelling")} for r in out.get("known_gaps") or []]}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=1, default=str) + "\n", encoding="utf-8")
    if (prior.get("fingerprint"), prior.get("ok"), bool(prior.get("retry"))) != \
            (out["fingerprint"], out["ok"], out["retry"]):
        _emit(project_dir, session_id, CT.EVENT_LIMITS_TRIED,
              {"fingerprint": out["fingerprint"], "ok": out["ok"], "retry": out["retry"], "by": by,
               "rows": out["rows"], "spec": spec})
    return state


def _controls_gate(project_dir, config, session_id, cfg, dry_run) -> bool:
    """AD-038-R45 (amended by ADDENDUM 17): the limits are tried when their fingerprint is new or the last try could
    not run; a failed control refuses every launch, an untried one refuses this pass only.

    One `limits_tried` per fingerprint and outcome (a standing condition is recorded where it begins), and each
    refusal joins the stuck streak under its own reason so it rings once. A dry run reads the last result and writes
    nothing."""
    from seldon.core import controls as CT
    spec, scfg = _limits_spec(project_dir, cfg)
    fp = CT.spec_fingerprint(spec)
    state = _read_state(_controls_state_path(project_dir, cfg))
    if state.get("fingerprint") != fp or state.get("retry"):
        if dry_run:
            click.echo(f"dry run: the launch line's limits ({fp}) have not been tried; a pass tries them first")
            return True
        # SEL-184 (AD-041-R3, plan item 1): the probe is reached through the sessions port. In production the port is
        # always the real adapter, today's `controls.try_limits`; a whole-pass test's scaffold installs the stand-in,
        # which hands the same plants to the same tool gate in process.
        from seldon.core import sessions_port as SP
        out = SP.for_project(project_dir).try_limits(spec, scfg, Path(project_dir))
        state = _record_limits(project_dir, session_id, cfg, spec, out, by="pass")
        if not out["ok"]:
            # Nothing launches, so nothing else commits it. A pass whose limits held commits the line with its launch.
            _record_and_push(project_dir, config, cfg)
    if state.get("ok"):
        if not dry_run:
            _standing_cleared(project_dir, cfg, CT.REFUSED_CONTROL_FAILED)
            _standing_cleared(project_dir, cfg, CT.REFUSED_CONTROL_UNTRIED)
        return True
    if state.get("retry"):
        names = "; ".join(f"{r.get('limit')} {r.get('spelling') or ''}: {r.get('error')}"
                          for r in state.get("untried") or [])
        click.echo(f"refused: {CT.REFUSED_CONTROL_UNTRIED}: a planted control could not be run ({names}); this pass "
                   f"launches nothing and the next tries again (AD-038-R45 as amended by ADDENDUM 17)", err=True)
        if not dry_run:
            _standing_streak(project_dir, session_id, cfg, CT.REFUSED_CONTROL_UNTRIED, identity=fp,
                             detail={"fingerprint": fp, "untried": state.get("untried")},
                             remedy="the controls' harness failed, not a limit: see the error named; "
                                    "`seldon dispatch controls` tries them now")
        return False
    names = "; ".join(f"{r.get('limit')} {json.dumps(r.get('request'), default=str)[:120]}: "
                      f"{r.get('error') or r.get('output') or 'went through'}" for r in state.get("failed") or [])
    click.echo(f"refused: {CT.REFUSED_CONTROL_FAILED}: a limit the launch line sets let its planted request "
               f"through ({names}); nothing launches until the limits change and hold (AD-038-R45; "
               f"`seldon dispatch controls` tries them now)", err=True)
    if not dry_run:
        _standing_streak(project_dir, session_id, cfg, CT.REFUSED_CONTROL_FAILED, identity=fp,
                         detail={"fingerprint": fp, "failed": state.get("failed")},
                         remedy="fix the limit named and run `seldon dispatch controls`")
    return False


def _project_premise_gate(project_dir, config, session_id, cfg, dry_run) -> bool:
    """AD-038-R42: `dispatch.premises`, evaluated before any launch. A false one refuses this pass's launches and names
    itself and its check's output; one `dispatch_refused` per episode (the same premises false), the stuck streak, no
    Issue; the first pass on which every premise holds ends the episode. Nothing here touches a running session, a
    merge or a redrive: they ran earlier in the pass.

    A project premise's outcome is the task premises' (`stations.check_outcome`: a check killed at its timeout is
    `unrunnable`), but a timeout is not counted toward `premise_timeouts_before_unrunnable` here, as station (a) counts
    it (SEL-077, REVIEW-004 F-06). That count exists because a task premise that is unrunnable files an Issue and c13
    holds the task until a person resolves it, so one slow pass under load needed a person (AD-038 ADDENDUM 21). A
    project premise files no Issue and holds nothing: whatever its outcome, this pass launches nothing and the next
    pass runs the check again, which is already the wait ADDENDUM 21 gives a timed-out task premise. Its escalation is
    the stuck streak below, which rings after `stuck_after_passes` consecutive refused passes of one episode: the same
    consecutive-pass threshold (Kubernetes' probe `failureThreshold`), counted where this path escalates. Counting
    timeouts here as well would only delay that alarm."""
    from seldon.core import lane as LN
    premises = cfg.get(LN.PREMISES_KEY) or []
    if not premises:
        return True
    scfg = QS.load_stations_config(cfg)
    review = LN.review_project_premises(premises, QS.run_check, Path(project_dir), scfg["check_timeout_s"],
                                        **QS.interpreter_kw(scfg))
    path = D.config_path(project_dir, cfg["lease_file"]).parent / PROJECT_PREMISE_STATE_FILE
    if review["outcome"] == "true":
        if not dry_run:
            _standing_cleared(project_dir, cfg, LN.REFUSED_PROJECT_PREMISE, path)
        return True
    identity = LN.episode_identity(review)
    for f in review["false"]:
        click.echo(f"refused: {LN.REFUSED_PROJECT_PREMISE}: {f['statement']} ({f['outcome']}"
                   f"{', timed out' if f.get('timed_out') else ''}, exit "
                   f"{f['exit_code']}): `{f['command']}`: {f['output']}", err=True)
    if dry_run:
        return False
    state = _read_state(path)
    if state.get("identity") != identity:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"identity": identity, "first_seen": _now(), "passes": 1}, indent=1) + "\n",
                        encoding="utf-8")
        _emit(project_dir, session_id, D.EVENT_REFUSED,
              {"task_id": None, "reason": LN.REFUSED_PROJECT_PREMISE, "false": review["false"]})
        _record_and_push(project_dir, config, cfg)
    else:
        state["passes"] = int(state.get("passes", 0)) + 1
        path.write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    _standing_streak(project_dir, session_id, cfg, LN.REFUSED_PROJECT_PREMISE, identity=identity,
                     detail={"false": review["false"]},
                     remedy="the project's premise is false (seldon.yaml dispatch.premises); launches resume when "
                            "its check passes")
    return False


#: SEL-155: `outcome_detail` of a pass `refused` because the account's usage limit is refused until a time ahead.
USAGE_LIMIT_DETAIL = "usage_limit"


def _usage_limit_holds(project_dir, cfg, dry_run) -> dict | None:
    """SEL-155 (AD-038-R54): the refused usage limit that holds every launch on this machine, or None.

    Read from the machine's record (`seldon.core.usage_limit.record_path`), which the finish of any repository's
    refused launch writes, so one refusal holds every dispatcher, not one per repository. When it holds, the pass says
    so on stdout and records `refused` with detail `usage_limit` and the limit (its type, `resets_at`, who read it,
    its trials and the next trial's time) in `.seldon/dispatch_last_pass.json`. A standing condition: no event (DN-006
    decision 7). A record that cannot be read holds nothing and is printed every pass it lasts: a launch into the limit
    is then classed and redriven at its reset as before, which costs one launch, while a hold on an unreadable file
    could stop dispatch for good.

    SEL-237 (AD-038 ADDENDUM 28): once every `refresh.usage_limit_trial_every_s` the hold lets this pass's first launch
    through as its trial (:func:`_usage_limit_gate`); then this returns None and the pass goes on to its other gates,
    and claims the trial just before it launches (:func:`_usage_limit_claimed`, SEL-273)."""
    return _usage_limit_gate(project_dir, cfg, dry_run)["held"]


def _usage_limit_gate(project_dir, cfg, dry_run) -> dict:
    """SEL-237: ``{held, trial}``: the record that holds this pass, or None; and whether this pass's first launch would
    be the hold's trial. An interval that cannot be read holds with no trial and says so, as before SEL-237: the trial
    is a release of R54's hold, never a default.

    SEL-273 (REVIEW-016 F-07): this only reads. It claimed the trial, and a repository whose launch gates or premises
    then refused used the machine's one trial each interval and launched nothing, so a stale limit held every
    repository past the bound AD-038-R56 states. The claim is :func:`_usage_limit_claimed`, at the launch."""
    return _usage_limit_read(project_dir, cfg, dry_run, claim=False)


def _usage_limit_claimed(project_dir, cfg) -> bool:
    """SEL-273 (AD-038-R56): may this pass launch now? The hold is read again and, when its trial is due, claimed for
    this repository, in one step under the record's lock (check-then-act in one locked step, MITRE CWE-367): the last
    thing each launching path does before its launch. False when the hold now stands, because another repository took
    the trial or a limit was refused since this pass's gate: the pass launches nothing, and says and records it as the
    gate does. A record that cannot be read holds nothing, as at the gate."""
    return _usage_limit_read(project_dir, cfg, dry_run=False, claim=True)["held"] is None


@STEPS.timed("usage_limit")
def _usage_limit_read(project_dir, cfg, dry_run, claim: bool) -> dict:
    """One reading of the hold for :func:`_usage_limit_gate` (`claim` False) and :func:`_usage_limit_claimed`."""
    from seldon.core import usage_limit as UL
    project = _trial_project(project_dir)
    try:
        every = UL.trial_every_s()
    except UL.UsageLimitError as exc:
        every = None
        click.echo(f"usage limit: no trial ({exc})", err=True)
    try:
        got = (UL.hold(project=project, every_s=every, claim=claim) if every
               else _no_trial(UL.in_force()))
    except UL.UsageLimitError as exc:
        click.echo(f"usage limit: the machine's record could not be read ({exc}); launches are not held", err=True)
        return {"held": None, "trial": False}
    if got is None:
        return {"held": None, "trial": False}
    held = got["record"]
    src = held.get("source") or {}
    head = (f"usage limit: {held.get('rate_limit_type')} refused until {held.get('resets_at')} (read by "
            f"{Path(str(src.get('project') or '?')).name} {str(src.get('task_id') or '')[:8]})")
    if got["trial"]:
        if claim:
            return {"held": None, "trial": True}                        # said at the gate
        click.echo(f"{head}; this pass's first launch is the hold's trial {int(held.get('trials') or 0) + 1} "
                   f"(AD-038 ADDENDUM 28): served, it retires the record; refused, the hold stands")
        return {"held": None, "trial": True}
    click.echo(f"{head}; nothing is launched until then (AD-038-R54); next trial at "
               f"{got.get('next_trial_at') or 'none (no interval)'}, {int(held.get('trials') or 0)} so far")
    _record_outcome(project_dir, cfg, "refused", detail=USAGE_LIMIT_DETAIL, dry_run=dry_run,
                    usage_limit={**{k: held.get(k) for k in ("rate_limit_type", "resets_at", "recorded_at", "source",
                                                             "first_recorded_at", "trials")},
                                 "next_trial_at": got.get("next_trial_at")})
    return {"held": held, "trial": False}


def _no_trial(rec: dict | None) -> dict | None:
    return None if rec is None else {"record": rec, "trial": False, "next_trial_at": None}


def _trial_project(project_dir) -> str:
    """The repository a trial is claimed and bound for: one spelling in both places."""
    return str(Path(project_dir).resolve())


def _give_back_usage_limit_trial(project_dir) -> None:
    """SEL-290 (AD-038-R56): the claim this process made of the hold's trial launched nothing, so the trial is due again
    (`usage_limit.give_back_trial`; nothing when there was none). Said, never raised: the refusal it follows must still
    be recorded, and a trial that is not given back costs one interval, as before."""
    from seldon.core import usage_limit as UL
    try:
        if UL.give_back_trial(project=_trial_project(project_dir)):
            click.echo("usage limit: the hold's trial is given back: the claim it was taken for launched nothing")
    except (UL.UsageLimitError, OSError) as exc:
        click.echo(f"usage limit: the trial could not be given back ({type(exc).__name__}: {exc})", err=True)


def _bind_usage_limit_trial(project_dir, task_id: str, child_session_id: str) -> dict | None:
    """SEL-237: name this launch as the hold's trial when its repository claimed one and has bound none yet. Said on
    stdout when it is; a record that cannot be read binds nothing (its hold already printed why)."""
    from seldon.core import usage_limit as UL
    try:
        trial = UL.bind_trial(project=_trial_project(project_dir), task_id=task_id,
                              child_session_id=child_session_id)
    except (UL.UsageLimitError, OSError) as exc:
        click.echo(f"usage limit: the trial could not be bound to {task_id[:8]} ({type(exc).__name__}: {exc})",
                   err=True)
        return None
    if trial is not None:
        click.echo(f"usage limit: {task_id[:8]}'s launch is the hold's trial (AD-038 ADDENDUM 28)")
    return trial


def _observe_usage_limit_trial(project_dir, session_id, task_id: str, child_session_id: str, log_path,
                               offset: int) -> dict | None:
    """SEL-237: when this session is the hold's bound trial and a model has served it, retire the record and write
    `usage_limit_lifted` to this repository's store. Total: a failure is said on stderr and the session goes on."""
    from seldon.core import usage_limit as UL
    from seldon.commands import dispatch_worktree as W
    try:
        # The record first: the session's log is read only while this session is the bound trial.
        if ((UL.read_record() or {}).get("trial") or {}).get("child_session_id") != child_session_id:
            return None
        lift = UL.observe_trial(child_session_id=child_session_id, lines=W._segment(Path(log_path), offset),
                                repository=Path(project_dir).name, task_id=task_id)
        if lift is None:
            return None
        _emit(project_dir, session_id, UL.EVENT_LIFTED, {"task_id": task_id, "child_session_id": child_session_id,
                                                         **lift})
    except Exception as exc:                                        # noqa: BLE001 - said; never ends a session
        click.echo(f"usage limit: the trial of {task_id[:8]} was not read ({type(exc).__name__}: {exc})", err=True)
        return None
    click.echo(f"usage limit: the trial {task_id[:8]} was served; the record is retired ({lift['lifted_to']}; held "
               f"{lift['held_s']} s, {lift['trials']} trial(s), stale {lift['stale_s']} s)")
    return lift


def _trial_watch(inspector, project_dir, session_id, task_id: str, child_session_id: str, log_path, offset: int):
    """SEL-237: the session's inspector, reading first whether this session is the hold's trial and has been served,
    so a served trial retires the record within one poll of its first model turn, not at its finish."""
    state = {"done": False}

    def watch():
        if not state["done"] and _observe_usage_limit_trial(project_dir, session_id, task_id, child_session_id,
                                                            log_path, offset) is not None:
            state["done"] = True
        return inspector() if inspector is not None else {}
    return watch


@STEPS.timed()
def _launch_gates(project_dir, config, session_id, cfg, dry_run) -> bool:
    """SEL-054: the project's own conditions on any launch, before a claim. All are standing conditions."""
    return (_project_premise_gate(project_dir, config, session_id, cfg, dry_run)
            and _controls_gate(project_dir, config, session_id, cfg, dry_run))


def _hive_env(project_dir: Path, config: dict, cfg: dict, session_id, task_id: str, name: str | None,
              child_session_id: str) -> dict:
    """AD-038-R43: mint the session's board identity, record its name and fingerprint, return the env it adds."""
    from seldon.core import hive as HV
    project = ((config or {}).get("project") or {}).get("name") or Path(project_dir).resolve().name
    minted = HV.mint(cfg.get("hive"), project=project, task_id=task_id, task_name=name,
                     session_id=child_session_id, cwd=Path(project_dir))
    if minted is None:
        return {}
    _emit(project_dir, session_id, HV.EVENT_SESSION_IDENTITY,
          HV.record(minted, task_id=task_id, child_session_id=child_session_id))
    if not minted["ok"]:
        click.echo(f"session identity not minted for {task_id[:8]}: {minted['error']}; it launches without "
                   f"{HV.ENV_TOKEN} (a board is context, never a gate: AD-038-R43)", err=True)
    return HV.session_env(minted, project=project, task_id=task_id)


@dispatch_group.command("controls")
def dispatch_controls():
    """Try every limit the launch line sets with its planted requests (AD-038-R45) and write the state the next pass
    reads; exit 2 if one goes through, 3 if a plant could not be run."""
    from seldon.core import controls as CT
    project_dir = Path.cwd().resolve()
    while not (project_dir / "seldon.yaml").is_file() and project_dir != project_dir.parent:
        project_dir = project_dir.parent
    if not (project_dir / "seldon.yaml").is_file():
        raise click.ClickException("no seldon.yaml at or above the working directory")
    cfg = D.load_dispatch_config(project_dir)
    spec, scfg = _limits_spec(project_dir, cfg)
    out = CT.try_limits(spec, scfg, Path(project_dir))
    # SEL-062 (F-05): the command's result is the state a pass reads, so a fixed limit clears here, not at the next
    # change to seldon.yaml.
    _record_limits(project_dir, None, cfg, spec, out, by="controls")
    for r in out["rows"]:
        # SEL-115: an `admit` plant holds when it goes through and fails when it is refused.
        verdict = ("untried" if r.get("refused") is None else
                   ("FAILED" if CT._went_wrong(r) else
                    ("admitted" if r.get("admit") else ("held" if r["refused"] else "GAP"))))
        req = r.get("request")
        why = r.get("error") or r.get("why")
        label = f"{r['limit']}{'/' + r['spelling'] if r.get('spelling') else ''}"
        click.echo(f"{verdict:8} {label:28} {json.dumps(req, default=str)[:140] if req else ''}"
                   + (f"  ({why})" if why else ""))
    summary = ("every tried limit held" if out["ok"] else
               ("UNTRIED: a plant could not be run" if out["retry"] else "FAILED"))
    if out.get("known_gaps"):
        summary += (f"; {len(out['known_gaps'])} known gap(s) went through, as AD-038-R44 claims ordinary reach only "
                    f"(the complete form is PL-018)")
    click.echo(f"limits fingerprint {out['fingerprint']}: {summary}")
    if not out["ok"]:
        sys.exit(3 if out["retry"] else 2)
