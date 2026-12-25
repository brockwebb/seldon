"""A launch the account's usage limit refused is redriven at the limit's reset, and nothing is launched into a refused
limit (SEL-155, AD-038 ADDENDUM 26: AD-038-R53, R54).

**Why this exists.** On 2026-12-05 the week's allowance ran out at about 01:04Z and reset at 02:00Z. Every session
launched in that hour wrote, in its first lines, a `rate_limit_event` whose `rate_limit_info.status` was `rejected`
with `resetsAt` 1796436000 (02:00:00Z), the CLI's synthetic turn "You've hit your weekly limit", and exited 1 within
about six seconds. `interruption.classify` does not class that (it is no transport failure), so each finish recorded
`session_failed`, which no pass redrives. At least 29 launches in four repositories were blocked; nothing relaunched
them at 02:00Z; a Desktop thread redrove 21 by hand at 02:06Z (factory filing `b274a116`). SEL-147's launch at
01:53:06Z (`dispatch_finished` af9df3d0) is the fixture: `tests/fixtures/usage_limit_stop/`.

**Prior art.** HTTP 429 Too Many Requests with `Retry-After` (RFC 6585 section 4; RFC 9110 section 10.2.3): a refusal
that says when to come back is retried at that time, not treated as a failure, and a client that has been told to wait
does not send meanwhile. SEL-040 (AD-034-R21) already holds the shape for a transport cut-off (`interrupted`, redriven
once a probe says the service answers); the usage limit is the same kind of stop with a better signal, since the
stream states the reset time, so no probe is needed.

**What is read.** Only the stream's own records: the newest `rate_limit_event` whose `rate_limit_info.status` is
`rejected` (never `overageStatus`, which reads `rejected` on every event of an account with overage disabled, an
`allowed_warning` included) and whether any assistant record came from a model (one not marked `<synthetic>`). A
session is a usage-limit stop (:func:`classify`) only when the limit was refused, it exited non-zero, no model served
it, it did no model turn and it committed no RESULT.

**SEL-252 (AD-038 ADDENDUM 29): a session the limit cuts off after it has worked is interrupted.** Such a session did
not stop for its own reasons: the account refused its next turn. squiddy SQ-214's first session (2026-12-12, 249
turns) ended on the same refused `rate_limit_event`, the CLI's 429 `usage_limit_reached` turn and `terminal_reason:
api_error` as a refused launch, and, recorded `session_failed`, sat blocked 15 hours with 342 uncommitted lines in its
kept tree (factory filing bfd97bf0). It is the 429 with `Retry-After` again, met mid-job: a job preempted mid-run is
requeued and resumed, not failed (Slurm `--requeue`; Kubernetes' disruption condition, which SEL-040 follows). So
:func:`classify_after_work` reads it: the limit was refused AFTER the session's last model turn (no model turn
follows the refusal), it exited non-zero, it committed no RESULT, and it worked (a model turn, or a model served it).
The finish records it `interrupted` with the refused limit beside the interruption reading
(`finish_rule.classify_finish` 5b), the machine holds on it as on a refused launch, its redrive waits for the hold to
end, not for the probe (`redrive.waits_for_usage_limit`), and the relaunch resumes the kept worktree
(`interruption.resume_plan`), its tokens carried toward the cap (AD-034-R22). A session that met the limit and then
committed its RESULT, or exited 0, keeps the finish it had.

**Where the refusal is kept.** Every repository's dispatcher launches under the same account, so one refusal is a
fact about all of them. It is recorded once per machine in :data:`RECORD_FILE`, in the parent of the model registry's
`refresh.holds_dir` (`models/registry.yaml`: `~/.local/share/seldon`), the directory where the CLI every dispatcher
launches is installed and where run holds that every repository's dispatcher reads are kept (AD-035-R13). The newest
refusal wins unless an older one in force resets later.

**SEL-237 (AD-038 ADDENDUM 28): the hold is tried, and retired on a served launch.** On 2026-12-12 the week was
refused at 08:40Z with a reset of 2026-12-19T02:00Z; he reset the plan that morning, and every dispatcher held until
he renamed the file at 22:10Z. The provider's `resetsAt` did not move with his reset (the first reading after the
rename, 22:15:06Z, still named 2026-12-19, with `utilization` 0.04): the stated time is the provider's statement at
the moment of refusal, and the account's owner can change the fact behind it, so only a request can tell. And a
refused launch bills nothing (`docs/evidence/usage_limit_trial/before.md`: 0 tokens, about 5 s of the CLI). So the
hold follows the circuit breaker's half-open state (Nygard; squiddy R-275, which built it for a lane's breaker): every
:data:`TRIAL_EVERY_KEY` seconds (one value for the machine, in the model registry beside `refresh.holds_dir`) ONE
launch on the machine is let through, the first the pass would make anyway (:func:`hold`, under a lock beside the
record, so two dispatchers in one second make one trial). Refused, its finish rewrites the record with the new reading
and the trial count (:func:`remember`); served (:func:`served`: a model turn, or a result naming a model), the record
is retired (:func:`retire`): renamed beside itself with `.lifted_<UTC>_by_<who>`, the forms factory's
`stop_lifted_marker` and `stop_lifted_by` already read, and the caller writes :data:`EVENT_LIFTED` with `held_s`,
`trials` and `stale_s`. The tasks the hold refused are redriven once no record is in force (`redrive._time_has_come`).

**One stop for the machine.** Once a served trial retires the record, the record can no longer pause the machine (on
2026-12-13 it was used as one). :data:`STOP_FILE` beside the record is that stop: every pass reads it where it reads
its project's own `dispatch.stop_file` (`seldon.core.dispatch.present_stop`).
"""
from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

