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


def append_findings(project_dir: Path, store_path: Path | None = None) -> list:
    """What `seldon verify` fails a `common_dir` store on when it is not an append of `refs/seldon/events` (REVIEW-010
    F-02): the same test `seal` refuses on (the store begins with the ref's blob, byte for byte). Under the tracked
    placement a rewritten store left the tree dirty and c7 held the queue; here the pass prints the seal's refusal and
    goes on, so verify is where it is read. Offline; reads the store under its lock (`_snapshot`).

    Returns a list of strings, empty when there is no ref yet or the store is an append of it."""
    project_dir = Path(project_dir)
    old = rev(project_dir)
    if old is None:
        return []
    from seldon.core import events as EV
    store = Path(store_path) if store_path is not None else EV.store_path(project_dir)
    base_blob, base_size = blob_of(project_dir, old)
    data = _snapshot(store)
    if len(data) >= base_size and git_blob_id(data[:base_size], _object_format(project_dir)) == base_blob:
        return []
    return [f"{store} ({len(data)} byte(s)) does not begin with the {base_size} byte(s) {REF} holds (blob "
            f"{base_blob[:12]} at {old[:12]}): the store was rewritten or truncated after its seal, and no line "
            f"appended since can be sealed. The sealed history is `git cat-file -p {old[:12]}:{TREE_ENTRY}` "
            f"(AD-040-R2, the append-only proof of AD-038-R1)"]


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


# ------------------------------------------------------------------ the cut-over (SEL-103, AD-040-R5, section 8)
#
# A repository moves from the tracked placement to the common directory by one cut-over that keeps its history
# (AD-040-R5), and moves back by the reversal AD-040 section 8 names. Both run under the pass lease, with no dispatched
# session in flight, on a clean tree on the configured branch: the store is the file every session appends to, so no
# one may be appending through the old path while it moves (SEL-103's `**Exclusive:** yes`).

#: The comment the cut-over writes above the placement line it adds to seldon.yaml's `event_store:` block.
PLACEMENT_COMMENT = ("  # SEL-103 (AD-040-R5): written by `seldon events cut-over`; `seldon events cut-over --back` "
                     "sets it to working_tree (AD-040 section 8).\n")


class CutOverRefused(RuntimeError):
    """The cut-over (or its reversal) was not made. The message names why; nothing was written unless it says so."""


def _set_placement(text: str, value: str) -> str:
    """seldon.yaml's text with `event_store.placement` set to `value`, every other byte kept (comments included).

    Text, not a parse-and-dump: seldon.yaml's comments are its documentation, and a yaml dump drops them. The caller
    reads the placement back, so an edit that did not land as intended is refused."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, ln in enumerate(lines) if ln.rstrip() == "event_store:"), None)
    if start is None:
        sep = "" if not text or text.endswith("\n") else "\n"
        return text + sep + "event_store:\n" + PLACEMENT_COMMENT + f"  placement: {value}\n"
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or lines[end][0] in " \t"):
        end += 1
    for i in range(start + 1, end):
        if lines[i].strip().startswith("placement:"):
            indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
            lines[i] = f"{indent}placement: {value}\n"
            return "".join(lines)
    # After the block's last non-blank line, so the block's own comments stay at its head.
    last = max((i for i in range(start + 1, end) if lines[i].strip()), default=start)
    lines[last + 1:last + 1] = [PLACEMENT_COMMENT, f"  placement: {value}\n"]
    return "".join(lines)


def _attributes(text: str, rel: str, union: bool) -> str:
    """`.gitattributes` text with the store's `merge=union` line dropped (`union` False) or present (True)."""
    out = "".join(ln for ln in text.splitlines(keepends=True) if ln.split() != [rel, "merge=union"])
    if union:
        if out and not out.endswith("\n"):
            out += "\n"
        out += f"{rel} merge=union\n"
    return out


