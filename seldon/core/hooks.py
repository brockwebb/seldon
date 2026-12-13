"""The commit point of AD-036-R4 as a git hook (HOOK-001; AD-036 ADDENDUM 02).

    seldon hooks install       # per repository: core.hooksPath -> the tracked .githooks/
    seldon hooks status        # is it installed here, and what did it replace
    seldon hooks pre-commit    # what .githooks/pre-commit runs; never typed by hand
    seldon hooks commit-msg F  # what .githooks/commit-msg runs: the prior-art half (DESK-001)

**Why this exists.** AD-036-R4 says `seldon verify` (pre-commit) refuses a design note without
receipts. PA-001 found that no pre-commit hook ran in any repository: `core.hooksPath` named a
`~/Documents/GitHub/...` path that the June 2026 move to `~/GitHub` left dead, and arnold's
ADR-012 hooks, copied into `.git/hooks`, were lost with it. So the "commit gate" was a prose rule
an agent might follow, which is the failure AD-036 exists to end (its section 2: instructions
decay inside an agent's session; enforcement is refusal, not reminder).

**Installed by path, never copied.** The hook lives in a TRACKED `.githooks/` directory and
`core.hooksPath` is set to that relative path in the checkout's own `config.worktree` (never `--global`,
never `--system`). Git resolves a relative hooks path against the top of the working tree, so a
pointed worktree runs the hook its own checkout carries, and a moved clone keeps a working hook.
SEL-052: the relative value lives in `config.worktree`, not the shared config, because the Claude Code CLI
rewrites a relative SHARED value to an absolute one on every `claude --worktree`; the shared config holds that
absolute value itself (the main worktree's `.githooks`), so the CLI finds nothing to change.
The interpreter is recorded in the same local config (`seldon.python`), because a hook run by a
launchd-started session may not have seldon on PATH; it is machine state, so it never enters a
tracked file.

**The staged bytes decide.** The hook judges the index, not the working tree: the staged copy of
each governed file, the staged `seldon.yaml`, the staged governed ledger (where verdicts live;
in a project with no governed graph, the staged `gate.verdict_ledger_without_governed` file)
and the staged decision register. One thing is read from disk on purpose: when the staged
`prior_art:` block is a `ref` to another repository's seldon.yaml (AD-036 ADDENDUM 03), the
defining file is read where it lies, because it belongs to a repository whose index this commit
cannot stage. The project's own baseline and verdicts are still read from this index. An unstaged edit can neither pass nor fail a commit. This is
the property the pre-commit framework (pre-commit.com) buys by stashing unstaged changes; here
the blobs are read from the index directly, so the working tree is never touched.

**What it checks.** The Tier A checks whose subject is a staged governed file and which the
index alone can decide:
- `Prior art` (AD-036-R4): each staged gated design note outside the baseline has a passing
  verdict for its staged bytes in the staged governed ledger.
- `Decision register` (AD-033-R2, AD-036 section 6.1): no `ruling_label_unparsed` label in a
  staged note added after the register's baseline; every label it carries has a record in the
  staged register; and, when register files are staged, the staged register's chain verifies.
- `Pass ledger` (squiddy DN-052 R-237, SQ-096): when seldon.yaml declares `pass_ledger:` and the
  commit stages it, the staged ledger is main's lines followed by lines chained onto main's last
  (`seldon.core.pass_ledger`; the rule is the project's own check).
The graph-wide Tier A checks (file hashes, ontology, references, binding constraints,
unregistered files, governed-doc ingest) are not properties of one staged file, need Neo4j or
another repository's pipeline, and stay with `seldon verify --strict`.

**Drafts (DESK-001, AD-036 ADDENDUM 05).** A design note without a passing verdict may be
committed when the commit says so: its subject carries the `draft:` marker. Pre-commit cannot see
the message, so where the tracked `.githooks/commit-msg` is present the prior-art check moves to
that hook, which reads the message and the same index. A checkout without it keeps the check in
pre-commit and refuses as before (fail closed). A draft is held at registration and dispatch
instead (`seldon cc register` reports it; the dispatcher refuses the task as
`governing_unverified`). The reason: a refused commit left the note untracked, the tree dirty and
the whole queue refused on c7 for hours (2026-09-22, 2026-10-12, 2026-10-14).

**The one way past** is `git commit --no-verify`. `bypassed()` finds what it let through: a
non-merge commit, at or after the one that added `.githooks/pre-commit`, that carried gated
design-note bytes with no passing verdict in the ledger. `seldon verify` reports each as
`hook_bypassed`.

**The installer commits what it writes (DESK-004R, AD-038-R15).** `install` writes the tracked hook
files and, by default, commits them alone, path-limited, through the hooks it has just pointed git
at. An installer that left `.githooks/commit-msg` untracked kept squiddy's dispatcher refusing every
candidate on c7 from 2026-10-21 21:17 until a person committed it, and `seldon_commit_governed`
refuses `.githooks/` paths, so no other tool could. `ensure_installed` runs before the dispatcher
takes its lease and must not commit there; what it writes, the lease holder's reconciler commits
(`seldon.core.reconcile`, class `hooks`).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import yaml

from seldon.core import workspace_port as WP

#: The tracked hooks directory, relative to the top of the working tree.
HOOKS_DIR = ".githooks"
#: The hook this module installs.
PRE_COMMIT = "pre-commit"
#: The second hook (DESK-001): the prior-art check, where the commit message is readable.
COMMIT_MSG = "commit-msg"
#: The third hook (squiddy SQ-096): the pass-ledger check where a rebase or cherry-pick commits. Their sequencer
#: commits a resolved conflict without running pre-commit or commit-msg; it does run prepare-commit-msg, whose non-zero
#: exit aborts the commit (githooks(5); measured on git 2.50.1, 2026-10-28: `rebase --continue` ran pre-rebase,
#: prepare-commit-msg, post-commit and post-rewrite, and no pre-commit).
PREPARE_COMMIT_MSG = "prepare-commit-msg"
#: The subject-line token that declares a draft (AD-036 ADDENDUM 05). A protocol token, like a
#: conventional-commits type, not a tunable: the hook, the commit tool, registration and the
#: bypass audit must all read the same one.
DRAFT_MARKER = "draft:"
_DRAFT_RE = re.compile(r"(?:^|\s)draft:(?=\s|$)")
#: Local git config key holding the interpreter the hook runs seldon with.
PYTHON_KEY = "seldon.python"
#: The bypass finding's name in `seldon verify`.
BYPASSED = "hook_bypassed"
#: A register record's top-level id line, as `seldon decision` writes it.
_ID_LINE = re.compile(rb"^id: ['\"]?([^'\"\n]+?)['\"]?\s*$", re.M)

#: What `.githooks/pre-commit` contains. Tracked in every repository; `install` writes it when it
#: is absent and refuses to overwrite a different one.
HOOK_SCRIPT = """#!/bin/sh
# Seldon's commit gate (AD-036-R4; HOOK-001, AD-036 ADDENDUM 02). Tracked and run in place:
# `seldon hooks install` points core.hooksPath at this directory; nothing is copied into .git/.
# It judges the STAGED governed files only. `git commit --no-verify` is the one way past it, and
# `seldon verify` reports a design note committed that way as hook_bypassed.
py="$(git config --get seldon.python)"
if [ -n "$py" ] && [ -x "$py" ]; then
  exec "$py" -m seldon hooks pre-commit
