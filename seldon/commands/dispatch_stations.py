"""AD-037-R6's stations at the dispatcher and the session's side of them (QC-002).

    seldon dispatch part-complete --part A     the session, at each Part boundary (station c)
    seldon dispatch boundary                   the session, at each loop boundary: halt if a stop is written
    seldon dispatch first-article --loop L --output P [--wait]     the session, after a loop's first unit (b)
    seldon dispatch stop <task> [--hard] --reason R                the operator's andon (d)
    seldon dispatch huddle <task> --reading R --cause C --gate G   FC-29's record; `--id` fills an open one (d)
    seldon dispatch inspect [<task>]           one inspection now, as the dispatcher's pass runs it
    seldon dispatch stop-gate --project P      the session's Stop hook: run declared Parts' checks (FRICTION-002 C)
    seldon dispatch classifier-denied --project P   the session's PermissionDenied hook (FRICTION-002 D)

The session's commands exit `HALT_EXIT` (3) when a stop is written for its task; they write `andon_halted` first,
so the dispatcher sees the halt before the process ends. The protocol a session follows is
`docs/conventions/dispatched_session_protocol.md`; `seldon go` prints its three lines in a Claude Code session.

Who runs the inspection: the lease holder (the pass that launched the session) inspects every `poll_interval_s`
while it waits, and is the only process that reaps. A pass that finds the lease held by a holder that does not
inspect (one started before this build) inspects in its place and reaps nothing (DN-006: the lease and its
session belong to the holder).
"""
from __future__ import annotations

import fcntl
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import click

from seldon import models
from seldon.config import get_current_session, load_project_config, resolve_cli_actor
from seldon.core import dispatch as D
from seldon.core import stations as S
from seldon.core.events import append_event, make_event, read_events
# Not from `seldon.commands.dispatch`, which imports `dispatch_worktree`, which reads this module (SEL-281).
from seldon.commands.dispatch_root import ACTOR, dispatch_group

#: The lease body's field naming a holder that inspects while it waits. Absent on a holder from before QC-002.
LEASE_STATIONS_FIELD = "stations"
LEASE_STATIONS_VERSION = 1
#: The inspection guard, beside the lease: two inspectors (the holder's loop and a pass) never interleave.
STATIONS_LOCK = "stations.lock"
#: Where a pass leaves its last premise review, for `seldon dispatch status --json`. Local state, gitignored
#: with the lease: the record is the `dispatch_launched` or `dispatch_refused` event.
PREMISE_REVIEW_FILE = "premise_review.json"
EVENT_STATION_ERROR = "station_error"


def _emit(project_dir: Path, event_type: str, payload: dict, actor: str = ACTOR, session_id=None) -> dict:
    ev = make_event(event_type=event_type, actor=actor, authority="accepted", payload=payload,
                    session_id=session_id)
    append_event(project_dir, ev)
    return ev


def _scfg(cfg: dict) -> dict:
    return S.load_stations_config(cfg)


def _lease_dir(project_dir: Path, cfg: dict) -> Path:
    return D.config_path(project_dir, cfg["lease_file"]).parent


# ----------------------------------------------------------------------------------------- dispatcher side

def inspect_in_flight(project_dir: Path, cfg: dict, task_id: str, holder: bool, now: datetime | None = None,
                      run=S.run_check, exited: bool = False) -> dict:
    """One inspection of `task_id` under the stations lock. Returns `stations.inspect`'s result, or
    `{"skipped": ...}` when another inspector holds the lock. Every record the inspection writes is appended to
    `events` as well as the store, so the reap reads what was just written.

    SEL-204 (AD-037-R36): `exited` is the inspection after the session's exit (`inspect_after_exit`). It waits for
    the lock rather than skipping: the other inspector's is one pass, and this reading is the launch's last chance
    before its merge round."""
    lock_path = _lease_dir(project_dir, cfg) / STATIONS_LOCK
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+") as fh:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX if exited else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"task_id": task_id, "skipped": "another inspector holds the stations lock", "reap": None}
        try:
            events = read_events(project_dir)
            launch = S.last_launch(events, task_id)
            role = (((launch or {}).get("payload") or {}).get("model") or {}).get("role") or "primary"
            band, band_error = session_band(project_dir, cfg)
            if band_error:
                # SEL-158: the band could not be read. Recorded on every inspection that lacks it (as any inspection
                # error is), and the inspection still runs: since SEL-170 the band is a record, not a stop, and the
                # milestones, first articles and reaps do not depend on it.
                _emit(project_dir, EVENT_STATION_ERROR, {"task_id": task_id, "error": band_error})
            points, points_error = session_points(project_dir)
            if points_error:
                # SEL-170: the deviation points could not be read; no deviation record is written, never a guessed
                # point, and the inspection still runs.
                _emit(project_dir, EVENT_STATION_ERROR, {"task_id": task_id, "error": points_error})
            out = S.inspect(
                project_dir, task_id, events, _scfg(cfg), cfg["poll_interval_s"],
                emit=lambda kind, payload: _emit(project_dir, kind, payload),
                run=run, judge=lambda: models.resolve_judge(models.CHECKER_ROLE, role),
                disk=lambda: D.disk_in_run(D.disk_state(project_dir, cfg, worktree=False),
                                           (((launch or {}).get("payload") or {}).get("criteria") or {}).get("c12")),
                now=now, band=band, points=points, exited=exited)
            if band_error:
                out["band_error"] = band_error
            if points_error:
                out["points_error"] = points_error
            # SEL-170 (SEL-158 ADDENDUM 02 item 2): no record of any spend point rings anyone or raises a check-in
            # question; SEL-158's ring at the look is removed. The records are read from the store, to be charted.
            out["holder"] = holder
            return out
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def session_band(project_dir: Path, cfg: dict) -> tuple:
    """`(band, error)`: the machine's token cap (SEL-158), read through `standing_band_ref` as c4 reads it at launch
    (`D.resolve_standing_band`). Since SEL-170 passing it is a `spend_point_passed` record, never a stop. `(None,
    why)` when it cannot be read."""
    ref = cfg.get("standing_band_ref")
    if not ref:
        return None, "standing_band_ref is not set: no band record for a running session"
    try:
        return D.resolve_standing_band(project_dir, ref), None
    except D.DispatchConfigError as exc:
        return None, f"band unread: {exc}"


def session_points(project_dir: Path) -> tuple:
    """`(points, error)`: `qc.spend_points` from the project's seldon.yaml (SEL-170), the parameters the inspector
    records the deviation points from, validated by `qc.points_for`. `(None, None)` when none is configured; `(None,
    why)` when the block is malformed or the configuration cannot be read."""
    from seldon.core import qc as QC
    try:
        block = ((load_project_config(Path(project_dir)).get("qc") or {}).get(QC.SPEND_POINTS_KEY))
        QC.points_for(block, None)
        return block, None
    except (QC.SpendPointsError, OSError, ValueError) as exc:
        return None, f"qc.{QC.SPEND_POINTS_KEY} unread: {exc}"