def _check_ready(project_dir: Path, cfg: dict, want_placement: str) -> list:
    """Why the repository is not ready for a cut-over (or its reversal), the pass lease aside: empty when it is."""
    from seldon.core import dispatch as D
    from seldon.core import events as EV

    why = []
    have = EV.placement(project_dir)
    if have != want_placement:
        why.append(f"event_store.placement is {have!r}, not {want_placement!r}: "
                   + ("the repository is already cut over" if have == EV.PLACEMENT_COMMON_DIR
                      else "the repository is not cut over, so there is nothing to put back"))
    branch = _out(_git(project_dir, "symbolic-ref", "--quiet", "--short", "HEAD"))
    if branch != cfg["branch"]:
        why.append(f"the checkout is on {branch or 'a detached HEAD'!r}, not the configured branch {cfg['branch']!r} "
                   f"(dispatch.branch)")
    # Unstripped: porcelain's first column is significant (` M` is an unstaged modification), and `_out`'s strip would
    # eat the leading space of the first line.
    status = _git(project_dir, "status", "--porcelain", "--untracked-files=all")
    if status.returncode != 0:
        why.append(f"git status failed, so the tree could not be checked clean: {_err(status)}")
    dirty = [d for d in status.stdout.decode("utf-8", "replace").splitlines() if d.strip()]
    if want_placement == EV.PLACEMENT_WORKING_TREE:
        # SEL-150 (AD-040-R5): the forward cut-over reads the tracked store's working-tree bytes under its lock, seals
        # them and removes the file in its own commit, so the store's uncommitted tail (the observed-stop line
        # `dispatch once` appends under a stop, which nothing commits while the stop stands) is carried, not lost, as a
        # WAL hand-off carries the segment being written. Exactly a modification of the configured path, unstaged
        # (` M`) or staged (`M `), is that tail: `MM` (an index version that is neither), `??` (no tracked store)
        # and every other path still refuse. The reversal carries no working-tree bytes, so it takes no exemption.
        rel = EV.store_relpath(_yaml(project_dir))
        own = {f" M {rel}", f"M  {rel}"}
        dirty = [d for d in dirty if d not in own]
    if dirty:
        why.append(f"the tree is not clean ({len(dirty)} path(s): {', '.join(d[3:] for d in dirty[:5])}): the "
                   f"cut-over commits its own change alone, on a clean tree")
    live = [x["stem"] for x in D.worktree_leases(project_dir, cfg) if x["held"] and x["alive"]]
    if live:
        why.append(f"{len(live)} dispatched session(s) in flight ({', '.join(live)}): each appends to the store, "
                   f"which may not move under them")
    if want_placement == EV.PLACEMENT_WORKING_TREE:
        unreconciled = [f"{t['path'].name} ({n})" for t, n, _touches in kept_trees(project_dir) if n]
        if unreconciled:
            why.append(f"{len(unreconciled)} linked worktree(s) hold store lines main's store lacks "
                       f"({', '.join(unreconciled)}): under common_dir a kept tree's tracked-file lines are not "
                       f"carried (AD-040 ADDENDUM 01 section 1), so run `seldon dispatch reconcile-kept <task>` for "
                       f"each first")
    return why


def kept_trees(project_dir: Path) -> list:
    """`[(tree, missing, touches)]` for each linked worktree of the repository (the primary excluded): `tree` is
    `{path, branch}`, `missing` how many of its tracked store's lines (on disk, then on its branch) main's store lacks
    (`kept_events.missing_from_main`, which counts an earlier discard as present), `touches` whether its branch changed
    the store since its merge base with HEAD (a rebase of it onto a main that removed the file stops on a
    modify/delete conflict; SEL-103, AD-040 ADDENDUM 02 section 3)."""
    return [(t, len(missing), touches) for t, missing, touches in _kept_lines(project_dir)]


def _kept_lines(project_dir: Path) -> list:
    """`kept_trees` with the missing lines themselves, `[(raw, event)]`, in place of their count."""
    from seldon.core import events as EV
    from seldon.core import kept_events as K

    project_dir = Path(project_dir)
    rel = EV.store_relpath(_yaml(project_dir))
    top = Path(_out(_git(project_dir, "rev-parse", "--show-toplevel"))).resolve()
    trees, cur = [], {}
    for line in _out(_git(project_dir, "worktree", "list", "--porcelain")).splitlines() + [""]:
        if not line:
            if cur.get("worktree") and Path(cur["worktree"]).resolve() != top:
                trees.append({"path": Path(cur["worktree"]).resolve(),
                              "branch": cur.get("branch", "").removeprefix("refs/heads/") or None})
            cur = {}
            continue
        key, _, val = line.partition(" ")
        cur[key] = val
    out = []
    for t in trees:
        missing = K.missing_from_main(top, K.worktree_lines(top, str(t["path"]), t["branch"], rel), rel)
        touches = False
        if t["branch"]:
            base = _out(_git(top, "merge-base", "HEAD", t["branch"]))
            touches = bool(base) and bool(_out(_git(top, "diff", "--name-only", base, t["branch"], "--", rel)))
        out.append((t, missing, touches))
    return out


