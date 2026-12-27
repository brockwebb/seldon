"""Releases of seldon: one immutable copy per commit, one `current` pointer, and `repin()` (SEL-114, AD-037 ADDENDUM 11).

**Why.** Every consumer process imported seldon from the checkout seldon's own dispatcher merges into. A process that
had loaded some modules before a merge and imported others after it ran a seldon that no commit is: on 2026-12-02
two factory supervisors died at their own merge, after a passed gate, on `cannot import name 'store_relpath'`; on
11-29 and 11-30 seldon's own pass read merged configuration with the code it started with and exited 1; on 12-01
every factory pass refused for 57 minutes after a merge changed how the opt-in record is read. squiddy SQ-167 counted
16 kit runs (14.55 h) thrown away the same way and fixed its kit pass alone (DN-066 R-348).

**The design (standard practice, named and not fetched):** immutable versioned releases, a `current` link switched
atomically, build then promote (the Capistrano/Debian-alternatives shape: build a release beside the others, move
one symbolic link with `rename(2)`, keep the one it replaced for a rollback). Internal prior art: squiddy SQ-069 and
DN-066 R-348 (a `git clone --shared` at one commit, first on PYTHONPATH, asserted before use, 1.3 s and 85 MB
measured), AD-037-R18 (a launch records the producer revision it read; its ADDENDUM 05 said the isolation was not
built) and AD-038-R3 (the MCP server's tools run in a fresh process).

* A release is `git clone --shared --no-checkout` of seldon's checkout, checked out detached at one commit, with
  `RELEASE.json` (`sha`, `built_at`, `source`), its bytecode compiled, its write permission removed, and only then
  renamed to `<home>/<sha>`. A half-built release never has its final name.
* `current` is a symbolic link to one release; `promote` moves it with `os.replace` and keeps the one it replaced as
  `previous`.
* `repin()` runs as the first act of the `seldon` console script: it reads `current` (or the release
  `SELDON_RELEASE` names) ONCE and `execve`s the same interpreter on that release, so the process and every child it
  gives the release to run one commit until they exit. Nothing else reads `current` to decide what code to run
  (`tests/test_sel114_release_pin.py` greps for it).
* Data that belongs to the checkout (the model lock, the decision register, the kit, the ontology log) is read from
  the checkout the release was built from (`source_checkout`), never from the release: a release is code.

Standard library only, and no import of any other seldon module: this runs before seldon's own imports decide which
tree they come from.
"""
from __future__ import annotations

import compileall
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

#: Where releases live. Not under any repository's tree (a release must never be inside a checkout a sweep or a
#: `git clean` reads), and per user, as the editable install it stands in front of is.
HOME_ENV = "SELDON_RELEASES_HOME"
DEFAULT_HOME = "~/.seldon/releases"
#: The release a process runs, by commit; `live` asks for the live checkout.
RELEASE_ENV = "SELDON_RELEASE"
LIVE = "live"
#: Set on a process repin() exec'd and on its children: it is not repinned again.
PINNED_ENV = "SELDON_RELEASE_PINNED"
#: Consumed by the exec'd process alone (popped): the release root its `seldon` must be imported from.
ASSERT_ENV = "SELDON_RELEASE_ASSERT"
#: Why a console-script process runs the live checkout, for the pass's `release_unpinned` record.
UNPINNED_ENV = "SELDON_RELEASE_UNPINNED"
#: The model lock is the checkout's (seldon/models.py reads it first).
MODELS_HOME_ENV = "SELDON_MODELS_HOME"
#: What a session's environment never inherits: a session's own `seldon` calls resolve to its launch release through
#: repin() (by `SELDON_RELEASE`), and a seldon worktree's tests import the worktree (AD-037-R14).
SESSION_STRIP = ("PYTHONPATH", PINNED_ENV, ASSERT_ENV, UNPINNED_ENV)

MANIFEST = "RELEASE.json"
CURRENT = "current"
PREVIOUS = "previous"
#: The console script's name; only a process started through it is repinned.
CONSOLE_SCRIPT = "seldon"
#: The exit code of an exec'd process that does not import its release (squiddy `_assert_imports_environment`).
EXIT_NOT_PINNED = 2