def holder_inspector(project_dir: Path, cfg: dict, task_id: str):
    """The callback `_run` calls every `poll_interval_s` while it waits on the session it launched."""
    def inspect_once() -> dict:
        try:
            return inspect_in_flight(project_dir, cfg, task_id, holder=True)
        except Exception as exc:                                    # noqa: BLE001 - recorded, the wait goes on
            _emit(project_dir, EVENT_STATION_ERROR, {"task_id": task_id, "error": f"{type(exc).__name__}: {exc}"})
            return {"task_id": task_id, "error": str(exc), "reap": None}
    return inspect_once


def inspect_after_exit(project_dir: Path, cfg: dict, task_id: str) -> dict:
    """SEL-204 (AD-037-R36): the reading taken for every inspected launch, once, after its session exits and before
    its merge round. `_run` calls it (`on_exit`) when its wait returns, and both the serial holder and the worktree
    supervisor call `finish_session` only after `_run` returns, so the session's last `stop_gate` record is already in
    the store and every `part_complete` it answers gets its `milestone`. Idempotent by `answers`, as every inspection
    is. Total: a failure is a `station_error` row (with `exited`), never an exception out of `_run`."""
    try:
        return inspect_in_flight(project_dir, cfg, task_id, holder=True, exited=True)
    except Exception as exc:                                        # noqa: BLE001 - recorded, the finish goes on
        error = f"{type(exc).__name__}: {exc}"
        try:
            _emit(project_dir, EVENT_STATION_ERROR, {"task_id": task_id, "error": error, "exited": True})
        except Exception as rec_exc:                                # noqa: BLE001 - the store itself failed
            click.echo(f"station_error not recorded for {task_id}: {error}; recording failed: {rec_exc}", err=True)
        return {"task_id": task_id, "error": error, "reap": None, "exited": True}


def record_reap(project_dir: Path, task_id: str, reap: dict, pid: int, signal_name: str) -> None:
    _emit(project_dir, S.EVENT_ANDON_REAPED, {"task_id": task_id, "stop_event_id": reap["stop_event_id"],
                                             "reason": reap["reason"], "pid": pid, "signal": signal_name,
                                             "waited_s": reap["age_s"], "reap_after_s": reap["wait_s"],
                                             # DISP-001R Part B step 3: the liveness reading the reap acted on.
                                             "last_log_growth_s": reap.get("last_log_growth_s")})


def inspect_for_held_lease(project_dir: Path, cfg: dict, body: dict) -> dict | None:
    """A pass that found the lease held: inspect the task in flight when its holder does not (QC-002 dogfood: the
    session that built the stations was launched by a dispatcher process that predates them)."""
    task_id = (body or {}).get("task")
    if not task_id or (body or {}).get(LEASE_STATIONS_FIELD):
        return None
    return inspect_in_flight(project_dir, cfg, task_id, holder=False)


def premise_review(project_dir: Path, config: dict, cfg: dict, row: dict, run=S.run_check,
                   lease_held=None) -> dict:
    """Station (a) for one chosen task: the dispatcher's environment premise, then the task's own premises."""
    scfg = _scfg(cfg)
    lease_held = lease_held or _sibling_lease
    env = S.environment_premise(project_dir, config, scfg, lease_held)
    text = (Path(project_dir) / row["source_file"]).read_text(encoding="utf-8", errors="surrogateescape")
    own = S.review_premises(project_dir, text, scfg, run=run) if env["outcome"] == "true" else \
        {"declared": None, "premises": [], "false": [], "judgment": [], "ok": True, "skipped": "environment_in_flight"}
    from seldon.commands.dispatch import _now  # the pass's clock; imported here to keep the module free of the cycle
    review = {"task_id": row["task_id"], "source_file": row["source_file"], "at": _now(), "environment": env,
              **own, "ok": env["outcome"] == "true" and own["ok"]}
    path = _lease_dir(project_dir, cfg) / PREMISE_REVIEW_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(review, indent=1, default=str) + "\n", encoding="utf-8")
    return review


def environment_now(project_dir: Path, config: dict, cfg: dict, lease_held=None) -> dict:
    """Station (a)'s environment premise as it reads now, for `seldon dispatch status` (SEL-043, AD-037-R17): which
    producers' leases hold this project, which are held and do not, each with its phase and gate progress, and the
    pins. Reads only; records nothing."""
    return S.environment_premise(project_dir, config, _scfg(cfg), lease_held or _sibling_lease)


def last_premise_review(project_dir: Path, cfg: dict) -> dict | None:
    path = _lease_dir(project_dir, cfg) / PREMISE_REVIEW_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def _sibling_lease(repo: Path) -> dict | None:
    """The lease body of `repo`'s dispatcher when its holder is alive, else None. A repository with no dispatch
    block has no dispatcher and holds nothing."""
    try:
        cfg = D.load_dispatch_config(repo)
    except (FileNotFoundError, D.DispatchConfigError):
        return None
    if not D.lease_is_held(repo, cfg):
        return None
    return D.read_lease(D.config_path(repo, cfg["lease_file"]))


def premise_holds(events: list, issue_state, premises_of=None) -> dict:
    """`{task_id: {issue_id, issue_state, premises}}` for tasks whose last `premise_false` refusal filed an Issue that
    is still open: c13 refuses them until the Issue is resolved (AD-037-R6 a: "a false premise blocks the task
    with an Issue naming it"). `issue_state(id)` reads the Issue's state from the graph.

    SEL-065 (AD-038-R47): `premises_of(source_file)` reads the task file's current premises. A refusal every one of
    whose false premises is now a wait (a `check:` premise marked `at: launch`) does not hold its task: R47 reads such a
    premise as a wait, so the task is reviewed again each pass instead of waiting on a person to resolve an Issue whose
    text calls a correct premise wrong (SEL-061, Issue 0e13405d)."""
    last = {}
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == D.EVENT_REFUSED and p.get("reason") == S.REFUSED_PREMISE_FALSE and p.get("task_id"):
            last[p["task_id"]] = p
        elif e.get("event_type") == D.EVENT_LAUNCHED and p.get("task_id"):
            last.pop(p["task_id"], None)
    out = {}
    for tid, p in last.items():
        false = p.get("false") or []
        if premises_of is not None and false and p.get("source_file"):
            current = premises_of(p["source_file"])
            if all(S.is_wait_premise(current, f) for f in false):
                continue
        state = issue_state(p.get("issue_id")) if p.get("issue_id") else None
        if state in S.ISSUE_OPEN_STATES:
            out[tid] = {"issue_id": p.get("issue_id"), "issue_state": state,
                        "premises": [f.get("statement") for f in p.get("false") or []]}
    return out


# ----------------------------------------------------------------------------------------- the session's side

def _session_task(project_dir: Path, events: list, task: str | None) -> dict:
    """This session's launch: by `--task` (an id, an id prefix of at least 8, or the task file's stem), else by
    `SELDON_SESSION_ID`, which the dispatcher sets to the child session id it records on `dispatch_launched`."""
    launches = [e for e in events if e.get("event_type") == D.EVENT_LAUNCHED]
    if task:
        hits = [e for e in launches if (e["payload"].get("task_id") or "").startswith(task) and len(task) >= 8
                or Path(e["payload"].get("source_file") or "").stem == task]
    else:
        sid = os.environ.get("SELDON_SESSION_ID") or get_current_session(project_dir)
        hits = [e for e in launches if e["payload"].get("child_session_id") == sid]
    if not hits:
        raise click.ClickException(
            f"no dispatch_launched names {'task ' + task if task else 'this session (SELDON_SESSION_ID)'}; "
            f"pass --task <id or stem>")
    return hits[-1]


