"""A halted task is redriven, not re-issued (AD-038-R2, FRICTION-001 Part B).

**Why this exists.** `blocked` used to lead only to `in_progress`, `superseded` and `withdrawn`, and only `proposed`
and `accepted` are dispatchable, so a false stop could only be answered by a new task file, a supersede and a
re-registration: DESK-002's halt became DESK-002R at the cost of one task file, one supersede and 44 minutes
(`docs/design/AD-038_the_machine_reconciles_its_own_state.md` §1, mechanism 2).

**Prior art.** Amazon SQS dead-letter-queue redrive: "By default, dead-letter queue redrive moves messages from a
dead-letter queue to a source queue." A blocked task is a dead-lettered message; the queue needs a redrive, not a new
message. The task keeps its file, its id and its history; `blocked -> accepted` is the one new edge.

`redrive` clears `claimed_by` (and, through the transition out of `blocked`, `block_reason`), records `dispatch_redrive` naming the stop it answers, and walks the
task to `accepted`. The dispatcher redrives on its own in these cases:

- a session it halted, when the stop's cause is one of its own recorded defects (`AUTO_REDRIVE_REASONS`): a station
  that ran its check in the wrong tree (AD-038-R4) or a database outage (R6's 59b2db84);
- a session its transport cut off (`interrupted`, SEL-040, AD-034-R21), once the API's host answers a probe: the
  relaunch reopens the kept worktree (`seldon.core.interruption.resume_plan`). The finish caps it at two
  (`interrupted_thrice`, which is not here, waits for a person). An `interrupted` finish that carries the refused
  usage limit (SEL-252, AD-038 ADDENDUM 29: the account refused the next turn of a session that had worked) is timed
  as a `usage_limit` stop below, not probed (:func:`waits_for_usage_limit`): the API's host answers a probe while the
  account still refuses every turn;
- a launch the account's usage limit refused (`usage_limit`, SEL-155, AD-038-R53), at or after the reset time the
  refusal stated (`resetsAt`, recorded on the finish as `usage_limit.resets_at`), or once the machine's usage-limit
  record is no longer in force (SEL-237, AD-038 ADDENDUM 28: a served trial or a hand retired it), whichever is
  first. It is not one of SEL-040's resumes, since no work was done;
- a DECLARED block (one no dispatcher claim set) on a task with cross-project waits, once every wait's target has
  reached terminal success (AD-038-R8, SEL-008), and only when the block's stored reason (AD-038-R7) was written for
  those waits: it opens "waits on" and names only waited tasks (AD-038-R55, SEL-235). Airflow's `ExternalTaskSensor`
  releases a waiting task on the same condition. A block for any other reason is a hold, which only a hand lifts
  (Kubernetes' `spec.suspend`); the pass records it once as `dispatch_hold_kept`.

Any other cause waits for a redrive from a Desktop or CC session.

**A redriven merge block goes on from its kept branch** (SEL-344, AD-034 ADDENDUM 64; `kept_route`). The work of a
`merge_blocked` task is finished and committed; only its merge was refused. When a new gate can answer the block and the
task has no addendum its last session was not given, the redrive leaves the task `blocked` and asks the next pass to merge
the kept branch on a new gate (`dispatch_worktree.merge_redriven`): no session starts. Otherwise it goes back on the
queue as any other, and its session goes on in the kept tree (`interruption.resume_plan`). Before it, every such redrive
started a new session in a new tree off main.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from seldon.core import interruption as INT
from seldon.core.artifacts import BLOCK_REASON_PROPERTY

#: The actor on every event a pass writes (`seldon.commands.dispatch_root.ACTOR`).
DISPATCHER = "dispatcher"
EVENT_REDRIVE = "dispatch_redrive"

#: SEL-344: where a redrive of a `merge_blocked` task goes (`dispatch_redrive.route`): the pass merges the kept branch on
#: a new gate; a session goes on in the kept tree; or a new launch from main, because the tree is gone or a person asked.
ROUTE_MERGE, ROUTE_SESSION, ROUTE_FRESH = "merge", "session", INT.ROUTE_FRESH
#: What a finish the pass made for a redrive carries: the redrive's event and the reason of the block it answers.
FINISH_KEY = "redriven_merge"
#: The merge blocks a new round can answer with nothing changed on the branch: main moved, the primary was on another
#: branch or held a file, or the gate had no tool. A rule, not a setting, and a closed list: a reason that is not here
#: goes to a session, which can read it.
ANSWERED_BY_A_NEW_ROUND = ("main_kept_moving", "main_red_before_fast_forward", "ff_refused", "primary_wrong_branch",
                           "gate_unrunnable")
#: The merge blocks that say no gate vouched for the tip: a new round answers them once the project has a full tier.
ANSWERED_BY_A_DECLARED_GATE = ("ungated", "regate_unavailable")
#: A red a new gate can answer: main's, one that did not repeat, one nobody has explained, one with no failed file (a
#: timeout). Not `branch`, and not a red with no class. The names are `gate_plan`'s.
REDS_ANSWERED_BY_A_NEW_GATE = ("main", "unshared", "flake", "unclassed")

#: Stops that are the dispatcher's own defects, so it answers them itself (AD-038-R2). Not a tunable: adding a reason
#: here decides that a class of stop is never the session's fault, which is a ruling, not a setting.
#: SEL-155 (AD-038-R53) added `usage_limit`: a launch the account's limit refused before any model turn did no work of
#: its own, so its stop is the account's, not the session's. `session_failed` itself stays out.
AUTO_REDRIVE_REASONS = ("check_unrunnable_wrong_tree", "database_unavailable", "interrupted", "usage_limit")

#: Of those, the reasons redriven only once a probe says the outside service is back (SEL-040, AD-034-R21): a relaunch
#: while the network is still down would be cut off again and spend one of its two resumes on nothing.
PROBED_REASONS = ("interrupted",)

#: Of those, the reasons redriven only at or after the time the stop itself named (SEL-155, AD-038-R53): the refusal's
#: `resetsAt`, as RFC 6585 section 4's `Retry-After`. A relaunch before it would be refused again. SEL-237: or once no
#: usage-limit record is in force (`_time_has_come`), since the account's owner can lift the limit before that time.
TIMED_REASONS = ("usage_limit",)

#: The stop reason a lifted declared block records (AD-038-R8).
WAITS_SATISFIED = "waits_on_satisfied"

#: SEL-235 (AD-038-R55, factory filing ad57d4de): the opening words of a block written for the task's waits. R9 lifts a
#: declared block only when its stored reason opens with these words and every task it names is one of the waits;
#: any other reason is a hold, lifted only by a hand. Not a tunable: the words are the grammar a writer uses to say
#: "this block is the waits", as the dispatcher's own `dispatcher: ` prefix says "this block is mine"
#: (`seldon.core.dispatch.BLOCK_REASON_PREFIX`). Matched case-insensitively, `wait on` included.
WAIT_BLOCK_OPENING = re.compile(r"^\s*waits?\s+on\b", re.IGNORECASE)

#: A task's number as the task files spell it (`SEL-158`, `SQ-048R`, `FAC-326`, `OODA-386`). A decision label such as
#: `AD-038-R9` reads as one too (`AD-038`), on purpose: a reason that names anything but the waited tasks is a hold.
TASK_NUMBER = re.compile(r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*-\d+[A-Za-z]?(?![0-9])")

#: An artifact id or its prefix (eight or more lower-case hex digits), bare or after `<project>:`.
TASK_ID = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{8,}(?:-[0-9a-f-]+)?(?![0-9A-Za-z])")

#: SEL-235 (AD-038-R55): the record the lift pass writes, once per block, for a declared hold whose waits are all met and
#: that it leaves in place, so the hold is seen and not silently stuck.
EVENT_HOLD_KEPT = "dispatch_hold_kept"


class RedriveRefused(ValueError):
    """The task cannot be redriven: it is not blocked, or it does not exist."""


def _ts(event: dict) -> str:
    return str(event.get("timestamp") or "")


def answered_stop(events: list, task_id: str) -> dict | None:
    """The stop a redrive of this task answers: `{event_id, event_type, reason}`, or None when nothing is recorded.

    Read from the task's records since its last `dispatch_launched`, most specific first: the last `session_stop`
    (a station, the operator or the dispatcher stopped the line); else the last `huddle` that carries a `reason`
    (AD-038-R4's wrong-tree check); else a `dispatch_finished` that was not ok (its `failure`, or `finished_not_ok`).
    """
    since, records = "", []
    for e in events:
        p = e.get("payload") or {}
        if p.get("task_id") != task_id:
            continue
        if e.get("event_type") == "dispatch_launched":
            since, records = _ts(e), []
            continue
        if _ts(e) >= since:
            records.append(e)
    for kind, pick in (("session_stop", lambda p: p.get("reason")),
                       ("huddle", lambda p: p.get("reason")),
                       ("dispatch_finished", lambda p: None if p.get("ok") else (p.get("failure") or "finished_not_ok"))):
        for e in reversed(records):
            if e.get("event_type") != kind:
                continue
            reason = pick(e.get("payload") or {})
            if reason:
                return {"event_id": e.get("event_id"), "event_type": kind, "reason": reason}
    return None


def already_redriven(events: list, stop: dict | None) -> bool:
    """Has a `dispatch_redrive` already answered this stop? Keeps the automatic redrive to one per stop."""
    if stop is None:
        return False
    return any(e.get("event_type") == EVENT_REDRIVE and (e.get("payload") or {}).get("answers") == stop["event_id"]
               for e in events)


def _needs_work(merge: dict, full_tier: bool) -> str | None:
    """Why no new gate can answer this merge block with the branch as it is, or None when one can."""
    reason = merge.get("reason")
    if reason == "regate_red":
        cls = (merge.get("red_class") or {}).get("class")
        if cls in REDS_ANSWERED_BY_A_NEW_GATE:
            return None
        return ("the red is the branch's own" if cls == "branch" else "the red has no class on record")
    if reason in ANSWERED_BY_A_DECLARED_GATE:
        return None if full_tier else f"the merge was blocked `{reason}` and the project declares no merge gate"
    return None if reason in ANSWERED_BY_A_NEW_ROUND else f"`{reason}` is answered by a change, not by another gate"


def kept_route(project_dir: Path, events: list, task_id: str, *, main: str, full_tier: bool,
               ask: str | None = None, automatic: bool = False) -> dict | None:
    """Where a redrive of this task goes when its current finish is `merge_blocked` (SEL-344, AD-034 ADDENDUM 64).

    The current finish is the relaunch's (`interruption.redriven_finish`), so a launch that did no work, and its finish,
    are passed over here too (REVIEW-025 F-05). A fresh start a person asked for since that finish stands until it is
    made or another route is named.

    Args:
        project_dir: The primary checkout.
        events: The event store.
        task_id: The full artifact id.
        main: The project's `dispatch.branch`.
        full_tier: Whether the project has a gate the merge round can run in full (`gate_record_rule.full_tier`).
        ask: What the person named, over what the block says: `ROUTE_MERGE` (`--regate`) or `ROUTE_FRESH` (`--fresh`).
        automatic: The dispatcher redrives by itself. When a launch that did no work ended since the block, what stopped
            is that launch, and it is what is made again: never a merge, which nobody asked for.

    Returns:
        `{route, why, reason, addenda, answers, worktree, branch}`, or None when the current finish is no merge block.
        `addenda` are those on main that the last session was not given (`dispatch.addenda_not_given`, SEL-287).

    Raises:
        RedriveRefused: `--regate` with nothing kept to gate, or with an addendum nobody has read.
    """
    from seldon.core.dispatch import addenda_not_given
    at = INT.redriven_finish(events, task_id)
    if at is None or at["finish"]["payload"].get("outcome") != INT.MERGE_BLOCKED:
        return None
    fin = at["finish"]
    fp = fin["payload"]
    merge = fp.get("merge") or {}
    out = {"route": ROUTE_FRESH, "why": None, "reason": merge.get("reason"), "addenda": [],
           "answers": fin.get("event_id"), "worktree": fp.get("worktree"), "branch": fp.get("branch")}
    if ask == ROUTE_FRESH:
        return {**out, "why": "a fresh start was asked for"}
    if at["fresh"] and not at["relaunched"] and ask is None:
        return {**out, "why": "a fresh start was asked for, and no session has started since"}
    wt, gone = INT.kept_tree(project_dir, fp.get("worktree"), fp.get("branch"))
    if wt is None:
        if ask == ROUTE_MERGE:
            raise RedriveRefused(f"there is nothing to gate again: {gone}")
        return {**out, "why": gone}
    unread = None
    try:
        out["addenda"] = addenda_not_given(Path(project_dir), events, fp, main)
    except (LookupError, RuntimeError, KeyError) as exc:
        # A session reads its addenda itself; a merge would go over one unseen.
        unread = f"which addenda its last session was given cannot be read ({type(exc).__name__}: {str(exc)[:200]})"
    work = (f"its last session was not given {', '.join(out['addenda'])}" if out["addenda"] else unread)
    if ask == ROUTE_MERGE:
        if work:
            raise RedriveRefused(f"not gated again: {work}; redrive it without --regate")
        return {**out, "route": ROUTE_MERGE, "why": "a new gate was asked for"}
    work = work or _needs_work(merge, full_tier) or (
        "the launch that did no work is made again" if automatic and at["no_work_since"] else None)
    if work:
        return {**out, "route": ROUTE_SESSION, "why": work}
    return {**out, "route": ROUTE_MERGE, "why": f"nothing new to do, and a new gate can answer `{merge['reason']}`"}


def route_of(project_dir: Path, events: list, task_id: str, ask: str | None = None,
             automatic: bool = False) -> dict | None:
    """:func:`kept_route` with the project's own branch and gate. The configuration is read only for a merge block."""
    at = INT.redriven_finish(events, task_id)
    fin = at and at["finish"]
    if fin is None or fin["payload"].get("outcome") != INT.MERGE_BLOCKED:
        if ask is not None:
            raise RedriveRefused(f"--{'regate' if ask == ROUTE_MERGE else 'fresh'} is for a task whose merge was "
                                 f"blocked; this one's last finish is "
                                 f"{(fin['payload'].get('outcome') if fin else None) or 'not on record'}")
        return None
    from seldon.core.dispatch import load_dispatch_config
    from seldon.core.gate_record import CONFIG_KEY
    from seldon.core.gate_record_rule import full_tier
    cfg = load_dispatch_config(Path(project_dir))
    return kept_route(project_dir, events, task_id, main=cfg["branch"], ask=ask, automatic=automatic,
                      full_tier=full_tier(cfg.get("gate_command"), cfg.get(CONFIG_KEY)) is not None)


def held_by_hand(events: list, task_id: str) -> str | None:
    """The reason a person blocked this task with, while it stands, or None (REVIEW-025 F-01, F-02).

    A block set by `seldon task update --state blocked --reason` or its MCP tool stays until a hand lifts it (AD-038
    ADDENDUM 27, section 3), whatever the pass had blocked the task for before. Every path by which a pass lifts a block
    without being asked reads this beside the state. It is the stored reason's last writer: the task leaving `blocked`
    clears the reason, a block of the pass replaces it, and a later redrive answers it."""
    held = None
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == EVENT_REDRIVE and p.get("task_id") == task_id:
            held = None
        elif e.get("event_type") == "artifact_updated" and p.get("artifact_id") == task_id:
            properties = p.get("properties") or {}
            if BLOCK_REASON_PROPERTY in properties:
                held = properties[BLOCK_REASON_PROPERTY] if e.get("actor") != DISPATCHER else None
    return held or None


def unless_held(project_dir: Path, task_id: str, over: str | None = None):
    """REVIEW-026 F-01: the `guard` of a write by which the dispatcher takes a task out of `blocked`
    (`artifacts.commit_writes`): why not, when a person holds the task, else None.

    It is asked under the store's lock, with the write. A path that reads the hold before its work is only sparing itself
    the work: the merge of the task before it, a gate or a probe can take hours, and a hold set in that time stands too.
    `over` is the hold a person's own command named the task over, which that command lifts; a newer one stands."""
    from seldon.core.events import read_events

    def held() -> str | None:
        now = held_by_hand(read_events(Path(project_dir)), task_id)
        return f"{task_id[:8]} is held by a person ({now[:200]})" if now and now != over else None
    return held


def awaiting_merge(events: list, task_id: str) -> dict | None:
    """The `dispatch_redrive` that asked for this task's kept branch to be merged and that no finish has answered: what
    the next pass takes up. A later redrive (a fresh start) replaces it, and a hold a person set after it withdraws it."""
    if held_by_hand(events, task_id):
        return None
    for e in reversed(events):
        if (e.get("payload") or {}).get("task_id") != task_id:
            continue
        if e.get("event_type") == EVENT_REDRIVE:
            return e if e["payload"].get("route") == ROUTE_MERGE else None
        if e.get("event_type") == "dispatch_finished":
            return None
    return None


def redriven_line(task_id: str, out: dict) -> str:
    """What `seldon dispatch redrive` and its MCP tool say of the payload :func:`redrive` returned."""
    answers = f"answers {out['stop_event_type'] or 'no recorded stop'} {out['stop_reason'] or ''}".rstrip()
    route = out.get("route")
    if route == ROUTE_MERGE:
        return (f"redriven: {task_id[:8]} {out['source_file']} stays blocked until the next pass, which merges its kept "
                f"branch {out['kept_branch']} on a new gate; no session starts ({out['route_why']}); {answers}")
    line = f"redriven: {task_id[:8]} {out['source_file']} blocked -> accepted; {answers}"
    if route == ROUTE_SESSION:
        return f"{line}; its session goes on in {out['kept_worktree']} ({out['route_why']})"
    return f"{line}; its session starts in a new tree ({out['route_why']})" if route == ROUTE_FRESH else line


def redrive(project_dir: Path, driver, database: str, domain_config, task_id: str, actor: str,
            session_id: str | None = None, events: list | None = None, stop: dict | None = None,
            ask: str | None = None, over: str | None = None) -> dict:
    """Walk a blocked task back to `accepted`, recording the stop it answers.

    SEL-344: a task whose merge was blocked, whose kept branch a new gate can answer for, is not walked: the record alone
    is written (`route: merge`), and the next pass merges the branch from `blocked`, as it does R42's (`kept_route`).

    Args:
        project_dir: The project root (the event store).
        driver: Neo4j driver.
        database: The project database.
        domain_config: The loaded domain configuration (the state machine).
        task_id: The full artifact id.
        actor: Who redrives: `dispatcher` for the automatic redrive, `desktop`, `cc` or `human` otherwise. `seldon
            qc chart` counts a non-dispatcher redrive as an operator intervention (AD-038-R6).
        session_id: Recorded on the events.
        events: The event store, when the caller has read it already.
        stop: The stop this redrive answers, `{event_id, event_type, reason}`, when the caller knows it better than
            :func:`answered_stop` does (a declared block has no session records to read it from).
        ask: `ROUTE_MERGE` or `ROUTE_FRESH` when the person named the route of a merge block (`kept_route`).
        over: The declared block's reason the dispatcher judged to be for its waits, which this redrive lifts
            (:func:`lift_satisfied_waits`). A reason a person has stored since then stands (REVIEW-027 F-03).

    Returns:
        The `dispatch_redrive` payload.

    Raises:
        RedriveRefused: When the task does not exist, is not `blocked`, already waits for the pass to merge its kept
            branch, or cannot take the route `ask` names; or when the dispatcher redrives by itself a task a person
            holds (:func:`unless_held`), but over the hold named in `over`.
    """
    from seldon.core.artifacts import StateMoved, commit_writes, ledger_only, plan_task_transition, plan_update_artifact
    from seldon.core.events import make_event, read_events

    guard = unless_held(project_dir, task_id, over=over) if actor == DISPATCHER else None
    with driver.session(database=database) as s:
        row = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS state, t.claimed_by AS claimed_by, "
                    "t.source_file AS source_file, t.block_reason AS block_reason", id=task_id).single()
    if row is None:
        raise RedriveRefused(f"no ResearchTask {task_id}")
    if row["state"] != "blocked":
        raise RedriveRefused(f"task {task_id[:8]} is {row['state']}, not blocked: only a halted task is redriven "
                             f"(AD-038-R2)")
    events = read_events(Path(project_dir)) if events is None else events
    stop = stop or answered_stop(events, task_id)
    route = route_of(Path(project_dir), events, task_id, ask, automatic=actor == DISPATCHER)
    payload = {"task_id": task_id, "source_file": row["source_file"], "answers": stop and stop["event_id"],
               "stop_event_type": stop and stop["event_type"], "stop_reason": stop and stop["reason"],
               "cleared_claim": row["claimed_by"], "cleared_block_reason": row["block_reason"], "by": actor,
               "automatic": actor == "dispatcher"}
    if route is not None:
        payload.update({"route": route["route"], "route_why": route["why"], "kept_worktree": route["worktree"],
                        "kept_branch": route["branch"], "addenda_not_given": route["addenda"],
                        **({"asked": True} if ask else {})})
        if route["route"] == ROUTE_MERGE:
            if awaiting_merge(events, task_id) is not None:
                raise RedriveRefused(f"task {task_id[:8]} is already redriven: the next pass merges its kept branch "
                                     f"{route['branch']} on a new gate (`--fresh` starts it again in a new tree)")
            # Nothing is cleared: the task leaves `blocked` when the pass takes its branch to the merge round.
            payload.update({"cleared_claim": None, "cleared_block_reason": None})
            asked = ledger_only(make_event(event_type=EVENT_REDRIVE, actor=actor, authority="accepted",
                                           payload=payload, session_id=session_id))
            try:
                commit_writes(project_dir, driver, database, [asked], guard=guard)
            except StateMoved as exc:
                raise RedriveRefused(f"not redriven: {exc}") from exc
            return payload
    # The claim first: an `accepted` task still carrying `claimed_by` would read as in flight to anything that keys
    # on the marker rather than the state. All three lines are planned (the transition validated) before the first
    # is appended, and they go down in one ledger write (SEL-007).
    writes = [plan_update_artifact(project_dir=project_dir, driver=driver, database=database, artifact_id=task_id,
                                   properties={"claimed_by": None, "claimed_at": None}, actor=actor,
                                   authority="accepted", session_id=session_id),
              ledger_only(make_event(event_type=EVENT_REDRIVE, actor=actor, authority="accepted",
                                     payload=payload, session_id=session_id))]
    transition, _ = plan_task_transition(project_dir=project_dir, driver=driver, database=database,
                                          domain_config=domain_config, artifact_id=task_id,
                                          current_state="blocked", new_state="accepted", actor=actor,
                                          authority="accepted", session_id=session_id)
    try:
        commit_writes(project_dir, driver, database, writes + transition, expect={task_id: "blocked"}, guard=guard)
    except StateMoved as exc:                               # REVIEW-018 F-01: withdrawn, say, since the read above
        raise RedriveRefused(f"not redriven: {exc}") from exc
    return payload