fi
if command -v seldon >/dev/null 2>&1; then
  exec seldon hooks pre-commit
fi
echo "seldon commit gate: no interpreter: git config seldon.python is unset or not executable" >&2
echo "and seldon is not on PATH. Run \\`seldon hooks install\\` in this repository." >&2
exit 1
"""


#: What `.githooks/commit-msg` contains (DESK-001). Same interpreter rule as the pre-commit hook.
COMMIT_MSG_SCRIPT = """#!/bin/sh
# Seldon's commit gate, prior-art half (AD-036-R4 as amended by ADDENDUM 05; DESK-001). A design
# note without a passing prior-art verdict commits only when the subject carries `draft:`; tasks
# governed by a draft are held at registration and dispatch. `git commit --no-verify` bypasses it.
py="$(git config --get seldon.python)"
if [ -n "$py" ] && [ -x "$py" ]; then
  exec "$py" -m seldon hooks commit-msg "$1"
fi
if command -v seldon >/dev/null 2>&1; then
  exec seldon hooks commit-msg "$1"
fi
echo "seldon commit gate: no interpreter: git config seldon.python is unset or not executable" >&2
echo "and seldon is not on PATH. Run \\`seldon hooks install\\` in this repository." >&2
exit 1
"""


#: What `.githooks/prepare-commit-msg` contains (squiddy SQ-096). Same interpreter rule as the others.
PREPARE_COMMIT_MSG_SCRIPT = """#!/bin/sh
# Seldon's commit gate where a rebase or cherry-pick commits (squiddy DN-052 R-237, SQ-096): git's
# sequencer runs no pre-commit hook, so a conflict resolved during `git rebase --continue` is judged
# here. It runs the checks of the staged bytes that a sequenced commit can break (the pass ledger).
py="$(git config --get seldon.python)"
if [ -n "$py" ] && [ -x "$py" ]; then
  exec "$py" -m seldon hooks prepare-commit-msg "$@"
fi
if command -v seldon >/dev/null 2>&1; then
  exec seldon hooks prepare-commit-msg "$@"
fi
echo "seldon commit gate: no interpreter: git config seldon.python is unset or not executable" >&2
echo "and seldon is not on PATH. Run \\`seldon hooks install\\` in this repository." >&2
exit 1
"""


#: The commit `install` makes of the hook files it wrote or found uncommitted (DESK-004R, AD-038-R15).
HOOKS_COMMIT_MESSAGE = ("chore: commit seldon's tracked hooks (DESK-004R, AD-038-R15)\n\n"
                        "Written by `seldon hooks install`: {paths}.\n")


def seldon_hook_scripts() -> dict:
    """{path relative to the top: seldon's exact text} for each tracked hook file seldon writes. What
    qualifies a dirty `.githooks/` file as seldon's own, for `install` and the reconciler alike."""
    return {f"{HOOKS_DIR}/{PRE_COMMIT}": HOOK_SCRIPT, f"{HOOKS_DIR}/{COMMIT_MSG}": COMMIT_MSG_SCRIPT,
            f"{HOOKS_DIR}/{PREPARE_COMMIT_MSG}": PREPARE_COMMIT_MSG_SCRIPT}


def is_draft(message: str) -> bool:
    """True when the commit message's subject line carries the draft marker."""
    subject = (message or "").lstrip("\n").split("\n", 1)[0]
    return bool(_DRAFT_RE.search(subject))


class HookError(RuntimeError):
    """A git or configuration problem the hook cannot judge around. Fatal; it refuses."""


def _git(repo: Path, *args: str, check: bool = True, input_bytes: bytes | None = None,
         text: bool = True) -> subprocess.CompletedProcess:
    """Run git in `repo`. The environment is inherited on purpose: inside a hook git sets
    GIT_INDEX_FILE (a `git commit -a` or `git commit <path>` stages into a temporary index), and
    the hook must read THAT index."""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=input_bytes,
                       text=text if input_bytes is None else False)
    if check and r.returncode != 0:
        err = r.stderr if isinstance(r.stderr, str) else r.stderr.decode("utf-8", "replace")
        raise HookError(f"git {' '.join(args)} failed in {repo}: {err.strip()}")
    return r


def toplevel(path: Path) -> Path:
    """The top of the working tree containing `path`."""
    # SEL-192: inside a pass the answer is asked once per path (`workspace_port`); outside one, every time.
    return Path(WP.remembered(path, WP.TOPLEVEL, lambda: _git(Path(path), *WP.TOPLEVEL)).stdout.strip())


# ---------------------------------------------------------------------------------- install

@dataclass
class InstallResult:
    repo: str
    old_hooks_path: Optional[str]
    hooks_path: str
    python: str
    wrote_hook: bool
    changed: bool
    #: The hook files `install` committed, and the commit (DESK-004R); empty when none was uncommitted.
    committed: tuple = ()
    commit: Optional[str] = None


def hook_file(repo: Path) -> Path:
    return Path(repo) / HOOKS_DIR / PRE_COMMIT


def commit_msg_file(repo: Path) -> Path:
    return Path(repo) / HOOKS_DIR / COMMIT_MSG


def prepare_commit_msg_file(repo: Path) -> Path:
    return Path(repo) / HOOKS_DIR / PREPARE_COMMIT_MSG


def _write_hook(path: Path, script: str) -> bool:
    """Write a tracked hook file when absent; refuse a different one. True when written."""
    wrote = False
    if path.exists():
        if path.read_text(encoding="utf-8") != script:
            raise HookError(f"{path} exists and is not seldon's hook; merge it by hand (seldon's "
                            f"text is in seldon.core.hooks) and re-run")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(script, encoding="utf-8")
        wrote = True
    if not os.access(path, os.X_OK):
        path.chmod(path.stat().st_mode | 0o111)
    return wrote


def drafts_enabled(repo: Path, hooks_path: str | None = None) -> bool:
    """True when git will run seldon's tracked commit-msg hook here, so the prior-art check runs
    there (where `draft:` is readable) instead of in pre-commit. Anything less keeps the check in
    pre-commit, which refuses an unverified note outright: the gate fails closed (DESK-001).

    `hooks_path` is `git config --get core.hooksPath` when the caller has already read it (`status`, SEL-243);
    None reads it here."""
    f = commit_msg_file(repo)
    if not f.is_file() or not os.access(f, os.X_OK):
        return False
    if f.read_text(encoding="utf-8") != COMMIT_MSG_SCRIPT:
        return False
    hp = (_git(Path(repo), "config", "--get", "core.hooksPath", check=False).stdout.strip()
          if hooks_path is None else hooks_path)
    return hp == HOOKS_DIR


def uncommitted_hooks(repo: Path) -> list[str]:
    """Seldon's hook files that are untracked or differ from HEAD, and whose bytes on disk are
    seldon's exact text. A `.githooks/` file with other bytes is someone's work, never listed."""
    repo = Path(repo)
    scripts = seldon_hook_scripts()
    out = _git(repo, "status", "--porcelain", "--untracked-files=all", "--", *scripts).stdout
    dirty = {ln[3:].strip() for ln in out.splitlines() if ln.strip()}
    return [rel for rel, text in scripts.items()
            if rel in dirty and (repo / rel).is_file()
            and (repo / rel).read_text(encoding="utf-8") == text]