#: The finish outcome, the `failure` a finish carries and so the stop reason `redrive.answered_stop` reads.
USAGE_LIMIT = "usage_limit"

#: The stream record the CLI writes for the account's limit, and the status that means the request was refused.
EVENT_RATE_LIMIT = "rate_limit_event"
STATUS_REJECTED = "rejected"

#: The machine's record of the newest refused limit, beside `refresh.holds_dir` (module docstring).
RECORD_FILE = "usage_limit.json"

#: SEL-237: the model registry's `refresh` key for the seconds between two trials of a hold (one value for the
#: machine, beside `holds_dir`, the key the record's path comes from). Not in code: AD-038-R54 as amended re-reads it
#: from the retire events.
TRIAL_EVERY_KEY = "usage_limit_trial_every_s"

#: SEL-237: the event a retire writes, in the store of the repository whose trial or verb retired the record.
EVENT_LIFTED = "usage_limit_lifted"

#: SEL-237: a retired record is renamed `<RECORD_FILE><LIFTED_MARKER><UTC><LIFTED_BY><who>`. The two forms are the
#: ones factory's `scripts/silent_intervals.yaml` (`stop_lifted_marker`, `stop_lifted_by`) already reads for a lifted
#: stop file, so a reader of one reads the other.
LIFTED_MARKER = ".lifted_"
LIFTED_BY = "_by_"

#: SEL-237 Part B: the machine's one stop file, beside the record. Every pass reads it where it reads its project's own
#: `dispatch.stop_file`.
STOP_FILE = "DISPATCH_STOP"

#: The lock beside the record under which a trial is claimed, bound, settled and a record retired.
LOCK_FILE = ".usage_limit.lock"


class UsageLimitError(RuntimeError):
    """The machine's usage-limit record cannot be located or read. Raised; the pass prints it every pass it lasts."""


def now() -> datetime:
    """The clock the redrive and the hold read. One function, so a test sets the time the limit is read at."""
    return datetime.now(timezone.utc)