def _halt_if_stopped(project_dir: Path, events: list, task_id: str, since: str, where: str) -> None:
    stop = S.pending_stop(S.task_records(events, task_id, since))
    if stop is None:
        return
    p = stop.get("payload") or {}
    _emit(project_dir, S.EVENT_ANDON_HALTED, {"task_id": task_id, "stop_event_id": stop["event_id"],
                                             "at": where, "stop_reason": p.get("reason"), "stop_kind": p.get("kind")},
          actor=resolve_cli_actor())
    click.echo(f"HALT: a {p.get('kind')} stop is written for {task_id[:8]} by {p.get('station') or p.get('by')} "
               f"({p.get('reason')}). `andon_halted` recorded at {where}. Write the RESULT with what stands and end "
               f"the session.", err=True)
    raise SystemExit(S.HALT_EXIT)


def _session_tree(cwd: Path) -> dict:
    """`{primary, cwd, branch}` for a session standing in `cwd` (AD-038-R4).

    `cwd` is the top of the checkout the session works in; `primary` is the checkout whose event store the
    dispatcher reads: the parent of git's common directory, which is `cwd` itself unless `cwd` is a linked
    worktree. Outside a git checkout all three fall back to `cwd` and no branch.
    """
    top = D.git(cwd, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return {"primary": cwd, "cwd": cwd, "branch": None}
    tree = Path(top.stdout.strip())
    common = D.git(tree, "rev-parse", "--path-format=absolute", "--git-common-dir")
    primary = Path(common.stdout.strip()).parent if common.returncode == 0 else tree
    branch = D.git(tree, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() or None
    return {"primary": primary, "cwd": tree, "branch": branch}


@dispatch_group.command("part-complete")
@click.option("--part", required=True, help="the Part just finished, as named in the task's **Parts:** header")
@click.option("--task", default=None, help="task id or stem; default: this session's launch")
def part_complete_command(part, task):
    """Station (c), the session's side: record a Part boundary, then halt if a stop is written.

    Appends `part_complete` with the Part's planned share, tokens used so far (from the dispatch log's stream-json
    usage: input plus cache writes plus output) and wall time since launch, and prints the tokens.

    AD-038-R4: the record carries the session's checkout (`cwd`) and `branch`, and the station runs the Part's
    checks there. Run from a linked worktree, the record is written to the PRIMARY checkout's event store, where
    the dispatcher reads it (Issue 02d52bc4: checks ran in main while the work sat on a worktree branch).

    SEL-143 (AD-037-R31): refused, and nothing recorded, while the session's worktree branch carries a merge commit
    past its fork from the dispatch branch; the message names the commit and the replay-or-squash remedy."""
    here = _session_tree(Path.cwd())
    project_dir = here["primary"]
    events = read_events(project_dir)
    launch = _session_task(project_dir, events, task)
    lp = launch["payload"]
    task_id = lp["task_id"]
    text = (project_dir / lp["source_file"]).read_text(encoding="utf-8", errors="surrogateescape")
    # SEL-017 Part C (AD-034-R15): a task with no header is one Part, `A 1.00`, and the record says so.
    parts = S.task_parts(text)
    shares = {p["name"]: p["share"] for p in parts["parts"]}
    if part not in shares:
        raise click.ClickException(f"Part {part!r} is not in the task's **Parts:** header "
                                   f"({parts['error'] or sorted(shares)})")
    # SEL-143 (AD-037-R31): a branch carrying a merge commit past its fork is refused here, before the Part is
    # recorded complete, so the session learns it at its own boundary, not from the merge round's rebase_conflict.
    branch_cfg = D.load_dispatch_config(project_dir)["branch"]
    merges = _session_merges(project_dir, {"branch": branch_cfg}, here)
    if merges:
        raise click.ClickException(f"Part {part} is not recorded complete: "
                                   f"{S.merge_commit_refusal(merges, branch_cfg)}; then run part-complete again")
    used =S.session_tokens(project_dir / lp["log_path"]) if lp.get("log_path") else {"tokens": None}
    # SEL-040 (AD-034-R22): a resumed launch counts the tokens its interrupted sessions spent.
    from seldon.core.interruption import launch_prior_tokens
    prior = launch_prior_tokens(lp)
    if prior and used.get("tokens") is not None:
        used = {**used, "tokens": used["tokens"] + prior, "prior_tokens": prior}
    launched = datetime.fromisoformat(lp.get("launched_at", launch["timestamp"]).replace("Z", "+00:00"))
    wall = round((datetime.now(timezone.utc) - launched).total_seconds(), 1)
    _emit(project_dir, S.EVENT_PART_COMPLETE,
          {"task_id": task_id, "part": part, "planned_share": shares[part], "tokens": used.get("tokens"),
           **({"prior_tokens": used["prior_tokens"]} if used.get("prior_tokens") else {}),
           "cache_read": used.get("cache_read"), "token_source": lp.get("log_path"), "wall_clock_s": wall,
           "cwd": str(here["cwd"]), "branch": here["branch"],
           **({"parts_defaulted": True} if parts["defaulted"] else {})},
          actor=resolve_cli_actor())
    click.echo(f"part_complete {task_id[:8]} Part {part}: planned share {shares[part]}, tokens so far "
               f"{used.get('tokens')}, wall {wall}s; checks run in {here['cwd']} ({here['branch']})"
               + ("; no **Parts:** header, read as A 1.00 (parts_defaulted)" if parts["defaulted"] else ""))
    _halt_if_stopped(project_dir, read_events(project_dir), task_id, launch["timestamp"], f"Part {part}")


def _carrying_task(project_dir: Path, ref: str, own_id: str) -> dict:
    """The registered, open task of this repository `ref` (a number, an 8-hex id or a stem) names, as `{task_id, name,
    source_file}`; a refusal that says what to do instead otherwise."""
    from seldon.config import get_neo4j_driver
    from seldon.core import filing as F
    config = load_project_config(project_dir)
    driver = get_neo4j_driver(config)
    try:
        with driver.session(database=config["neo4j"]["database"]) as s:
            rows = s.run("MATCH (t:ResearchTask) WHERE t.source_file IS NOT NULL RETURN t.artifact_id AS id, "
                         "t.source_file AS f, t.name AS name, t.state AS state, t.task_kind AS kind").data()
    finally:
        driver.close()
    rows = [r for r in rows if not D.is_addendum_name(Path(r["f"]).name)]
    full = F.resolve_ref(ref, rows)
    hit = next((r for r in rows if r["id"] == full), None)
    why = (f"names no one registered task of this repository. Work in another repository cannot carry a Part here: say "
           f"it in --reason, leave --carried-by out, and give the task that later does the rest a "
           f"`**{F.LANDS_HEADER}:** {own_id[:8]}` header" if hit is None
           else "is this task itself" if hit["id"] == own_id
           else "is a filing, which asks and does not do the work" if hit["kind"] == D.KIND_FILING
           else f"is {hit['state']}, so it has nothing left to do" if hit["state"] in F.LANDING_ENDED_STATES else None)
    if why:
        raise click.ClickException(f"--carried-by {ref!r} {why}. Nothing is recorded")
    return {"task_id": hit["id"], "name": hit["name"], "source_file": hit["f"]}


@dispatch_group.command("part-left")
@click.option("--part", required=True, help="the Part left undone, as named in the task's **Parts:** header")
@click.option("--reason", required=True, help="why it was left, in one line; the RESULT says it in full")
@click.option("--carried-by", "carried_by", default=None,
              help="the registered task of this repository that does the rest: its number, 8-hex id or stem")
@click.option("--task", default=None, help="task id or stem; default: this session's launch")
def part_left_command(part, reason, carried_by, task):
    """Record a Part this session leaves undone on purpose (SEL-386, AD-037-R39). It does not complete the Part.

    For a Part a redrive of this task would stop at again. The merge still blocks the task; the block then says why, and
    the pass ends it when the carrying task completes. With no `--carried-by` it says that such a task is owed. A Part
    that waits for an answer, or was not finished in time, is not left: record nothing and say so in the RESULT."""
    here = _session_tree(Path.cwd())
    project_dir = here["primary"]
    events = read_events(project_dir)
    launch = _session_task(project_dir, events, task)
    lp = launch["payload"]
    parts = S.task_parts((project_dir / lp["source_file"]).read_text(encoding="utf-8", errors="surrogateescape"))
    names = [p["name"] for p in parts["parts"]]
    if part not in names:
        raise click.ClickException(f"Part {part!r} is not in the task's **Parts:** header ({parts['error'] or names})")
    if not reason.strip():
        raise click.ClickException("--reason is empty: say why the Part was left. Nothing is recorded")
    if any(e.get("event_type") == S.EVENT_PART_COMPLETE and e["payload"].get("part") == part
           for e in S.task_records(events, lp["task_id"], launch["timestamp"])):
        raise click.ClickException(f"Part {part} is recorded complete by this session. Nothing is recorded")
    carrier = _carrying_task(project_dir, carried_by, lp["task_id"]) if carried_by else None
    _emit(project_dir, S.EVENT_PART_LEFT,
          {"task_id": lp["task_id"], "part": part, "reason": reason.strip(), "carried_by": carrier,
           "cwd": str(here["cwd"]), "branch": here["branch"]}, actor=resolve_cli_actor())
    click.echo(f"part_left {lp['task_id'][:8]} Part {part}: "
               + (f"carried by {D.carrier_words(carrier)}" if carrier else "no task carries it yet, so one is owed")
               + "; the Part is not complete")


@dispatch_group.command("boundary")
@click.option("--task", default=None, help="task id or stem; default: this session's launch")
@click.option("--at", "where", default="loop boundary", help="where the session is, for the halt record")
def boundary_command(task, where):
    """Station (d), the session's side: exit 0 to continue, or write `andon_halted` and exit 3 if a stop is written.
    From a linked worktree the stops are read from the primary checkout's store (AD-038-R4)."""
    project_dir = _session_tree(Path.cwd())["primary"]
    events = read_events(project_dir)
    launch = _session_task(project_dir, events, task)
    _halt_if_stopped(project_dir, events, launch["payload"]["task_id"], launch["timestamp"], where)
    click.echo("continue: no stop written")


@dispatch_group.command("first-article")
@click.option("--loop", "loop", required=True, help="the loop's name as the task's **First article:** line gives it")
@click.option("--output", required=True, help="path of the first unit's output")
@click.option("--task", default=None, help="task id or stem; default: this session's launch")
@click.option("--wait/--no-wait", default=True, help="wait on the dispatcher's verdict (default) or only record")
@click.option("--poll-s", type=float, default=None, help="seconds between reads; default dispatch.poll_interval_s")
def first_article_command(loop, output, task, wait, poll_s):
    """Station (b), the session's side: record the first unit, then wait on the record, not on a person.

    A `first_article_pass` continues the loop (exit 0); a stop ends it (exit 3, `andon_halted` written); nothing
    within `first_article_polls` polls opens a huddle with its reading and halts (exit 3)."""
    here = _session_tree(Path.cwd())
    project_dir = here["primary"]
    cfg = D.load_dispatch_config(project_dir)
    scfg = _scfg(cfg)
    events = read_events(project_dir)
    launch = _session_task(project_dir, events, task)
    task_id = launch["payload"]["task_id"]
    ev = _emit(project_dir, S.EVENT_FIRST_ARTICLE, {"task_id": task_id, "loop": loop, "output": output,
                                                    "cwd": str(here["cwd"]), "branch": here["branch"]},
               actor=resolve_cli_actor())
    click.echo(f"first_article {task_id[:8]} loop {loop!r}: {output}")
    if not wait:
        return
    poll = poll_s if poll_s is not None else cfg["poll_interval_s"]
    for _ in range(scfg["first_article_polls"]):
        time.sleep(poll)
        events = read_events(project_dir)
        recs = S.task_records(events, task_id, launch["timestamp"])
        if any(e.get("event_type") == S.EVENT_FIRST_ARTICLE_PASS and e["payload"].get("answers") == ev["event_id"]
               for e in recs):
            click.echo("first_article_pass: continue the loop")
            return
        _halt_if_stopped(project_dir, events, task_id, launch["timestamp"], f"first article of {loop}")
    h = S.huddle_payload(task_id, f"no first-article verdict within {scfg['first_article_polls']} polls of {poll}s "
                                  f"for loop {loop!r}", "first_article_wait", loop=loop, answers=ev["event_id"])
    _emit(project_dir, S.EVENT_HUDDLE, h, actor=resolve_cli_actor())
    _emit(project_dir, S.EVENT_SESSION_STOP, {"task_id": task_id, "station": "first_article", "kind": "line",
                                                     "reason": "first_article_unanswered", "by": "session",
                                                     "huddle_id": h["huddle_id"]}, actor=resolve_cli_actor())
    _halt_if_stopped(project_dir, read_events(project_dir), task_id, launch["timestamp"], f"first article of {loop}")


@dispatch_group.command("stop")
@click.argument("task")
@click.option("--reason", required=True, help="the out-of-spec reading, in words")
@click.option("--hard", is_flag=True,
              help="a hard stop (FC-32's toxic tier): reaped by the lease holder if the session has not halted "
                   "within the reap interval")
def stop_command(task, reason, hard):
    """The andon (FC-28): write a stop for TASK (id, 8+ character prefix, or stem). The session halts at its next
    Part or loop boundary; nothing is killed by hand.

    SEL-065 (factory 294f6326): written to the PRIMARY checkout's event store when run from a linked worktree, as
    `part-complete` is (AD-038-R4). aacps-ai-policy AP-08's session pulled the andon from its worktree; the stop sat in
    the worktree's store, the dispatcher's finish never read it, and the branch merged and completed."""
    project_dir = _session_tree(Path.cwd())["primary"]
    events = read_events(project_dir)
    launch = _session_task(project_dir, events, task)
    task_id = launch["payload"]["task_id"]
    ev = _emit(project_dir, S.EVENT_SESSION_STOP,
               {"task_id": task_id, "station": "operator", "kind": "hard" if hard else "andon", "reason": reason,
                "by": resolve_cli_actor()}, actor=resolve_cli_actor())
    click.echo(f"session_stop {ev['event_id'][:8]} for {task_id[:8]} ({'hard' if hard else 'andon'}): {reason}")


@dispatch_group.command("huddle")
@click.argument("task")
@click.option("--reading", default=None, help="the out-of-spec reading")
@click.option("--cause", default=None, help="the cause, one level down")
@click.option("--gate", default=None, help="the gate that now prevents it")
@click.option("--id", "huddle_id", default=None, help="fill and close an open huddle (8+ character prefix)")
def huddle_command(task, reading, cause, gate, huddle_id):
    """FC-29's huddle record for TASK: the reading, the cause one level down, the gate. With `--id`, an open
    huddle (one a station opened with its reading) is closed by naming its cause and gate.

    SEL-065: written to the primary checkout's store from a linked worktree, as `stop` and `part-complete` are."""
    project_dir = _session_tree(Path.cwd())["primary"]
    events = read_events(project_dir)
    actor = resolve_cli_actor()
    if huddle_id:
        if not (cause and gate):
            raise click.ClickException("closing a huddle names both --cause and --gate (FC-29)")
        hits = [h for h in S.open_huddles(events) if h["huddle_id"].startswith(huddle_id)]
        if len(hits) != 1:
            raise click.ClickException(f"{len(hits)} open huddle(s) match {huddle_id!r}")
        _emit(project_dir, S.EVENT_HUDDLE_CLOSED, {"task_id": hits[0].get("task_id"), "huddle_id": hits[0]["huddle_id"],
                                                  "cause": cause, "gate": gate, "by": actor}, actor=actor)
        click.echo(f"huddle {hits[0]['huddle_id'][:8]} closed")
        return
    if not reading:
        raise click.ClickException("a new huddle names its --reading")
    try:
        task_id = _session_task(project_dir, events, task)["payload"]["task_id"]
    except click.ClickException:
        task_id = task
    h = S.huddle_payload(task_id, reading, actor, cause=cause, gate=gate)
    _emit(project_dir, S.EVENT_HUDDLE, h, actor=actor)
    state = "closed" if (cause and gate) else "open: close with --id and --cause/--gate"
    click.echo(f"huddle {h['huddle_id'][:8]} for {str(task_id)[:8]} ({state})")


@dispatch_group.command("inspect")
@click.argument("task", required=False)
def inspect_command(task):
    """Run one inspection of TASK (default: the task the lease names) now, as the dispatcher's pass does. Writes
    the records it finds due; reaps nothing."""
    project_dir = Path.cwd()
    config = load_project_config()
    cfg = D.load_dispatch_config(project_dir, config)
    if task:
        task_id = _session_task(project_dir, read_events(project_dir), task)["payload"]["task_id"]
    else:
        task_id = (D.read_lease(D.config_path(project_dir, cfg["lease_file"])) or {}).get("task")
        if not task_id:
            raise click.ClickException("no task in flight; name one")
    out = inspect_in_flight(project_dir, cfg, task_id, holder=False)
    click.echo(json.dumps(out, indent=1, default=str))


# ------------------------------------------------------------------------------------ the session's hooks

def _hook_input() -> dict:
    """The hook's JSON on stdin (Claude Code hooks: `session_id`, `cwd`, `hook_event_name`, ...). An unreadable
    input is an error, never an empty dict: a gate that read nothing would wave the session through."""
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise click.ClickException(f"hook input is not JSON: {exc}") from exc


def _hook_launch(project_dir: Path, events: list) -> dict | None:
    """The `dispatch_launched` whose child session id is this process's `SELDON_SESSION_ID`, which the dispatcher
    set for the session and the CLI passes to its hooks; None for a session the dispatcher did not launch."""
    return S.launch_for_session(events, os.environ.get("SELDON_SESSION_ID"))


def _stop_gate_plan(project_dir: Path, cfg: dict, scfg: dict, tree: dict, lp: dict, events: list) -> dict | None:
    """SEL-041 (AD-034-R35): the scoped gate the Stop hook runs before a session may end, or None when the project
    declares no slices (the Stop gate then runs only the Parts' checks, as before, R37).

    A full plan (SEL-293: one the task's header asked for, or one that could not be made) is not run in the hook: it is
    recorded as `deferred` to the merge round, which runs it under the gate's own timeout (AD-034-R26's merge gate). A tree that already has a passing `gate_run` is not gated again
    (`reused`). Otherwise the scoped plan runs in the session's tree and is recorded (`call_site: stop_gate`); its
    record is the merge evidence (R34) when it passes on a clean tree."""
    from seldon.core import gate_plan as GP

    gcfg = cfg.get(GP.CONFIG_KEY)
    if not GP.declared(gcfg):
        return None
    cwd = Path(tree["cwd"])
    rel = lp.get("source_file")
    text = (cwd / rel).read_text(encoding="utf-8", errors="surrogateescape") if rel and (cwd / rel).is_file() else None
    try:
        plan = GP.plan(cwd, gcfg, base=cfg["branch"], gate_command=cfg["gate_command"], events=events,
                       task_text=text, branch=tree["branch"], exclude=cfg.get("worktree_links") or (),
                       primary=project_dir)
    except GP.GateConfigError as exc:
        return {"tier": GP.TIER_FULL, "reason": f"plan_failed: {exc}", "deferred": "merge_round"}
    if plan["tier"] == GP.TIER_FULL:
        return {"tier": GP.TIER_FULL, "reason": plan["reason"], "deferred": "merge_round"}
    prior = None if plan["dirty"] else GP.passing_record(events, plan["tree"])
    if prior is not None:
        return {"tier": GP.TIER_SCOPED, "reason": plan["reason"], "outcome": GP.OUTCOME_PASS, "exit_code": 0,
                "gate_run": prior["event_id"], "reused": True}
    log = D.config_path(project_dir, cfg["log_dir"]) / f"{Path(rel or 'session').stem}.gate.log"
    # Inside the hook's own timeout, so a slow scoped gate is recorded red (`timeout`) rather than killed unrecorded.
    timeout = S.scoped_gate_timeout(cfg["gate_timeout_s"], scfg["stop_gate_timeout_s"])
    result = GP.run(cwd, plan, gcfg, gate_command=cfg["gate_command"], timeout_s=timeout, log_path=log,
                    primary=project_dir, **S.interpreter_kw(scfg))
    ev = GP.emit(project_dir, GP.record_payload(plan, result, call_site="stop_gate", events=events,
                                                task_id=lp["task_id"], branch=tree["branch"],
                                                log_rel=D.config_rel(project_dir, log)),
                 actor=resolve_cli_actor())
    return {"tier": GP.TIER_SCOPED, "reason": plan["reason"], "outcome": result["outcome"],
            "exit_code": result["exit_code"], "seconds": result["seconds"], "files_selected": plan["files_selected"],
            "files_total": plan["files_total"], "failed_files": result["failed_files"],
            "tail": (result["tail"] or "")[-300:], "gate_run": ev["event_id"]}


def _session_dirt(project_dir: Path, cfg: dict, tree: dict, lp: dict, events: list) -> list | None:
    """SEL-052: what the merge round would refuse as `uncommitted_changes` in the session's worktree, read with the
    merge round's own predicate (`worktree.dirty_paths`, minus the paths the launch linked), so the Stop gate hands it
    back to the session that can fix it. critical-thinking-ai CTAI-006R ended with one untracked directory holding a
    `.gitkeep`; the merge refused it and a person redrove it twenty minutes later to delete it.

    None (not judged) outside a dispatched branch worktree, or when git cannot read the tree."""
    from seldon.core import worktree as WT
    cwd = Path(tree.get("cwd") or "")
    if not tree.get("branch") or not cwd.is_dir() or cwd.resolve() == Path(project_dir).resolve():
        return None
    linked = None
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == "dispatch_worktree_named" and p.get("child_session_id") == lp.get("child_session_id"):
            linked = p.get("linked")
    if linked is None:
        # The named record is held until the finish (`NAMED_PENDING`): the declared links are what it linked at most.
        linked = list(cfg.get("worktree_links") or ())
    try:
        # SEL-368: the gate says these to the session and records them, and opens none.
        return WT.spelled(WT.dirty_paths(cwd, exclude=linked))
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"stop gate: the tree's dirt was not read ({exc}); the merge round still judges it", err=True)
        return None


def _session_merges(project_dir: Path, cfg: dict, tree: dict) -> list | None:
    """SEL-143 (AD-037-R31, factory filing a9104ae4): the merge commits the merge round's plain `git rebase` would
    drop from the session's branch (`worktree.branch_merge_commits` against the dispatch branch, the round's own
    `merge-base HEAD <main>`..HEAD range).

    None (not judged) outside a dispatched branch worktree, as `_session_dirt`. A failed read is said aloud and not
    judged: the merge round still meets the conflict, so nothing is lost by not refusing here."""
    from seldon.core import worktree as WT
    cwd = Path(tree.get("cwd") or "")
    if not tree.get("branch") or not cwd.is_dir() or cwd.resolve() == Path(project_dir).resolve():
        return None
    try:
        return WT.branch_merge_commits(cwd, cfg["branch"])
    except RuntimeError as exc:
        click.echo(f"merge-commit check: the branch's merges were not read ({exc}); the merge round still rebases",
                   err=True)
        return None


def _says_it_is_done(tree: dict, launch: dict, events: list) -> bool:
    """Whether the session has a RESULT at the path the finish reads and no stop was written for it since its launch."""
    from seldon.commands import dispatch as C            # in the function: it imports this module
    lp = launch["payload"]
    return (Path(tree["cwd"]) / C.finish_result_rel(Path(lp["source_file"]).stem)).is_file() and not any(
        e.get("event_type") == S.EVENT_SESSION_STOP
        for e in S.task_records(events, lp["task_id"], launch["timestamp"]))


def _tests_unsaid(cfg: dict, tree: dict, launch: dict, events: list) -> list | None:
    """SEL-363: the tests this session's branch removed or newly skips that its task's texts do not say by name, with the
    finish's own reading (`removed_tests.unsaid`), at the commit the session would end on.

    None (not judged) as `_unrecorded_parts` is not. A failed read is said aloud and never holds the session: the
    finish records why it could not be compared."""
    from seldon.commands import dispatch as C
    from seldon.core import removed_tests as RT
    if not _says_it_is_done(tree, launch, events):
        return None
    rel = launch["payload"]["source_file"]
    try:
        return RT.unsaid(Path(tree["cwd"]), cfg["branch"], "HEAD", rel, C.finish_result_rel(Path(rel).stem))
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"stop gate: the branch's tests were not compared with main's ({type(exc).__name__}: {exc}); the "
                   f"finish says why", err=True)
        return None