def commit_hooks(repo: Path) -> tuple[list[str], Optional[str]]:
    """Commit `uncommitted_hooks` alone, path-limited, through the hooks: `(paths, short sha)`,
    or `([], None)` when there is nothing to commit.

    Raises:
        HookError: The commit is refused or git fails. The paths are unstaged again, so the
            index is as it was found; the files stay on disk.
    """
    repo = Path(repo)
    paths = uncommitted_hooks(repo)
    if not paths:
        return [], None
    _git(repo, "add", "--", *paths)
    done = _git(repo, "commit", "-q", "-m", HOOKS_COMMIT_MESSAGE.format(paths=", ".join(paths)),
                "--", *paths, check=False)
    if done.returncode != 0:
        _git(repo, "reset", "-q", "--", *paths, check=False)
        raise HookError(f"the commit of {', '.join(paths)} was refused: "
                        f"{(done.stderr or done.stdout).strip()}")
    return paths, _git(repo, "rev-parse", "--short", "HEAD").stdout.strip()


def install(repo: Path, python: str | None = None, commit: bool = True) -> InstallResult:
    """Point this repository's own `core.hooksPath` at the tracked `.githooks/`.

    Writes `.githooks/pre-commit` and `.githooks/commit-msg` when absent. Refuses when a
    different file is there: someone's hook is never overwritten silently. Records the
    interpreter in local config. With `commit` (the default) it then commits seldon's hook files
    that are not committed, written now or left by an earlier install, alone and through the
    hooks (DESK-004R, AD-038-R15). Idempotent.

    Args:
        commit: False only for `ensure_installed`, which runs outside the dispatcher's lease;
            the lease holder's reconciler commits what it wrote.

    Raises:
        HookError: Not a git repository, a different hook already there, a git command
            failing, or the commit of the hook files refused.
    """
    repo = toplevel(Path(repo))
    python = python or sys.executable
    wrote = _write_hook(hook_file(repo), HOOK_SCRIPT)
    # DESK-001: the commit-msg half, so a `draft:` commit of an unverified note is possible here.
    wrote = _write_hook(commit_msg_file(repo), COMMIT_MSG_SCRIPT) or wrote
    # squiddy SQ-096: the pass-ledger check where git's sequencer commits (rebase, cherry-pick).
    wrote = _write_hook(prepare_commit_msg_file(repo), PREPARE_COMMIT_MSG_SCRIPT) or wrote
    old = _git(repo, "config", "--get", "core.hooksPath", check=False).stdout.strip()
    old_py = _git(repo, "config", "--local", "--get", PYTHON_KEY, check=False).stdout.strip()
    pointed = _point_both(repo)
    if old_py != python:
        _git(repo, "config", "--local", PYTHON_KEY, python)
    # After core.hooksPath is set, so the commit runs the hooks it commits.
    committed, sha = commit_hooks(repo) if commit else ([], None)
    return InstallResult(repo=str(repo), old_hooks_path=old or None, hooks_path=HOOKS_DIR,
                         python=python, wrote_hook=wrote,
                         changed=wrote or pointed or old_py != python or bool(committed),
                         committed=tuple(committed), commit=sha)


def main_worktree(repo: Path) -> Path:
    """The repository's main working tree: the first entry of `git worktree list` (git-worktree(1): "the main
    worktree is listed first"), whichever checkout `repo` is."""
    out = _git(Path(repo), "worktree", "list", "--porcelain").stdout
    for line in out.splitlines():
        if line.startswith("worktree "):
            return Path(line[len("worktree "):])
    raise HookError(f"{repo}: git worktree list named no worktree")


def shared_hooks_path(repo: Path) -> str:
    """The value the repository's SHARED config holds (SEL-052): the main worktree's `.githooks`, absolute.

    Absolute because the Claude Code CLI rewrites a relative one to exactly this on every `claude --worktree` launch
    (`tests/test_sel052_hook_path.py`); holding its fixed point leaves it nothing to write, so the value has one
    writer. It is only the fallback a linked worktree nobody pointed reads; every checkout seldon installs or points
    reads its own `config.worktree`, which wins."""
    return str(main_worktree(repo) / HOOKS_DIR)


def _point_both(repo: Path) -> bool:
    """SEL-052: the shared value absolute (`shared_hooks_path`), and this checkout's own `config.worktree` relative,
    with `extensions.worktreeConfig` on. Returns whether anything changed.

    Raises:
        HookError: The shared config sets `core.worktree` or `core.bare = true`, which git-worktree(1) says must move
            to the main worktree's `config.worktree` before the extension is turned on; that move is not this
            installer's to make.
    """
    shared_wt = _git(repo, "config", "--local", "--get", "core.worktree", check=False).stdout.strip()
    shared_bare = _git(repo, "config", "--local", "--bool", "--get", "core.bare", check=False).stdout.strip()
    if shared_wt or shared_bare == "true":
        raise HookError(f"{repo}: the shared config sets core.worktree or core.bare = true; git-worktree(1) "
                        f"requires moving it to the main worktree's config.worktree before "
                        f"extensions.worktreeConfig, and `seldon hooks install` does not make that move")
    changed = False
    want = {("--local", "extensions.worktreeConfig"): "true",
            ("--local", "core.hooksPath"): shared_hooks_path(repo)}
    for (scope, key), value in want.items():
        if _git(repo, "config", scope, "--get", key, check=False).stdout.strip() != value:
            _git(repo, "config", scope, key, value)
            changed = True
    # After the extension is on: `--worktree` without it writes the shared config.
    if _git(repo, "config", "--worktree", "--get", "core.hooksPath", check=False).stdout.strip() != HOOKS_DIR:
        _git(repo, "config", "--worktree", "core.hooksPath", HOOKS_DIR)
        changed = True
    return changed


#: Every config entry git reads in a checkout, in the order it reads them, with each entry's scope and file (SEL-243).
CONFIG_LISTING = ("config", "--show-scope", "--show-origin", "--list", "-z")


def _canonical_key(key: str) -> str:
    """A key as `git config --list` prints it: section and variable lower-cased, a subsection as written."""
    section, _, rest = key.partition(".")
    middle, _, name = rest.rpartition(".")
    return ".".join(x for x in (section.lower(), middle, name.lower()) if x)


