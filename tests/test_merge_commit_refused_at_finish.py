"""SEL-143 (factory filing a9104ae4, AD-037-R31): a session branch carrying a merge commit is refused at its own finish.

Twice a coordinator's replay landed a kept branch by MERGING it into the session branch and resolving the conflict
in the merge commit (SEL-045R round three, 2026-11-24; SEL-099 ADDENDUM 01's replay, 2026-12-02, merge commit
`9a2c5394`). Both Stop gates passed; the merge round's plain `git rebase <main>` (`worktree.rebase`) then dropped the
merge commit, replayed the kept branch's commits one by one, met the conflict the merge had resolved, and blocked the
task `rebase_conflict` after the session's tokens were spent. git-rebase(1): "By default, a rebase will simply drop
merge commits from the todo list". The Stop gate and `seldon dispatch part-complete` now read the merge round's own
range (`git merge-base HEAD <main>`..HEAD) and refuse a merge commit in it, naming the commit and the remedy.
"""
from __future__ import annotations

from pathlib import Path

from seldon.commands.dispatch import dispatch_group
from seldon.core import stations as Q
from seldon.core import worktree as WT
from seldon.core.events import read_events
from tests.dispatch_scaffold import git, run_cli
from tests.test_friction002_stop_hook_gate import _records, _stop, project  # noqa: F401


def _commit(tree: Path, path: str, text: str, msg: str) -> str:
    (tree / path).write_text(text, encoding="utf-8")
    git(tree, "add", path)
    git(tree, "commit", "-q", "-m", msg)
    return git(tree, "rev-parse", "HEAD").stdout.strip()


def _commit_fixture(p: Path) -> None:
    """The fixture's task file and log are untracked; commit them so main is a clean base for a worktree."""
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "fixture", check=False)


def _worktree(p: Path, name: str = "w") -> Path:
    wt = p / ".claude" / "worktrees" / name
    git(p, "worktree", "add", "-q", "-b", f"worktree-{name}", str(wt))
    return wt