def _unrecorded_parts(project_dir: Path, cfg: dict, tree: dict, launch: dict, events: list) -> list | None:
    """SEL-298 (AD-037-R38): the declared Parts the finish would find missing if this session's branch merged now.

    Read with the finish's own reading (`dispatch_worktree.parts_reading`), so the gate asks for what would block
    `parts_not_in_merge` and nothing else: a Part an earlier launch landed is not owed again (SEL-111, SEL-233), nor is
    one whose branch this session's own HEAD carries, which the merge is about to land.

    None (not judged) when the session has no RESULT at the path the finish reads (it is not claiming to be done),
    when a stop was written for it since its launch (the andon, AD-037-R25: it is ending on purpose), and when the task
    has no `**Parts:**` header. A failed read is said aloud and not judged: the finish still judges it."""
    # In the function: that module imports this one.
    from seldon.commands import dispatch_worktree as W
    from seldon.core import worktree as WT

    lp = launch["payload"]
    if not _says_it_is_done(tree, launch, events):
        return None
    try:
        reading = W.parts_reading(project_dir, cfg, {"task_id": lp["task_id"], "source_file": lp["source_file"],
                                                     "child_session_id": lp.get("child_session_id")}, events=events,
                                  session_head=WT.rev(Path(tree["cwd"]), "HEAD"))
    except Exception as exc:                                        # noqa: BLE001
        click.echo(f"stop gate: the recorded Parts were not read ({type(exc).__name__}: {exc}); the finish still "
                   f"judges them", err=True)
        return None
    # SEL-386: a Part the session said it left on purpose is answered; it is still missing to the finish.
    return None if reading is None else [m for m in reading["missing"] if m not in (reading.get("left") or {})]