def auto_redrive(project_dir: Path, driver, database: str, domain_config, session_id: str | None = None,
                 probe=None, leave=frozenset()) -> list:
    """Redrive every dispatcher-claimed blocked task whose stop is one of `AUTO_REDRIVE_REASONS`, once per stop, and
    every declared block whose cross-project waits are all satisfied (:func:`lift_satisfied_waits`).

    A stop in `TIMED_REASONS` is redriven only once the time its finish recorded has come (SEL-155).
    A stop in `PROBED_REASONS` is redriven only when `probe()` returns ``{"ok": True, ...}``; with no probe it waits.
    Each probe's answer is recorded (`interruption_probe`) when it differs from the last one recorded for that stop,
    so a long outage writes one line, not one per pass.

    `leave` (SEL-276) holds the ids of tasks whose kept branch the same pass regates after this; none is redriven. Nor is
    a task a person has since blocked in words of their own (:func:`held_by_hand`), and one that is refused at its write
    (held while the probe ran, say) is named and the next is taken up.

    Returns the `dispatch_redrive` payloads written. The caller holds the lease with no claim in flight.
    """
    from seldon.core.events import read_events

    with driver.session(database=database) as s:
        blocked = [dict(r) for r in s.run(
            "MATCH (t:ResearchTask {state: 'blocked'}) WHERE t.claimed_by STARTS WITH 'dispatcher:' "
            "RETURN t.artifact_id AS id ORDER BY t.created_at")]
    done = []
    if blocked:
        events = read_events(Path(project_dir))
        for b in blocked:
            if b["id"] in leave or held_by_hand(events, b["id"]):
                continue
            stop = answered_stop(events, b["id"])
            if stop is None or stop["reason"] not in AUTO_REDRIVE_REASONS or already_redriven(events, stop):
                continue
            timed = stop["reason"] in TIMED_REASONS or waits_for_usage_limit(events, stop)
            if timed and not _time_has_come(events, stop):
                continue
            if not timed and stop["reason"] in PROBED_REASONS and not _probe_answers(
                    project_dir, events, b["id"], stop, probe, session_id):
                continue
            try:                                # SEL-368: a refusal is this task's, not that of the ones after it
                done.append(redrive(project_dir, driver, database, domain_config, b["id"], "dispatcher", session_id,
                                    events=events))
            except RedriveRefused as exc:
                print(f"redrive: {b['id'][:8]} is not redriven: {exc}", file=sys.stderr)
    return done + lift_satisfied_waits(project_dir, driver, database, domain_config, session_id)