def creations_in_worktrees(project_dir: Path) -> dict:
    """SEL-323: `{artifact_id: worktree path}` of each `artifact_created` a linked worktree's store, or its branch,
    holds and main's store lacks. Empty under `common_dir`, where every worktree writes the one store."""
    from seldon.core import events as EV

    if not EV.store_in_tree(project_dir):
        return {}
    out = {}
    for tree, missing, _touches in _kept_lines(project_dir):
        for _raw, ev in missing:
            if (ev or {}).get("event_type") == "artifact_created":
                out[(ev.get("payload") or {}).get("artifact_id")] = str(tree["path"])
    return out


def _commit_cut(project_dir: Path, message: str, paths: list) -> str:
    """Commit the staged cut-over through the hooks (the tree was clean, so the index holds only it). Returns the
    commit."""
    done = _git(project_dir, "commit", "-q", "-m", message)
    if done.returncode != 0:
        raise CutOverRefused(f"the commit of {', '.join(paths)} was refused: {_err(done)}. The files are staged as "
                             f"the cut-over left them; the common directory's store and {REF} are kept")
    return _out(_git(project_dir, "rev-parse", "HEAD"))


def _push_branch(project_dir: Path, remote: str, branch: str) -> dict:
    """Push the branch by name, not forced. Never raises: the commit is made, and a failed push is reported."""
    if _git(project_dir, "remote", "get-url", remote).returncode != 0:
        return {"pushed": False, "reason": "no_remote"}
    done = _git(project_dir, "push", "--quiet", remote, f"{branch}:{branch}", env={"GIT_TERMINAL_PROMPT": "0"})
    if done.returncode != 0:
        return {"pushed": False, "reason": "push_failed", "stderr": _err(done)[-500:]}
    return {"pushed": True, "reason": None}


def _stragglers(tracked: Path, store: Path) -> int:
    """Carry lines appended to the tracked path after it was removed into the common store, and remove the file.

    A process that resolved the store's path before seldon.yaml changed, and waited on the store's lock while the
    cut-over held it, re-creates the tracked file when the lock frees (`events._open_locked` opens with O_CREAT). Its
    line is carried, never dropped (AD-040-R4: a store line is never removed). Returns the bytes carried."""
    from seldon.core.events import append_text, store_lock

    if not tracked.exists():
        return 0
    with store_lock(tracked):
        data = tracked.read_bytes()
        if data:
            append_text(store, data.decode("utf-8"))
        tracked.unlink()
    return len(data)


def _store_ignored(project_dir: Path, rel: str) -> bool:
    """SEL-323: does git ignore the store's path and hold no version of it? (`git check-ignore` answers no for a path
    in the index, whatever `.gitignore` says.)"""
    return (_git(project_dir, "cat-file", "-e", f"HEAD:{rel}").returncode != 0
            and _git(project_dir, "check-ignore", "-q", "--", rel).returncode == 0)


def _back_ignored(project_dir: Path, rel: str) -> bool:
    """SEL-331 (REVIEW-023 F-05): does `--back` put the store on disk only? When git ignores its path and it was not
    tracked before the cut-over. HEAD cannot say what it was, because the cut-over took the file out of it, so the
    cut-over's own commit is read: a store it removed is in its parent. With no such commit (a project that began in the
    common directory) the ignore rule decides alone."""
    from seldon.core.events import EventStoreConfigError, cut_over_commit

    if not _store_ignored(project_dir, rel):
        return False

    def git(*args: str) -> tuple:
        done = _git(project_dir, *args)
        return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")

    try:
        cut = cut_over_commit(git)
    except EventStoreConfigError as exc:
        raise CutOverRefused(f"cannot tell whether {rel} was tracked before the cut-over: {exc}") from None
    return not cut or _git(project_dir, "cat-file", "-e", f"{cut}^:{rel}").returncode != 0