@dispatch_group.command("stop-gate", hidden=True)
@click.option("--project", "project", required=True, type=click.Path(exists=True, file_okay=False),
              help="the primary checkout, whose event store the dispatcher reads")
def stop_gate_command(project):
    """FRICTION-002 Part C: the Stop hook each dispatched session is launched with. Not for operators.

    Runs the `check:` criteria of every Part the session declared complete, in the session's tree, and records
    `stop_gate`. While a check fails it prints the CLI's block decision (`{"decision": "block", "reason": ...}`), so
    the session keeps working; two rounds with the same output let it end (`no_progress`). A session ending with a RESULT
    and a declared Part unrecorded is told so once (SEL-298), and so is one whose branch removed or newly skips a test
    its RESULT does not name (SEL-363). It has no token ceiling (SEL-170: no session is failed
    for spend). A session the dispatcher did not launch ends untouched."""
    hook = _hook_input()
    project_dir = Path(project).resolve()
    events = read_events(project_dir)
    launch = _hook_launch(project_dir, events)
    if launch is None:
        return
    lp = launch["payload"]
    if S.terminal_transition(events, lp["task_id"], lp.get("child_session_id")) is not None:
        # SEL-034 Part A: the task ended under the session, so no check is run and nothing holds the session; the
        # finish keeps the worktree unmerged whatever a gate would say.
        return
    cwd = Path(hook.get("cwd") or os.getcwd())
    tree = _session_tree(cwd)
    cfg = D.load_dispatch_config(project_dir)
    scfg = _scfg(cfg)
    floor = S.spend_floor(project_dir, events, cfg["poll_interval_s"], scfg["floor_launches"],
                          exclude_session=launch["payload"].get("child_session_id"))
    # SEL-134 (factory filing bc29d19c): the tree is read before the scoped gate and the checks run, and again
    # after each of them (`read_dirt`), so what a check writes is judged here, while the session can still fix it.
    dirt = _session_dirt(project_dir, cfg, tree, lp, events)
    gate = _stop_gate_plan(project_dir, cfg, scfg, tree, lp, events)
    # SEL-170: the gate has no spend ceiling; the no-progress rule is what lets a failing session end.
    out = S.stop_gate(project_dir, launch, events, scfg, tree["cwd"], tree["branch"],
                      stop_hook_active=bool(hook.get("stop_hook_active")), floor=floor, gate=gate, dirt=dirt,
                      read_dirt=(lambda: _session_dirt(project_dir, cfg, tree, lp, events)) if dirt is not None
                      else None,
                      emit=lambda t, p: _emit(project_dir, t, p, actor=resolve_cli_actor()),
                      merges=_session_merges(project_dir, cfg, tree), main=cfg["branch"],
                      unrecorded=_unrecorded_parts(project_dir, cfg, tree, launch, events),
                      unsaid=_tests_unsaid(cfg, tree, launch, events))
    gate = _emit(project_dir, S.EVENT_STOP_GATE, out["record"], actor=resolve_cli_actor())
    if out["hard_stop"]:
        stop = _emit(project_dir, S.EVENT_SESSION_STOP, {**out["hard_stop"], "stop_gate_event_id": gate["event_id"]})
        # The session is about to end at the gate's word, which is the halt the stop asks for; recorded so the
        # holder does not reap a process that is already ending.
        _emit(project_dir, S.EVENT_ANDON_HALTED, {"task_id": out["record"]["task_id"],
                                                 "stop_event_id": stop["event_id"], "at": "stop gate",
                                                 "stop_reason": out["hard_stop"]["reason"], "stop_kind": "hard"},
              actor=resolve_cli_actor())
    if out["block"]:
        click.echo(json.dumps({"decision": "block", "reason": out["reason"]}))


