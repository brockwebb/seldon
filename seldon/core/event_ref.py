"""SEL-096 (AD-040-R2, R3): the event store's history on its own ref, `refs/seldon/events`, written by plumbing.

Under `event_store.placement: common_dir` the store is one file in git's common directory (AD-040-R1), outside every
working tree. Its history is kept in git anyway, on a ref no branch or worktree checks out:

* **The seal** (`seal`). The store's bytes become a blob (`git hash-object -w`), the blob a one-file tree
  (`git mktree`), the tree a commit whose parent is the ref's current commit (`git commit-tree -p`), and the ref moves
  to it only if it still names that parent (`git update-ref <ref> <new> <old>`, git's compare-and-swap: "after
  verifying that the current value of the <ref> matches <old-oid>"; the all-zero old value asserts the ref does not
  exist yet). No working tree, index or hook is touched, so none of the merge round's windows (AD-034-R19, R27, R43)
  can open on it, and a seal costs no hooked commit (githooks(5): the commit hooks are git-commit's and git-merge's).
* **The append-only proof** moves from HEAD's blob (AD-038-R1's `appended_events`) to the ref's blob: a seal is
  refused unless the file begins with the bytes the ref already holds. The proof is made without reading the blob:
  git names a blob by the hash of `blob <size>\\0<bytes>`, so the file's first `<size>` bytes hash to the ref's blob id
  exactly when they are those bytes (gitformat-object / git-hash-object(1)).
* **A lost compare-and-swap** (another sealer moved the ref between this one's read and its update) is retried from a
  fresh read of the ref, `event_store.seal_attempts` times, then refused by name.
* **Transport and restore** (AD-040-R3). The pass pushes the ref by name when it pushes main (`push`); a clone or a new
  machine fetches it by name (git-clone(1): a ref outside branches and tags needs its own refspec), into
  `refs/remotes/<remote>/seldon/events`. A missing store file is restored from the local ref, else from origin's copy
  (`restore`).

Prior art and the record of the decision: `docs/design/AD-040_the_event_store_leaves_the_working_tree_and_stays_in_git_on_its_own_ref.md`
(sections 3, 5 and 9) and `docs/evidence/sel091/prior_art.md`, which quote each git manual page used here.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

#: The ref that holds the store's history (AD-040-R2). Under `refs/` and outside `refs/heads` and `refs/tags`, so it is
#: shared by every worktree (git-worktree(1)) and no checkout, branch listing or tag push touches it.
REF = "refs/seldon/events"
#: Where a fetch or the pass's push leaves origin's copy of the ref: a remote-tracking name, so a fetch never moves the
#: local ref (a forced fetch onto `refs/seldon/events` could rewind a seal not yet pushed).
TRACKING_REF = "refs/remotes/{remote}/seldon/events"
#: The fetch refspec `seldon init` and `seldon project new` declare (AD-040-R3). Forced on the remote-tracking side
#: only, as git's own default `+refs/heads/*:refs/remotes/origin/*` is.
FETCH_REFSPEC = "+refs/seldon/*:refs/remotes/{remote}/seldon/*"
#: The name of the store inside each sealed tree: the tracked placement's name, so a reversal (AD-040 section 8)
#: commits the ref's blob under the name the tracked code reads.
TREE_ENTRY = "seldon_events.jsonl"
#: The identity the seal's commits carry. A seal is written by the machine, never by a person; naming it so keeps
#: `git log refs/seldon/events` honest about who wrote each commit, and lets a seal run where no user identity is set.
SEAL_NAME = "seldon"
SEAL_EMAIL = "seldon@localhost"


class SealRefused(RuntimeError):
    """A seal was not made: the store is not an append to the ref's blob, or the compare-and-swap was lost on every
    attempt, or git failed. The message names which, the store and the ref."""


def _git(project_dir: Path, *args: str, input_bytes: bytes | None = None, env: dict | None = None
         ) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=project_dir, input=input_bytes, capture_output=True,
                          env={**os.environ, **(env or {})})


def _out(done: subprocess.CompletedProcess) -> str:
    return done.stdout.decode("utf-8", "replace").strip()


def _err(done: subprocess.CompletedProcess) -> str:
    return (done.stderr or done.stdout).decode("utf-8", "replace").strip()


def rev(project_dir: Path, ref: str = REF) -> str | None:
    """The commit `ref` names, or None when it does not exist."""
    done = _git(project_dir, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return _out(done) or None if done.returncode == 0 else None


def blob_of(project_dir: Path, commit: str) -> tuple:
    """`(blob id, size)` of the store in a sealed commit's tree.

    Raises:
        SealRefused: The commit's tree holds no `TREE_ENTRY` blob (the ref was written by something else).
    """
    done = _git(project_dir, "rev-parse", "--verify", "--quiet", f"{commit}:{TREE_ENTRY}")
    if done.returncode != 0:
        raise SealRefused(f"{REF} at {commit[:12]} holds no {TREE_ENTRY}: the ref was not written by a seal")
    blob = _out(done)
    size = _git(project_dir, "cat-file", "-s", blob)
    if size.returncode != 0:
        raise SealRefused(f"git cat-file -s {blob} failed: {_err(size)}")
    return blob, int(_out(size))


def blob_bytes(project_dir: Path, commit: str) -> bytes:
    blob, _size = blob_of(project_dir, commit)
    done = _git(project_dir, "cat-file", "blob", blob)
    if done.returncode != 0:
        raise SealRefused(f"git cat-file blob {blob} failed: {_err(done)}")
    return done.stdout


def _object_format(project_dir: Path) -> str:
    done = _git(project_dir, "rev-parse", "--show-object-format")
    return _out(done) if done.returncode == 0 and _out(done) else "sha1"


def git_blob_id(data: bytes, object_format: str = "sha1") -> str:
    """The id git gives a blob of `data`: the hash of `blob <len>\\0` followed by the bytes."""
    h = hashlib.new("sha256" if object_format == "sha256" else "sha1")
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def _zero(object_format: str) -> str:
    return "0" * (64 if object_format == "sha256" else 40)


def seal_attempts(project_dir: Path, config: dict | None = None) -> int:
    from seldon.core import events as EV
    return int(EV.store_block(project_dir, config).get(EV.SEAL_ATTEMPTS_KEY, EV.SEAL_ATTEMPTS_DEFAULT))


def remote_of(project_dir: Path, config: dict | None = None) -> str:
    from seldon.core import events as EV
    return str(EV.store_block(project_dir, config).get(EV.REMOTE_KEY, EV.REMOTE_DEFAULT))


def _snapshot(store: Path) -> bytes:
    """The store's bytes, read under its lock, so no append is half-written in them (every append is one write
    under the same lock, `events.append_text`). The lock is held for the read alone."""
    from seldon.core.events import store_lock
    if not store.exists():
        return b""
    with store_lock(store):
        return store.read_bytes()


def seal(project_dir: Path, store_path: Path | None = None, *, attempts: int | None = None,
         config: dict | None = None, message: str | None = None) -> dict:
    """Seal the store's bytes to `refs/seldon/events` (AD-040-R2).

    Returns `{sealed, commit, old, lines, bytes, attempts, reason}`: `sealed` False with `reason` `unchanged` when the
    ref already holds exactly these bytes (nothing to do), else the new commit and how many lines it added.

    Raises:
        SealRefused: The store does not begin with the ref's blob (not an append), every compare-and-swap was lost,
            or a git plumbing command failed.
    """
    from seldon.core import events as EV

    project_dir = Path(project_dir)
    store = Path(store_path) if store_path is not None else EV.store_path(project_dir)
    tries = attempts if attempts is not None else seal_attempts(project_dir, config)
    fmt = _object_format(project_dir)
    env = {"GIT_AUTHOR_NAME": SEAL_NAME, "GIT_AUTHOR_EMAIL": SEAL_EMAIL,
           "GIT_COMMITTER_NAME": SEAL_NAME, "GIT_COMMITTER_EMAIL": SEAL_EMAIL}
    lost = []
    for attempt in range(1, tries + 1):
        old = rev(project_dir)
        base_blob, base_size = blob_of(project_dir, old) if old else (None, 0)
        data = _snapshot(store)
        if old is not None:
            if len(data) < base_size or git_blob_id(data[:base_size], fmt) != base_blob:
                raise SealRefused(
                    f"{store} does not begin with the {base_size} byte(s) {REF} already holds (blob {base_blob[:12]} "
                    f"at {old[:12]}): a sealed store is only ever appended to, and this one was rewritten or "
                    f"truncated. Nothing was sealed (AD-040-R2, the append-only proof of AD-038-R1)")
            if len(data) == base_size:
                return {"sealed": False, "commit": old, "old": old, "lines": 0, "bytes": len(data),
                        "attempts": attempt, "reason": "unchanged"}
        elif not data:
            return {"sealed": False, "commit": None, "old": None, "lines": 0, "bytes": 0, "attempts": attempt,
                    "reason": "empty"}
        added = data[base_size:].count(b"\n")
        blob = _git(project_dir, "hash-object", "-w", "--stdin", input_bytes=data)
        if blob.returncode != 0:
            raise SealRefused(f"git hash-object -w failed: {_err(blob)}")
        tree = _git(project_dir, "mktree", input_bytes=f"100644 blob {_out(blob)}\t{TREE_ENTRY}\n".encode())
        if tree.returncode != 0:
            raise SealRefused(f"git mktree failed: {_err(tree)}")
        text = message or f"seal: {added} line(s), {len(data)} byte(s) of the event store (AD-040-R2)"
        parents = ["-p", old] if old else []
        commit = _git(project_dir, "commit-tree", _out(tree), *parents, "-m", text, env=env)
        if commit.returncode != 0:
            raise SealRefused(f"git commit-tree failed: {_err(commit)}")
        new = _out(commit)
        moved = _git(project_dir, "update-ref", "-m", text, REF, new, old or _zero(fmt))
        if moved.returncode == 0:
            return {"sealed": True, "commit": new, "old": old, "lines": added, "bytes": len(data),
                    "attempts": attempt, "reason": None}
        lost.append(_err(moved))
    raise SealRefused(
        f"{REF}'s compare-and-swap was lost on all {tries} attempt(s) ({EV.CONFIG_BLOCK}.{EV.SEAL_ATTEMPTS_KEY}): "
        f"another sealer kept moving the ref. Nothing was sealed by this one; the store is unchanged and the next "
        f"seal takes these lines. git said: {lost[-1] if lost else 'nothing'}")


def restore(project_dir: Path, store: Path, remote: str | None = None) -> bool:
    """A missing store file is the ref's blob (AD-040-R3): from `refs/seldon/events`, else from origin's copy, in which
    case the local ref is created at that commit too. Returns whether a file was written. Under the store's lock, so
    two processes that both find it missing write it once; an append that waits on the lock lands after the bytes."""
    from seldon.core.events import append_text, store_lock

    project_dir = Path(project_dir)
    remote = remote or remote_of(project_dir)
    commit = rev(project_dir)
    tracking = TRACKING_REF.format(remote=remote)
    from_tracking = False
    if commit is None:
        commit = rev(project_dir, tracking)
        from_tracking = commit is not None
    if commit is None:
        return False
    data = blob_bytes(project_dir, commit)
    with store_lock(store):
        if store.stat().st_size:
            return False
        append_text(store, data.decode("utf-8"))
    if from_tracking:
        fmt = _object_format(project_dir)
        _git(project_dir, "update-ref", "-m", f"restore {REF} from {tracking}", REF, commit, _zero(fmt))
    return True


def push(project_dir: Path, remote: str | None = None) -> dict:
    """Push `refs/seldon/events` to `remote` by name when it differs from origin's copy as last seen (AD-040-R2: "pushes
    the ref when it pushes main"). Not forced: origin's ref moving ahead of this one is a second sealer elsewhere, and
    the refusal is reported, never overwritten. After a push the remote-tracking ref is set to what was pushed, so
    `seldon verify` reads origin's state without a network call. Never raises: an offline machine is an ordinary
    state, as in `dispatch.push_if_ahead`.

    Returns `{pushed, reason, commit, stderr?}`; `reason` is None, `no_ref`, `up_to_date`, `no_remote` or
    `push_failed`."""
    project_dir = Path(project_dir)
    remote = remote or remote_of(project_dir)
    local = rev(project_dir)
    if local is None:
        return {"pushed": False, "reason": "no_ref", "commit": None}
    tracking = TRACKING_REF.format(remote=remote)
    if rev(project_dir, tracking) == local:
        return {"pushed": False, "reason": "up_to_date", "commit": local}
    if _git(project_dir, "remote", "get-url", remote).returncode != 0:
        return {"pushed": False, "reason": "no_remote", "commit": local}
    done = _git(project_dir, "push", "--quiet", remote, f"{REF}:{REF}", env={"GIT_TERMINAL_PROMPT": "0"})
    if done.returncode != 0:
        return {"pushed": False, "reason": "push_failed", "commit": local, "stderr": _err(done)[-500:]}
    _git(project_dir, "update-ref", "-m", f"push {REF} to {remote}", tracking, local)
    return {"pushed": True, "reason": None, "commit": local}


def ensure_refspec(project_dir: Path, remote: str | None = None) -> dict:
    """Declare the fetch refspec for `refs/seldon/*` on `remote` (AD-040-R3), once. Returns `{remote, refspec,
    added, reason}`; `reason` `no_remote` when the repository has no such remote yet (nothing is written: a
    `remote.<name>.fetch` with no url would make git see a half-configured remote).

    The push side is not a configured refspec: a `remote.<name>.push` value replaces git's `push.default` for every
    plain `git push` (git-push(1): the configured refspecs are what is pushed "when the command line does not specify
    what to push"), so declaring `refs/seldon/*` there would stop a plain `git push` from pushing the branch. The pass
    pushes the ref by name instead (`push`)."""
    project_dir = Path(project_dir)
    remote = remote or remote_of(project_dir)
    spec = FETCH_REFSPEC.format(remote=remote)
    if _git(project_dir, "remote", "get-url", remote).returncode != 0:
        return {"remote": remote, "refspec": spec, "added": False, "reason": "no_remote"}
    have = _git(project_dir, "config", "--get-all", f"remote.{remote}.fetch")
    if spec in _out(have).splitlines():
        return {"remote": remote, "refspec": spec, "added": False, "reason": "present"}
    done = _git(project_dir, "config", "--add", f"remote.{remote}.fetch", spec)
    if done.returncode != 0:
        return {"remote": remote, "refspec": spec, "added": False, "reason": "git_failed", "stderr": _err(done)}
    return {"remote": remote, "refspec": spec, "added": True, "reason": None}


def is_ancestor(project_dir: Path, older: str, newer: str) -> bool:
    return _git(project_dir, "merge-base", "--is-ancestor", older, newer).returncode == 0


def origin_findings(project_dir: Path, config: dict | None = None) -> list:
    """What `seldon verify` fails a `common_dir` repository on (AD-040-R3): the store has lines the ref lacks is not a
    finding (the pass seals them), but a ref that origin lacks, or holds behind the local seal, is. Read offline, from
    origin's copy as the last fetch or push left it (`TRACKING_REF`): verify makes no network call.

    Returns a list of strings, empty when the repository's ref is on its origin and not behind."""
    project_dir = Path(project_dir)
    remote = remote_of(project_dir, config)
    local = rev(project_dir)
    if local is None:
        return [f"{REF} does not exist: the store has never been sealed (the pass seals it, or `seldon events seal`)"]
    if _git(project_dir, "remote", "get-url", remote).returncode != 0:
        return [f"the repository has no remote {remote!r} (event_store.remote): {REF} has no copy off this machine"]
    tracking = TRACKING_REF.format(remote=remote)
    there = rev(project_dir, tracking)
    if there is None:
        return [f"{remote} lacks {REF} (as of the last fetch or push): push it with "
                f"`git push {remote} {REF}:{REF}` or let the pass push it"]
    if there == local:
        return []
    if is_ancestor(project_dir, there, local):
        return [f"{remote}'s {REF} ({there[:12]}) is behind the local seal ({local[:12]}): the pass pushes it, or "
                f"`git push {remote} {REF}:{REF}`"]
    if is_ancestor(project_dir, local, there):
        return [f"{remote}'s {REF} ({there[:12]}) is ahead of the local seal ({local[:12]}): another checkout sealed "
                f"lines this store does not hold. A store has one writer machine (AD-040-R1); find the other sealer"]
    return [f"{remote}'s {REF} ({there[:12]}) and the local seal ({local[:12]}) have diverged: two stores were sealed "
            f"to one ref, and neither is an append of the other"]
