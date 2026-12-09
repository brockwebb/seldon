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
session is a usage-limit stop only when the limit was refused, it exited non-zero, no model served it, it did no model
turn and it committed no RESULT: a session that did work and then met the limit stopped for its own reasons too, and
keeps the finish it had.

**Where the refusal is kept.** Every repository's dispatcher launches under the same account, so one refusal is a
fact about all of them. It is recorded once per machine in :data:`RECORD_FILE`, in the parent of the model registry's
`refresh.holds_dir` (`models/registry.yaml`: `~/.local/share/seldon`), the directory where the CLI every dispatcher
launches is installed and where run holds that every repository's dispatcher reads are kept (AD-035-R13). The newest
refusal wins unless an older one in force resets later.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

#: The finish outcome, the `failure` a finish carries and so the stop reason `redrive.answered_stop` reads.
USAGE_LIMIT = "usage_limit"

#: The stream record the CLI writes for the account's limit, and the status that means the request was refused.
EVENT_RATE_LIMIT = "rate_limit_event"
STATUS_REJECTED = "rejected"

#: The machine's record of the newest refused limit, beside `refresh.holds_dir` (module docstring).
RECORD_FILE = "usage_limit.json"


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

    Returns ``{rejected, worked}``: ``rejected`` is the newest refused `rate_limit_event` as
    ``{status, rate_limit_type, resets_at, resets_at_epoch, overage_status, written_at}`` (``resets_at`` ISO UTC,
    None when the event names no `resetsAt`), or None; ``worked`` is True when any assistant record came from a model.
    """
    rejected, worked = None, False
    for obj in _records(lines):
        if obj.get("type") == "assistant" and (obj.get("message") or {}).get("model") not in (None, "<synthetic>"):
            worked = True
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
    return {"rejected": rejected, "worked": worked}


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


def due(limit: dict | None, at: datetime | None = None) -> bool:
    """Has the limit's reset come (at or after `resets_at`)? False for a limit with no readable reset time."""
    reset = _parse((limit or {}).get("resets_at"))
    return reset is not None and (at or now()) >= reset


# ------------------------------------------------------------------------------------------- the machine's record

def record_path(models_home: Path | None = None) -> Path:
    """`<parent of refresh.holds_dir>/usage_limit.json`, from the model registry every dispatcher reads.

    Raises:
        UsageLimitError: the registry cannot be read.
    """
    from seldon import models as M
    try:
        holds = M.load_registry(models_home)["refresh"]["holds_dir"]
    except M.ModelsError as exc:
        raise UsageLimitError(f"the model registry names no holds_dir to keep the usage-limit record beside: {exc}") \
            from exc
    return Path(holds).expanduser().parent / RECORD_FILE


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


def remember(limit: dict, source: dict, path: Path | None = None) -> dict:
    """Record a refused limit for every dispatcher on this machine; return the record that stands.

    The new refusal replaces the record unless the record still in force resets later (two windows refused at once:
    the hold lasts until the later reset). `source` names who read it (project, task, finish). Written atomically
    (a temporary file renamed over the record), so a dispatcher never reads half of one.
    """
    path = path or record_path()
    try:
        old = read_record(path)
    except UsageLimitError:
        old = None                                        # an unreadable record is replaced by a readable one
    if old and not due(old) and (_parse(old.get("resets_at")) or now()) > (_parse(limit.get("resets_at")) or now()):
        return old
    body = {**limit, "recorded_at": now().strftime("%Y-%m-%dT%H:%M:%SZ"), "source": source}
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{RECORD_FILE}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(body, indent=1) + "\n")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return body


def in_force(path: Path | None = None, at: datetime | None = None) -> dict | None:
    """The machine's refused limit while its reset is still ahead, else None. Raises UsageLimitError."""
    rec = read_record(path)
    if rec is None or not rec.get("resets_at") or due(rec, at):
        return None
    return rec