def _iso(epoch: int | float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse(ts) -> datetime | None:
    from seldon.core.timestamps import parse_ts
    return parse_ts(ts) if ts else None


def _records(lines: list):
    for ln in lines:
        if ln.startswith("{"):
            try:
                obj = json.loads(ln)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield obj


def read_stream(lines: list) -> dict:
    """What a session's stream says about the account's limit.

    Returns ``{rejected, worked, refused_last}``: ``rejected`` is the newest refused `rate_limit_event` as
    ``{status, rate_limit_type, resets_at, resets_at_epoch, overage_status, written_at}`` (``resets_at`` ISO UTC,
    None when the event names no `resetsAt`), or None; ``worked`` is True when any assistant record came from a model;
    ``refused_last`` (SEL-252) is True when that refusal comes after the stream's last model turn, so no turn was
    served after it.
    """
    rejected, worked, refused_last = None, False, False
    for obj in _records(lines):
        if obj.get("type") == "assistant" and (obj.get("message") or {}).get("model") not in (None, "<synthetic>"):
            worked, refused_last = True, False
        if obj.get("type") != EVENT_RATE_LIMIT:
            continue
        info = obj.get("rate_limit_info") or {}
        if info.get("status") != STATUS_REJECTED:
            continue
        epoch = info.get("resetsAt")
        epoch = epoch if isinstance(epoch, (int, float)) and not isinstance(epoch, bool) else None
        rejected = {"status": info.get("status"), "rate_limit_type": info.get("rateLimitType"),
                    "resets_at": _iso(epoch) if epoch is not None else None, "resets_at_epoch": epoch,
                    "overage_status": info.get("overageStatus"), "written_at": obj.get("written_at")}
        refused_last = True
    return {"rejected": rejected, "worked": worked, "refused_last": refused_last}


def classify(lines: list, *, exit_code, result_committed: bool, served) -> dict | None:
    """The usage-limit stop this session's finish records, or None when it is not one (module docstring).

    Returns the refused limit (`read_stream`'s ``rejected``) when the stream carries one with a reset time, the CLI
    exited non-zero, no model served the session, it did no model turn and its RESULT is not committed.
    """
    if exit_code == 0 or result_committed or served:
        return None
    reading = read_stream(lines)
    limit = reading["rejected"]
    if limit is None or reading["worked"] or not limit["resets_at"]:
        return None
    return limit


def classify_after_work(lines: list, *, exit_code, result_committed: bool, served) -> dict | None:
    """SEL-252 (AD-038 ADDENDUM 29): the refused limit that cut off a session which had worked, or None.

    Returns the refused limit (`read_stream`'s ``rejected``) when the stream carries one with a reset time and no model
    turn after it, the CLI exited non-zero, the RESULT is not committed, and the session worked: a model turn in the
    stream, or a model served it (the receipt). A session that did no work is :func:`classify`'s, never this one's,
    so the two never both answer. The finish records it `interrupted` (module docstring).
    """
    if exit_code == 0 or result_committed:
        return None
    reading = read_stream(lines)
    limit = reading["rejected"]
    if limit is None or not limit["resets_at"] or not reading["refused_last"]:
        return None
    if not (reading["worked"] or served):
        return None
    return limit


def due(limit: dict | None, at: datetime | None = None) -> bool:
    """Has the limit's reset come (at or after `resets_at`)? False for a limit with no readable reset time."""
    reset = _parse((limit or {}).get("resets_at"))
    return reset is not None and (at or now()) >= reset


# ------------------------------------------------------------------------------------------- the machine's record

def record_path(models_home: Path | None = None) -> Path:
    """`<parent of refresh.holds_dir>/usage_limit.json`, from the model registry every dispatcher reads.

    SEL-279 (REVIEW-017 F-06): that one key is read, not the whole registry validated. A value only newer code accepts
    made the running release refuse every pass, before the step that would promote that newer code (AD-037-R32).

    Raises:
        UsageLimitError: that key cannot be read.
    """
    from seldon import models as M
    try:
        holds = M.registry_holds_dir(models_home)
    except M.ModelsError as exc:
        raise UsageLimitError(f"the model registry names no holds_dir to keep the usage-limit record beside: {exc}") \
            from exc
    return holds.parent / RECORD_FILE


def read_record(path: Path | None = None) -> dict | None:
    """The machine's newest refused limit, or None when none was ever recorded.

    Raises:
        UsageLimitError: the file exists and is not a JSON object.
    """
    path = path or record_path()
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise UsageLimitError(f"{path}: {type(exc).__name__}: {exc}") from exc
    try:
        body = json.loads(text)
    except json.JSONDecodeError as exc:
        raise UsageLimitError(f"{path} is not JSON ({exc}); remove it and the next refused launch rewrites it") \
            from exc
    if not isinstance(body, dict):
        raise UsageLimitError(f"{path} holds {type(body).__name__}, not an object")
    return body


def _stamp(at: datetime) -> str:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def _locked(path: Path):
    """An exclusive `flock` on :data:`LOCK_FILE` beside the record, for one read-change-write of it. Every dispatcher on
    the machine takes the same lock, so two that find a trial due in the same second claim it once."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.parent / LOCK_FILE, "a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _write(path: Path, body: dict) -> None:
    """Written atomically (a temporary file renamed over the record), so a dispatcher never reads half of one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{RECORD_FILE}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(body, indent=1) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


#: SEL-237: the fields a hold carries from one rewrite of its record to the next.
_HOLD_FIELDS = ("trials", "void_trials", "last_trial_at", "last_refused_trial_at")


def remember(limit: dict, source: dict, path: Path | None = None) -> dict:
    """Record a refused limit for every dispatcher on this machine; return the record that stands.

    The new refusal replaces the record unless the record still in force resets later (two windows refused at once:
    the hold lasts until the later reset). `source` names who read it (project, task, finish, child session).

    SEL-237: a refusal while a record is in force continues that hold: `first_recorded_at` (the hold's first refusal),
    the trial count and the trial times are carried. When `source.child_session_id` is the hold's bound trial, this is
    the trial refused again: the newest reading replaces the record whatever its reset (it is the provider's newest
    statement), `last_refused_trial_at` is set and the trial is answered (removed). Written under the lock beside the
    record, atomically.
    """
    path = path or record_path()
    with _locked(path):
        try:
            old = read_record(path)
        except UsageLimitError:
            old = None                                    # an unreadable record is replaced by a readable one
        live = old if old and old.get("resets_at") and not due(old) else None
        trial = (live or {}).get("trial") or {}
        is_trial = bool(trial.get("child_session_id")) and trial.get("child_session_id") == source.get(
            "child_session_id")
        if (live and not is_trial
                and (_parse(live.get("resets_at")) or now()) > (_parse(limit.get("resets_at")) or now())):
            return live
        stamp = _stamp(now())
        carry = {"first_recorded_at": stamp}
        if live:
            carry = {k: live[k] for k in _HOLD_FIELDS if k in live}
            carry["first_recorded_at"] = live.get("first_recorded_at") or live.get("recorded_at") or stamp
            if trial and not is_trial:
                carry["trial"] = trial                    # another session's refusal leaves an open trial open
        if is_trial:
            carry["last_refused_trial_at"] = stamp
        body = {**limit, "recorded_at": stamp, **carry, "source": source}
        _write(path, body)
        return body


def in_force(path: Path | None = None, at: datetime | None = None) -> dict | None:
    """The machine's refused limit while its reset is still ahead, else None. Raises UsageLimitError."""
    rec = read_record(path)
    if rec is None or not rec.get("resets_at") or due(rec, at):
        return None
    return rec


# ------------------------------------------------------------------------------------- SEL-237: the trial and the retire

def trial_every_s(models_home: Path | None = None) -> int:
    """The seconds between two trials of a hold: :data:`TRIAL_EVERY_KEY` in the model registry's `refresh` block.

    Raises:
        UsageLimitError: the registry cannot be read, or the key is missing or not a positive whole number. There is
            no default in code: a pass that cannot read it holds as SEL-155 did and says so.
    """
    from seldon import models as M
    try:
        refresh = M.load_registry(models_home)["refresh"]
    except M.ModelsError as exc:
        raise UsageLimitError(f"the model registry cannot be read for {TRIAL_EVERY_KEY}: {exc}") from exc
    value = refresh.get(TRIAL_EVERY_KEY)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise UsageLimitError(f"the model registry's refresh.{TRIAL_EVERY_KEY} must be a positive number of seconds, "
                              f"got {value!r}")
    return value


def next_trial_at(rec: dict, every_s: int) -> datetime:
    """When a hold's next trial is due: `every_s` after the newer of its last reading (`recorded_at`, which a refused
    trial or any other refusal rewrites) and its last trial's claim (`last_trial_at`)."""
    times = [t for t in (_parse(rec.get("recorded_at")), _parse(rec.get("last_trial_at"))) if t is not None]
    return (max(times) if times else now()) + timedelta(seconds=every_s)


def hold(path: Path | None = None, *, project: str, every_s: int, at: datetime | None = None,
         claim: bool = True) -> dict | None:
    """The pass's question: is a launch held, or is this the hold's trial? None when no record is in force.

    Otherwise ``{record, trial, next_trial_at}``. ``trial`` is True when the trial is due (:func:`next_trial_at`); with
    ``claim`` the trial is then claimed for `project` (``record.trial``, ``last_trial_at``) under the lock, so a
    second dispatcher finding it due in the same second reads it claimed and holds.

    SEL-273 (REVIEW-016 F-07): a pass asks twice. At its gate it only reads (``claim=False``, as a dry run does): its
    other gates and the premise review come after and may refuse every launch, and a trial claimed there and never
    launched held every repository for another interval. It claims as the last step before a launch.

    SEL-290: the claim keeps what it replaced (``trial.before``), so :func:`give_back_trial` can undo it.

    Raises:
        UsageLimitError: the record cannot be read.
    """
    path = path or record_path()
    at = at or now()
    with _locked(path):
        rec = in_force(path, at)
        if rec is None:
            return None
        nxt = next_trial_at(rec, every_s)
        if at < nxt:
            return {"record": rec, "trial": False, "next_trial_at": _stamp(nxt)}
        if claim:
            before = {k: rec[k] for k in ("trial", "last_trial_at") if k in rec}
            if before.get("trial"):
                before["trial"] = {k: v for k, v in before["trial"].items() if k != "before"}
            rec = {**rec, "trial": {"claimed_at": _stamp(at), "project": project, "pid": os.getpid(), "before": before},
                   "last_trial_at": _stamp(at)}
            _write(path, rec)
        return {"record": rec, "trial": True, "next_trial_at": _stamp(at + timedelta(seconds=every_s))}


def give_back_trial(path: Path | None = None, *, project: str) -> bool:
    """SEL-290 (REVIEW-018 F-03): undo this process's claim of the trial, because the launch it was claimed for was not
    made. True when it was undone.

    The trial is claimed just before the task is, and the task's claim can still refuse (a stop file, a state that
    moved, a new order). Nothing was asked of the provider, so nothing was learned, and the trial is due again at once
    for whichever repository asks next: `last_trial_at` is put back too, since :func:`next_trial_at` counts from it.
    Prior art: a reservation is released on every path that does not use it. Only a claim this process made for
    `project` and no session is bound to: a bound one is answered by its session (:func:`observe_trial`,
    :func:`remember`, :func:`void_trial`)."""
    path = path or record_path()
    with _locked(path):
        rec = read_record(path)
        trial = (rec or {}).get("trial") or {}
        if trial.get("pid") != os.getpid() or trial.get("project") != project or trial.get("child_session_id"):
            return False
        body = {k: v for k, v in rec.items() if k not in ("trial", "last_trial_at")}
        _write(path, {**body, **(trial.get("before") or {})})
        return True


def bind_trial(path: Path | None = None, *, project: str, task_id: str, child_session_id: str,
               at: datetime | None = None) -> dict | None:
    """Name the session a claimed trial launched: the first launch `project` makes after its claim. Returns the
    trial, or None when this launch is not the trial (no open claim, one bound already, or another project's)."""
    path = path or record_path()
    with _locked(path):
        try:
            rec = in_force(path, at)
        except UsageLimitError:
            return None
        trial = (rec or {}).get("trial")
        if not trial or trial.get("child_session_id") or trial.get("project") != project:
            return None
        trial = {**{k: v for k, v in trial.items() if k != "before"}, "task_id": task_id,
                 "child_session_id": child_session_id, "bound_at": _stamp(at or now())}
        _write(path, {**rec, "trial": trial, "trials": int(rec.get("trials") or 0) + 1})
        return trial


def served(lines: list) -> bool:
    """Did a model serve this session? A model turn (an assistant record from a model, not the CLI's `<synthetic>`
    one) or a `result` record whose `modelUsage` names a model. A refused launch has neither (its `modelUsage` is
    empty: `before.md` section 1)."""
    if read_stream(lines)["worked"]:
        return True
    return any(obj.get("type") == "result" and obj.get("modelUsage") for obj in _records(lines))


def observe_trial(path: Path | None = None, *, child_session_id: str, lines: list, repository: str, task_id: str,
                  at: datetime | None = None) -> dict | None:
    """Retire the record when this session is its bound trial and a model has served it. Returns the retire's payload
    (:func:`retire`), or None. Read by the session's inspector every poll and once at its finish."""
    if not served(lines):
        return None
    path = path or record_path()
    with _locked(path):
        try:
            rec = read_record(path)
        except UsageLimitError:
            return None
        trial = (rec or {}).get("trial") or {}
        if not trial.get("child_session_id") or trial["child_session_id"] != child_session_id:
            return None
        return _retire_locked(path, rec, by=f"trial_{repository}_{task_id[:8]}", reason=None, by_trial=True, at=at)


def void_trial(path: Path | None = None, *, child_session_id: str) -> bool:
    """A bound trial whose session ended neither served nor refused (a launch that failed before any record, a lost
    supervisor) answers nothing: the trial is removed and counted in `void_trials`. The next trial stays due one
    interval after this one's claim, not at once (AD-038 ADDENDUM 28 departs here from R-275's void). True when the
    session was the bound trial."""
    path = path or record_path()
    with _locked(path):
        try:
            rec = read_record(path)
        except UsageLimitError:
            return False
        trial = (rec or {}).get("trial") or {}
        if not trial.get("child_session_id") or trial["child_session_id"] != child_session_id:
            return False
        body = {k: v for k, v in rec.items() if k != "trial"}
        body["void_trials"] = int(rec.get("void_trials") or 0) + 1
        _write(path, body)
        return True


def retire(path: Path | None = None, *, by: str, reason: str | None = None,
           at: datetime | None = None) -> dict | None:
    """Retire the record by hand (`seldon dispatch usage-limit --lift`): renamed beside itself with
    `.lifted_<UTC>_by_<by>`. Returns the payload of :data:`EVENT_LIFTED` (the caller writes it), or None when there is
    no record."""
    path = path or record_path()
    with _locked(path):
        rec = read_record(path)
        if rec is None:
            return None
        return _retire_locked(path, rec, by=by, reason=reason, by_trial=False, at=at)


_UNSAFE = re.compile(r"[^A-Za-z0-9._-]")


def _retire_locked(path: Path, rec: dict, *, by: str, reason: str | None, by_trial: bool,
                   at: datetime | None) -> dict:
    at = at or now()
    by = _UNSAFE.sub("-", by)
    first = _parse(rec.get("first_recorded_at") or rec.get("recorded_at"))
    last_refused = _parse(rec.get("last_refused_trial_at")) or first
    dest = path.with_name(f"{path.name}{LIFTED_MARKER}{at.strftime('%Y%m%dT%H%M%SZ')}{LIFTED_BY}{by}")
    if dest.exists():
        raise UsageLimitError(f"{dest} exists already; the record {path} was not retired")
    os.rename(path, dest)
    return {"lifted_to": str(dest), "lifted_at": _stamp(at), "by": by, "reason": reason, "by_trial": by_trial,
            "held_s": int((at - first).total_seconds()) if first else None,
            "trials": int(rec.get("trials") or 0), "void_trials": int(rec.get("void_trials") or 0),
            "stale_s": int((at - last_refused).total_seconds()) if by_trial and last_refused else None,
            "record": {k: rec.get(k) for k in ("rate_limit_type", "resets_at", "first_recorded_at", "recorded_at",
                                               "last_refused_trial_at", "source")}}


def stop_path(models_home: Path | None = None) -> Path:
    """The machine's one stop file, :data:`STOP_FILE` beside the record. Raises UsageLimitError as `record_path`."""
    return record_path(models_home).parent / STOP_FILE
