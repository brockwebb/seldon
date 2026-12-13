"""SEL-243 (plan item 13, seam 13): the commit gate's check reads its `git config` values in one call, and answers
exactly what the per-key reads answered.

Part A measured `hooks.ensure_installed` on the scaffold: 11 git calls a pass, seven of them `git config` reads of four
keys. One `git config --show-scope --show-origin --list -z` read makes it 5 calls and about half the time. The
stand-in the plan proposed would then add a saving at its 100 gate-second bound
(`docs/evidence/seam13_ensure_installed/prediction.md`). So the task's step 2 holds: the one-call read is built and no
stand-in. The file keeps the name the task declared. Its contract is the one the stand-in would have had: the new read
and the old one return the same result on every configuration `hooks.status` distinguishes (AD-041-R8: no criterion,
refusal or exit code changes).

`ReferenceReads` below is the old real call, the per-key reads `hooks.status` made before SEL-243, copied verbatim. It
is the reference, kept here so the contract outlives the code it replaced.

The cost is the saving's: one repository and its linked worktree are built once and stepped through the states, each
state checked in both. Ten separately built repositories cost 13.4 call-seconds alone, a quarter of what the seam saves
(`before_after.md`). The scaffold's hooks are installed by the scaffold's own `install_commit_gate`, not by copying a
`make_project` template, whose first build alone is about 2 s in a process that has not built it.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from seldon.core import hooks as H
from tests.dispatch_scaffold import install_commit_gate


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True, text=True, env=env)


class ReferenceReads:
    """`hooks.status`'s config reads before SEL-243: one `git config` call per question (base `439e0423`,
    `seldon/core/hooks.py:395-403` and `drafts_enabled`'s `:261`)."""

    def __init__(self, repo: Path):
        self.repo = Path(repo)

    def get(self, key: str, scope: str | None = None) -> str:
        args = ("config", *((f"--{scope}",) if scope else ()), "--get", key)
        return H._git(self.repo, *args, check=False).stdout.strip()

    def scope_of(self, key: str) -> str:
        return H._git(self.repo, "config", "--show-scope", "--get", key, check=False).stdout.split("\t")[0].strip()


#: Every (key, scope) `hooks.status` reads. The `--worktree` read is made only with `extensions.worktreeConfig` on
#: (without it git reads `--worktree` as `--local`, and `status` does not ask it).
READS = [("core.hooksPath", None), ("core.hooksPath", "local"), (H.PYTHON_KEY, None),
         ("extensions.worktreeConfig", None)]
WORKTREE_READ = ("core.hooksPath", "worktree")


def _check(repo: Path, state: str, whole: bool = False) -> dict | None:
    """The contract at one state: every read `status` makes, and the scope it prints, through the one-call read and
    through the per-key reads. With `whole`, also the whole `status` dict both ways, which is returned.

    Equal reads make equal dicts by construction (`status_from` is the same code over the same files), except for the
    `core.hooksPath` `status` hands `drafts_enabled`, which `whole` checks against `drafts_enabled` reading it itself.
    So the whole dict is compared at four states (scaffold, pointed worktree, nothing installed, command scope), not
    at every one: each comparison is about 17 more git calls."""
    top = H.toplevel(repo)
    ref, one = ReferenceReads(top), H.config_listing(top)
    reads = READS + ([WORKTREE_READ] if ref.get("extensions.worktreeConfig") == "true" else [])
    for key, scope in reads:
        assert one.get(key, scope) == ref.get(key, scope), (state, key, scope)
    assert one.scope_of("core.hooksPath") == ref.scope_of("core.hooksPath"), state
    if not whole:
        return None
    st = H.status(top)
    assert st == H.status_from(top, ref), state
    # `status` hands `drafts_enabled` the core.hooksPath it read; called alone, `drafts_enabled` reads it itself.
    assert st["drafts"] == H.drafts_enabled(top), state
    return st


@pytest.fixture
def installed(tmp_path):
    """A repository with the scaffold's commit gate (`install_commit_gate`) and one commit, and a linked worktree."""
    d = tmp_path / "r"
    d.mkdir()
    _git(d, "init", "-q", "-b", "main")
    install_commit_gate(d)
    _git(d, "add", "-A")
    _git(d, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--no-verify", "-m", "init")
    wt = tmp_path / "wt"
    _git(d, "worktree", "add", "-q", "-b", "side", str(wt))
    return d, wt


def test_the_one_call_read_gives_every_read_and_the_status_the_per_key_reads_gave(tmp_path, installed):
    d, wt = installed
    assert _check(d, "scaffold installed", whole=True)["installed"]
    _check(wt, "linked worktree as `git worktree add` left it")
    if _git(wt, "config", "--worktree", "--get", "core.hooksPath", check=False).returncode == 0:
        _git(wt, "config", "--worktree", "--unset", "core.hooksPath")
    _check(wt, "linked worktree nobody pointed")
    H.point_worktree(wt)
    assert _check(wt, "linked worktree pointed", whole=True)["installed"]

    _git(d, "config", "--local", "--unset", H.PYTHON_KEY)
    _check(d, "no interpreter")
    _git(d, "config", "--local", H.PYTHON_KEY, "/nonexistent/python")
    _check(d, "interpreter not executable")

    _git(d, "config", "--worktree", "core.hooksPath", "elsewhere")
    _check(d, "own config.worktree points elsewhere")

    # git-config(1): plain reads follow an include, `--local --get` does not.
    inc = tmp_path / "inc.cfg"
    inc.write_text("[core]\n\thooksPath = from-include\n[seldon]\n\tpython = /from/include\n", encoding="utf-8")
    _git(d, "config", "--worktree", "--unset", "core.hooksPath")
    _git(d, "config", "--local", "--add", "include.path", str(inc))
    _check(d, "include after the own values")
    cfg = d / ".git" / "config"
    text = cfg.read_text(encoding="utf-8")
    cfg.write_text(f"[include]\n\tpath = {inc}\n" + text.replace(f"[include]\n\tpath = {inc}\n", ""), encoding="utf-8")
    _check(d, "include before the own values")
    cfg.write_text(text.replace(f"[include]\n\tpath = {inc}\n", ""), encoding="utf-8")

    # SEL-052's old install: a relative value in the shared config, no extension, no config.worktree.
    _git(d, "config", "--local", "--unset", "extensions.worktreeConfig")
    (d / ".git" / "config.worktree").unlink(missing_ok=True)
    _git(d, "config", "--local", "core.hooksPath", H.HOOKS_DIR)
    _check(d, "old relative shared install")

    bare = tmp_path / "nothing"
    bare.mkdir()
    _git(bare, "init", "-q", "-b", "main")
    assert not _check(bare, "nothing installed", whole=True)["installed"]


def test_a_command_scope_value_is_read_as_the_per_key_reads_read_it(installed, monkeypatch):
    d, _ = installed
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.hooksPath")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "from-command")
    assert _check(d, "command scope", whole=True)["scope"] == "command"


def test_status_asks_git_config_once(installed, monkeypatch):
    """The saving itself: on an installed checkout `ensure_installed` makes one `git config` call, not seven."""
    d, _ = installed
    calls = []
    real = subprocess.run

    def counting(argv, *a, **k):
        if list(argv[:1]) == ["git"]:
            calls.append(list(argv[3:4]))
        return real(argv, *a, **k)

    monkeypatch.setattr(subprocess, "run", counting)
    assert H.ensure_installed(d) == {"ok": True, "changed": False, "error": None}
    assert calls.count(["config"]) == 1, calls