#: The event types the PreToolUse gate reads. It runs before EVERY tool call of every dispatched session, so it
#: parses only the lines that can carry one of these rather than the whole event store (16 MB in seldon today).
TOOL_GATE_EVENTS = (D.EVENT_LAUNCHED, S.EVENT_SESSION_STOP, S.EVENT_ANDON_HALTED, S.EVENT_ANDON_REAPED)


def _tool_gate_events(project_dir: Path) -> list:
    return _tool_gate_read(project_dir)[0]


def _tool_gate_read(project_dir: Path) -> tuple:
    """`(events, state_lines)`: the gate's event types parsed, and every `artifact_state_changed` line left as text
    (SEL-034 Part A), so only the lines naming the session's task are parsed once the launch says which task it is.
    One read of the store per tool call, as before; no graph connection in the hook."""
    from seldon.core.events import _events_path

    path = _events_path(project_dir)
    if not path.is_file():
        return [], []
    marks = tuple(f'"{t}"' for t in TOOL_GATE_EVENTS)
    state_mark = f'"{S.EVENT_STATE_CHANGED}"'
    out, states = [], []
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if state_mark in line:
                states.append(line)
            elif any(m in line for m in marks):
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if e.get("event_type") in TOOL_GATE_EVENTS:
                    out.append(e)
    return out, states


