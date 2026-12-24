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
"""
from __future__ import annotations

import re
from pathlib import Path

EVENT_REDRIVE = "dispatch_redrive"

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


def redrive(project_dir: Path, driver, database: str, domain_config, task_id: str, actor: str,
            session_id: str | None = None, events: list | None = None, stop: dict | None = None) -> dict:
    """Walk a blocked task back to `accepted`, recording the stop it answers.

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

    Returns:
        The `dispatch_redrive` payload.

    Raises:
        RedriveRefused: When the task does not exist or is not `blocked`.
    """
    from seldon.core.artifacts import StateMoved, commit_writes, ledger_only, plan_task_transition, plan_update_artifact
    from seldon.core.events import make_event, read_events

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
    payload = {"task_id": task_id, "source_file": row["source_file"], "answers": stop and stop["event_id"],
               "stop_event_type": stop and stop["event_type"], "stop_reason": stop and stop["reason"],
               "cleared_claim": row["claimed_by"], "cleared_block_reason": row["block_reason"], "by": actor,
               "automatic": actor == "dispatcher"}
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
        commit_writes(project_dir, driver, database, writes + transition, expect={task_id: "blocked"})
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

    `leave` (SEL-276) holds the ids of tasks whose kept branch the same pass regates after this; none is redriven.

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
            if b["id"] in leave:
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
            done.append(redrive(project_dir, driver, database, domain_config, b["id"], "dispatcher", session_id,
                                events=events))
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
        block = _last_block_event(events, tid)
        waits = list(r[X.PROPERTY])
        if not block_for_waits(r.get("block_reason"), {q: states.get(q) for q in waits}):
            _record_hold_kept(project_dir, events, tid, block, r.get("block_reason"), waits, session_id)
            continue
        stop = {"event_id": block and block.get("event_id"), "event_type": "artifact_state_changed",
                "reason": WAITS_SATISFIED}
        done.append(redrive(project_dir, driver, database, domain_config, tid, "dispatcher", session_id,
                            events=events, stop=stop))
    return done
