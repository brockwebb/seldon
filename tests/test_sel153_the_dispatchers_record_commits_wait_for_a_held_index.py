"""SEL-153: the dispatcher's record commits wait for a held index, as a filing's commit does since SEL-149.

`cc_tasks/2026-12-05_SEL-153_the_dispatchers_record_commits_wait_for_a_held_index_as_a_filings_commit_does_since_sel149.md`.

factory, `logs/seldon_dispatch.log` line 9775: a record commit (`dispatch.commit_paths`) failed `git_add_failed` at
once on an `index.lock` another git writer held, so its lines stayed in the tracked store until a later pass. The
collision here is a real one, planted as SEL-149 plants it (`_Planted`): `<git dir>/index.lock` is written the moment
the record's `git add` returns, as a second writer would, so git itself refuses the next write. No Neo4j.
"""
from __future__ import annotations

import threading
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from tests.dispatch_scaffold import git
from tests.test_sel149_a_filing_leaves_no_registered_uncommitted_file import _Planted

STORE = "seldon_events.jsonl"


def _repo(tmp_path: Path, wait_s) -> Path:
    p = tmp_path / "repo"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@example.com")
    git(p, "config", "user.name", "t")
    (p / "seldon.yaml").write_text(yaml.safe_dump({"filings": {"index_lock_wait_s": wait_s}}), encoding="utf-8")
    (p / STORE).write_text('{"event": "first"}\n', encoding="utf-8")
    git(p, "add", "seldon.yaml", STORE)
    git(p, "commit", "-q", "-m", "init")
    with (p / STORE).open("a", encoding="utf-8") as fh:
        fh.write('{"event": "second"}\n')
    return p


def _status(p: Path) -> str:
    return git(p, "status", "--porcelain", "--untracked-files=all").stdout


def test_reproduction_a_record_commit_that_meets_a_held_index_waits_and_commits(tmp_path, monkeypatch):
    """The incident, planted: the lock is held 0.6 s after the record's add. Before SEL-153 the commit failed at
    once (`git_commit_failed`, or `git_add_failed` when the add met it) and the store's lines stayed uncommitted."""
    repo = _repo(tmp_path, 30)
    planted = _Planted(monkeypatch, D, "git", repo, STORE, hold_s=0.6)
    try:
        out = D.commit_paths(repo, [STORE], "record: planted")
    finally:
        planted.done()
    assert out["committed"], f"the record commit gave up on a lock held 0.6 s: {out}; tree: {_status(repo)!r}"
    assert _status(repo) == ""
    assert planted.count("commit") >= 2, "the first commit met the lock and a later one landed"


def test_the_wait_is_bounded_by_filings_index_lock_wait_s_and_the_index_is_left_as_found(tmp_path, monkeypatch):
    """Past the project's `filings.index_lock_wait_s` the commit gives up; the unstage after it waits for the index
    too (SEL-149's rule for the filer's side), so the store is left modified, never staged."""
    repo = _repo(tmp_path, 0.4)
    planted = _Planted(monkeypatch, D, "git", repo, STORE, until_failed="reset")
    try:
        out = D.commit_paths(repo, [STORE], "record: bounded")
    finally:
        planted.done()
    assert not out["committed"] and out["reason"] == "git_commit_failed", out
    assert "index.lock" in out["stderr"], out
    assert planted.count("commit") >= 2, "the commit waited for the index before giving up"
    assert planted.released_on and planted.released_on[0] == "reset", "the unstage met the lock"
    assert planted.count("reset") >= 2, "the unstage waited for the index and tried again"
    assert _status(repo) == f" M {STORE}\n", "modified, not staged"


def test_a_deletion_waits_for_a_held_index(tmp_path, monkeypatch):
    """`rm --cached` for a caller's deletions waits too: the lock is held when the call starts and freed 0.6 s in."""
    repo = _repo(tmp_path, 30)
    (repo / "gone.md").write_text("x\n", encoding="utf-8")
    git(repo, "add", "gone.md")
    git(repo, "commit", "-q", "-m", "gone")
    (repo / "gone.md").unlink()
    lock = repo / ".git" / "index.lock"
    lock.write_text("", encoding="utf-8")
    timer = threading.Timer(0.6, lambda: lock.unlink(missing_ok=True))
    timer.daemon = True
    calls = []
    real = D.git

    def counting(d, *args):
        r = real(d, *args)
        calls.append((args[0] if args else "", r.returncode))
        return r
    monkeypatch.setattr(D, "git", counting)
    timer.start()
    try:
        out = D.commit_paths(repo, ["gone.md"], "record: deletion", deletions=("gone.md",))
    finally:
        timer.join(timeout=30)
        lock.unlink(missing_ok=True)
    assert out["committed"], f"{out}; tree: {_status(repo)!r}"
    assert sum(1 for v, rc in calls if v == "rm" and rc != 0) >= 1, "the deletion met the lock and waited"
    assert git(repo, "cat-file", "-e", "HEAD:gone.md", check=False).returncode != 0


def test_a_failure_that_is_not_the_index_lock_returns_at_once(tmp_path, monkeypatch):
    """A hook's refusal is the same on every try: one commit, then the path is unstaged."""
    repo = _repo(tmp_path, 30)
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho refused-by-hook >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    calls = []
    real = D.git

    def counting(d, *args):
        r = real(d, *args)
        calls.append(args[0] if args else "")
        return r
    monkeypatch.setattr(D, "git", counting)
    out = D.commit_paths(repo, [STORE], "record: hooked")
    assert not out["committed"] and out["reason"] == "git_commit_failed", out
    assert "refused-by-hook" in out["stderr"]
    assert calls.count("commit") == 1, calls
    assert _status(repo) == f" M {STORE}\n"


def test_a_malformed_bound_is_refused_loudly(tmp_path):
    """A bound that is not seconds is a configuration error, named, as a filing names it (`filing.settings`)."""
    from seldon.core.filing import FilingError
    repo = _repo(tmp_path, "soon")
    with pytest.raises(FilingError, match="index_lock_wait_s"):
        D.commit_paths(repo, [STORE], "record: malformed")