def _task_state_events(lines: list, task_id: str) -> list:
    out = []
    for line in lines:
        if task_id in line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _deny(reason: str, end: bool = False) -> None:
    body = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}
    if end:
        # Claude Code's common hook output: `continue: false` ends the session after this hook (SEL-034 Part A).
        body.update({"continue": False, "stopReason": reason})
    click.echo(json.dumps(body))


def _record_halt(project_dir: Path, payload: dict) -> str:
    """REVIEW-020 F-01: write one `andon_halted` and return what the refusal says of it. Never raises: the refusal is
    printed after this, and a hook that raised would exit 1, which admits the very call the stop refuses. A halt that
    was not recorded leaves the stop unanswered, so the holder's reap still comes (AD-037-R6)."""
    try:
        _emit(project_dir, S.EVENT_ANDON_HALTED, payload, actor=resolve_cli_actor())
    except Exception as exc:                                         # noqa: BLE001 - said, and the refusal stands
        note = f"`andon_halted` could not be written ({type(exc).__name__}: {exc})"[:400]
        click.echo(f"tool-gate: {note}", err=True)
        return note
    return "`andon_halted` is recorded"


def _terminal_gate(project_dir: Path, hook: dict, launch: dict, events: list, state_lines: list) -> bool:
    """SEL-034 Part A (AD-037-R16): refuse the call and end the session when its task went terminal by another hand.
    Records `andon_halted` (reason `task_terminal`) once per launch, answering the `task_terminal` stop if one is
    written. Every later call of the same session is refused too: nothing the session does now is wanted."""
    lp = launch["payload"]
    task_id = lp["task_id"]
    term = S.terminal_transition(_task_state_events(state_lines, task_id), task_id, lp.get("child_session_id"))
    if term is None:
        return False
    records = S.task_records(events, task_id, S._ts(launch))
    halted = [e for e in records if e.get("event_type") == S.EVENT_ANDON_HALTED
              and (e.get("payload") or {}).get("stop_reason") == S.STOP_REASON_TASK_TERMINAL]
    said = "`andon_halted` is recorded"
    if not halted:
        stop = next((e for e in records if e.get("event_type") == S.EVENT_SESSION_STOP
                     and (e.get("payload") or {}).get("reason") == S.STOP_REASON_TASK_TERMINAL), None)
        said = _record_halt(project_dir, {
            "task_id": task_id, "stop_event_id": stop["event_id"] if stop else None, "at": "tool boundary",
            "tool_name": hook.get("tool_name"), "stop_reason": S.STOP_REASON_TASK_TERMINAL, "stop_kind": "hard",
            "task_state": term["state"], "by": term["actor"], "transition_event_id": term["event_id"]})
    _deny(f"HALT: task {task_id[:8]} is {term['state']} (set by {term['actor']} at {term['at']}, event "
          f"{(term['event_id'] or '')[:8]}). Its work is no longer wanted: this tool call and every later one is "
          f"refused, {said} with reason task_terminal, and the session ends now. Nothing on this "
          f"branch will be merged.", end=True)
    return True


def _record_network_refused(project_dir: Path, hit: dict) -> str:
    """SEL-115: write one `network_refused` for a dispatched session's refused call, and return the refusal's reason.

    A call with no launch behind it (a planted control, which runs without `SELDON_SESSION_ID`) records nothing. The
    refusal stands whether or not the record could be written: a hook that raised would exit non-zero, and the CLI
    lets a call through on any non-zero exit but 2, so an unwritable store would open the gate. The failure is said
    on stderr and in the reason the session reads, not dropped."""
    from seldon.core import controls as CT
    reason = hit["reason"]
    try:
        launch = _hook_launch(project_dir, _tool_gate_events(project_dir))
        if launch is not None:
            lp = launch["payload"]
            _emit(project_dir, CT.EVENT_NETWORK_REFUSED,
                  {"task_id": lp["task_id"], "child_session_id": lp.get("child_session_id"),
                   **{k: v for k, v in hit.items() if k != "reason"}},
                  actor=resolve_cli_actor())
    except Exception as exc:                                         # noqa: BLE001 - said, and the refusal stands
        note = f"the network_refused record could not be written ({type(exc).__name__}: {exc})"
        click.echo(f"tool-gate: {note}", err=True)
        reason += f" ({note}.)"
    return reason