@dataclass(frozen=True)
class ConfigListing:
    """The `git config` values `status` reads, answered from one `git config --show-scope --show-origin --list -z`
    call instead of one call each (SEL-243, plan item 13: seven reads were 7 of the commit gate check's 11 git calls on
    every dispatcher pass; `docs/evidence/seam13_ensure_installed/prediction.md`). Each answer is the one the per-key
    read gave, pinned by `tests/test_seam13_ensure_installed_stand_in_matches_the_real_call.py`:

    * `get(key)` is `git config --get key`: the last value in every scope, includes followed.
    * `get(key, "local")` and `get(key, "worktree")` are `git config --local --get key` and `--worktree --get key`:
      the last value written in that scope's own file. git-config(1) turns `--includes` off when a specific file is
      given, while the listing reports an included file's entries under the including file's scope. So entries are
      told apart by origin. git lists an `include.path` entry before the included file's entries, so a scope's first
      entry always comes from the scope's own file. `"worktree"` is what `--worktree` reads with
      `extensions.worktreeConfig` on, the only case in which `status` asks it.
    * `scope_of(key)` is the scope `git config --show-scope --get key` prints.

    Values are stripped, as the callers stripped `--get`'s output. A listing git fails to give (a malformed config)
    reads as no values, as each failed `--get` did: the same `check=False`, so `status` reports the same problems."""
    #: (scope, origin, key, value), in git's reading order, keys as `--list` prints them.
    entries: tuple

    @classmethod
    def parse(cls, out: str) -> "ConfigListing":
        """`-z` output: scope NUL origin NUL key, then LF value when the key has one, NUL; repeated."""
        fields = out.split("\0")
        entries = []
        for i in range(0, len(fields) - 2, 3):
            key, _, value = fields[i + 2].partition("\n")
            entries.append((fields[i], fields[i + 1], key, value))
        return cls(tuple(entries))

    def _values(self, key: str, scope: str | None) -> list:
        key = _canonical_key(key)
        if scope is None:
            return [e for e in self.entries if e[2] == key]
        if scope not in ("local", "worktree"):
            raise ValueError(f"scope {scope!r}: only 'local' and 'worktree' are read from one file")
        in_scope = [e for e in self.entries if e[0] == scope]
        own = in_scope[0][1] if in_scope else None
        return [e for e in in_scope if e[1] == own and e[2] == key]

    def get(self, key: str, scope: str | None = None) -> str:
        found = self._values(key, scope)
        return found[-1][3].strip() if found else ""

    def scope_of(self, key: str) -> str:
        found = self._values(key, None)
        return found[-1][0].strip() if found else ""


def config_listing(repo: Path) -> ConfigListing:
    """This checkout's config, read in one git call (SEL-243)."""
    return ConfigListing.parse(_git(Path(repo), *CONFIG_LISTING, check=False).stdout)


def status(repo: Path) -> dict:
    """{installed, problems, advisories, hooks_path, scope, shared_hooks_path, effective, python, ...}. `installed` is
    True only when git will run the tracked seldon hook in this checkout, with an interpreter that exists.

    AD-036-R31 as amended by ADDENDUM 17 (SEL-063, REVIEW-001 F-32): a checkout is judged by its OWN `config.worktree`
    alone (`extensions.worktreeConfig` on and `core.hooksPath` there `.githooks`), which git reads after the shared
    config and which wins (git-worktree(1)). The shared value is the fallback a worktree nobody pointed reads; one other
    than the `shared_hooks_path` install writes (the Claude Code CLI's fixed point, SEL-052) is an advisory, so whatever
    another tool writes there cannot make a pointed checkout read not installed."""
    repo = toplevel(Path(repo))
    return status_from(repo, config_listing(repo))


def status_from(repo: Path, config) -> dict:
    """`status` of the checkout whose top level is `repo`, its `git config` values answered by `config` (a
    `ConfigListing`, or anything with its `get` and `scope_of`; the contract test passes the per-key reads)."""
    hp = config.get("core.hooksPath")
    scope = config.scope_of("core.hooksPath")
    py = config.get(PYTHON_KEY)
    effective = _git(repo, "rev-parse", "--git-path", "hooks").stdout.strip()
    extension = config.get("extensions.worktreeConfig") == "true"
    own = config.get("core.hooksPath", "worktree") if extension else ""
    shared = config.get("core.hooksPath", "local")
    problems, advisories = [], []
    if own == HOOKS_DIR:
        try:
            want = shared_hooks_path(repo)
        except HookError as exc:
            want = None
            advisories.append(f"the shared core.hooksPath was not checked: {exc}")
        if want is not None and shared != want:
            advisories.append(f"the shared core.hooksPath is {shared or 'unset'!r}, not {want!r}: only a worktree "
                              f"nobody pointed reads it; `seldon hooks install` writes it")
    elif own:
        problems.append(f"this checkout's own config.worktree sets core.hooksPath {own!r}, not {HOOKS_DIR!r}; "
                        f"run `seldon hooks install`")
    else:
        # SEL-052: a value only in the shared config is rewritten to an absolute path by the next `claude --worktree`.
        # `install` (and the dispatcher's `ensure_installed`) points this checkout's own config.worktree.
        problems.append(f"this checkout's own config.worktree does not set core.hooksPath {HOOKS_DIR!r} (git reads "
                        f"{hp or 'no value'!r} from {scope or 'no'} config, and a relative value in the shared "
                        f"config is rewritten by Claude Code's worktree creation, SEL-052); run `seldon hooks install`")
    hf = hook_file(repo)
    if not hf.is_file():
        problems.append(f"{HOOKS_DIR}/{PRE_COMMIT} is missing from this checkout")
    else:
        if hf.read_text(encoding="utf-8") != HOOK_SCRIPT:
            problems.append(f"{HOOKS_DIR}/{PRE_COMMIT} is not seldon's hook")
        if not os.access(hf, os.X_OK):
            problems.append(f"{HOOKS_DIR}/{PRE_COMMIT} is not executable")
        tracked = _git(repo, "ls-files", "--error-unmatch", f"{HOOKS_DIR}/{PRE_COMMIT}",
                       check=False).returncode == 0
        if not tracked:
            problems.append(f"{HOOKS_DIR}/{PRE_COMMIT} is not tracked (commit it)")
    if not py:
        if shutil.which("seldon") is None:
            problems.append(f"no interpreter: {PYTHON_KEY} unset and seldon not on PATH")
    elif not os.access(py, os.X_OK):
        problems.append(f"{PYTHON_KEY} {py!r} is not executable")
    # DESK-001: not a problem when absent (a checkout without it refuses unverified notes in
    # pre-commit, as before), but reported, so `install` is the visible fix.
    return {"installed": not problems, "problems": problems, "advisories": advisories, "hooks_path": hp or None,
            "scope": scope or None, "shared_hooks_path": shared or None, "effective": effective, "python": py or None,
            "drafts": drafts_enabled(repo, hooks_path=hp),
            # squiddy SQ-096: like commit-msg, not a problem when absent (pre-commit still judges every
            # `git commit`), but reported, so `install` is the visible fix for rebases.
            "sequenced": prepare_commit_msg_file(repo).is_file()}