#: Event types (written by the pass, `seldon/commands/release.py`).
EVENT_RELEASE_BUILT = "release_built"
EVENT_RELEASE_PROMOTED = "release_promoted"
EVENT_RELEASE_HELD = "release_held"
EVENT_RELEASE_UNPINNED = "release_unpinned"
EVENT_RELEASE_ROLLED_BACK = "release_rolled_back"
#: SEL-127: the releases a promotion removed under the retention rule (`prune`).
EVENT_RELEASE_REMOVED = "release_removed"
#: SEL-161 (AD-037-R33): a consumer's own link moved (`by`: first, trial, command, config_unreadable).
EVENT_RELEASE_PINNED = "release_pinned"
#: SEL-273 (AD-037-R33): a promotion met a consumer's link that points at no release; it went on without it.
EVENT_RELEASE_LINK_BROKEN = "release_link_broken"
#: SEL-161 (AD-037-R34): a consumer's gate run on the candidate at a stated time, in a scratch checkout of its main.
EVENT_RELEASE_TRIAL = "release_trial"

#: SEL-161 (AD-037-R33): the directory under the releases home holding one link per pinned consumer repository, named
#: by the repository's resolved path (`consumer_key`). A repository with a link runs it; one without runs `current`.
CONSUMERS = "consumers"
#: The suffix of a consumer's link to the release it ran before its last move (its by-hand roll-back target).
PREVIOUS_SUFFIX = ".previous"

#: The paths whose change makes a new release: the package and what installs it. A commit touching only docs or a
#: ledger runs the same code, and promoting it would only churn the releases directory.
PACKAGE_PATHS = ("seldon", "pyproject.toml")


class ReleaseError(RuntimeError):
    """A release cannot be built, found or promoted. Raised, never swallowed: the caller records it."""


# ================================================================================================== where and what

def home(env=None) -> Path:
    env = os.environ if env is None else env
    return Path(os.path.expanduser(env.get(HOME_ENV) or DEFAULT_HOME))


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def _must(r: subprocess.CompletedProcess, what: str) -> str:
    if r.returncode != 0:
        raise ReleaseError(f"{what}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.stdout.strip()


def manifest(root) -> dict | None:
    """The release's `RELEASE.json`, or None for a tree that is not a release (a checkout, a worktree)."""
    path = Path(root) / MANIFEST
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def package_root() -> Path:
    """The directory holding the `seldon` package this module was imported from: a release root or a checkout."""
    return Path(__file__).resolve().parent.parent


def running(root=None) -> dict | None:
    """`{sha, root, source}` when the code running is a release, else None (the live checkout or a worktree).

    Read from the package's own location, never from `current`: this is the release this process started with."""
    root = Path(root) if root is not None else package_root()
    m = manifest(root)
    if m is None:
        return None
    return {"sha": m["sha"], "root": str(root), "source": m["source"]}


def source_checkout(root=None) -> Path:
    """The checkout whose DATA this code reads (Part A step 5): the release's recorded source, or the tree itself."""
    root = Path(root) if root is not None else package_root()
    m = manifest(root)
    return Path(m["source"]) if m else root


# ======================================================================================================= the build

def build(checkout, sha: str, home_dir) -> Path:
    """The release of `checkout` at `sha` under `home_dir`, built if absent. An existing release is returned as it is.

    Built under a temporary name in `home_dir` and renamed last, so a reader never sees half a release: a clone that
    fails, a checkout that fails or a compile that fails leaves only a temporary directory, removed here."""
    checkout, home_dir = Path(checkout).resolve(), Path(home_dir)
    full = _must(_git(checkout, "rev-parse", "--verify", f"{sha}^{{commit}}"), f"{sha} is not a commit in {checkout}")
    final = home_dir / full
    if (final / MANIFEST).is_file():
        return final
    if final.exists():
        raise ReleaseError(f"{final} exists without {MANIFEST}: not a release this module built; remove it by hand")
    if checkout == home_dir.resolve() or home_dir.resolve().is_relative_to(checkout):
        raise ReleaseError(f"releases home {home_dir} is inside the checkout {checkout}; a release is never built "
                           f"inside a repository's tree")
    home_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".building-{full[:12]}-", dir=home_dir))
    try:
        # Cloned INTO the temporary directory, so the final rename stays within `home_dir`: renaming a read-only
        # directory to another parent needs write permission on the directory itself on some systems.
        _must(subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(checkout), str(tmp)],
                             capture_output=True, text=True), f"clone of {checkout}")
        work = tmp
        _must(_git(work, "-c", "advice.detachedHead=false", "checkout", "-q", "--detach", full),
              f"checkout of {full}")
        (work / MANIFEST).write_text(json.dumps({"sha": full, "built_at": _now(), "source": str(checkout)},
                                                indent=1) + "\n", encoding="utf-8")
        # Compiled now, because a read-only tree cannot cache its bytecode, and every process would recompile.
        pkg = work / "seldon"
        if pkg.is_dir() and not compileall.compile_dir(str(pkg), quiet=1):
            raise ReleaseError(f"{full}: the package does not compile")
        _read_only(work)
        try:
            os.rename(work, final)
        except OSError as exc:
            # SEL-127 (REVIEW-011 F-03): a concurrent build of the same commit (a pass and `seldon release build`)
            # renamed its copy first, and rename(2) onto a non-empty directory fails. That release is this one; any
            # other refusal is a build failure, which the pass records as a held candidate.
            if not (final / MANIFEST).is_file():
                raise ReleaseError(f"{full}: renaming the built tree to {final} failed: {exc}") from exc
    finally:
        if tmp.exists():
            _writable(tmp)
            shutil.rmtree(tmp)
    return final