def waits_for_usage_limit(events: list, stop: dict) -> bool:
    """SEL-252 (AD-038 ADDENDUM 29): is this stop a finish that carries a refused usage limit (`usage_limit` in its
    payload), so its redrive is timed by the limit's hold (:func:`_time_has_come`) and not probed? True for an
    `interrupted` finish the limit cut off after work; the `usage_limit` outcome is timed already (`TIMED_REASONS`)."""
    from seldon.core import usage_limit as UL
    if stop.get("event_type") != "dispatch_finished":
        return False
    fin = next((e for e in events if e.get("event_id") == stop["event_id"]), None)
    return bool(((fin or {}).get("payload") or {}).get(UL.USAGE_LIMIT))


def _time_has_come(events: list, stop: dict) -> bool:
    """SEL-155: has the reset the stop's finish recorded (`usage_limit.resets_at`) come? A finish with no readable
    reset time is never due, so it waits for a person as `session_failed` did.

    SEL-237 (AD-038-R53 as amended by ADDENDUM 28): or has the hold ended? A task the limit refused is redriven once the
    machine's record is no longer in force, whenever that is: a served trial retired it, a hand retired it with
    `seldon dispatch usage-limit --lift`, or its reset came. On 2026-12-12 the record was moved aside at 22:10Z and
    factory's OODA-382 stayed blocked "until 2026-12-19T02:00:00Z" on its own finish (DIAG-010 condition 2). Not
    while any record is in force (a newer refusal is the same account's), and not for a finish whose refusal was never
    written to the record (`usage_limit_record_error`), whose hold no record shows: that keeps the stated reset, so an
    unwritable record never relaunches into the limit every pass. A record that cannot be read ends nothing."""
    from seldon.core import usage_limit as UL

    fin = next((e for e in events if e.get("event_id") == stop["event_id"]), None)
    payload = (fin or {}).get("payload") or {}
    if UL.due(payload.get(UL.USAGE_LIMIT)):
        return True
    if payload.get("usage_limit_record_error"):
        return False
    try:
        return UL.in_force() is None
    except UL.UsageLimitError:
        return False