def point_worktree(worktree: Path) -> dict:
    """SEL-017 Part B (AD-034-R14): set a linked worktree's OWN `core.hooksPath` to the relative `.githooks`.
    `{ok, changed, error}`; never raises.

    A linked worktree reads the repository's shared config, so it inherits whatever the primary checkout's
    `core.hooksPath` is at that moment; an absolute value (seen in seldon's and squiddy's, SEL-012's RESULT; written
    by the Claude Code CLI on every `claude --worktree`, SEL-052, `tests/test_sel052_hook_path.py`) resolves to the PRIMARY's `.githooks` and HOOK-001's relative path never resolves
    in the worktree, so `seldon verify` there prints "not installed". git's per-worktree config is the mechanism for
    exactly this (git-worktree(1), CONFIGURATION FILE; git-config(1) `--worktree`): with
    `extensions.worktreeConfig` on, `config.worktree` is read after the shared config and wins, so the worktree
    resolves `.githooks` against its own top whatever the shared value becomes. The primary's own value is not
    touched.

    Skipped (ok, unchanged) when the worktree carries no `.githooks/pre-commit`: pointing git at a directory with no
    hook would only switch off whatever `.git/hooks` runs. Refused when the shared config sets `core.worktree` or
    `core.bare = true`, which git-worktree(1) says must move to the main worktree's `config.worktree` before the
    extension is turned on; that move is not this function's to make."""
    try:
        wt = toplevel(Path(worktree))
        if not hook_file(wt).is_file():
            return {"ok": True, "changed": False, "error": None}
        have = _git(wt, "config", "--worktree", "--get", "core.hooksPath", check=False)
        if _git(wt, "config", "--get", "extensions.worktreeConfig", check=False).stdout.strip() == "true" \
                and have.stdout.strip() == HOOKS_DIR:
            return {"ok": True, "changed": False, "error": None}
        shared_wt = _git(wt, "config", "--local", "--get", "core.worktree", check=False).stdout.strip()
        shared_bare = _git(wt, "config", "--local", "--bool", "--get", "core.bare", check=False).stdout.strip()
        if shared_wt or shared_bare == "true":
            return {"ok": False, "changed": False,
                    "error": "the shared config sets core.worktree or core.bare = true; git-worktree(1) requires "
                             "moving it to the main worktree's config.worktree before extensions.worktreeConfig"}
        _git(wt, "config", "--local", "extensions.worktreeConfig", "true")
        _git(wt, "config", "--worktree", "core.hooksPath", HOOKS_DIR)
        st = status(wt)
        return {"ok": st["installed"], "changed": True, "error": "; ".join(st["problems"]) or None}
    except HookError as exc:
        return {"ok": False, "changed": False, "error": str(exc)}


def ensure_installed(repo: Path) -> dict:
    """The dispatcher's launch-path call: install when the tracked hook is present but git is
    not pointed at it. {ok, changed, error}. Never writes `.githooks/pre-commit`: a checkout
    without it is reported, not repaired, because writing it would dirty the tree a dispatched
    session must open clean. It may write `.githooks/commit-msg` and does not commit it: this
    runs before the lease is taken, so the lease holder's reconciler commits seldon's own hook
    files (class `hooks`, AD-038-R15)."""
    try:
        repo = toplevel(Path(repo))
        if not hook_file(repo).is_file():
            return {"ok": False, "changed": False,
                    "error": f"{HOOKS_DIR}/{PRE_COMMIT} is not in this checkout; a dispatched "
                             f"session would commit without the gate (HOOK-001)"}
        st = status(repo)
        if st["installed"]:
            return {"ok": True, "changed": False, "error": None}
        res = install(repo, commit=False)
        st = status(repo)
        return {"ok": st["installed"], "changed": res.changed,
                "error": "; ".join(st["problems"]) or None}
    except HookError as exc:
        return {"ok": False, "changed": False, "error": str(exc)}


# ------------------------------------------------------------------- the union declaration

#: The file git reads merge drivers from. Tracked: a driver applies on a rebase only when the attribute is in the tree.
GITATTRIBUTES = ".gitattributes"
#: Written above the lines `declare_union` adds, so a reader of any repository's `.gitattributes` learns why.
UNION_COMMENT = (
    "# Append-only logs merge by union (seldon AD-034-R7, SEL-004 decision 4; written by `seldon hooks install`,\n"
    "# AD-034 ADDENDUM 05): two branches that each appended lines keep both sides'. The dispatcher checks the merged\n"
    "# file is valid JSONL with unique event_ids before main moves; git's union driver alone cannot see a fused or\n"
    "# duplicated line.\n")
#: The commit `declare_union` makes. The tool that writes a governed file commits it (DESK-001).
UNION_COMMIT_MESSAGE = ("chore: declare append-only logs merge=union (AD-034 ADDENDUM 05, SEL-004 decision 4)\n\n"
                        "Written by `seldon hooks install`: {paths}.\n")


def append_only_paths(repo: Path, config: dict) -> list[str]:
    """The repository-relative append-only logs this project has, which must merge by union (AD-034 ADDENDUM 05).

    The event store (`event_store.path`); the governed ledger where the governed graph directory exists; the
    prior-art query log where a `prior_art:` block is configured (its own or the one its `ref` names, AD-036-R10:
    the log is the calling project's), and the saved-receipt store beside it (AD-036-R62); and the prior-art
    verdict ledger (AD-036-R23, SEL-038), which every writer
    appends to as the query log is written. The verdict ledger is the governed ledger when the project keeps a
    governed graph (`prior_art.verdict_ledger`), already listed; otherwise it is `gate.verdict_ledger_without_governed`,
    resolved against the project as the log is. A block without that key has no verdict ledger to declare:
    `prior_art.settings` refuses such a block, so no verdict can be written to one. A path git ignores is left out:
    an untracked file is never merged. A path outside the repository is left out: no attribute here can govern it.

    Raises:
        HookError: the `prior_art:` block cannot be resolved, or names no `log`. A list that silently omitted the
            log would declare the repository done while its rebases still conflicted on it.
    """
    from seldon.core import governed, prior_art
    from seldon.core.events import store_in_tree, store_relpath

    repo = Path(repo).resolve()
    # SEL-096 (AD-040-R1): a store in git's common directory is never merged, so it has no union line to declare.
    paths = [store_relpath(config)] if store_in_tree(repo, config) else []
    if governed.graph_dir(repo, config).is_dir():
        paths.append(governed.ledger_path(repo, config))
    if config.get("prior_art") is not None:
        try:
            block, _definer, _defined_in = prior_art.resolve_block(repo, config)
        except prior_art.PriorArtError as exc:
            raise HookError(f"the prior_art block cannot be resolved, so its query log cannot be declared "
                            f"merge=union: {exc}") from exc
        if not block.get("log"):
            raise HookError("the prior_art block names no `log`; its query log cannot be declared merge=union")
        paths.append(Path(os.path.expanduser(str(block["log"]))))
        # AD-036-R62 (SEL-231): the saved-receipt store beside the log is the same kind of file, appended by every
        # branch that runs a search; without union, two such branches conflict on rebase as the log once did.
        paths.append(Path(os.path.expanduser(str(block["log"]))).with_name(prior_art.SAVED_STORE_NAME))
        # AD-036-R23: hazbrief HB-166 conflicted twice in `state/prior_art_verdicts.jsonl` on a rebase where main and
        # the branch had each appended one verdict; the query log beside it merged by union and this did not.
        verdicts = (block.get("gate") or {}).get("verdict_ledger_without_governed")
        if prior_art.governed_ledger(repo, config) is None and verdicts:
            paths.append(Path(os.path.expanduser(str(verdicts))))
    out = []
    for p in paths:
        p = Path(p)
        absolute = (p if p.is_absolute() else repo / p).resolve()
        try:
            rel = absolute.relative_to(repo).as_posix()
        except ValueError:
            continue
        if rel in out or _git(repo, "check-ignore", "-q", "--", rel, check=False).returncode == 0:
            continue
        out.append(rel)
    return out