def _read_only(root: Path) -> None:
    for d, dirs, files in os.walk(root, topdown=False):
        for name in files:
            p = os.path.join(d, name)
            if not os.path.islink(p):
                os.chmod(p, stat.S_IMODE(os.stat(p).st_mode) & ~0o222)
        os.chmod(d, stat.S_IMODE(os.stat(d).st_mode) & ~0o222)


def _writable(root: Path) -> None:
    for d, dirs, files in os.walk(root):
        os.chmod(d, stat.S_IMODE(os.stat(d).st_mode) | stat.S_IWUSR)
        for name in files:
            p = os.path.join(d, name)
            if not os.path.islink(p):
                os.chmod(p, stat.S_IMODE(os.stat(p).st_mode) | stat.S_IWUSR)


# =================================================================================================== the pointers

def _link(home_dir: Path, name: str) -> Path | None:
    path = Path(home_dir) / name
    if not path.is_symlink():
        return None
    target = path.resolve()
    if not (target / MANIFEST).is_file():
        raise ReleaseError(f"{path} points at {target}, which is not a release")
    return target


def current(home_dir) -> Path | None:
    """The real path `current` points at, or None when no release has been promoted."""
    return _link(Path(home_dir), CURRENT)


def previous(home_dir) -> Path | None:
    return _link(Path(home_dir), PREVIOUS)


def _point(home_dir: Path, name: str, target: Path) -> None:
    """`name` -> `target`, by a link made under a temporary name and `os.replace`d onto it (rename(2) is atomic).
    The link is relative to the directory that holds it, so a releases home can be moved whole."""
    tmp = home_dir / f".{name}.{os.getpid()}"
    if tmp.is_symlink() or tmp.exists():
        tmp.unlink()
    os.symlink(os.path.relpath(Path(target).resolve(), Path(home_dir).resolve()), tmp)
    os.replace(tmp, home_dir / name)


def promote(home_dir, sha: str) -> dict:
    """Point `current` at the built release `sha`, keeping the one it replaced as `previous`. `{from, to}`."""
    home_dir = Path(home_dir)
    target = home_dir / sha
    if not (target / MANIFEST).is_file():
        raise ReleaseError(f"no release {sha} under {home_dir}; build it first")
    was = current(home_dir)
    if was is not None and was.name == target.name:
        return {"from": was.name, "to": target.name}
    if was is not None:
        _point(home_dir, PREVIOUS, was)
    _point(home_dir, CURRENT, target)
    return {"from": was.name if was is not None else None, "to": target.name}


def rollback(home_dir) -> dict:
    """Point `current` back at `previous` (and `previous` at what `current` was). `{from, to}`."""
    home_dir = Path(home_dir)
    was, back = current(home_dir), previous(home_dir)
    if back is None:
        raise ReleaseError(f"no previous release under {home_dir} to roll back to")
    if was is not None:
        _point(home_dir, PREVIOUS, was)
    _point(home_dir, CURRENT, back)
    return {"from": was.name if was is not None else None, "to": back.name}