def _probe_answers(project_dir: Path, events: list, task_id: str, stop: dict, probe, session_id) -> bool:
    """Run the probe for one probed stop and record its answer when it changed. True when the service answers."""
    from seldon.core.events import append_event, make_event
    from seldon.core.interruption import EVENT_PROBE

    if probe is None:
        return False
    out = probe()
    last = None
    for e in events:
        p = e.get("payload") or {}
        if e.get("event_type") == EVENT_PROBE and p.get("answers") == stop["event_id"]:
            last = p
    if last is None or bool(last.get("ok")) != bool(out.get("ok")):
        append_event(Path(project_dir), make_event(EVENT_PROBE, "dispatcher", "accepted",
                                                   {"task_id": task_id, "answers": stop["event_id"],
                                                    "stop_reason": stop["reason"], **out}, session_id=session_id))
    return bool(out.get("ok"))


def _last_block_event(events: list, task_id: str) -> dict | None:
    """The newest `artifact_state_changed` into `blocked` for this task: the stop a lifted declared block answers."""
    for e in reversed(events):
        p = e.get("payload") or {}
        if (e.get("event_type") == "artifact_state_changed" and p.get("artifact_id") == task_id
                and p.get("to_state") == "blocked"):
            return e
    return None


def _waited_names(targets: dict) -> tuple[set, list]:
    """The task numbers and the full ids a block may name for these waits.

    A target's number is the FIRST task number in its name (the task-file stem) and the first in its description:
    only the leading one, because a description may mention other tasks (SEL-158's could name SEL-170, which replaces
    it), and those are not waits.
    """
    numbers, ids = set(), []
    for qualified, st in targets.items():
        ids.append(qualified.split(":", 1)[-1])
        for text in ((st and st.name) or "", (st and st.description) or ""):
            m = TASK_NUMBER.search(text)
            if m:
                numbers.add(m.group(0).upper())
    return numbers, ids