def union_missing(repo: Path, config: dict) -> list[str]:
    """`append_only_paths` git does not merge by union here. Git's own answer (`git check-attr`), not a text match,
    so a wider pattern someone already wrote (`*.jsonl merge=union`) counts."""
    from seldon.core.worktree import union_files

    repo = toplevel(Path(repo))
    wanted = append_only_paths(repo, config)
    have = set(union_files(repo, wanted))
    return [p for p in wanted if p not in have]


def declare_union(repo: Path, config: dict) -> dict:
    """Write the missing `merge=union` lines into `.gitattributes` (creating or extending it) and commit that file
    alone, through the hooks (DESK-001). Idempotent: nothing missing writes and commits nothing.

    Returns `{added, committed, commit, path}`.

    Raises:
        HookError: `append_only_paths` cannot list the files, or the commit is refused (the file is unstaged
            again, so the index is as it was found; the written lines stay on disk for the operator).
    """
    repo = toplevel(Path(repo))
    missing = union_missing(repo, config)
    out = {"added": missing, "committed": False, "commit": None, "path": GITATTRIBUTES}
    if not missing:
        return out
    f = repo / GITATTRIBUTES
    text = f.read_text(encoding="utf-8") if f.is_file() else ""
    if text and not text.endswith("\n"):
        text += "\n"
    if UNION_COMMENT not in text:
        text += UNION_COMMENT
    text += "".join(f"{p} merge=union\n" for p in missing)
    f.write_text(text, encoding="utf-8")
    _git(repo, "add", "--", GITATTRIBUTES)
    done = _git(repo, "commit", "-q", "-m", UNION_COMMIT_MESSAGE.format(paths=", ".join(missing)),
                "--", GITATTRIBUTES, check=False)
    if done.returncode != 0:
        _git(repo, "reset", "-q", "--", GITATTRIBUTES, check=False)
        raise HookError(f"the commit of {GITATTRIBUTES} was refused: {(done.stderr or done.stdout).strip()}")
    out["committed"] = True
    out["commit"] = _git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    return out


# ------------------------------------------------------------------------------- the index

class Index:
    """Blobs from git's index (`:path`) or from a commit (`<rev>:path`), read through one
    `git cat-file --batch` per lookup set."""

    def __init__(self, repo: Path, rev: str = ""):
        self.repo = Path(repo)
        self.rev = rev            # "" is the index
        self._cache: dict[str, Optional[bytes]] = {}

    def spec(self, rel: str) -> str:
        return f"{self.rev}:{rel}"

    def blobs(self, rels: Iterable[str]) -> dict[str, Optional[bytes]]:
        want = [r for r in dict.fromkeys(rels) if r not in self._cache]
        if want:
            r = _git(self.repo, "cat-file", "--batch",
                     input_bytes=("\n".join(self.spec(x) for x in want) + "\n").encode())
            out, pos = r.stdout, 0
            for rel in want:
                nl = out.index(b"\n", pos)
                header = out[pos:nl].decode("utf-8", "replace")
                pos = nl + 1
                if header.endswith(" missing") or header.endswith(" ambiguous"):
                    self._cache[rel] = None
                    continue
                size = int(header.rsplit(" ", 1)[1])
                self._cache[rel] = out[pos:pos + size]
                pos += size + 1
        return {r: self._cache[r] for r in rels}

    def blob(self, rel: str) -> Optional[bytes]:
        return self.blobs([rel])[rel]

    def text(self, rel: str) -> Optional[str]:
        b = self.blob(rel)
        return None if b is None else b.decode("utf-8", "replace")

    def files_under(self, prefix: str) -> list[str]:
        """Paths in the index (or the commit) under a directory."""
        prefix = prefix.rstrip("/") + "/"
        if self.rev:
            out = _git(self.repo, "ls-tree", "-r", "--name-only", "-z", self.rev, "--",
                       prefix).stdout
        else:
            out = _git(self.repo, "ls-files", "-z", "--", prefix).stdout
        return sorted(p for p in out.split("\0") if p)


def staged_paths(repo: Path) -> list[str]:
    """Paths the commit adds or modifies (renames read as a delete plus an add)."""
    out = _git(repo, "diff", "--cached", "--name-only", "-z", "--no-renames",
               "--diff-filter=ACM").stdout
    return sorted(p for p in out.split("\0") if p)


def _tracked(repo: Path, rel: str) -> bool:
    return _git(repo, "ls-files", "--error-unmatch", "--", rel, check=False).returncode == 0


def text_of(repo: Path, idx: Index, rel: str) -> Optional[str]:
    """A file as the commit will hold it: the staged blob when the path is tracked; the working
    tree's copy when it is not tracked at all (an untracked file is never part of any commit, so
    it is configuration of the checkout, like the environment); None when neither exists."""
    if _tracked(repo, rel) or idx.rev:
        return idx.text(rel)
    p = Path(repo) / rel
    return p.read_text(encoding="utf-8") if p.is_file() else None



def _ignored(repo: Path, rel: str) -> bool:
    return _git(repo, "check-ignore", "-q", "--", rel, check=False).returncode == 0


def verdict_text(repo: Path, idx: Index, rel: str) -> Optional[str]:
    """The verdict ledger as the commit will hold it (AD-036 ADDENDUM 03).

    Like `text_of`, except for a ledger that is untracked and NOT ignored: that file can be
    committed, so it counts only once it is staged, and the commit then carries its own receipt
    (ADDENDUM 02 section 2.2). A project's fallback verdict ledger is born that way: before this
    rule its first verdict, unstaged, passed the note and was never committed. A gitignored ledger
    can never be committed, so its working-tree copy is all there is and is read as before.
    """
    if _tracked(repo, rel) or idx.rev:
        return idx.text(rel)
    if not _ignored(repo, rel):
        return None
    p = Path(repo) / rel
    return p.read_text(encoding="utf-8") if p.is_file() else None

def staged_config(repo: Path, idx: Index) -> dict:
    """seldon.yaml as the commit will hold it. {} when the repository has none."""
    raw = text_of(repo, idx, "seldon.yaml")
    if raw is None:
        return {}
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise HookError("seldon.yaml (staged) is not a mapping")
    return data


# ---------------------------------------------------------------------------------- checks

def _rel_to(repo: Path, p: Path) -> str:
    return Path(p).resolve().relative_to(Path(repo).resolve()).as_posix()