def _dispatch_config(project_dir: Path, back: bool) -> dict:
    """The project's `dispatch:` block, from which the cut-over takes its lease, stop file and branch.

    SEL-345 (factory's filing b25650cd): a project without one is refused, by the dry run too. The store leaves the
    working tree because a pass and the sessions beside it dirty a tracked one, and such a project has neither."""
    from seldon.core import dispatch as D

    if not _yaml(project_dir).get("dispatch"):
        raise CutOverRefused(
            "seldon.yaml has no `dispatch:` block, and the cut-over takes its lease and its branch from it. "
            + ("Adopt a dispatcher (`seldon dispatch adopt`) and run this again; until then the store stays where it is"
               if back else
               "A project with no dispatcher has no need of it: its store stays tracked. If it gets one "
               "(`seldon dispatch adopt`), run this again"))
    try:
        return D.load_dispatch_config(project_dir)
    except D.DispatchConfigError as exc:
        raise CutOverRefused(f"the `dispatch:` block does not load: {exc}") from None


def cut_over_plan(project_dir: Path, back: bool = False) -> list:
    """The steps `cut_over` makes, in order, as lines for `--dry-run`.

    Raises:
        CutOverRefused: The project has no `dispatch:` block that loads.
    """
    from seldon.core import events as EV

    _dispatch_config(project_dir, back)
    rel, remote = EV.store_relpath(_yaml(project_dir)), remote_of(project_dir)
    common = EV.git_common_dir(project_dir) / EV.COMMON_DIR_SUBDIR / EV.COMMON_DIR_FILENAME
    first = "take the pass lease; refuse a held lease, a session in flight, a dirty tree or another branch"
    ignored = _back_ignored(project_dir, rel) if back else _store_ignored(project_dir, rel)
    if back and ignored:
        return [first,
                f"seal {common} to {REF} (append-only proof against the ref's blob)",
                f"copy the ref's blob to {rel}, which git ignores: the file is put back and not committed",
                f"commit: event_store.placement: working_tree in seldon.yaml; the message names {REF} and its commit; "
                f"{REF} is kept",
                f"push the branch to {remote}"]
    if back:
        return [first,
                f"seal {common} to {REF} (append-only proof against the ref's blob)",
                f"copy the ref's blob to {rel}",
                f"commit: {rel} added, `{rel} merge=union` restored in .gitattributes, event_store.placement: "
                f"working_tree in seldon.yaml; the message names {REF} and its commit; {REF} is kept",
                f"push the branch to {remote}"]
    removal = (f"{rel} deleted from disk (git ignores it, so there is nothing to remove from the index)" if ignored else
               f"{rel} removed, its `merge=union` line dropped from .gitattributes")
    return [first,
            *([f"the store {rel} is ignored by git, not tracked: its lines are in no commit today, and the push below "
               f"sends all of them to {remote} for the first time"] if ignored else []),
            f"seal {rel} to {REF} (refused unless the file is an append to the ref's blob, when the ref exists)",
            f"copy {rel} byte for byte to {common}",
            f"commit: {removal}, event_store.placement: "
            f"common_dir in seldon.yaml; the message names {REF} and its commit",
            f"carry any straggler append to {rel} into {common}, and seal again",
            f"declare the fetch refspec {FETCH_REFSPEC.format(remote=remote)}",
            f"push the branch and {REF} to {remote}"]