def block_for_waits(reason: str | None, targets: dict) -> bool:
    """Is this declared block written for its waits (AD-038-R55), so that their being met lifts it?

    True only when ``reason`` opens with "waits on" (:data:`WAIT_BLOCK_OPENING`), names at least one task, and every
    task it names (a task number, an artifact id or prefix, bare or as ``<project>:<prefix>``) is one of ``targets``.
    Anything else is a hold: a reason in other words (an operator's word, a fault under diagnosis, a plan), a
    "waits on" naming a task that is not a recorded wait, one naming no task, and a block with no reason at all.
    A reason is prose, so the reading fails closed: what it cannot tell is a wait is a hold, which a hand lifts and the
    held ring (AD-038-R36) keeps in view; it never lifts what was not meant.

    REVIEW-016 F-02: so is a reason that says anything beside its waits (:func:`_says_only`). "waits on SEL-158, and on
    the operator's word" named only the wait, and was lifted without him.

    Args:
        reason: The block's stored ``block_reason`` (AD-038-R7).
        targets: ``{<project>:<artifact_id>: TargetState}`` for the task's waits, as ``cross_project.read_targets``
            returns them (the name and description are what a task number is read from).
    """
    if not reason or not WAIT_BLOCK_OPENING.match(reason):
        return False
    numbers, ids = _waited_names(targets)
    named_numbers = [m.group(0).upper() for m in TASK_NUMBER.finditer(reason)]
    named_ids = [m.group(0) for m in TASK_ID.finditer(reason)]
    if not named_numbers and not named_ids:
        return False
    return (all(n in numbers for n in named_numbers)
            and all(any(i.startswith(ref) for i in ids) for ref in named_ids)
            and _says_only(reason, targets))