def prior_art_findings(repo: Path, config: dict, staged: list[str], idx: Index) -> list[str]:
    """AD-036-R4 over the staged gated notes, judged against the staged ledger."""
    from seldon.core import prior_art as pa

    if not isinstance(config.get("prior_art"), dict):
        return []
    try:
        s = pa.settings(repo, config)
    except pa.PriorArtError as exc:
        return [f"Prior art: {exc}"]
    gated = [p for p in staged if pa.is_gated(s, p)]
    if not gated:
        return []
    base_text = text_of(repo, idx, _rel_to(repo, s.baseline))
    if base_text is None:
        return [f"Prior art: the AD-036 baseline list {s.baseline} is not in the commit"]
    base = pa.baseline_from_text(base_text)
    gated = [p for p in gated if p not in base]
    if not gated:
        return []
    # The governed ledger, or the fallback verdict ledger in a project with no governed graph
    # (AD-036 ADDENDUM 03); either way read as the commit will hold it.
    ledger = pa.verdict_ledger(repo, config)
    lrel = _rel_to(repo, ledger)
    have: dict = {}
    raw = verdict_text(repo, idx, lrel)
    if raw is not None:
        have = pa.verdicts_from_lines(raw.splitlines(), f"{lrel} (staged)")
    blobs = idx.blobs(gated)
    out = []
    for rel in gated:
        row = pa.judge(rel, pa._sha(blobs[rel]), have)
        if not row["ok"]:
            why = row["why"]
            if why.startswith("no prior-art verdict"):
                why += f"; then stage the verdict ledger {lrel} with the note"
            out.append(f"Prior art: {rel}: {why}")
    return out


def decision_findings(repo: Path, config: dict, staged: list[str], idx: Index) -> list[str]:
    """AD-033-R2 and AD-036 section 6.1 over the staged design notes and register files."""
    from seldon.core import decisions as dr

    try:
        s = dr.settings(repo, config)
    except dr.RegisterError as exc:
        return [f"Decision register: {exc}"]
    if s is None:
        return []
    out = []
    reg_prefix = s.register_dir.rstrip("/") + "/"
    notes = [p for p in staged if dr.is_design_note(s, p)]
    if s.baseline_commit:
        notes = [p for p in notes if not dr._in_tree(s.root, s.baseline_commit, p)]
    labels: dict[str, str] = {}
    for rel in notes:
        text = idx.text(rel) or ""
        for _, line, label in dr.unparsed_labels_in(s, rel, text):
            out.append(f"Decision register: {dr.UNPARSED}: {rel}:{line} {label} is in a heading "
                       f"or bold position and no `decisions.design_notes` pattern captures it "
                       f"(AD-036 section 6.1)")
        if s.baseline_commit:
            for qid in dr.labeled_ids_in(s, rel, text):
                labels.setdefault(qid, rel)
    reg_files = [p for p in idx.files_under(s.register_dir) if p.endswith(".yaml")]
    if labels:
        # The `id:` line of each record file, read by pattern rather than parsed: the command
        # writes canonical YAML with `id` at the top level, and squiddy's register is ~900 files.
        ids = {m.group(1).decode() for raw in idx.blobs(reg_files).values()
               if raw and (m := _ID_LINE.search(raw))}
        for qid, rel in sorted(labels.items()):
            if qid not in ids:
                out.append(f"Decision register: {rel} labels {qid}, which has no record in the "
                           f"staged register; write it with `seldon decision` and stage it "
                           f"(AD-033-R2)")
    if any(p.startswith(reg_prefix) for p in staged):
        out.extend(f"Decision register: {x}" for x in _staged_register_verify(repo, s, idx,
                                                                              reg_files))
    return out


#: SQ-010 ADDENDUM 01 Part 8b: the finding's name, as `ruling_label_unparsed` is the other label check's.
LABEL_TAKEN = "ruling_label_taken"


def label_taken_findings(repo: Path, config: dict, staged: list[str], idx: Index) -> list[str]:
    """`ruling_label_taken`: a staged design note may not INTRODUCE a ruling label that an accepted
    record of the staged register already holds for a different source document.

    "Introduces" means the label is declared by the note's staged bytes (a configured
    `decisions.design_notes` pattern captures it, so it is in a heading or bold position) and was not
    declared by the note as `HEAD` holds it. So:
      - a note, addendum or erratum that CITES a label in prose does not declare it and passes;
      - a note re-declaring a label whose record's source is the note itself passes (an edit);
      - a note that already declared the label at `HEAD` is not re-judged on every later edit (a
        collision committed before this check existed is the register's business, not this commit's).
    The cause (SQ-010 ADDENDUM 01; squiddy DN-043 ADDENDUM 01): DN-043 numbered its first ruling from a
    handoff's prose instead of the register and reused R-181, which DN-042's accepted record holds; the
    record check passed, because a record with that id existed.

    Runs in every repository the hook is installed in. A repository without a `decisions:` block has no
    register to hold a label, so the check has nothing to judge and returns no finding.
    """
    from seldon.core import decisions as dr

    try:
        s = dr.settings(repo, config)
    except dr.RegisterError:
        return []                      # decision_findings reports a bad block; one finding, not two
    if s is None:
        return []
    notes = [p for p in staged if dr.is_design_note(s, p)]
    if not notes:
        return []
    head = Index(repo, "HEAD") if _git(repo, "rev-parse", "--verify", "-q", "HEAD",
                                        check=False).returncode == 0 else None
    introduced: dict[str, list[str]] = {}
    for rel in notes:
        now = set(dr.labeled_ids_in(s, rel, idx.text(rel) or ""))
        before = set(dr.labeled_ids_in(s, rel, head.text(rel) or "")) if head else set()
        for qid in sorted(now - before):
            introduced.setdefault(qid, []).append(rel)
    if not introduced:
        return []
    # Only the files of the introduced ids are read: a register file is named `<seq>_<slug(id)>_<event>.yaml`
    # (`decisions.file_name`), and squiddy's register is ~900 files.
    slugs = {dr.slug(q) for q in introduced}
    reg_files = sorted(p for p in idx.files_under(s.register_dir)
                       if p.endswith(".yaml") and p.rsplit("/", 1)[-1].split("_", 1)[-1].rsplit("_", 1)[0]
                       in slugs)
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    events = [yaml.load(raw, Loader=loader) for raw in idx.blobs(reg_files).values() if raw]
    try:
        recs = dr.fold(e for e in events if isinstance(e, dict) and e.get("id") in introduced)
    except dr.BrokenRegister as exc:
        return [f"Decision register: {LABEL_TAKEN}: the staged register cannot be read: {exc}"]
    out = []
    for qid, rels in sorted(introduced.items()):
        rec = recs.get(qid)
        if rec is None or rec.status != dr.BINDING:
            continue
        holder = (rec.get("source") or {}).get("path")
        for rel in rels:
            if holder and holder != rel:
                out.append(f"Decision register: {LABEL_TAKEN}: {rel} declares {qid}, which the accepted "
                           f"record {qid} already holds for {holder}. Number the ruling from the register "
                           f"(`seldon decision list`), or correct it in an addendum that cites the label "
                           f"without declaring it (SQ-010 ADDENDUM 01)")
    return out


def _staged_register_verify(repo: Path, s, idx: Index, reg_files: list[str]) -> list[str]:
    """The register's chain check (`Register.verify`) over the STAGED register files."""
    from seldon.core import decisions as dr

    with tempfile.TemporaryDirectory(prefix="seldon-hook-") as tmp:
        root = Path(tmp)
        for rel, raw in idx.blobs(reg_files).items():
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw or b"")
        return dr.Register(s.repository, root, s.register_dir).verify()


