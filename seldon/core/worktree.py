"""Git worktrees for the parallel dispatcher: one task, one worktree, one branch.

`cc_tasks/2026-10-07_SEL-004_worktree_per_task_dispatch.md` decisions 2 to 5, recorded as
AD-034 (`docs/design/AD-034_worktree_per_task_dispatch.md`).

**Why worktrees.** A dispatched session works in a checkout, and two sessions in one checkout
share an index, a HEAD and every file. ai-readiness-kg's recollection suite died at 35% on
2026-10-07 when a Desktop session committed in the checkout it was running in. `git worktree`
gives each session its own working tree, index and HEAD over one shared object store and one
set of refs, which is the standard way to run parallel agent sessions on one repository
(git-worktree(1)).

**What this module is.** Git plumbing and the one lock discipline, nothing that reads the graph
or writes the event store. The command module composes these; keeping them here keeps each one
testable against a scratch repository.

Prior art for the merge these helpers serve: the merge queue ("not rocket science rule",
Graydon Hoare's bors for Rust, 2014; GitHub's merge queue): main only ever moves to a commit
that was tested as it will be, so the branch is rebased onto the main it will land on, re-gated
when that changed what it touched, and fast-forwarded only if main has not moved since.
"""
from __future__ import annotations

import fcntl
import os
import re
import subprocess
import tempfile
from contextlib import contextmanager
from pathlib import Path

from seldon.core import merge_rule as MR
from seldon.core import step_times as STEPS
from seldon.core import workspace_port as WP

#: The primary checkout's absolute path, set in every worktree session's environment. A
#: non-Python tool reads it; Python code may call :func:`primary_checkout`, which derives the
#: same path from git and needs no environment.
PRIMARY_CHECKOUT_ENV = "SELDON_PRIMARY_CHECKOUT"


class WorktreeError(RuntimeError):
    """A git state the parallel dispatcher cannot work with, named."""