# ======================================================================================= one link per consumer (R33)

def consumer_key(repo) -> str:
    """The name of `repo`'s link under `<home>/consumers/`: its resolved path with `/` as `%` (`%Users%me%GitHub%x`).
    A path, not a registered name, because `repin()` runs before any configuration can be read and knows only where
    the process started."""
    return str(Path(repo).resolve()).strip(os.sep).replace(os.sep, "%")


def _consumers(home_dir) -> Path:
    return Path(home_dir) / CONSUMERS


def consumer_release(home_dir, repo) -> Path | None:
    """The release `repo` is pinned to, or None when it has no link (it runs `current`: seldon itself, or a consumer
    left on promotion at merge). Raises when the link points at no release (`readable_consumer_release` does not)."""
    return _link(_consumers(home_dir), consumer_key(repo))


def readable_consumer_release(home_dir, repo) -> Path | None:
    """SEL-273 (REVIEW-016 F-11): `consumer_release`, with a link to a deleted release read as no link. Such a consumer
    runs `current` (`resolve`), and a command that moves its link replaces the broken one: read strictly, neither
    `pin_consumer` nor `rollback_consumer` could repair it."""
    try:
        return consumer_release(home_dir, repo)
    except ReleaseError:
        return None


def consumer_previous(home_dir, repo) -> Path | None:
    return _link(_consumers(home_dir), consumer_key(repo) + PREVIOUS_SUFFIX)


def pin_consumer(home_dir, repo, sha: str) -> dict:
    """Point `repo`'s link at the built release `sha`, keeping the one it replaced as its previous. `{from, to}`. A
    link to a release that is gone is replaced and not kept (`from` None)."""
    home_dir = Path(home_dir)
    target = home_dir / sha
    if not (target / MANIFEST).is_file():
        raise ReleaseError(f"no release {sha} under {home_dir}; build it first")
    where = _consumers(home_dir)
    where.mkdir(parents=True, exist_ok=True)
    key = consumer_key(repo)
    was = readable_consumer_release(home_dir, repo)
    if was is not None and was.name == target.name:
        return {"from": was.name, "to": target.name}
    if was is not None:
        _point(where, key + PREVIOUS_SUFFIX, was)
    _point(where, key, target)
    return {"from": was.name if was is not None else None, "to": target.name}


def rollback_consumer(home_dir, repo) -> dict:
    """Point `repo`'s link back at its previous release (and its previous at what it ran). `{from, to}`."""
    was, back = readable_consumer_release(home_dir, repo), consumer_previous(home_dir, repo)
    if back is None:
        raise ReleaseError(f"{repo} has no previous release under {_consumers(home_dir)} to roll back to")
    where, key = _consumers(home_dir), consumer_key(repo)
    if was is not None:
        _point(where, key + PREVIOUS_SUFFIX, was)
    _point(where, key, back)
    return {"from": was.name if was is not None else None, "to": back.name}


def pinned_releases(home_dir) -> set:
    """Every release a consumer's link or its previous names: none of them is ever pruned. A link to something that
    is not a release raises, as `current` does: a release some process may run is never removed on a guess."""
    where = _consumers(home_dir)
    out = set()
    for entry in where.iterdir() if where.is_dir() else []:
        if entry.name.startswith(".") or not entry.is_symlink():
            continue
        out.add(_link(where, entry.name).name)
    return out


def _consumer_for(home_dir, cwd) -> tuple:
    """`(directory, release root)` of the nearest directory at or above `cwd` that has a consumer link, else
    `(None, None)`. Nearest first, so a consumer's worktree under `<repo>/.claude/worktrees/` runs the repo's link."""
    if cwd is None:
        return None, None
    try:
        here = Path(cwd).resolve()
    except OSError:
        return None, None
    for d in (here, *here.parents):
        root = _link(_consumers(home_dir), consumer_key(d)) if (_consumers(home_dir) / consumer_key(d)).is_symlink() \
            else None
        if root is not None:
            return d, root
    return None, None


# ===================================================================================================== retention