def cut_over(project_dir: Path, *, back: bool = False) -> dict:
    """Move the event store to git's common directory (AD-040-R5), or back to the tracked file (`back`, section 8).

    Returns `{commit, ref, lines, bytes, stragglers, refspec, push_branch, push_ref}`.

    Raises:
        CutOverRefused: There is no `dispatch:` block that loads, the pass lease is held, a session is in flight, the
            tree is dirty, the checkout is not on the configured branch, the placement is already the target, the store
            is not an append to the existing ref, or the commit was refused. Nothing is written before the
            readiness checks pass.
    """
    from seldon.core import dispatch as D

    project_dir = Path(project_dir)
    cfg = _dispatch_config(project_dir, back)
    lease_path = D.config_path(project_dir, cfg["lease_file"])
    lease = D.Lease(lease_path, kind=D.LOCK_PASS_LEASE, journal=D.lock_journal_path(project_dir, cfg))
    try:
        lease.__enter__()
    except D.LeaseHeld as held:
        raise CutOverRefused(f"the pass lease {lease_path} is held by {held.body.get('holder')!r} (pid "
                             f"{held.body.get('pid')}): a pass or a serial session is running. Set the stop file "
                             f"({cfg['stop_file']}), wait for it to end, and run this again") from None
    try:
        from seldon.core import events as EV
        why = _check_ready(project_dir, cfg, EV.PLACEMENT_COMMON_DIR if back else EV.PLACEMENT_WORKING_TREE)
        if why:
            raise CutOverRefused("; ".join(why))
        return _back(project_dir, cfg) if back else _forward(project_dir, cfg)
    finally:
        lease.__exit__(None, None, None)