def _deny_undecided(what: str, exc: Exception) -> None:
    """SEL-291 (REVIEW-018 F-05): refuse a call the gate failed to decide, naming the error. The CLI lets a call through
    when this hook exits with any code but 0 or 2, so an exception here was an admission. Fail-safe defaults (Saltzer
    and Schroeder 1975): a call not shown to be allowed is refused."""
    said = f"{type(exc).__name__}: {exc}"[:400]
    click.echo(f"tool-gate: {what} failed ({said})", err=True)
    _deny(f"GUARD: {what} failed on this call ({said}), so the gate cannot tell that the call is allowed, and refuses it "
          f"(SEL-291). Make the call in another form, or say in the RESULT what was refused.")


def _tool_call() -> dict:
    """The tool call on stdin. Input that names none is an error here: a gate with nothing to judge has judged nothing."""
    hook = _hook_input()
    if not isinstance(hook, dict) or not hook:
        raise ValueError(f"the hook input is not a tool call: {str(hook)[:80]!r}")
    return hook


@dispatch_group.command("tool-gate", hidden=True)
@click.option("--project", "project", required=True, type=click.Path(exists=True, file_okay=False),
              help="the primary checkout, whose event store the dispatcher reads")
@click.option("--deny-path", "deny_paths", multiple=True,
              help="a directory the session guard refuses (repeatable; the launch line writes them, AD-038-R44)")
@click.option("--network-held", "network_held", is_flag=True,
              help="hold the task's Network header (SELDON_NETWORK_ALLOWLIST) for WebFetch, WebSearch and MCP calls "
                   "(SEL-115; the launch line writes it)")
def tool_gate_command(project, deny_paths, network_held):
    """DISP-001R Part B step 2: the PreToolUse hook each dispatched session is launched with. Not for operators.

    A hard stop on the ledger for this session's task, not yet answered, is delivered here: the tool call is
    refused with the stop's reason (the CLI's `permissionDecision: deny`, whose reason the model reads), and the
    session records `andon_halted` itself, so it halts at a tool boundary instead of being killed inside a call.
    Every other call, and every call of a session the dispatcher did not launch, proceeds untouched.

    SEL-054 (AD-038-R44): first, the session guard. A call that names a path under a `--deny-path` is refused, before
    the event store is read, so the guard holds whatever the store says and the planted controls can try it alone.

    SEL-115 (AD-038-R44 as amended by ADDENDUM 24): then, with `--network-held`, the Network header. Also decided
    before the store is read; the store is read only to record a refusal against the session's launch.

    SEL-302 (AD-038-R44 as amended by ADDENDUM 33): the guard also refuses a `pkill`, a `killall` or a searched `kill`
    that is not held to the session's own processes, with or without a `--deny-path`.

    SEL-291 (REVIEW-018 F-05): a failure to read the call, or in either of those two checks, refuses it. REVIEW-020 F-01:
    so does a failure in what follows them (`_session_gate`), and a stop is delivered whether or not it is recorded."""
    try:
        hook = _tool_call()
    except Exception as exc:                                         # noqa: BLE001 - said, and the call is refused
        _deny_undecided("reading the tool call", exc)
        return
    try:
        from seldon.core import controls as CT
        why = CT.refusal(hook, list(deny_paths)) or CT.signal_refusal(hook)
    except Exception as exc:                                         # noqa: BLE001 - said, and the call is refused
        _deny_undecided("the session guard", exc)
        return
    if why:
        _deny(why)
        return
    project_dir = Path(project).resolve()
    if network_held:
        try:
            hit = CT.network_refusal(hook, CT.allowlist_from_env(os.environ.get(D.NETWORK_ALLOWLIST_ENV)))
        except Exception as exc:                                     # noqa: BLE001 - said, and the call is refused
            _deny_undecided("the network gate", exc)
            return
        if hit:
            _deny(_record_network_refused(project_dir, hit))
            return
    try:
        _session_gate(project_dir, hook)
    except Exception as exc:                                         # noqa: BLE001 - said, and the call is refused
        _deny_undecided("the check for a stop", exc)


def _session_gate(project_dir: Path, hook: dict) -> None:
    """The tool gate's last part, which reads the event store: the session's task went terminal, the call changes the
    task's own spec, or a hard stop is written for it. Its caller refuses the call when this raises."""
    from seldon.core import controls as CT
    events, state_lines = _tool_gate_read(project_dir)
    launch = _hook_launch(project_dir, events)
    if launch is None:
        return
    if _terminal_gate(project_dir, hook, launch, events, state_lines):
        return
    # SEL-065 (factory 29aca810 item 2, AD-038-R48): the merge's `spec_modified`, refused at the tool while the session
    # can still act on the refusal.
    own = CT.own_task_refusal(hook, launch["payload"].get("source_file"))
    if own:
        _deny(own)
        return
    task_id = launch["payload"]["task_id"]
    stop = S.pending_hard_stop(S.task_records(events, task_id, S._ts(launch)))
    if stop is None:
        return
    p = stop.get("payload") or {}
    said = _record_halt(project_dir, {"task_id": task_id, "stop_event_id": stop["event_id"], "at": "tool boundary",
                                      "tool_name": hook.get("tool_name"), "stop_reason": p.get("reason"),
                                      "stop_kind": p.get("kind")})
    reason = (f"HALT: a hard stop is written for task {task_id[:8]} by {p.get('station') or p.get('by')} "
              f"({p.get('reason')}; reading {json.dumps(p.get('reading'), default=str)[:400]}). This tool call is "
              f"refused and {said}. Write the RESULT with what stands, commit it on this "
              f"branch, and end the session.")
    _deny(reason)


@dispatch_group.command("classifier-denied", hidden=True)
@click.option("--project", "project", required=True, type=click.Path(exists=True, file_okay=False),
              help="the primary checkout, whose event store the dispatcher reads")
def classifier_denied_command(project):
    """FRICTION-002 Part D: the PermissionDenied hook each dispatched session is launched with. Not for operators.

    The CLI runs it after its auto-mode classifier denies a tool call, with `tool_name`, `tool_input`,
    `tool_use_id` and `reason`. It records one `classifier_block` for the launch and prints nothing, so the
    denial stands (the hook may not overrule the classifier)."""
    hook = _hook_input()
    project_dir = Path(project).resolve()
    launch = _hook_launch(project_dir, read_events(project_dir))
    if launch is None:
        return
    lp = launch["payload"]
    _emit(project_dir, S.EVENT_CLASSIFIER_BLOCK,
          {"task_id": lp["task_id"], "child_session_id": lp.get("child_session_id"),
           "tool_name": hook.get("tool_name"), "tool_use_id": hook.get("tool_use_id"),
           "reason": hook.get("reason"),
           "tool_input": json.dumps(hook.get("tool_input"), sort_keys=True, default=str)[:S.CLASSIFIER_INPUT_CHARS]},
          actor=resolve_cli_actor())