def releases(home_dir) -> list:
    """Every release under `home_dir`, newest build first: `[{sha, root, built_at}]`. A link (`current`, `previous`),
    a hidden entry (a build in progress, `.building-*`, or a link being made) and a directory without `RELEASE.json`
    are not releases and are never listed."""
    home_dir = Path(home_dir)
    out = []
    for entry in home_dir.iterdir() if home_dir.is_dir() else []:
        if entry.name.startswith(".") or entry.is_symlink() or not entry.is_dir():
            continue
        m = manifest(entry)
        if m is None:
            continue
        out.append({"sha": entry.name, "root": entry, "built_at": str(m.get("built_at") or "")})
    return sorted(out, key=lambda r: (r["built_at"], r["sha"]), reverse=True)


def prune(home_dir, keep, protect) -> dict:
    """SEL-127 (REVIEW-011 F-06, AD-037-R27 as amended): remove every release but `current`, `previous`, the shas in
    `protect` (those a live lease names) and the newest `keep` by build time; Capistrano's `keep_releases` rule with
    the pointers and the leases added. `{removed, kept, failed}`: a release that cannot be removed is named in
    `failed` with its error and the rest go on (nothing a process runs is in it: it is none of the kept)."""
    if isinstance(keep, bool) or not isinstance(keep, int) or keep < 1:
        raise ReleaseError(f"the number of releases to keep is {keep!r}; it must be an integer of at least 1")
    home_dir = Path(home_dir)
    pinned = {p.name for p in (current(home_dir), previous(home_dir)) if p is not None} | pinned_releases(home_dir)
    every = releases(home_dir)
    kept = {r["sha"] for r in every[:keep]} | pinned | set(protect or ())
    removed, failed = [], []
    for r in every:
        if r["sha"] in kept:
            continue
        try:
            _writable(r["root"])
            shutil.rmtree(r["root"])
        except OSError as exc:
            failed.append({"sha": r["sha"], "error": f"{type(exc).__name__}: {exc}"[:300]})
            continue
        removed.append(r["sha"])
    return {"removed": removed, "kept": sorted(kept & {r["sha"] for r in every}), "failed": failed}


def resolve_commit(checkout, rev: str) -> str:
    """The full commit `rev` names in `checkout`; raises when it names none."""
    return _must(_git(Path(checkout), "rev-parse", "--verify", f"{rev}^{{commit}}"), f"{rev} is not a commit in "
                                                                                     f"{checkout}")


def newest_package_commit(checkout, branch: str) -> str | None:
    """The newest commit on `branch` that touches the package or what installs it (`PACKAGE_PATHS`)."""
    out = _must(_git(Path(checkout), "log", "-1", "--format=%H", branch, "--", *PACKAGE_PATHS),
                f"git log {branch} in {checkout}")
    return out or None


# ============================================================================================= what a process runs

def resolve(env, home_dir, cwd=None) -> dict:
    """The release a starting process runs: `{root, sha, why, note, consumer}`. `root` None means the live checkout,
    `why` says why. `SELDON_RELEASE` naming a release that exists wins; then the link of the nearest consumer
    repository at or above `cwd` (SEL-161, AD-037-R33; `consumer` names it); otherwise `current`.

    SEL-273: a consumer link that points at no release falls through to `current` with a `note` naming the link. It
    raised, and `repin()` then ran the consumer on the live, unpromoted checkout while `current` was good."""
    named = env.get(RELEASE_ENV)
    if named == LIVE:
        return {"root": None, "sha": None, "why": f"{RELEASE_ENV}={LIVE}", "note": None, "consumer": None}
    note = None
    if named:
        root = Path(home_dir) / named
        if (root / MANIFEST).is_file():
            return {"root": root, "sha": named, "why": None, "note": None, "consumer": None}
        note = f"{RELEASE_ENV}={named} names no release under {home_dir}"
    try:
        repo, root = _consumer_for(home_dir, cwd)
    except ReleaseError as exc:
        repo, root = None, None
        note = "; ".join(n for n in (note, f"the consumer link {exc}") if n)
    if root is not None:
        return {"root": root, "sha": root.name, "why": None, "note": note, "consumer": str(repo)}
    root = current(home_dir)
    if root is None:
        why = f"no release promoted under {home_dir}"
        return {"root": None, "sha": None, "why": f"{note}; {why}" if note else why, "note": None, "consumer": None}
    return {"root": root, "sha": root.name, "why": None, "note": note, "consumer": None}