def _forward(project_dir: Path, cfg: dict) -> dict:
    from seldon.core import events as EV
    from seldon.core.project_new import refspec_step

    rel = EV.store_relpath(_yaml(project_dir))
    tracked = project_dir / rel
    if not tracked.is_file():
        raise CutOverRefused(f"{rel} does not exist: there is no store to cut over")
    # SEL-323: a store git ignores cuts over too, sealed from the working tree's bytes as the tracked one is.
    ignored = _store_ignored(project_dir, rel)
    if not ignored and _git(project_dir, "cat-file", "-e", f"HEAD:{rel}").returncode != 0:
        raise CutOverRefused(f"{rel} is neither a tracked file at HEAD nor ignored by git: there is no tracked store "
                             f"to cut over")
    store = EV.git_common_dir(project_dir) / EV.COMMON_DIR_SUBDIR / EV.COMMON_DIR_FILENAME
    touching = [t["branch"] for t, _n, touches in kept_trees(project_dir) if touches]
    with EV.store_lock(tracked):
        try:
            sealed = seal(project_dir, store_path=tracked)
        except SealRefused as exc:
            raise CutOverRefused(f"the tracked store is not an append to the existing {REF}: {exc}") from None
        if sealed["commit"] is None:
            raise CutOverRefused(f"{rel} is empty and {REF} does not exist: there is no history to seal")
        data = tracked.read_bytes()
        if store.exists() and store.stat().st_size and not data.startswith(store.read_bytes()):
            raise CutOverRefused(f"{store} already holds lines that are not the head of {rel}: two stores, and "
                                 f"neither is an append of the other. Nothing was moved")
        store.parent.mkdir(parents=True, exist_ok=True)
        tmp = store.with_name(store.name + ".cut-over")
        with tmp.open("wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, store)
        cfg_file = project_dir / "seldon.yaml"
        cfg_file.write_text(_set_placement(cfg_file.read_text(encoding="utf-8"), EV.PLACEMENT_COMMON_DIR),
                            encoding="utf-8")
        if EV.placement(project_dir) != EV.PLACEMENT_COMMON_DIR:
            raise CutOverRefused("seldon.yaml did not read back as placement common_dir after the edit")
        attrs = project_dir / ".gitattributes"
        paths = ["seldon.yaml", rel]
        if attrs.is_file():
            attrs.write_text(_attributes(attrs.read_text(encoding="utf-8"), rel, union=False), encoding="utf-8")
            paths.append(".gitattributes")
        if not ignored:
            _git(project_dir, "rm", "-q", "--cached", "--", rel)
        tracked.unlink()
        _git(project_dir, "add", "--", *[x for x in paths if x != rel])
    ref_commit = sealed["commit"]
    lines = data.count(b"\n")
    was = (f"{rel}, which git ignores, leaves the disk; HEAD held no version of it." if ignored else
           f"{rel} leaves main's tree and its merge=union line is dropped. Main's history keeps every earlier version "
           f"of the file.")
    message = (f"{EV.CUT_OVER_SUBJECT} (AD-040-R5, SEL-103)\n\n{was} "
               f"Its {lines} line(s), {len(data)} byte(s), are sealed to {REF} at "
               f"{ref_commit} and are the store at <git common dir>/{EV.COMMON_DIR_SUBDIR}/{EV.COMMON_DIR_FILENAME}. "
               f"event_store.placement is common_dir. Reversed by `seldon events cut-over --back` (AD-040 section "
               f"8).\n")
    commit = _commit_cut(project_dir, message, paths)
    carried = _stragglers(tracked, store)
    if carried:
        seal(project_dir)
    remote = remote_of(project_dir)
    step = refspec_step(project_dir)
    return {"commit": commit, "ref": ref_commit, "lines": lines, "bytes": len(data), "stragglers": carried,
            "refspec": f"{step.status}: {step.detail}", "kept_branches_touching_store": touching,
            "push_branch": _push_branch(project_dir, remote, cfg["branch"]), "push_ref": push(project_dir, remote)}


def _back(project_dir: Path, cfg: dict) -> dict:
    from seldon.core import events as EV

    rel = EV.store_relpath(_yaml(project_dir))
    tracked = project_dir / rel
    if tracked.exists() or _git(project_dir, "cat-file", "-e", f"HEAD:{rel}").returncode == 0:
        raise CutOverRefused(f"{rel} is in the tree already: there is a tracked store, so nothing to put back")
    store = EV.store_path(project_dir)
    if not store.exists():
        raise EV._missing(project_dir, store)
    with EV.store_lock(store):
        try:
            sealed = seal(project_dir)
        except SealRefused as exc:
            raise CutOverRefused(f"the store could not be sealed before the reversal: {exc}") from None
        ref_commit = sealed["commit"]
        if ref_commit is None:
            raise CutOverRefused(f"{store} is empty and {REF} does not exist: there is nothing to put back")
        data = blob_bytes(project_dir, ref_commit)
        if store.read_bytes() != data:
            raise CutOverRefused(f"{store} differs from {REF}'s blob after the seal; nothing was moved")
        # SEL-323: a store git ignored is put back as it was, on disk and in no commit. Read before anything is written.
        ignored = _back_ignored(project_dir, rel)
        tracked.write_bytes(data)
        cfg_file = project_dir / "seldon.yaml"
        cfg_file.write_text(_set_placement(cfg_file.read_text(encoding="utf-8"), EV.PLACEMENT_WORKING_TREE),
                            encoding="utf-8")
        if EV.placement(project_dir) != EV.PLACEMENT_WORKING_TREE:
            raise CutOverRefused("seldon.yaml did not read back as placement working_tree after the edit")
        paths = ["seldon.yaml"]
        if not ignored:
            attrs = project_dir / ".gitattributes"
            attrs.write_text(_attributes(attrs.read_text(encoding="utf-8") if attrs.is_file() else "", rel,
                                         union=True), encoding="utf-8")
            paths += [".gitattributes", rel]
        # -f: a store tracked before the cut-over is tracked again although an ignore rule matches it (SEL-331).
        _git(project_dir, "add", "-f", "--", *paths)
    lines = data.count(b"\n")
    message = (f"chore: the event store returns to the working tree (AD-040 section 8, SEL-103)\n\n"
               f"{rel} is {REF}'s blob at {ref_commit}: {lines} line(s), {len(data)} byte(s). "
               f"event_store.placement is working_tree; "
               f"{'git ignores the file, so no commit holds it' if ignored else 'its merge=union line is restored'}. "
               f"{REF} is kept as "
               f"history, and the common directory's file is left in place, unread.\n")
    commit = _commit_cut(project_dir, message, paths)
    # A line appended to the common store after the copy (a writer that resolved its path before the edit) is carried
    # into the tracked file, as the forward cut-over carries stragglers; the pass commits it as its own line.
    grown = store.read_bytes()[len(data):]
    if grown:
        EV.append_text(tracked, grown.decode("utf-8"))
    remote = remote_of(project_dir)
    return {"commit": commit, "ref": ref_commit, "lines": lines, "bytes": len(data), "stragglers": len(grown),
            "refspec": "unchanged", "push_branch": _push_branch(project_dir, remote, cfg["branch"]),
            "push_ref": push(project_dir, remote)}


def _yaml(project_dir: Path) -> dict:
    import yaml
    return yaml.safe_load((Path(project_dir) / "seldon.yaml").read_text(encoding="utf-8")) or {}
