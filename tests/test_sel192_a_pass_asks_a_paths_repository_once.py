"""SEL-192 (AD-041 seam 3): inside a pass, the workspace port asks a path's repository facts (its git common directory and
its top level) once, and hands the same answer to every later asker; outside a pass every asking goes to git as before.

Small tests over a scratch repository and one linked worktree. Git calls are counted by wrapping `subprocess.run` as
the port's callers reach it, so a test fails when a second asking reaches git inside a pass, or when an asking
outside a pass is served from memory.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from seldon.core import hooks as H
from seldon.core import workspace_port as WP
from seldon.core import worktree as WT


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    for args in (["init", "-q", "-b", "main"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                                                  "--allow-empty", "-m", "first"]):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    wt = tmp_path / "wt"
    subprocess.run(["git", "worktree", "add", "-q", "-b", "side", str(wt)], cwd=root, check=True,
                   capture_output=True)
    return root, wt


@pytest.fixture
def asked(monkeypatch):
    """Every git question that reaches `subprocess.run`, as its argv after `git` (and `-C <path>`)."""
    seen = []
    real = subprocess.run

    def run(argv, *a, **k):
        if argv and argv[0] == "git":
            rest = list(argv[1:])
            if rest[:1] == ["-C"]:
                rest = rest[2:]
            seen.append(tuple(rest))
        return real(argv, *a, **k)

    monkeypatch.setattr(subprocess, "run", run)
    return seen


def _common(seen):
    return [q for q in seen if q == WP.COMMON_DIR]


def test_outside_a_pass_every_asking_goes_to_git(repo, asked):
    root, wt = repo
    for _ in range(3):
        assert WT.primary_checkout(wt) == root.resolve()
    assert len(_common(asked)) == 3


def test_inside_a_pass_a_paths_common_dir_is_asked_once_and_the_answer_is_the_same(repo, asked):
    root, wt = repo
    outside = [WT.anchor(root), WT.anchor(wt), WT.primary_checkout(wt)]
    asked.clear()
    with WP.pass_scope():
        inside = [[WT.anchor(root), WT.anchor(wt), WT.primary_checkout(wt)] for _ in range(4)]
    assert all(row == outside for row in inside)
    # one asking per distinct path (root, wt), however many askers
    assert len(_common(asked)) == 2
    # the pass is over: the next asking goes to git again
    WT.primary_checkout(wt)
    assert len(_common(asked)) == 3


def test_inside_a_pass_the_top_level_is_asked_once(repo, asked):
    root, wt = repo
    with WP.pass_scope():
        tops = [H.toplevel(wt / ".") for _ in range(3)] + [H.toplevel(root)]
    assert tops == [wt.resolve()] * 3 + [root.resolve()]
    assert len([q for q in asked if q == WP.TOPLEVEL]) == 2


def test_a_failed_asking_is_not_remembered(tmp_path, asked):
    plain = tmp_path / "not_a_repo"
    plain.mkdir()
    with WP.pass_scope():
        for _ in range(2):
            with pytest.raises(WT.WorktreeError):
                WT.primary_checkout(plain)
            assert WT.anchor(plain) == plain
    assert len(_common(asked)) == 4


def test_a_removed_path_is_asked_again_and_fails_as_it_does_outside_a_pass(repo, asked):
    root, wt = repo
    with WP.pass_scope():
        assert WT.anchor(wt) == root.resolve()
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=root, check=True, capture_output=True)
        if wt.exists():
            shutil.rmtree(wt)
        assert not wt.exists()
        # asked again, not served from memory: it fails exactly as it does outside a pass (git cannot start there)
        with pytest.raises(FileNotFoundError):
            WT.anchor(wt)
    with pytest.raises(FileNotFoundError):
        WT.anchor(wt)
    assert len(_common(asked)) == 3


def test_nested_scopes_share_the_outer_passes_memory(repo, asked):
    root, wt = repo
    with WP.pass_scope():
        WT.primary_checkout(wt)
        with WP.pass_scope():
            WT.primary_checkout(wt)
        WT.primary_checkout(wt)
    assert len(_common(asked)) == 1


def test_only_the_invariant_questions_can_be_remembered(repo):
    root, _ = repo
    with WP.pass_scope(), pytest.raises(ValueError, match="not a question whose answer"):
        WP.remembered(root, ("status", "--porcelain"), lambda: None)


def test_dispatch_once_runs_inside_a_pass_scope(monkeypatch):
    """The wiring: the `dispatch once` command opens the scope around the whole pass."""
    from seldon.commands import dispatch as CD

    seen = {}

    def body(dry_run):
        seen["in_scope"] = WP.in_pass()
        seen["dry_run"] = dry_run

    monkeypatch.setattr(CD, "_dispatch_once", body)
    from click.testing import CliRunner

    r = CliRunner().invoke(CD.dispatch_group, ["once", "--dry-run"])
    assert r.exit_code == 0, r.output
    assert seen == {"in_scope": True, "dry_run": True}
    assert not WP.in_pass()