def child_env(root, sha: str, env) -> dict:
    """The environment that runs release `root` (`sha`): PYTHONPATH led by the root, the release named and pinned,
    and the checkout's model lock exported (it is the checkout's data, not the release's)."""
    rest = [p for p in (env.get("PYTHONPATH") or "").split(os.pathsep) if p and p != str(root)]
    out = {**env, "PYTHONPATH": os.pathsep.join([str(root), *rest]), RELEASE_ENV: sha, PINNED_ENV: "1"}
    if MODELS_HOME_ENV not in env:
        out[MODELS_HOME_ENV] = str(source_checkout(root) / "models")
    return out


def hook_argv(python: str) -> list:
    """The argv prefix of a hook line a pass writes: its own release named on the line when it runs one, so the
    hook runs that release and not whatever the live checkout holds when the session stops."""
    r = running()
    prefix = ["env", f"PYTHONPATH={r['root']}"] if r else []
    return [*prefix, python, "-P", "-m", "seldon"]


def launch_release(cwd=None, env=None) -> dict:
    """SEL-236 (AD-037-R37): the seldon a session launched now by this process would run, `{sha, root, source, live}`.

    The session inherits this process's release by name (`session_env`); a process that runs none (unpinned) hands
    none, and the session's own `seldon` resolves as any starting process does: the nearest consumer's link at or above
    `cwd`, else `current` (R26, R33). With no release at all it runs the live checkout, whose commit is its HEAD
    (`live` True). `source` is the seldon checkout the commit is read in."""
    r = running()
    if r:
        return {"sha": r["sha"], "root": r["root"], "source": r["source"], "live": False}
    env = dict(os.environ if env is None else env)
    env.pop(RELEASE_ENV, None)
    try:
        picked = resolve(env, home(env), cwd)
    except ReleaseError:
        # The same fall-back repin() takes for a broken `current`: the session would run the live checkout.
        picked = {"root": None}
    if picked["root"] is not None:
        m = manifest(picked["root"])
        return {"sha": picked["sha"], "root": str(picked["root"]), "source": m["source"], "live": False}
    root = package_root()
    sha = _must(_git(root, "rev-parse", "HEAD"), f"the live checkout {root} has no readable HEAD")
    return {"sha": sha, "root": str(root), "source": str(root), "live": True}


def lacking(checkout, needed: str, sha: str, *, live: bool = False) -> str | None:
    """The commit the release `sha` lacks of what `needed` asks for, read in `checkout`; None when it lacks nothing.

    SEL-333 (AD-037-R37 as amended): a release is named by the newest commit that touches the package, so `needed` is
    named by the same rule before the two are compared: the release holds `needed` when it contains the newest package
    commit `needed` reaches, which is the package as it stood there. A merge records its branch's tip, usually a later
    commit that touches no package path, and comparing that tip itself refused the release built from the merge.
    `newest_package_commit` and not `git rev-list <sha>..<needed> -- <paths>`: when `needed` is a merge commit that
    brought the package in unchanged and the release is later than the parent it came from, the range form lists the
    merge itself and would refuse the release.

    Plain ancestry of `needed` itself where no package rule named the commit: a live checkout read at its HEAD
    (`live`), and a `needed` with no package commit behind it. Raises `ReleaseError` when `needed` names no commit."""
    full = resolve_commit(checkout, needed)
    if not live:
        full = newest_package_commit(checkout, full) or full
    r = _git(Path(checkout), "merge-base", "--is-ancestor", full, sha)
    if r.returncode in (0, 1):
        return None if r.returncode == 0 else full
    raise ReleaseError(f"git merge-base --is-ancestor {full[:12]} {sha[:12]} in {checkout}: "
                       f"{(r.stderr or r.stdout).strip()[-300:]}")


def holds(checkout, needed: str, sha: str, *, live: bool = False) -> bool:
    """SEL-236 (AD-037-R37): True when the release `sha` holds the package as it stood at commit `needed`
    (`lacking`, whose arguments and errors these are)."""
    return lacking(checkout, needed, sha, live=live) is None


