from __future__ import annotations

import contextvars
import fcntl
import hashlib
import json
import logging
import os
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from seldon.core import step_times as STEPS

logger = logging.getLogger(__name__)

EVENTS_FILENAME = "seldon_events.jsonl"


class DuplicateEventError(Exception):
    """Raised when the event log contains duplicate event_id values."""
    pass


def make_event(
    event_type: str,
    actor: str,
    authority: str,
    payload: Dict[str, Any],
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Construct a new event dict with generated event_id and timestamp.

    A caller that passes no ``session_id`` gets the id this process inherited or bound
    (`seldon.config.process_session_id`), so an MCP tool call carries its server's id and a
    dispatched session's call carries the id the dispatcher gave it. Only a process with
    neither falls back to a per-event uuid, the pre-2026-09-16 behaviour.
    """
    from seldon.config import process_session_id

    return {
        "event_id": str(uuid.uuid4()),
        "event_type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "session_id": session_id or process_session_id() or str(uuid.uuid4()),
        "actor": actor,
        "authority": authority,
        "payload": payload,
    }


def _events_path(project_path: Path) -> Path:
    """The event store of the project at `project_path`: the one path function every writer and reader uses.

    `event_store.placement` chooses it (SEL-096, AD-040-R1): `working_tree` (the default, today's placement) is
    `<project>/seldon_events.jsonl`; `common_dir` is `<git common dir>/seldon/events.jsonl`, the one file the primary
    and every linked worktree share. Under `common_dir` a missing file is restored from `refs/seldon/events` when the
    ref (or origin's copy of it) is present (AD-040-R3); with neither, the returned path does not exist and a reader
    that needs the store refuses (`StoreMissing`).
    """
    project_path = Path(project_path)
    if placement(project_path) != PLACEMENT_COMMON_DIR:
        return project_path / EVENTS_FILENAME
    path = common_dir_store(project_path)
    if not path.exists():
        from seldon.core import event_ref
        event_ref.restore(project_path, path)
    return path


def store_path(project_path: Path) -> Path:
    """The public name of `_events_path`: where this project's event store is, under its placement."""
    return _events_path(project_path)


#: SEL-081 (REVIEW-005 F-05): the modules that make up the event store's write path. A process that imported them
#: before their file last changed appends the way the old code did until it ends. (Moved here from `go.py` by SEL-101,
#: which records their digest in the lease.)
STORE_WRITE_PATH_MODULES = ("seldon.core.events", "seldon.core.kept_events")


def store_code(files: Optional[list] = None) -> dict:
    """`{digest, files}`: a sha256 (16 hex) over the bytes of the store's write-path code and the absolute files it
    was read from, by default the files this process imported `STORE_WRITE_PATH_MODULES` from.

    SEL-101 (REVIEW-008 F-14): the pass lease records this at acquire, and `seldon go` digests the same files on disk
    again; a different digest is a holder appending with code that is not on disk any more. It replaces a comparison
    of the lease's `acquired_at` with the files' mtimes, which a checkout touching them, or `go` run from a worktree
    importing other files, made false. A file that cannot be read is hashed as its name and the error, so the digest
    still differs when it does (as `controls.enforcing_code_digest`). Read at acquire, seconds after the process
    imported the modules: a change inside that window is not seen."""
    import importlib

    if files is None:
        files = [importlib.import_module(name).__file__ for name in STORE_WRITE_PATH_MODULES]
    files = [str(Path(f).resolve()) for f in files]
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode("utf-8") + b"\0")
        try:
            h.update(Path(f).read_bytes())
        except OSError as exc:
            h.update(f"unreadable: {type(exc).__name__}".encode("utf-8"))
        h.update(b"\0")
    return {"digest": h.hexdigest()[:16], "files": files}


def store_relpath(config: Optional[dict] = None) -> str:
    """The tracked store's path relative to the project top, as git's commits, diffs and the union-merge attribute name
    it: the one accessor every such reader uses (SEL-101, REVIEW-008 F-08). Meaningful under the `working_tree`
    placement only; a caller asks `store_in_tree` first.

    `config` is the parsed seldon.yaml (None or {} for none). The key is pinned to `EVENTS_FILENAME` at load (SEL-081,
    AD-034-R44), so this validates the block and returns that name; nine readers each carried
    `config.get("event_store", {}).get("path", ...)`, which raised AttributeError on `event_store: null`.

    Raises:
        EventStoreConfigError: The block is malformed (`event_store_refusal`), null included.
    """
    refusal = event_store_refusal(config if isinstance(config, dict) else None)
    if refusal:
        raise EventStoreConfigError(refusal)
    return ((config or {}).get(CONFIG_BLOCK) or {}).get(PATH_KEY, EVENTS_FILENAME)


# ------------------------------------------------------------------ the store's placement (SEL-096, AD-040-R1)
#
# AD-040 moves the store out of the working tree into git's common directory, which `git rev-parse --git-common-dir`
# names and which every linked worktree shares (git-worktree(1): "all refs starting with refs/ are shared"; the
# common directory is where they live, gitrepository-layout(5)). The move is behind a switch whose default is today's
# placement, so nothing changes in any repository until its cut-over sets it (AD-040-R5).

PLACEMENT_KEY = "placement"
PLACEMENT_WORKING_TREE = "working_tree"
PLACEMENT_COMMON_DIR = "common_dir"
PLACEMENTS = (PLACEMENT_WORKING_TREE, PLACEMENT_COMMON_DIR)
PLACEMENT_DEFAULT = PLACEMENT_WORKING_TREE
#: The directory under git's common directory that holds seldon's files, and the store's name in it (AD-040-R1).
COMMON_DIR_SUBDIR = "seldon"
COMMON_DIR_FILENAME = "events.jsonl"

#: (seldon.yaml path, mtime_ns) -> its validated `event_store:` block. One stat per lookup; a re-read on any edit.
_BLOCK_CACHE: Dict[tuple, dict] = {}
#: realpath(project) -> realpath(git common dir). A repository's common directory does not move while it runs.
_COMMON_CACHE: Dict[str, Path] = {}
#: realpath(common-dir store) -> the seldon.yaml that configures it, so `lock_wait_s` reads the project's block for a
#: store that has no seldon.yaml beside it.
_STORE_CONFIG: Dict[str, Path] = {}


class StoreMissing(RuntimeError):
    """`event_store.placement: common_dir`, and neither the store file nor `refs/seldon/events` exists (AD-040-R3): a
    reader that needs the store refuses, naming the repository, rather than reading nothing."""


def store_block(project_path: Path, config: Optional[dict] = None) -> dict:
    """The project's `event_store:` block, validated: from `config` when the caller has it, else from the seldon.yaml
    at the project's top level ({} when there is none).

    Raises:
        EventStoreConfigError: The block is malformed (`event_store_refusal`).
    """
    if config is not None:
        refusal = event_store_refusal(config)
        if refusal:
            raise EventStoreConfigError(refusal)
        return (config or {}).get(CONFIG_BLOCK) or {}
    import yaml

    cfg_path = Path(project_path) / "seldon.yaml"
    try:
        key = (str(cfg_path), cfg_path.stat().st_mtime_ns)
    except (FileNotFoundError, NotADirectoryError):
        return {}
    if key not in _BLOCK_CACHE:
        loaded = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        refusal = event_store_refusal(loaded if isinstance(loaded, dict) else None)
        if refusal:
            raise EventStoreConfigError(f"{cfg_path}: {refusal}")
        _BLOCK_CACHE[key] = (loaded.get(CONFIG_BLOCK) or {}) if isinstance(loaded, dict) else {}
    return _BLOCK_CACHE[key]


def placement(project_path: Path, config: Optional[dict] = None) -> str:
    """`event_store.placement` for the project: `working_tree` (default) or `common_dir`."""
    return store_block(project_path, config).get(PLACEMENT_KEY, PLACEMENT_DEFAULT)


def store_in_tree(project_path: Path, config: Optional[dict] = None) -> bool:
    """Is the store a file in the working tree (`working_tree`), so that git's commits, merges and the reconcile must
    carry it? Under `common_dir` every such path is skipped by the placement, not deleted (AD-040-R5)."""
    return placement(project_path, config) == PLACEMENT_WORKING_TREE


def git_common_dir(project_path: Path) -> Path:
    """`git rev-parse --git-common-dir` for the project, absolute. Cached per project.

    Raises:
        EventStoreConfigError: The project is not in a git repository: `common_dir` has no meaning there.
    """
    import subprocess

    key = os.path.realpath(project_path)
    hit = _COMMON_CACHE.get(key)
    if hit is not None:
        return hit
    out = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=project_path, capture_output=True, text=True)
    if out.returncode != 0 or not out.stdout.strip():
        raise EventStoreConfigError(
            f"{CONFIG_BLOCK}.{PLACEMENT_KEY} is {PLACEMENT_COMMON_DIR!r} but {project_path} is not in a git repository "
            f"({(out.stderr or out.stdout).strip()}): the store has no common directory to live in (AD-040-R1)")
    common = Path(out.stdout.strip())
    if not common.is_absolute():
        common = Path(project_path) / common
    common = Path(os.path.realpath(common))
    _COMMON_CACHE[key] = common
    return common


def common_dir_store(project_path: Path) -> Path:
    """`<git common dir>/seldon/events.jsonl`, its directory created (AD-040-R1). The project's seldon.yaml is
    remembered for the store, so `lock_wait_s` reads that project's block."""
    path = git_common_dir(project_path) / COMMON_DIR_SUBDIR / COMMON_DIR_FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    _STORE_CONFIG[os.path.realpath(path)] = Path(project_path) / "seldon.yaml"
    return path


def _missing(project_path: Path, path: Path) -> StoreMissing:
    return StoreMissing(
        f"the event store of {Path(project_path).resolve().name} ({project_path}) is missing: "
        f"{CONFIG_BLOCK}.{PLACEMENT_KEY} is {PLACEMENT_COMMON_DIR!r}, {path} does not exist, and neither "
        f"refs/seldon/events nor origin's copy of it is in the repository. Fetch the ref "
        f"(`git fetch origin 'refs/seldon/*:refs/remotes/origin/seldon/*'`) or put the placement back to "
        f"{PLACEMENT_WORKING_TREE!r} (AD-040-R3)")


#: The first words of the commit `seldon events cut-over` makes (`event_ref`), which every clone of the branch holds.
CUT_OVER_SUBJECT = "chore: the event store cuts over to git's common directory"


def cut_over_commit(git) -> Optional[str]:
    """The newest commit of HEAD's history that made the cut-over, or None (SEL-341, REVIEW-024 F-04).

    `git log --grep` finds the phrase anywhere in a message, so a later commit that quotes it matches too. The one meant
    has it as its subject and set the placement: its seldon.yaml says `common_dir` and its first parent's does not. A root
    commit that says it set it, having no parent. A parent that a shallow clone lacks leaves the answer unknown (SEL-356,
    REVIEW-025 F-04).

    Args:
        git: Runs one git command in the project and returns `(exit code, stdout, stderr)`, both as text.

    Raises:
        EventStoreConfigError: `git log` failed, or git cannot read such a commit or its parent, so the answer is unknown.
    """
    import yaml

    def common(rev: str, whose: str) -> bool:
        code, text, err = git("show", f"{rev}:./seldon.yaml")
        if code != 0:                                                # no such file there, or a commit git cannot read
            listed, held, why = git("ls-tree", rev, "--", "./seldon.yaml")
            if listed != 0 or held.strip():
                raise EventStoreConfigError(f"git cannot read seldon.yaml in {whose}: {(why or err).strip()}")
            return False
        try:
            loaded = yaml.safe_load(text)
        except yaml.YAMLError:                                       # a version nobody could load set no placement
            return False
        block = loaded.get(CONFIG_BLOCK) if isinstance(loaded, dict) else None
        return isinstance(block, dict) and block.get(PLACEMENT_KEY) == PLACEMENT_COMMON_DIR

    code, out, err = git("log", "--format=%H %s", "--fixed-strings", f"--grep={CUT_OVER_SUBJECT}", "HEAD")
    if code != 0:
        raise EventStoreConfigError(f"git log failed: {err.strip()}")
    for line in out.splitlines():
        commit, _, subject = line.partition(" ")
        if not subject.startswith(CUT_OVER_SUBJECT) or not common(commit, commit):
            continue
        # The commit's own text names its parents. `git log` and `commit^` leave out the ones a shallow clone lacks.
        code, raw, err = git("cat-file", "commit", commit)
        if code != 0:
            raise EventStoreConfigError(f"git cannot read {commit}: {err.strip()}")
        root = "\nparent " not in raw.partition("\n\n")[0]
        if root or not common(f"{commit}^", f"the parent of {commit} (in a shallow clone, `git fetch --unshallow` "
                                            f"brings it)"):
            return commit
    return None


def _history_elsewhere(project_path: Path) -> bool:
    """Under `common_dir`, with the store file missing after `_events_path`'s restore: does this repository's history
    say the store has lines somewhere else (REVIEW-010 F-01)? It does when HEAD's history ever tracked the store's file,
    as a cut-over repository's does (the cut-over removes the file from the tree, never from history), and the restore
    found neither `refs/seldon/events` nor origin's copy: a clone that has not fetched the ref. So does the cut-over's
    own commit, which is the only trace where git ignored the store before (SEL-323). A repository with neither has no
    other history, and its first append creates the store.

    Raises:
        EventStoreConfigError: git could not read the history, so the answer is unknown; a guess either way could fork
            the log.
    """
    if store_in_tree(project_path):
        return False
    import subprocess

    rel = store_relpath({CONFIG_BLOCK: store_block(project_path)})
    unknown = (f"cannot tell whether {project_path}'s history held {rel} before creating a {PLACEMENT_COMMON_DIR!r} "
               f"store")

    def git(*args: str) -> tuple:
        done = subprocess.run(["git", *args], cwd=project_path, capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    code, out, err = git("log", "-1", "--format=%H", "HEAD", "--", rel)
    if code != 0:
        if "does not have any commits" in err or "unknown revision" in err:
            return False
        raise EventStoreConfigError(f"{unknown}: git log failed: {err.strip()}")
    if out.strip():
        return True
    try:
        return cut_over_commit(git) is not None
    except EventStoreConfigError as exc:
        raise EventStoreConfigError(f"{unknown}: {exc}") from None


def append_event(project_path: Path, event: Dict[str, Any]) -> None:
    """
    Append a single event to the JSONL event log.

    Writes the JSON line atomically as a single write call followed by fsync.
    The event log is created if it does not exist.
    """
    append_events(project_path, [event])


def append_events(project_path: Path, events: List[Dict[str, Any]]) -> None:
    """Append several events to the JSONL event log in one write.

    The all-or-nothing half of a command that writes more than one line
    (SEL-007): every line is serialised first, so an event that cannot be
    encoded raises before the file is touched, and the lines then go down in a
    single ``write`` followed by one fsync. A command validates everything,
    builds its events, then calls this once; a refusal at any step before it
    leaves the log exactly as it was. An empty list writes nothing.

    The write is made under the store's lock (`store_lock`, SEL-078), so it
    waits while a merge round is between committing the store and its
    fast-forward.
    """
    if not events:
        return
    payload = "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events)
    path = _events_path(project_path)
    if not path.exists() and _history_elsewhere(project_path):
        # REVIEW-010 F-01 (AD-040-R3): a reader refuses a missing `common_dir` store; a writer must too, or it starts
        # a second, history-less store that no seal or push can join to the one on `refs/seldon/events`.
        raise _missing(project_path, path)
    append_text(path, payload)
    for ids in _CAPTURES.get():
        ids.update(str(e.get("event_id")) for e in events)


#: SEL-101 (REVIEW-008 F-11): the open `capture_appends` blocks of this context, innermost last. A context variable, so
#: another thread of the process (which starts with an empty context) or another process is never counted.
_CAPTURES: "contextvars.ContextVar[tuple]" = contextvars.ContextVar("seldon_events_captures", default=())


@contextmanager
def capture_appends():
    """Yield the set of event ids this context appends (through `append_events`) while the block runs.

    SEL-101 (REVIEW-008 F-11): a caller that commits "the lines it wrote" names them by event id, not by actor. The
    reconciler registers Desktop task files as actor `dispatcher`, so an actor filter took a concurrent dispatcher
    process's line for the registration's own. Nested blocks each see every append made inside them."""
    ids: set = set()
    token = _CAPTURES.set(_CAPTURES.get() + (ids,))
    try:
        yield ids
    finally:
        _CAPTURES.reset(token)


# ------------------------------------------------------------------ the store's lock (SEL-078, AD-034-R43)
#
# The merge round commits the store under the pass lease and then fast-forwards main (AD-034-R19). Every other
# process appends to the same file without the lease (a parallel session's supervisor, its gate's `gate_run`, a
# station, a session writing to the primary store). One line landing between that commit and the fast-forward leaves
# the store modified in the primary, and git refuses to fast-forward over a branch that also appended to it
# (`ff_refused`): SEL-078 measured it as the cause of `test_union_merge_of_two_event_appends_is_valid`'s failures.
#
# Prior art: POSIX advisory record locking, as `worktree.locked` already applies it to a shared ledger (DD-022, the
# spend guard of ai-readiness-kg): writers and the committer take one exclusive `flock` on the file, so no append
# lands inside the committer's critical section. A lock on a file that is replaced while a waiter blocks is the
# known hazard of that discipline (git's checkout writes a new inode); the standard answer, used here, is to compare
# the locked descriptor's inode with the path's after the lock is granted and to retry on the new file when they
# differ, so no line is written to an unlinked inode.

#: The stores this process holds the lock on (realpath -> depth). An append from the holding process writes without
#: taking the lock again: a second `flock` on a fresh descriptor would wait on its own holder forever.
_HELD: Dict[str, int] = {}

# ------------------------------------------------------------------ one store path, a bounded wait (SEL-081, AD-034-R44)
#
# REVIEW-005 F-03: the merge round locked `event_store.path` while every appender wrote `EVENTS_FILENAME`; they were one
# lock only while the key held its default, and every other reader of the store read the key. The key is therefore
# pinned to `EVENTS_FILENAME` at load (`event_store_refusal`, called by `seldon.config.load_project_config`): every
# repository on this machine already holds the default (22 of 22, 2026-12-01), so the refusal costs none of them, where
# threading a configured path through every `append_event(project_dir, ...)` caller would be a second store design.
#
# REVIEW-005 F-04: the lock was taken with a bare `flock(LOCK_EX)`, so a waiter waited silently and without end. It is
# now taken the way git bounds its own ref lock (`core.filesRefLockTimeout`: poll a non-blocking lock to a deadline,
# then fail naming the lock): `flock(LOCK_EX | LOCK_NB)` polled every `LOCK_POLL_S` until `event_store.lock_wait_s`,
# then `StoreLockTimeout`, which names the store, the wait, and the holder the merge round recorded.

#: seldon.yaml's block for the store, and its keys. Any other key is refused, not ignored (the SEL-073 precedent).
CONFIG_BLOCK = "event_store"
PATH_KEY = "path"
LOCK_WAIT_KEY = "lock_wait_s"
#: SEL-096 (AD-040): `placement` (`working_tree` or `common_dir`, defined with the placement below), `seal_attempts`
#: and `remote` (`seldon.core.event_ref`'s seal and push).
SEAL_ATTEMPTS_KEY = "seal_attempts"
REMOTE_KEY = "remote"
CONFIG_KEYS = (PATH_KEY, LOCK_WAIT_KEY, "placement", SEAL_ATTEMPTS_KEY, REMOTE_KEY)  # "placement": PLACEMENT_KEY

#: How many times a seal tries its compare-and-swap before it refuses. A lost swap means another sealer moved the ref
#: between this one's read and its `update-ref`; each retry re-reads the ref and re-proves the append. Sealers are the
#: pass (under the lease) and a person running `seldon events seal`, so two at once is rare and three in a row would
#: mean something is sealing in a loop. NO MEASURED RATE of lost swaps exists; AD-040 section 8 counts them once a
#: repository cuts over, and this is tuned from that count.
SEAL_ATTEMPTS_DEFAULT = 3
#: The remote the pass pushes the ref to and `seldon verify` compares it with: git's own default remote name.
REMOTE_DEFAULT = "origin"

#: The seconds an append waits for the store's lock before it raises `StoreLockTimeout`. Basis: the longest holder is
#: the merge round, from its journal commit through its fast-forward (a commit, at most a rebase over housekeeping, a
#: register check and `git merge --ff-only`); an append holds the lock for one write. Five minutes is well past any
#: such window this repository has recorded, and short enough that a deadlocked appender (a process the window
#: started, which AD-034-R44 forbids) fails loud within one dispatcher poll. NO MEASURED DISTRIBUTION of the window's
#: length exists; tune `event_store.lock_wait_s` from the error's own report if it is ever reached.
LOCK_WAIT_S_DEFAULT = 300.0

#: The interval between non-blocking attempts while the lock is held elsewhere. Short against an append (one write)
#: and long enough that a waiter costs nothing measurable.
LOCK_POLL_S = 0.05

#: Where a long holder (`store_lock`, the merge round) records itself, so a waiter that times out can name it. Not in
#: the project tree: an untracked file there dirties the primary and c7 refuses every task (AD-038-R22).
#: SEL-101 (REVIEW-008 F-09): under `HOLDER_ROOT`, in a directory named for the user (`holder_dir`), not under
#: `tempfile.gettempdir()`, which follows `TMPDIR` and so differed between the launchd agent and a shell.
HOLDER_DIR_NAME = "seldon_store_locks"
#: The fixed root of `holder_dir`: `/tmp` is the path the Filesystem Hierarchy Standard (3.0, section 3.18) requires
#: for temporary files, the same for every process of the machine whatever its environment; macOS keeps it too
#: (`/private/tmp`). A record there is lost at reboot, as the lock it describes is.
HOLDER_ROOT = "/tmp"


class EventStoreConfigError(ValueError):
    """seldon.yaml's `event_store:` block names a store path other than `EVENTS_FILENAME`, an unknown key, or a lock
    wait that is not a positive finite number of seconds."""


class StoreLockTimeout(RuntimeError):
    """The store's lock was not granted within `event_store.lock_wait_s` (AD-034-R44). The message names the store,
    the wait and the recorded holder."""


def event_store_refusal(config: Optional[dict]) -> Optional[str]:
    """Why `config`'s `event_store:` block cannot be used, or None (SEL-081, REVIEW-005 F-03 and F-04)."""
    import math

    block = (config or {}).get(CONFIG_BLOCK)
    if block is None:
        if CONFIG_BLOCK in (config or {}):
            # SEL-101 (REVIEW-008 F-08): `event_store:` with nothing under it is YAML null, not an absent block; every
            # reader then took `None.get(...)` and raised AttributeError far from the file. Say so at load instead.
            return (f"seldon.yaml `{CONFIG_BLOCK}:` is null (the key with nothing under it); give it a mapping "
                    f"(`{CONFIG_BLOCK}: {{{PATH_KEY}: {EVENTS_FILENAME}}}`) or remove the key (AD-034-R44)")
        return None
    if not isinstance(block, dict):
        return f"seldon.yaml `{CONFIG_BLOCK}:` must be a mapping, got {block!r}"
    unknown = sorted(str(k) for k in set(block) - set(CONFIG_KEYS))
    if unknown:
        return f"seldon.yaml `{CONFIG_BLOCK}:` has unknown key(s) {unknown}; known: {list(CONFIG_KEYS)} (AD-034-R44)"
    path = block.get(PATH_KEY, EVENTS_FILENAME)
    if path != EVENTS_FILENAME:
        return (f"{CONFIG_BLOCK}.{PATH_KEY} is {path!r}, and every writer, reader and the merge round's lock use "
                f"{EVENTS_FILENAME!r}: a store elsewhere would be written to one file and locked on another. Set it to "
                f"{EVENTS_FILENAME!r} (AD-034-R44)")
    wait = block.get(LOCK_WAIT_KEY, LOCK_WAIT_S_DEFAULT)
    if isinstance(wait, bool) or not isinstance(wait, (int, float)) or not math.isfinite(wait) or wait <= 0:
        return f"{CONFIG_BLOCK}.{LOCK_WAIT_KEY} must be a number of seconds above 0, got {wait!r} (AD-034-R44)"
    where = block.get(PLACEMENT_KEY, PLACEMENT_DEFAULT)
    if where not in PLACEMENTS:
        return (f"{CONFIG_BLOCK}.{PLACEMENT_KEY} must be one of {list(PLACEMENTS)} (default {PLACEMENT_DEFAULT!r}), "
                f"got {where!r} (AD-040-R1)")
    attempts = block.get(SEAL_ATTEMPTS_KEY, SEAL_ATTEMPTS_DEFAULT)
    if isinstance(attempts, bool) or not isinstance(attempts, int) or attempts < 1:
        return (f"{CONFIG_BLOCK}.{SEAL_ATTEMPTS_KEY} must be a whole number of attempts above 0, got {attempts!r} "
                f"(AD-040-R2)")
    remote = block.get(REMOTE_KEY, REMOTE_DEFAULT)
    if not isinstance(remote, str) or not remote.strip():
        return f"{CONFIG_BLOCK}.{REMOTE_KEY} must name a git remote, got {remote!r} (AD-040-R3)"
    return None


#: (seldon.yaml path, its mtime_ns) -> the wait it configures; read only when a lock is contended.
_WAIT_CACHE: Dict[tuple, float] = {}


def lock_wait_s(store: Path) -> float:
    """`event_store.lock_wait_s` from the seldon.yaml beside `store` (the store is at the project's top level), or
    `LOCK_WAIT_S_DEFAULT` when there is no seldon.yaml or no key.

    Raises:
        EventStoreConfigError: The block is malformed: a wait that cannot be read is never replaced by a default.
    """
    import yaml

    # A common-directory store has no seldon.yaml beside it; its project's is the one `common_dir_store` recorded.
    cfg_path = _STORE_CONFIG.get(os.path.realpath(store)) or Path(store).parent / "seldon.yaml"
    try:
        key = (str(cfg_path), cfg_path.stat().st_mtime_ns)
    except FileNotFoundError:
        return LOCK_WAIT_S_DEFAULT
    if key not in _WAIT_CACHE:
        config = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        refusal = event_store_refusal(config)
        if refusal:
            raise EventStoreConfigError(f"{cfg_path}: {refusal}")
        _WAIT_CACHE[key] = float((config.get(CONFIG_BLOCK) or {}).get(LOCK_WAIT_KEY, LOCK_WAIT_S_DEFAULT))
    return _WAIT_CACHE[key]


def holder_dir() -> Path:
    """The per-user directory the store locks' holder records are in: `HOLDER_ROOT/<HOLDER_DIR_NAME>-<uid>`.

    SEL-101 (REVIEW-008 F-09): it was `tempfile.gettempdir()`, which follows `TMPDIR`: a launchd agent with no `TMPDIR`
    wrote under `/tmp` while an interactive shell's waiter read `/var/folders/.../T`, and reported no holder while the
    merge round held the lock. The path now depends only on the user id."""
    return Path(HOLDER_ROOT) / f"{HOLDER_DIR_NAME}-{os.getuid()}"


def _holder_dir_for_writing() -> Path:
    """`holder_dir()`, created private to this user (mode 0700, and made so if it was not). A path there that is not a
    directory this user owns (another user's, a symlink) is refused (`OSError`, which `store_lock` logs): `/tmp` is
    shared, and the record names a process to wait on or to look at."""
    import stat as _stat

    d = holder_dir()
    d.mkdir(mode=0o700, exist_ok=True)
    st = d.lstat()
    if not _stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        raise OSError(f"store lock holder directory {d} is not a directory this user owns "
                      f"(uid {st.st_uid}, mode {oct(st.st_mode)})")
    if st.st_mode & 0o077:
        os.chmod(d, 0o700)
    return d


def _holder_path(path: Path) -> Path:
    digest = hashlib.sha256(_lock_key(path).encode("utf-8")).hexdigest()[:16]
    return holder_dir() / f"{digest}.json"


def _record_holder(path: Path) -> None:
    """Write who holds the lock on `path` (this process), for a waiter that times out to name."""
    import sys

    target = _holder_dir_for_writing() / _holder_path(path).name
    body = {"pid": os.getpid(), "store": _lock_key(path), "argv": sys.argv[:4],
            "since": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")}
    tmp = target.with_name(f"{target.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(body), encoding="utf-8")
    os.replace(tmp, target)


def _clear_holder(path: Path) -> None:
    """Remove the holder record if it is still this process's (a later holder's record is left alone)."""
    target = _holder_path(path)
    try:
        if json.loads(target.read_text(encoding="utf-8")).get("pid") == os.getpid():
            target.unlink()
    except FileNotFoundError:
        return
    except (OSError, ValueError) as exc:
        logger.warning("store lock holder record %s could not be cleared: %s", target, exc)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def holder_of(path: Path) -> str:
    """The recorded holder of `path`'s lock, as one phrase for an error message."""
    target = _holder_path(path)
    try:
        body = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return ("no holder is recorded: only the merge round records itself, so the holder is an append (one write) "
                "or a process running code from before SEL-081")
    except (OSError, ValueError) as exc:
        return f"the holder record {target} is unreadable ({exc})"
    pid = body.get("pid")
    state = "running" if isinstance(pid, int) and _alive(pid) else "NOT running (its record is stale)"
    return f"pid {pid} ({' '.join(map(str, body.get('argv') or []))}), holding since {body.get('since')}, {state}"


def _acquire(fd: int, path: Path, deadline: list) -> None:
    """`flock(LOCK_EX)` on `fd`, polled non-blocking to the deadline. `deadline` is a one-item list holding the
    monotonic deadline, or None until the first contention (the configuration is read only then)."""
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            pass
        now = time.monotonic()
        if deadline[0] is None:
            deadline[0] = now + lock_wait_s(path)
        if now >= deadline[0]:
            wait = lock_wait_s(path)
            raise StoreLockTimeout(
                f"the event store's lock on {path} was not granted in {wait:g} s ({CONFIG_BLOCK}.{LOCK_WAIT_KEY}). "
                f"Holder: {holder_of(path)}. Nothing was written. A step inside the merge window that started this "
                f"process would deadlock it (AD-034-R44); otherwise, if the holder is not running, its lock is gone "
                f"with it and a retry proceeds")
        time.sleep(min(LOCK_POLL_S, max(deadline[0] - now, 0.0)))


def _lock_key(path: Path) -> str:
    return os.path.realpath(path)


@STEPS.timed("store_lock_wait")
def _open_locked(path: Path) -> int:
    """An O_APPEND descriptor on `path` holding an exclusive `flock`, re-opened until the locked inode is the one at
    the path (the file can be replaced while this waits). The wait is bounded (`_acquire`); one deadline spans every
    re-open.

    Raises:
        StoreLockTimeout: The lock was not granted within `event_store.lock_wait_s`.
        EventStoreConfigError: The lock was contended and seldon.yaml's `event_store:` block is malformed.
    """
    deadline: list = [None]
    while True:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            _acquire(fd, path, deadline)
            held, here = os.fstat(fd), os.stat(path)
        except FileNotFoundError:
            os.close(fd)
            continue
        except BaseException:
            os.close(fd)
            raise
        if (held.st_dev, held.st_ino) == (here.st_dev, here.st_ino):
            return fd
        os.close(fd)


def append_text(path: Path, text: str) -> None:
    """Append `text` to the journal at `path` in one write followed by an fsync, under its lock unless this process
    already holds it."""
    if not text:
        return
    path = Path(path)
    data = text.encode("utf-8")
    if _HELD.get(_lock_key(path)):
        with open(path, "ab") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        return
    fd = _open_locked(path)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
        os.fsync(fd)
    finally:
        os.close(fd)   # closing the descriptor releases its flock


@contextmanager
def store_lock(path: Path):
    """Hold the lock every `append_text` to `path` takes, for the body of the `with`. Re-entrant in the holding
    process. Yields a `release()` that ends the hold early (idempotent), for a caller whose body goes on to run
    something that may append from another process (a notifier, a hook), which would otherwise wait on this one."""
    path = Path(path)
    key = _lock_key(path)
    if _HELD.get(key):
        _HELD[key] += 1
        state = {"fd": None, "done": False}
    else:
        state = {"fd": _open_locked(path), "done": False}
        _HELD[key] = 1
        # SEL-081 (F-04): the long holder names itself, so an appender that times out on it can say who it was.
        try:
            _record_holder(path)
        except OSError as exc:
            logger.warning("store lock holder record for %s not written: %s", path, exc)

    def release() -> None:
        if state["done"]:
            return
        state["done"] = True
        _HELD[key] -= 1
        if not _HELD[key]:
            del _HELD[key]
        if state["fd"] is not None:
            _clear_holder(path)
            os.close(state["fd"])

    try:
        yield release
    finally:
        release()


#: The events that set an artifact's state in `payload.to_state`. An `artifact_updated` sets it too when its
#: `payload.properties` carry `state` (how a repair of the graph sets one); `seldon rebuild` applies all three.
STATE_EVENTS = ("artifact_created", "artifact_state_changed")
UPDATE_EVENT = "artifact_updated"


def last_state(store: Path, artifact_id: str) -> Optional[str]:
    """The state the newest line of `store` that sets one for `artifact_id` set, or None when the store holds none.

    REVIEW-018 F-01: read while the store's lock is held, so from the end of the file backwards, parsing only lines that
    name the artifact, rather than through `read_events`, which parses every line."""
    import mmap

    needle = artifact_id.encode("utf-8")
    with open(store, "rb") as fh:
        if not os.fstat(fh.fileno()).st_size:
            return None                                     # an empty file cannot be mapped
        with mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as log:
            end = len(log)
            while (at := log.rfind(needle, 0, end)) >= 0:
                start = log.rfind(b"\n", 0, at) + 1
                stop = log.find(b"\n", at)
                line = log[start:stop if stop >= 0 else len(log)]
                end = start
                if not any(kind.encode() in line for kind in (*STATE_EVENTS, UPDATE_EVENT)):
                    continue
                try:
                    event = json.loads(line)
                except ValueError:                          # `read_events` skips and reports a malformed line
                    continue
                payload = event.get("payload") or {}
                if payload.get("artifact_id") != artifact_id:
                    continue
                if event.get("event_type") in STATE_EVENTS:
                    return payload.get("to_state")
                if event.get("event_type") == UPDATE_EVENT and "state" in (payload.get("properties") or {}):
                    return payload["properties"]["state"]
    return None


def read_events(project_path: Path) -> List[Dict[str, Any]]:
    """
    Read all events from the JSONL event log.

    - Skips malformed lines with a WARNING log (does not crash).
    - Repairs legacy pre-envelope records: a record with no ``event_id`` gets a
      deterministic derived one and its flat top-level fields are folded into
      ``payload``. See `seldon.core.legacy_events` for the recipe and the
      argument that a derived id can never collide with a real uuid4. The log
      file itself is never modified — the repair happens in memory on every
      read, which is what makes it safe to apply to an append-only substrate.
    - Raises DuplicateEventError if any event_id appears more than once.
    - Returns events in append order (oldest first).

    On the duplicate check and legacy records
    -----------------------------------------
    The check is *strengthened*, not weakened. Before the repair, two records
    that both lacked an id collided on ``None`` and the whole log became
    unreadable — a false positive that made full replay impossible and broke
    Recoverability. Now every record carries a distinct id and the check does
    what it was written to do: two genuinely duplicated uuid4 values still
    raise, because they are equal strings in ``seen_ids`` exactly as before.
    Nothing in this path special-cases legacy ids out of the comparison.
    """
    scope = _SCOPE.get()
    if scope is None:
        return read_events_uncached(project_path)
    return _scoped_read(scope, project_path)


def read_events_uncached(project_path: Path) -> List[Dict[str, Any]]:
    """`read_events` with no pass scope: the whole file parsed now."""
    path = _events_path(project_path)
    if not path.exists():
        if not store_in_tree(project_path):
            raise _missing(project_path, path)
        return []
    with open(path, "rb") as f:
        data = f.read()
    return _parse(data, path, set(), 0, 0)[0]


def _parse(data: bytes, path: Path, seen_ids: set, ordinal: int, lineno: int) -> tuple:
    """Parse JSONL bytes as `read_events` does, continuing from `ordinal` and `lineno` with `seen_ids`.

    Returns `(events, ordinal, lineno)`. Shared by the full read and the pass scope's tail read, so a tail is parsed
    exactly as it would be in a full read (the legacy ordinal and the duplicate check included)."""
    # Imported here rather than at module scope: legacy_events documents the
    # repair in terms of this reader, and a module-level import in both
    # directions would be circular.
    from seldon.core.legacy_events import is_legacy_record, normalise_legacy_record

    events: List[Dict[str, Any]] = []
    for raw_line in data.decode("utf-8").split("\n"):
        lineno += 1
        line = raw_line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            logger.warning(
                "Malformed line in event log (line %d, skipped): %r",
                lineno,
                line[:120],
            )
            continue

        # Ordinal counts parsed records only, and must stay in lockstep
        # with legacy_events.raw_records — the derived id embeds it.
        ordinal += 1

        if is_legacy_record(event):
            event = normalise_legacy_record(ordinal, event)
            logger.debug(
                "Repaired legacy event log record at line %d as %s",
                lineno,
                event["event_id"],
            )

        event_id = event.get("event_id")
        if event_id in seen_ids:
            raise DuplicateEventError(
                f"Duplicate event_id '{event_id}' found at line {lineno} "
                f"of {path}"
            )
        seen_ids.add(event_id)
        events.append(event)
    # `split("\n")` yields one empty piece after a final newline; it is not a line of the file.
    if data.endswith(b"\n") or not data:
        lineno -= 1
    return events, ordinal, lineno


# ------------------------------------------------------------------------------------------------ the pass scope
#
# SEL-062 (REVIEW-001 F-17; AD-038 ADDENDUM 17 §4). The primary store is about 20 MB and 15,000 events, and one
# dispatcher pass read it in full more than ten times. Inside `pass_scope()` the store is parsed once while it is
# unchanged. When it has only grown, and its first N bytes still hash to what was parsed, only the tail is parsed:
# the append-only property, checked the way RFC 9162's consistency check takes a log's prefix as its evidence. Any
# other change (a rebase, a union merge, a rewrite) is parsed again in full. Each caller gets its own copy of the list,
# of each event at every depth (SEL-071 F-16), so a caller that mutates what it read changes nothing for the next.

_SCOPE: "contextvars.ContextVar[Optional[dict]]" = contextvars.ContextVar("seldon_events_pass_scope", default=None)


@contextmanager
def pass_scope():
    """Parse each event store at most once per unchanged state while the block runs; yields the counters
    `{full, tail, hits}`. Nested scopes share the outermost one."""
    current = _SCOPE.get()
    if current is not None:
        yield current["stats"]
        return
    state = {"stats": {"full": 0, "tail": 0, "hits": 0}, "cache": {}}
    token = _SCOPE.set(state)
    try:
        yield state["stats"]
    finally:
        _SCOPE.reset(token)


def _json_copy(value):
    """A copy of a parsed JSON value down to its leaves (SEL-071, REVIEW-002 F-16). A parsed event holds only dicts,
    lists and immutable scalars, so this is `copy.deepcopy` without its memo and dispatch, which a pass pays for on
    every event of every read."""
    if isinstance(value, dict):
        return {k: _json_copy(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_copy(v) for v in value]
    return value


def _copy(events: list) -> list:
    """Each caller's own copy of the cached events, at every depth: a one-level copy shared nested lists (`parts`,
    `checks`, `waiting`) with the cache, so one reader's mutation changed what every later read in the pass saw."""
    return [_json_copy(e) for e in events]


def fold(project_path: Path, reader: Callable[[List[Dict[str, Any]]], Any]) -> Any:
    """`reader(events)` over the whole store. Inside a pass scope it is made once while the store is unchanged, and again
    after any append or rewrite, so a question asked for each task does not copy the store for each task (SEL-358).

    `reader` is a module-level function (it is the key) that returns plain JSON values. Inside a scope it is handed the
    scope's own events, so it must not change them; every caller gets its own copy of the answer."""
    scope = _SCOPE.get()
    if scope is None:
        return reader(read_events(project_path))
    entry = _scoped_entry(scope, project_path)
    if entry is None:
        return reader([])
    if reader not in entry["folds"]:
        entry["folds"][reader] = reader(entry["events"])
    return _json_copy(entry["folds"][reader])


def _scoped_read(scope: dict, project_path: Path) -> List[Dict[str, Any]]:
    entry = _scoped_entry(scope, project_path)
    return [] if entry is None else _copy(entry["events"])


def _scoped_entry(scope: dict, project_path: Path) -> Optional[dict]:
    """The scope's own reading of the store as it is now (never handed out uncopied), or None when there is no store."""
    path = _events_path(project_path)
    key = str(path.resolve()) if path.exists() else str(path)
    cache, stats = scope["cache"], scope["stats"]
    try:
        st = path.stat()
    except FileNotFoundError:
        cache.pop(key, None)
        if not store_in_tree(project_path):
            raise _missing(project_path, path)
        return None
    entry = cache.get(key)
    if entry and (st.st_size, st.st_mtime_ns, st.st_ino) == (entry["size"], entry["mtime_ns"], entry["ino"]):
        stats["hits"] += 1
        return entry
    with open(path, "rb") as f:
        data = f.read()
    if entry and len(data) > entry["size"] and _digest(data[:entry["size"]]) == entry["digest"]:
        tail = data[entry["size"]:]
        try:
            events, ordinal, lineno = _parse(tail, path, entry["seen"], entry["ordinal"], entry["lineno"])
        except DuplicateEventError:
            cache.pop(key, None)     # its `seen` set took the tail's ids; the next read parses the file afresh
            raise
        entry["events"].extend(events)
        stats["tail"] += 1
    else:
        seen: set = set()
        events, ordinal, lineno = _parse(data, path, seen, 0, 0)
        entry = {"events": events, "seen": seen}
        stats["full"] += 1
    entry.update(size=len(data), mtime_ns=st.st_mtime_ns, ino=st.st_ino, digest=_digest(data), ordinal=ordinal,
                 lineno=lineno, folds={})
    if data and not data.endswith(b"\n"):
        # A line still being written: parsed as it stands (as an uncached read would) but never extended as a tail.
        cache.pop(key, None)
    else:
        cache[key] = entry
    return entry


def _digest(data: bytes) -> str:
    return hashlib.blake2b(data, digest_size=16).hexdigest()


def read_events_since(
    project_path: Path, last_event_id: str
) -> List[Dict[str, Any]]:
    """
    Return all events that were appended AFTER the event with last_event_id.

    Raises ValueError if last_event_id is not found in the log.
    """
    all_events = read_events(project_path)
    for i, event in enumerate(all_events):
        if event["event_id"] == last_event_id:
            return all_events[i + 1:]
    raise ValueError(
        f"Sync point event_id '{last_event_id}' not found in event log at {project_path}"
    )


def event_count(project_path: Path) -> int:
    """
    Return the number of events in the log using fast line counting.

    Does NOT parse JSON. Empty lines are excluded from the count.
    """
    path = _events_path(project_path)
    if not path.exists():
        if not store_in_tree(project_path):
            raise _missing(project_path, path)
        return 0
    count = 0
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                count += 1
    return count