#: REVIEW-016 F-02: the words that may join the waited tasks in a block written for its waits. The grammar's, as
#: `WAIT_BLOCK_OPENING` is; every other word is something else the block waits for.
WAIT_JOINING_WORDS = frozenset({"and", "task", "tasks"})
_WORD = re.compile(r"[A-Za-z0-9]+(?:['\u2019][A-Za-z]+)?")


def _says_only(reason: str, targets: dict) -> bool:
    """Does ``reason``, after "waits on", hold nothing but the waited tasks? Each may be written by its number, its id,
    its file's stem or as ``<project> <ref>``; a parenthesis may repeat words of their names ("(the spend look)")."""
    names = [st.name for st in targets.values() if st and st.name]
    projects = {q.split(":", 1)[0].lower() for q in targets if ":" in q}
    title = {w.lower() for n in names for w in re.split(r"[^A-Za-z0-9]+", n) if w}
    rest = reason[WAIT_BLOCK_OPENING.match(reason).end():]
    for n in names:
        rest = rest.replace(n, " ")
    rest = TASK_ID.sub(" ", TASK_NUMBER.sub(" ", rest))
    for note in re.findall(r"\(([^()]*)\)", rest):
        if any(w.group(0).lower() not in title for w in _WORD.finditer(note)):
            return False
    rest = re.sub(r"\([^()]*\)", " ", rest)
    return all(w.group(0).lower() in WAIT_JOINING_WORDS | projects for w in _WORD.finditer(rest))