def current_holding(checkout, needed: str, running_sha: str) -> str | None:
    """SEL-236's remedy hint, read here because SEL-114's rule keeps every read of `current` in this module (a process
    moves to a new release only by ending; `tests/test_sel114_release_pin.py`): the name of the release `current`
    points at when it is not `running_sha` and holds commit `needed` (`holds`), else None. A read for a message only:
    nothing moves. Moved from `commands/dispatch._current_hint` by SEL-237, whose scoped gate found the read outside
    this module. Raises `ReleaseError` as `holds` does."""
    cur = current(home())
    if cur is None or cur.name == running_sha or not holds(checkout, needed, cur.name):
        return None
    return cur.name


def session_env(env) -> dict:
    """What a dispatched session inherits: never PYTHONPATH or the pin markers; `SELDON_RELEASE` is the pass's own
    release when it runs one, and absent otherwise (an inherited name from elsewhere is not this launch's)."""
    out = {k: v for k, v in env.items() if k not in SESSION_STRIP and k != RELEASE_ENV}
    r = running()
    if r:
        out[RELEASE_ENV] = r["sha"]
    return out


def _cwd() -> Path | None:
    """The working directory, or None when it was removed under the process (it then runs `current`)."""
    try:
        return Path.cwd()
    except OSError:
        return None


def _started_as_console_script() -> bool:
    """True only for the `seldon` console script: `python -m seldon` has a `__main__` with a spec, and so does
    pytest's or any other module run; an installed script's `__main__` has none."""
    main = sys.modules.get("__main__")
    return getattr(main, "__spec__", None) is None and Path(sys.argv[0]).name == CONSOLE_SCRIPT


def _assert_imports_release(root: str) -> None:
    import seldon
    where = Path(seldon.__file__).resolve()
    want = Path(root).resolve()
    if want not in where.parents:
        sys.stderr.write(f"release: this process was started to run the release at {want}, but `import seldon` "
                         f"resolves to {where}; refusing to run a seldon that is not the release (SEL-114)\n")
        raise SystemExit(EXIT_NOT_PINNED)


def repin() -> None:
    """The first act of the `seldon` console script (`seldon.cli.LazyGroup.main` with no arguments given).

    * The process repin() exec'd asserts it imports its release, then runs.
    * Only the console script is repinned: `python -m seldon` runs the code on its own path (AD-037-R14), and a call
      of `main` with arguments (click's runner) never reaches here.
    * A process already pinned is not touched.
    * Otherwise the release `SELDON_RELEASE` names, or `current`, is exec'd with the same arguments; with none, the
      live checkout runs and says so on stderr, and a pass records it (`release_unpinned`).
    """
    expected = os.environ.pop(ASSERT_ENV, None)
    if expected is not None:
        _assert_imports_release(expected)
        return
    if not _started_as_console_script() or os.environ.get(PINNED_ENV):
        return
    try:
        # SEL-161 (AD-037-R33): where the process starts says which repository's link it runs; a dispatcher's job
        # starts in its repository (`scripts/jobs/seldon_dispatch.sh`: `cd "$REPO" && seldon dispatch once`).
        picked = resolve(os.environ, home(), _cwd())
    except ReleaseError as exc:
        # A broken `current` (a link to something that is not a release) must not stop every dispatcher: a process
        # that runs nothing is worse than one that runs the live checkout and says so (filing `a16f4a24`).
        picked = {"root": None, "sha": None, "why": f"current is unreadable: {exc}", "note": None, "consumer": None}
    if picked["note"]:
        whose = f"{picked['consumer']}'s pinned release" if picked.get("consumer") else "current"
        sys.stderr.write(f"release: {picked['note']}; running {whose} {picked['sha']}\n")
    if picked["root"] is None:
        sys.stderr.write(f"release: unpinned ({picked['why']})\n")
        os.environ[UNPINNED_ENV] = picked["why"]
        return
    env = child_env(picked["root"], picked["sha"], dict(os.environ))
    env[ASSERT_ENV] = str(picked["root"])
    sys.stdout.flush()
    sys.stderr.flush()
    os.execve(sys.executable, [sys.executable, "-P", "-m", "seldon", *sys.argv[1:]], env)