def _side_branch_merged_into(wt: Path, p: Path) -> str:
    """A side branch with one commit, merged into the session branch with `--no-ff`; returns the merge commit."""
    git(p, "branch", "side", "main")
    side = p / ".claude" / "worktrees" / "side"
    git(p, "worktree", "add", "-q", str(side), "side")
    _commit(side, "side.txt", "side\n", "side work")
    _commit(wt, "own.txt", "own\n", "the session's own work")
    git(wt, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    return git(wt, "rev-parse", "HEAD").stdout.strip()


# ------------------------------------------------------------------------------------------------ the reading

def test_merge_commits_names_only_merges_past_the_fork(project):
    _commit_fixture(project)
    # main's own history carries a merge commit before the launch: it is not the session's.
    git(project, "checkout", "-q", "-b", "old", "main")
    _commit(project, "old.txt", "old\n", "old work")
    git(project, "checkout", "-q", "main")
    git(project, "merge", "-q", "--no-ff", "-m", "main's own merge", "old")
    wt = _worktree(project)
    assert WT.branch_merge_commits(wt, "main") == [], "a merge at or before the fork is main's history"
    merge = _side_branch_merged_into(wt, project)
    got = WT.branch_merge_commits(wt, "main")
    assert [m["sha"] for m in got] == [merge]
    assert got[0]["short"] == merge[:len(got[0]["short"])] and got[0]["subject"] == "merge side"


def test_the_refusal_message_names_the_commit_and_the_remedy():
    msg = Q.merge_commit_refusal([{"sha": "9a2c5394" + "0" * 32, "short": "9a2c5394", "subject": "merge kept"}],
                                 "main")
    assert "9a2c5394" in msg and "merge kept" in msg
    assert "cherry-pick" in msg and "squash" in msg and "git rebase" in msg


# ------------------------------------------------------------------------------------------------ the Stop gate

def test_the_stop_gate_refuses_a_branch_carrying_a_merge_commit(project):
    _commit_fixture(project)
    wt = _worktree(project)
    merge = _side_branch_merged_into(wt, project)
    decision = _stop(project, cwd=wt)
    assert decision is not None and decision["decision"] == "block", decision
    assert merge[:8] in decision["reason"] and "squash" in decision["reason"], decision["reason"]
    gate = _records(project, Q.EVENT_STOP_GATE)[-1]["payload"]
    assert gate["verdict"] == "block"
    assert [m["sha"] for m in gate["merge_commits"]] == [merge]

    # The remedy: the same work as replayed commits. The session's own commit and the side commit, linear.
    git(wt, "reset", "-q", "--hard", "HEAD^1")
    git(wt, "cherry-pick", "side")
    assert _stop(project, cwd=wt) is None
    gate = _records(project, Q.EVENT_STOP_GATE)[-1]["payload"]
    assert gate["verdict"] == "pass" and gate["merge_commits"] == []


def test_a_linear_branch_passes_exactly_as_before(project):
    """The negative control (AD-038-R6)."""
    _commit_fixture(project)
    wt = _worktree(project)
    _commit(wt, "made.txt", "x\n", "the work")
    assert _stop(project, cwd=wt) is None
    gate = _records(project, Q.EVENT_STOP_GATE)[-1]["payload"]
    assert gate["verdict"] == "pass" and gate["merge_commits"] == []


def test_the_primary_checkout_is_not_judged(project):
    """Outside a dispatched branch worktree there is no merge round to drop a merge: not judged (None)."""
    _commit_fixture(project)
    git(project, "checkout", "-q", "-b", "x", "main")
    _commit(project, "x.txt", "x\n", "x")
    git(project, "checkout", "-q", "main")
    git(project, "merge", "-q", "--no-ff", "-m", "merge x", "x")
    assert _stop(project) is None
    assert "merge_commits" not in _records(project, Q.EVENT_STOP_GATE)[-1]["payload"]


# ------------------------------------------------------------------------------------------------ part-complete

def test_part_complete_refuses_a_branch_carrying_a_merge_commit(project):
    _commit_fixture(project)
    wt = _worktree(project)
    merge = _side_branch_merged_into(wt, project)
    out = run_cli(wt, dispatch_group, ["part-complete", "--part", "A", "--task", "t"])
    assert out.exit_code != 0, out.output
    assert merge[:8] in out.output and "squash" in out.output, out.output
    assert not [e for e in read_events(project) if e["event_type"] == Q.EVENT_PART_COMPLETE], \
        "a refused Part is not recorded complete"


def test_part_complete_on_a_linear_branch_records_as_before(project):
    _commit_fixture(project)
    wt = _worktree(project)
    _commit(wt, "made.txt", "x\n", "the work")
    out = run_cli(wt, dispatch_group, ["part-complete", "--part", "A", "--task", "t"])
    assert out.exit_code == 0, out.output
    assert len([e for e in read_events(project) if e["event_type"] == Q.EVENT_PART_COMPLETE]) == 1


# ------------------------------------------------------------------------------------------------ the filing's case

def test_the_filings_case_is_refused_at_the_finish_not_blocked_after_the_round(project):
    """A kept branch and main both change `seldon.yaml`-like `conf.txt`; the session merges the kept branch and
    resolves the conflict in the merge commit. Before SEL-143 the gate passed and the round's rebase onto a moved
    main met the conflict again (`rebase_conflict`). Now the finish refuses it, and the replayed form passes the gate
    and rebases clean."""
    _commit_fixture(project)
    _commit(project, "conf.txt", "a: 1\n", "conf")
    git(project, "branch", "kept", "main")
    kept = project / ".claude" / "worktrees" / "kept"
    git(project, "worktree", "add", "-q", str(kept), "kept")
    _commit(kept, "conf.txt", "a: 1\nkept: 1\n", "kept's line")
    _commit(project, "conf.txt", "a: 1\nmain: 1\n", "main's line (SEL-102's, in the filing)")
    wt = _worktree(project)
    r = git(wt, "merge", "-q", "-m", "merge kept", "kept", check=False)
    assert r.returncode != 0, "the merge must conflict for the reproduction to hold"
    (wt / "conf.txt").write_text("a: 1\nmain: 1\nkept: 1\n", encoding="utf-8")
    git(wt, "add", "conf.txt")
    git(wt, "commit", "-q", "--no-edit")
    merge = git(wt, "rev-parse", "HEAD").stdout.strip()

    # What the round did before: main moves (the dispatcher's own record commit), the plain rebase drops the merge.
    _commit(project, "record.txt", "r\n", "the dispatcher's record commit")
    probe = _worktree(project, "probe")
    git(probe, "reset", "-q", "--hard", merge)
    rb = WT.rebase(probe, git(project, "rev-parse", "main").stdout.strip())
    assert rb["ok"] is False and rb["conflicts"] == ["conf.txt"], rb

    # Now the finish refuses it, naming the merge.
    decision = _stop(project, cwd=wt)
    assert decision is not None and decision["decision"] == "block" and merge[:8] in decision["reason"], decision

    # The remedy the message gives: replay the kept branch's commits, resolving once.
    git(wt, "reset", "-q", "--hard", "HEAD^1")
    r = git(wt, "cherry-pick", "kept", check=False)
    assert r.returncode != 0
    (wt / "conf.txt").write_text("a: 1\nmain: 1\nkept: 1\n", encoding="utf-8")
    git(wt, "add", "conf.txt")
    git(wt, "-c", "core.editor=true", "cherry-pick", "--continue")
    assert _stop(project, cwd=wt) is None
    rb = WT.rebase(wt, git(project, "rev-parse", "main").stdout.strip())
    assert rb["ok"] is True, rb
    assert (wt / "conf.txt").read_text(encoding="utf-8") == "a: 1\nmain: 1\nkept: 1\n", "the resolution survives"