def git_bytes(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run git in `cwd`; `stdout` and `stderr` are the bytes it printed. For a caller that hashes or stores them."""
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def _text(data: bytes, errors: str) -> str:
    """As `subprocess`'s text mode reads a pipe (UTF-8, every line end a newline), but with `errors` of our own."""
    return data.decode("utf-8", errors).replace("\r\n", "\n").replace("\r", "\n")


def git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run git in `cwd`; `stdout` and `stderr` are text, whatever bytes git printed.

    SEL-349 (arnold's filing 78169979): git prints the bytes of the files and paths it reads, and a repository may hold
    text that is not UTF-8. Read strictly, one such file raised out of whatever step asked. In `stdout`, which callers
    parse, a byte that is not UTF-8 is carried as itself (`surrogateescape`, as `completion_gate.PATCH_TEXT`, SEL-273),
    so two outputs that differ in one still differ and a path still opens. `stderr` is a message, and callers record it
    in the event store, which is strict UTF-8: there the byte is spelled out (`\\xf6`)."""
    r = git_bytes(cwd, *args)
    return subprocess.CompletedProcess(r.args, r.returncode, _text(r.stdout, "surrogateescape"),
                                       _text(r.stderr, "backslashreplace"))


#: A byte that is not UTF-8, as `surrogateescape` carries it in text.
_CARRIED_BYTE_RE = re.compile("[\udc80-\udcff]")


def spelled(value):
    """`value` as a record can hold it: in every string, a byte `git` above carries is spelled out (`caf\\xe9.txt`).

    SEL-368 (REVIEW-027 F-02): the event store and the graph are strict UTF-8, and a path is carried as its bytes so that
    it still opens. So a path becomes a record's text here, where the record is made, and not where it is read. Lists,
    tuples and mappings are walked, keys too, so a whole record can be handed over; anything else is returned as it is."""
    if isinstance(value, str):
        # `isascii` first: nearly every string is, and a record can hold thousands.
        return value if value.isascii() else _CARRIED_BYTE_RE.sub(
            lambda m: f"\\x{ord(m[0]) - 0xdc00:02x}", value).encode("utf-8", "backslashreplace").decode("utf-8")
    if isinstance(value, dict):
        return {spelled(k): spelled(v) for k, v in value.items()}
    if isinstance(value, list):
        return [spelled(v) for v in value]
    if isinstance(value, tuple):
        return tuple(spelled(v) for v in value)
    return value


def primary_checkout(path: Path) -> Path:
    """The primary checkout of the repository `path` is in, from a worktree or from itself.

    Every worktree shares the primary's git directory (`git rev-parse --git-common-dir`), and
    the primary checkout is that directory's parent. This is how a worktree session resolves a
    file that must be ONE file across all worktrees, such as a spend ledger (decision 5):
    resolved against its own root it would get its own copy, and each parallel run would check
    a daily cap against a ledger the others never write, which is DD-019's batch-identity
    defect at worktree grain.

    Raises:
        WorktreeError: `path` is not in a git work tree, or the repository's git directory is
            not a `.git` directory inside a checkout (a bare repository has no primary).
    """
    # SEL-192: inside a pass the answer is asked once per path (`workspace_port`); outside one, every time.
    r = WP.remembered(path, WP.COMMON_DIR, lambda: git(Path(path), *WP.COMMON_DIR))
    if r.returncode != 0:
        raise WorktreeError(f"{path} is not inside a git work tree: {r.stderr.strip()}")
    common = Path(r.stdout.strip())
    if common.name != ".git":
        raise WorktreeError(f"git common dir {common} is not a checkout's .git directory; "
                            f"there is no primary checkout to resolve to")
    return common.parent


def anchor(path: Path) -> Path:
    """The directory a repository-relative path in `seldon.yaml` resolves against: the primary checkout.

    From a linked worktree that is the primary (`primary_checkout`), because the operator wrote a path such as
    `../squiddy/...` or `.seldon/DISPATCH_STOP` for the checkout they work in, and a gitignored or sibling target
    exists only there (SEL-018; SEL-017 B and RECALL-002R are the same class). From the primary itself, `path`
    is returned exactly as given, so nothing that ran there changes; outside a git work tree (a fixture, a bare
    repository) `path` is its own anchor, as `cross_project._anchor` and `recall` already rule.
    """
    path = Path(path)
    try:
        primary = primary_checkout(path)
    except WorktreeError:
        return path
    return path if primary.resolve() == path.resolve() else primary


@contextmanager
def locked(path: Path):
    """An exclusive `fcntl.flock` on the file itself, held for the body of the `with`.

    The discipline ai-readiness-kg's spend guard already uses (`kg/spend.py`, DD-022: the
    ledger opened `a+` and flocked for the whole read, compute and append), so a process using
    this and a process using that exclude each other on the same file. The pass holds it while
    it stages and commits a shared append-only file, so no append lands half-staged.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = path.open("a+", encoding="utf-8")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        yield fh
    finally:
        fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        fh.close()


def rev(repo: Path, ref: str) -> str | None:
    r = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    return r.stdout.strip() if r.returncode == 0 else None


def is_ignored(repo: Path, rel: str) -> bool:
    return git(repo, "check-ignore", "-q", "--", rel).returncode == 0


def add(primary: Path, worktree: Path, branch: str, base: str) -> dict:
    """`git worktree add <worktree> -b <branch> <base>`. `{ok, stderr}`; never raises."""
    r = git(primary, "worktree", "add", "-q", "-b", branch, str(worktree), base)
    return {"ok": r.returncode == 0, "stderr": (r.stderr or r.stdout).strip()}


def remove(primary: Path, worktree: Path) -> dict:
    """Remove a MERGED task's worktree. The branch is kept: nothing deletes a branch
    (FRICTION-002 Part B step 3, AD-034 ADDENDUM 01).

    The Claude Code CLI locks a worktree it enters with `--worktree` (`git worktree list`
    shows `locked`), and git refuses to remove a locked worktree, so it is unlocked first; an
    unlock of a worktree that is not locked fails harmlessly and is not reported. `--force` on
    the removal is for the symlinks `link` made and for untracked build debris; the caller has
    already checked that nothing tracked is modified or unstaged.
    """
    git(primary, "worktree", "unlock", str(worktree))
    r = git(primary, "worktree", "remove", "--force", str(worktree))
    return {"worktree_removed": r.returncode == 0,
            "stderr": "" if r.returncode == 0 else (r.stderr or r.stdout).strip()}


def link(primary: Path, worktree: Path, rels: list) -> list:
    """Symlink each existing `rel` from the primary checkout into the worktree. Returns the
    paths linked; a path absent from the primary is skipped, not invented."""
    return link_report(primary, worktree, rels)[0]


#: Why a declared `worktree_links` entry was not linked (SEL-052, factory's 2026-11-25 filing).
LINK_ABSENT = "absent_in_primary"
#: The checkout itself made the path, because the repository tracks something at or under it (factory's
#: `corpus/inbox/.gitkeep`; seldon's `graphs/seldon-biblio/exports/`, SEL-037): a link can never take its place.
LINK_TRACKED = "tracked_in_checkout"
LINK_EXISTS = "exists_in_worktree"


def link_report(primary: Path, worktree: Path, rels: list) -> tuple:
    """`link`, saying what it did not link and why: `(linked, [{"path", "reason"}])`.

    Before SEL-052 a skip was silent: factory declared `corpus/inbox` and twice found an empty real directory where
    its sessions expected the link, because the repository tracks `corpus/inbox/.gitkeep`."""
    done, skipped = [], []
    for rel in rels:
        src, dst = Path(primary) / rel, Path(worktree) / rel
        if not src.exists():
            skipped.append({"path": rel, "reason": LINK_ABSENT})
            continue
        if dst.exists() or dst.is_symlink():
            tracked = bool(git(Path(worktree), "ls-files", "--", rel).stdout.strip())
            skipped.append({"path": rel, "reason": LINK_TRACKED if tracked else LINK_EXISTS})
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src)
        done.append(rel)
    return done, skipped