def _record_hold_kept(project_dir: Path, events: list, task_id: str, block: dict | None, reason: str | None,
                      waits: list, session_id: str | None) -> dict | None:
    """Write one :data:`EVENT_HOLD_KEPT` for this block, unless one was already written for it. Returns its payload."""
    from seldon.core.events import append_event, make_event

    answers = block and block.get("event_id")
    for e in events:
        p = e.get("payload") or {}
        if (e.get("event_type") == EVENT_HOLD_KEPT and p.get("task_id") == task_id
                and p.get("answers") == answers and p.get("block_reason") == reason):
            return None
    payload = {"task_id": task_id, "answers": answers, "block_reason": reason, "waits": list(waits),
               "why": ("its waits are all satisfied, and its reason is not one written for them (AD-038-R55): "
                       "a hold is lifted by a hand"),
               "clears": (f"seldon task update {task_id[:8]} --state accepted (or seldon dispatch redrive "
                          f"{task_id[:8]}) when the hold's own reason is answered")}
    event = make_event(EVENT_HOLD_KEPT, "dispatcher", "accepted", payload, session_id=session_id)
    append_event(Path(project_dir), event)
    events.append(event)
    return payload


def lift_satisfied_waits(project_dir: Path, driver, database: str, domain_config,
                         session_id: str | None = None) -> list:
    """Redrive every declared block whose cross-project waits are all satisfied and that is for them (AD-038-R8, R55).

    A declared block is one no dispatcher claim set (`claimed_by` absent or not `dispatcher:`): a Desktop, CC or
    operator session recorded that the task waits. A session the dispatcher halted keeps AD-038-R2's rule, because a
    satisfied wait says nothing about why that session stopped. A wait whose other graph could not be read is not
    satisfied, so an outage never lifts a block.

    SEL-235 (AD-038-R55, factory filing ad57d4de): a declared block is lifted only when its stored reason was written for
    its waits (:func:`block_for_waits`). A hold placed for any other reason (four such were lifted from 2026-12-06 to
    2026-12-08, two of them placed on the operator's word) stays, and the pass records it once
    (:data:`EVENT_HOLD_KEPT`), as Kubernetes' `spec.suspend` stays set until its setter clears it whatever the job
    waits on.

    Returns the `dispatch_redrive` payloads written, each answering the block's own state-change event with reason
    :data:`WAITS_SATISFIED`.
    """
    from seldon.core import cross_project as X
    from seldon.core.events import read_events

    with driver.session(database=database) as s:
        rows = [dict(r) for r in s.run(
            "MATCH (t:ResearchTask {state: 'blocked'}) "
            "WHERE size(coalesce(t.waits_on_external, [])) > 0 "
            "  AND NOT coalesce(t.claimed_by, '') STARTS WITH 'dispatcher:' "
            "RETURN t.artifact_id AS artifact_id, t.waits_on_external AS waits_on_external, "
            "       t.block_reason AS block_reason "
            "ORDER BY t.created_at")]
    if not rows:
        return []
    unmet = X.unsatisfied_waits(Path(project_dir), rows)
    ready = [r for r in rows if r["artifact_id"] not in unmet]
    if not ready:
        return []
    # A second read of the met targets only, for their names: a block may name a waited task by its number. The waits
    # were satisfied a moment ago; a target the second read cannot see names nothing, so its block reads as a hold.
    from seldon.config import load_project_config
    states = X.read_targets(sorted({q for r in ready for q in r[X.PROPERTY]}), Path(project_dir),
                            load_project_config(Path(project_dir)))
    events = read_events(Path(project_dir))
    done = []
    for r in ready:
        tid = r["artifact_id"]
        if awaiting_merge(events, tid) is not None:
            continue                            # SEL-344: lifted already; a pass merges its kept branch from `blocked`
        block = _last_block_event(events, tid)
        waits = list(r[X.PROPERTY])
        if not block_for_waits(r.get("block_reason"), {q: states.get(q) for q in waits}):
            _record_hold_kept(project_dir, events, tid, block, r.get("block_reason"), waits, session_id)
            continue
        stop = {"event_id": block and block.get("event_id"), "event_type": "artifact_state_changed",
                "reason": WAITS_SATISFIED}
        # REVIEW-027 F-03: the waits were read from other projects' graphs since this reason was, and a person may have
        # replaced it. Only the reason judged above is lifted; the refusal is this task's, not the ones' after it.
        try:
            done.append(redrive(project_dir, driver, database, domain_config, tid, "dispatcher", session_id,
                                events=events, stop=stop, over=r["block_reason"]))
        except RedriveRefused as exc:
            print(f"redrive: {tid[:8]} is not lifted for its waits: {exc}", file=sys.stderr)
    return done