def pass_ledger_findings(repo: Path, config: dict, staged: list[str], idx: Index) -> list[str]:
    """squiddy DN-052 R-237 (SQ-096): a commit that stages the declared pass ledger is refused when the staged ledger
    has forked from main's (`pass_ledger_forked`). A rebase or merge whose conflict on the file was resolved to the
    branch's side is the commit this catches. The rule is the project's own check (`seldon.core.pass_ledger`)."""
    from seldon.core import pass_ledger as PL

    try:
        return PL.staged_findings(repo, config, staged, idx.blob)
    except PL.PassLedgerError as exc:
        return [f"seldon.yaml {PL.CONFIG_KEY}: {exc}"]


def pre_commit(repo: Path) -> tuple[list[str], dict]:
    """Every finding that refuses this commit, and a summary of what was judged.

    Raises:
        HookError: When the index or the configuration cannot be read. The hook refuses then too.
    """
    started = time.monotonic()
    repo = toplevel(Path(repo))
    staged = staged_paths(repo)
    idx = Index(repo)
    summary = {"staged": len(staged), "checked": [], "seconds": None}
    findings: list[str] = []
    if staged:
        config = staged_config(repo, idx)
        if config:
            if drafts_enabled(repo):
                summary["prior_art"] = f"deferred to {COMMIT_MSG} (DESK-001)"
            else:
                findings += prior_art_findings(repo, config, staged, idx)
            findings += decision_findings(repo, config, staged, idx)
            findings += label_taken_findings(repo, config, staged, idx)
            findings += pass_ledger_findings(repo, config, staged, idx)
            summary["checked"] = [k for k in ("prior_art", "decisions", "pass_ledger") if config.get(k)]
    summary["seconds"] = round(time.monotonic() - started, 3)
    return findings, summary


def prepare_commit_msg(repo: Path) -> list[str]:
    """What `.githooks/prepare-commit-msg` runs (squiddy SQ-096): the staged-bytes checks a commit made
    by git's sequencer can break, which never reach pre-commit. Today that is the pass ledger alone.
    For an ordinary `git commit` it repeats what pre-commit already passed, on the same index.

    Raises:
        HookError: When the index or the configuration cannot be read. The hook refuses then too.
    """
    repo = toplevel(Path(repo))
    staged = staged_paths(repo)
    if not staged:
        return []
    idx = Index(repo)
    config = staged_config(repo, idx)
    return pass_ledger_findings(repo, config, staged, idx) if config else []


def merging(repo: Path) -> bool:
    """True while a merge is being concluded: its commits were judged on their branch."""
    return _git(repo, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False).returncode == 0


def commit_msg(repo: Path, message: str) -> tuple[list[str], list[str], dict]:
    """The prior-art half of the gate, run where the message is readable (DESK-001).

    Returns ``(findings that refuse, drafts admitted, summary)``. A note without a passing
    verdict refuses unless the subject carries `draft:`; then it is admitted and listed. A merge
    is not judged (its commits were judged on their branch, as `bypassed` already holds).

    Raises:
        HookError: When the index or the configuration cannot be read.
    """
    started = time.monotonic()
    repo = toplevel(Path(repo))
    summary = {"staged": 0, "draft": is_draft(message), "seconds": None}
    if merging(repo):
        summary["merge"] = True
        return [], [], summary
    staged = staged_paths(repo)
    summary["staged"] = len(staged)
    findings: list[str] = []
    if staged:
        idx = Index(repo)
        config = staged_config(repo, idx)
        if config:
            findings = prior_art_findings(repo, config, staged, idx)
    summary["seconds"] = round(time.monotonic() - started, 3)
    if findings and summary["draft"]:
        return [], findings, summary
    return findings, [], summary


DRAFT_FOOTER = ("Or commit it as a draft: put `draft:` in the subject (`seldon commit-governed` "
                "does). A task governed by a draft is held at registration and dispatch until "
                "`seldon prior-art verify <note>` passes (AD-036 ADDENDUM 05).")


REFUSAL_FOOTER = ("Refused by the commit gate (AD-036-R4; HOOK-001). The staged files decide; "
                  "fix them and stage again. `git commit --no-verify` bypasses the gate, and "
                  "`seldon verify` reports a design note committed that way as hook_bypassed.")


# ----------------------------------------------------------------------------- the bypass

def anchor(repo: Path, rev: str = "HEAD") -> Optional[str]:
    """The first commit reachable from `rev` that added `.githooks/pre-commit`: the moment the
    gate existed in this history. None when it never did."""
    out = _git(repo, "log", "--diff-filter=A", "--format=%H", "--reverse", rev, "--",
               f"{HOOKS_DIR}/{PRE_COMMIT}", check=False).stdout.split()
    return out[0] if out else None


def bypassed(repo: Path, config: dict, rev: str = "HEAD") -> Optional[list[dict]]:
    """Commits the gate should have refused. None when the gate is not configured (no
    `prior_art:` block) or never existed in this history.

    A row per (commit, note): a non-merge commit at or after the anchor that added or modified a
    gated design note outside the baseline whose bytes in that commit have no passing verdict in
    the governed ledger as `rev` holds it. `healed` says whether the note as `rev` holds it now
    passes. Merge commits are not walked: the commits they bring were judged on their branch.
    """
    from seldon.core import prior_art as pa

    repo = toplevel(Path(repo))
    if not isinstance(config.get("prior_art"), dict):
        return None
    a = anchor(repo, rev)
    if a is None:
        return None
    s = pa.settings(repo, config)
    at = Index(repo, rev)
    base_text = at.text(_rel_to(repo, s.baseline))
    base = pa.baseline_from_text(base_text) if base_text is not None else set()
    ledger = pa.verdict_ledger(repo, config)
    have: dict = {}
    lrel = _rel_to(repo, ledger)
    raw = at.text(lrel)
    if raw is None and not _tracked(repo, lrel) and ledger.is_file():
        raw = ledger.read_text(encoding="utf-8")      # an untracked ledger is never in git
    if raw is not None:
        have = pa.verdicts_from_lines(raw.splitlines(), f"{lrel}@{rev}")
    parents = _git(repo, "rev-list", "--parents", "-n", "1", a).stdout.split()
    walk = [rev, "--not", parents[1]] if len(parents) > 1 else [rev]
    log = _git(repo, "log", "--no-merges", "--format=%x00%H %s", "--name-only",
               "--diff-filter=AM", "--no-renames", *walk, "--", s.design_dir).stdout
    rows = []
    for chunk in log.split("\0"):
        lines = [x for x in chunk.strip().splitlines() if x]
        if not lines:
            continue
        commit, _, subject = lines[0].partition(" ")
        files = lines[1:]
        if is_draft(subject):
            # A declared draft is not a bypass (AD-036 ADDENDUM 05): the commit-msg hook admitted
            # it by its marker, and registration and dispatch hold what it governs.
            continue
        for rel in files:
            if not pa.is_gated(s, rel) or rel in base:
                continue
            blob = Index(repo, commit).blob(rel)
            if blob is None:
                continue
            row = pa.judge(rel, pa._sha(blob), have)
            if row["ok"]:
                continue
            now = at.blob(rel)
            healed = now is not None and pa.judge(rel, pa._sha(now), have)["ok"]
            rows.append({"commit": commit, "note": rel, "sha256": row["sha256"],
                         "why": row["why"], "healed": healed})
    return rows