def _porcelain(repo: Path, *flags: str) -> list:
    """`git status --porcelain -z` as `[(XY, path)]`. `-z`, so a path is never quoted; a rename's or copy's second
    record (its source) is consumed, not listed."""
    recs = git(repo, "status", "--porcelain", "-z", *flags).stdout.split("\0")
    out, i = [], 0
    while i < len(recs):
        rec = recs[i]
        i += 1
        if len(rec) < 4:
            continue
        out.append((rec[:2], rec[3:]))
        if rec[0] in "RC":
            i += 1
    return out


def _ignored_as_directory(repo: Path, rel: str) -> bool:
    """Would `rel` be ignored were it a directory? git cannot be asked directly: `git check-ignore rel/` refuses a
    symlink ("beyond a symbolic link"), and without the slash a symlink is a file, which a `dir/` pattern never
    matches (gitignore(5): "If there is a separator at the end of the pattern then the pattern will only match
    directories"). So git answers it about a scratch work tree holding `rel` as an empty directory and the only
    `.gitignore` files that can bear on it, `rel`'s ancestors', with the repository's own git directory supplying
    `info/exclude` and `core.excludesFile`. `--no-index`: the scratch tree has no index of its own to agree with."""
    import shutil
    import tempfile
    repo = Path(repo)
    gitdir = git(repo, "rev-parse", "--path-format=absolute", "--git-dir").stdout.strip()
    scratch = Path(tempfile.mkdtemp(prefix="seldon-ignore-"))
    try:
        (scratch / rel).mkdir(parents=True)
        parts = Path(rel).parts
        for depth in range(len(parts)):
            src = repo.joinpath(*parts[:depth], ".gitignore")
            if src.is_file() and not src.is_symlink():
                shutil.copyfile(src, scratch.joinpath(*parts[:depth], ".gitignore"))
        r = subprocess.run(["git", f"--git-dir={gitdir}", f"--work-tree={scratch}", "check-ignore", "-q",
                            "--no-index", "--", rel.rstrip("/") + "/"],
                           cwd=scratch, capture_output=True, text=True,
                           env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        return r.returncode == 0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _clean_link(repo: Path, rel: str, primary: Path | None) -> bool:
    """SEL-017 Part A (AD-034-R13): an untracked symlink git would not report had it been the directory it points
    to. Clean when its own path is ignored once the trailing slash of a `dir/` pattern is disregarded, or when its
    target is inside the primary checkout at a path the primary ignores."""
    path = Path(repo) / rel
    if not path.is_symlink():
        return False
    if _ignored_as_directory(repo, rel):
        return True
    if primary is None:
        return False
    target = Path(os.path.realpath(path))
    try:
        trel = target.relative_to(Path(primary).resolve())
    except ValueError:
        return False
    return bool(trel.parts) and is_ignored(primary, trel.as_posix())


def session_links(repo: Path, exclude=()) -> list:
    """The untracked paths of `repo` that are a session's own links to gitignored data, which `dirty_paths` counts
    clean: each is a symlink `_clean_link` accepts. A collapsed untracked directory (`corpus/`, made by the session
    to hold its link) is listed by the link paths inside it, and only when every untracked path inside it is such a
    link. `exclude` (the dispatcher's configured `worktree_links`) is left out: those are recorded as `linked`."""
    return _untracked_split(repo, exclude)[0]


def _untracked_split(repo: Path, exclude=()) -> tuple:
    """`(links, clean_entries)`: the session links under `repo`'s untracked entries, and the default-porcelain
    untracked entries that consist of nothing else."""
    entries = [p for xy, p in _porcelain(repo) if xy == "??" and p not in set(exclude)]
    if not entries:
        return [], set()
    try:
        primary = primary_checkout(repo)
    except WorktreeError:
        primary = None
    every = [p for xy, p in _porcelain(repo, "--untracked-files=all") if xy == "??"]
    verdict = {p: _clean_link(repo, p.rstrip("/"), primary) for p in every
               if p not in set(exclude) and (Path(repo) / p.rstrip("/")).is_symlink()}
    links, clean = [], set()
    for entry in entries:
        inside = [p for p in every if p == entry or (entry.endswith("/") and p.startswith(entry))]
        if inside and all(verdict.get(p) for p in inside):
            clean.add(entry)
            links.extend(p.rstrip("/") for p in inside)
    return sorted(set(links)), clean


def dirty_paths(repo: Path, exclude=()) -> list:
    """`git status --porcelain` paths, minus `exclude` and minus a session's own links to gitignored data
    (`session_links`, SEL-017 Part A): a symlink at a path a `dir/` pattern ignores is clean exactly as the
    directory would be. A symlink at a tracked path is a type change, never untracked, so it still counts. Not
    stripped: see `tree_state`."""
    _, clean = _untracked_split(repo, exclude)
    return [p for _, p in _porcelain(repo) if p not in set(exclude) and p not in clean]


def ignored_paths(repo: Path, exclude=()) -> list:
    """Gitignored paths present in a worktree (`git status --ignored`), minus `exclude`.
    Removing a merged worktree discards these, so they are named before it is removed."""
    out = git(repo, "status", "--porcelain", "--ignored").stdout
    paths = [ln[3:] for ln in out.split("\n") if ln.startswith("!! ")]
    return [x for x in paths if x.rstrip("/") not in {e.rstrip("/") for e in exclude}]


def changed_files(repo: Path, a: str, b: str) -> list:
    # `--no-renames`: a rename lists both the old and the new path, so a write set never
    # loses the file the task moved away from.
    r = git(repo, "diff", "--name-only", "--no-renames", a, b)
    return sorted(p for p in r.stdout.splitlines() if p)


#: The heading git prints above a tab-indented list of the paths that stopped a merge, checkout or rebase
#: (`unpack-trees.c`'s messages): "Your local changes to the following files would be overwritten by merge:", "The
#: following untracked working tree files would be removed by checkout:", and their kin.
_FILES_HEADING_RE = re.compile(r"following (?:untracked working tree )?files? would be \w+ by \w+:\s*$")
#: The line a content merge prints for each conflicted path ("CONFLICT (content): Merge conflict in <path>").
_CONFLICT_IN_RE = re.compile(r"^CONFLICT \([^)]*\): Merge conflict in (.+?)\s*$")


def files_named(said: str) -> list:
    """The paths git's own message names (AD-034-R20, SEL-038), sorted and unique; `[]` when it names none.

    hazbrief HB-155's `ff_refused` Issue said "Files: none named" while the stderr it carried read "Your local changes
    to the following files would be overwritten by merge:" followed by `\\tstate/prior_art_queries.jsonl`. The round
    records these in a block's `files`, so the Issue names what git named.
    """
    out, listing = set(), False
    for line in (said or "").splitlines():
        if listing and line[:1] in ("\t", " ") and line.strip():
            out.add(line.strip())
            continue
        listing = bool(_FILES_HEADING_RE.search(line))
        m = _CONFLICT_IN_RE.match(line.strip())
        if m:
            out.add(m.group(1))
    return sorted(out)


#: SEL-319: the merge driver of `rebase`'s `keep_onto`. It is `true`, which leaves the version already in place.
KEEP_ONTO_DRIVER = "seldon-keep-onto"


@STEPS.timed()
def rebase(worktree: Path, onto: str, keep_onto: tuple = ()) -> dict:
    """Rebase the worktree's branch onto `onto`. `{ok, conflicts, stderr}`.

    A conflict is never resolved here (decision 3): the unmerged paths are read, the rebase is
    aborted so the branch is exactly as the session left it, and the caller reports the files.
    `merge=union` paths merge by git's own union driver during the rebase (decision 4).

    SEL-319 (AD-034-R78): a path in `keep_onto` that both sides changed keeps `onto`'s version, commit by commit, by a
    merge driver this one command is given; the caller holds what the branch had there. Every other path conflicts as
    before. An attribute the tree itself declares for such a path (`merge=union`) still wins.
    """
    if keep_onto:
        with tempfile.NamedTemporaryFile("w", prefix="seldon_attributes_", encoding="utf-8") as attributes:
            attributes.writelines(f'"/{path}" merge={KEEP_ONTO_DRIVER}\n' for path in keep_onto)
            attributes.flush()
            r = git(worktree, "-c", f"core.attributesFile={attributes.name}",
                    "-c", f"merge.{KEEP_ONTO_DRIVER}.driver=true", "rebase", "-q", onto)
    else:
        r = git(worktree, "rebase", "-q", onto)
    if r.returncode == 0:
        return {"ok": True, "conflicts": [], "stderr": ""}
    conflicts = sorted(p for p in git(worktree, "diff", "--name-only",
                                      "--diff-filter=U").stdout.splitlines() if p)
    git(worktree, "rebase", "--abort")
    return {"ok": False, "conflicts": conflicts, "stderr": (r.stderr or r.stdout).strip()}


def branch_merge_commits(worktree: Path, main: str) -> list:
    """SEL-143 (AD-037-R31): the merge commits `rebase` would drop from this branch, newest first.

    The range is the merge round's own: `git merge-base HEAD <main>`..HEAD, the commits the round replays onto main.
    A merge commit in it is dropped by the round's plain `git rebase` (git-rebase(1): "By default, a rebase will
    simply drop merge commits from the todo list"), and any conflict it resolved is met again commit by commit. A
    merge commit at or before the fork is main's own history and is not the branch's.

    Returns `[{sha, short, subject}]`. Raises RuntimeError when git cannot read the range (no common ancestor, an
    unknown `main`), so a caller never reads "no merges" from a failed read.
    """
    fork = git(worktree, "merge-base", "HEAD", main)
    if fork.returncode != 0 or not fork.stdout.strip():
        raise RuntimeError(f"git merge-base HEAD {main} failed in {worktree}: {(fork.stderr or '').strip()}")
    # An 8-character short sha, the length every seldon record quotes; git lengthens it only when it is ambiguous.
    r = git(worktree, "log", "--merges", "--abbrev=8", "--format=%H%x00%h%x00%s",
            f"{fork.stdout.strip()}..HEAD")
    if r.returncode != 0:
        raise RuntimeError(f"git log --merges failed in {worktree}: {(r.stderr or '').strip()}")
    out = []
    for line in r.stdout.splitlines():
        sha, short, subject = (line.split("\x00") + ["", ""])[:3]
        if sha:
            out.append({"sha": sha, "short": short, "subject": subject})
    return out


def union_files(repo: Path, paths: list) -> list:
    """The subset of `paths` git merges with the union driver (`merge=union` in
    `.gitattributes`). The attribute is the one source of truth for "append-only": the files
    git merges by union are exactly the files whose merge result must be checked."""
    if not paths:
        return []
    r = git(repo, "check-attr", "merge", "--", *paths)
    out = []
    for line in r.stdout.splitlines():
        path, _, value = line.rpartition(": merge: ")
        if value.strip() == "union":
            out.append(path)
    return out


def show(repo: Path, rev_: str, path: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{rev_}:{path}"], cwd=repo, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def put_back(repo: Path, before: dict) -> None:
    """Leave each path of `before` (`{path: its bytes, or None for no file}`) as it was before a commit that failed.

    SEL-318 (REVIEW-021 F-01, F-07, F-08): the bytes go back first and by hand, never by `git checkout`, which needs the
    index whose hold may be why the commit failed. Then what the commit staged is unstaged, tried once. A commit
    can also land and then raise (a hook printed bytes that are not UTF-8): what HEAD now holds is written instead, for
    the old bytes would be a change of their own."""
    for rel, data in before.items():
        path = Path(repo) / rel
        if data is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(data)
    git(repo, "reset", "-q", "--", *before)
    for rel, data in before.items():
        landed = show(repo, "HEAD", rel)
        if landed not in (None, data):
            (Path(repo) / rel).write_bytes(landed)


# Decision 4's post-merge check is a rule over a file's bytes, so it lives in the merge stage's rule module
# (SEL-195, AD-041-R2). This name is kept for its callers.
check_union_text = MR.check_union_text
