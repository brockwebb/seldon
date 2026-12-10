"""SEL-206: the evidence commit on the primary (`dispatch_worktree.commit_paths_on_main`) waits for a held index, as
the record commits do since SEL-153 and a filing's commit since SEL-149.

`cc_tasks/2026-12-09_SEL-206_the_gate_evidence_commit_on_the_primary_waits_for_a_held_index_as_the.md`.

DIAG-004 episode E5 (factory, 2026-12-05 04:13Z, 653 s, eight tasks refused): a file left STAGED after two git writers
met on the index. `commit_paths_on_main` was the last committer on the primary that ran a plain `git add` and
`git commit`: on a held `index.lock` it gave up at once, and when the add had succeeded nothing unstaged the file.
The collision is planted as SEL-149 plants it (`_Planted`): `<git dir>/index.lock` is written the moment the evidence
file's `git add` returns, as a second writer would, so git itself refuses the next write. No Neo4j.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from seldon.commands import dispatch_worktree as DW
from seldon.core import worktree as WT
from tests.dispatch_scaffold import git
from tests.test_sel149_a_filing_leaves_no_registered_uncommitted_file import _Planted

EVIDENCE = "docs/evidence/kept_events/planted.jsonl"


def _repo(tmp_path: Path, wait_s) -> Path:
    p = tmp_path / "repo"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@example.com")
    git(p, "config", "user.name", "t")
    (p / "seldon.yaml").write_text(yaml.safe_dump({"filings": {"index_lock_wait_s": wait_s}}), encoding="utf-8")
    git(p, "add", "seldon.yaml")
    git(p, "commit", "-q", "-m", "init")
    ev = p / EVIDENCE
    ev.parent.mkdir(parents=True)
    ev.write_text('{"event": "discarded"}\n', encoding="utf-8")
    return p


def _status(p: Path) -> str:
    return git(p, "status", "--porcelain", "--untracked-files=all").stdout


def test_reproduction_an_evidence_commit_that_meets_a_held_index_waits_and_commits(tmp_path, monkeypatch):
    """E5's mechanism, planted: the lock is held 0.6 s after the evidence's add. Before SEL-206 the commit failed at
    once (`index.lock': File exists`) and the evidence file was left staged on the primary."""
    repo = _repo(tmp_path, 30)
    planted = _Planted(monkeypatch, WT, "git", repo, EVIDENCE, hold_s=0.6)
    try:
        out = DW.commit_paths_on_main(repo, [EVIDENCE], "evidence: planted")
    finally:
        planted.done()
    assert out["committed"], f"the evidence commit gave up on a lock held 0.6 s: {out}; tree: {_status(repo)!r}"
    assert _status(repo) == ""
    assert planted.count("commit") >= 2, "the first commit met the lock and a later one landed"
    assert git(repo, "cat-file", "-e", f"HEAD:{EVIDENCE}", check=False).returncode == 0


def test_the_wait_is_bounded_and_the_evidence_is_left_unstaged(tmp_path, monkeypatch):
    """Past the project's `filings.index_lock_wait_s` the commit gives up; the unstage after it waits for the index
    too, so the evidence file is left untracked, never staged (a staged file is what c7 refuses as edited)."""
    repo = _repo(tmp_path, 0.4)
    planted = _Planted(monkeypatch, WT, "git", repo, EVIDENCE, until_failed="reset")
    try:
        out = DW.commit_paths_on_main(repo, [EVIDENCE], "evidence: bounded")
    finally:
        planted.done()
    assert not out["committed"] and out["reason"] == "git_failed", out
    assert "index.lock" in out["stderr"], out
    assert planted.count("commit") >= 2, "the commit waited for the index before giving up"
    assert planted.released_on and planted.released_on[0] == "reset", "the unstage met the lock"
    assert planted.count("reset") >= 2, "the unstage waited for the index and tried again"
    assert _status(repo) == f"?? {EVIDENCE}\n", "left untracked, not staged"


def test_a_failure_that_is_not_the_index_lock_returns_at_once(tmp_path, monkeypatch):
    """A pre-commit hook's refusal is the same on every try: one commit, then the path is unstaged."""
    repo = _repo(tmp_path, 30)
    hook = repo / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho refused-by-hook >&2\nexit 1\n", encoding="utf-8")
    hook.chmod(0o755)
    calls = []
    real = WT.git

    def counting(d, *args):
        r = real(d, *args)
        calls.append(args[0] if args else "")
        return r
    monkeypatch.setattr(WT, "git", counting)
    out = DW.commit_paths_on_main(repo, [EVIDENCE], "evidence: hooked")
    assert not out["committed"] and out["reason"] == "git_failed", out
    assert "refused-by-hook" in out["stderr"]
    assert calls.count("commit") == 1, calls
    assert _status(repo) == f"?? {EVIDENCE}\n"
