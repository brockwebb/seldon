"""SEL-134, answering factory filing bc29d19c: the Stop gate judges the tree's dirt after its checks have run.

squiddy REVIEW-006-F1 (`28f6ff9e`) ended on 2026-12-02 with a clean tree and its Stop gate passed, and the merge round
then refused it `uncommitted_changes: kit/ledger/passes.jsonl`. The dirt was written by the Stop gate itself: a Part
check (`python -m squiddy.kitpass record-pass --checkout .`) appended a line to a tracked ledger, and the gate had read
the tree (`_session_dirt`, SEL-052) before it ran the checks. A post-condition is read after the action it guards.

Driven as `tests/test_sel052_stop_gate_dirt.py` drives the hook: the command line from the launch settings, the
hook's JSON on stdin, a dispatched branch worktree as the session's tree. No model call, no Neo4j.
"""
from __future__ import annotations

import sys

from tests.dispatch_scaffold import git
from tests.test_friction002_stop_hook_gate import _part_complete, _records, _stop, project  # noqa: F401
from seldon.core import stations as Q

#: A check that passes and appends a line to the tracked ledger, as `kitpass record-pass` did.
WRITER = f"{sys.executable} -c \"print('pass', file=open('ledger.txt', 'a'))\""
#: A check that passes and writes nothing.
READER = f"{sys.executable} -c pass"


def _task(p, *checks):
    lines = "\n".join(f"- `check: {c}`" for c in checks)
    (p / "cc_tasks" / "t.md").write_text(
        "# T\n\n**Date:** 2026-12-04\n**Spend:** est. 1000000 tokens. **Network:** none.\n**Parts:** A 1.\n\n"
        f"## Part A: the work\n\nAcceptance:\n{lines}\n", encoding="utf-8")


def _worktree(p):
    """A dispatched branch worktree whose tree is clean, holding a tracked ledger."""
    wt = p / ".claude" / "worktrees" / "w"
    git(p, "worktree", "add", "-q", "-b", "worktree-w", str(wt))
    (wt / "ledger.txt").write_text("first\n", encoding="utf-8")
    git(wt, "add", "ledger.txt")
    git(wt, "commit", "-q", "-m", "the ledger")
    return wt


def _gate(p):
    return _records(p, Q.EVENT_STOP_GATE)[-1]["payload"]


def test_a_check_that_writes_a_tracked_file_fails_the_gate_and_is_named(project):
    _task(project, READER, WRITER)
    wt = _worktree(project)
    _part_complete(project, "A")
    decision = _stop(project, cwd=wt)
    assert decision is not None and decision["decision"] == "block", decision
    reason = decision["reason"]
    assert WRITER in reason and "ledger.txt" in reason, reason
    gate = _gate(project)
    assert gate["verdict"] == "block"
    assert gate["dirt"] == ["ledger.txt"]
    assert gate["dirt_by_check"] == [{"part": "A", "command": WRITER, "paths": ["ledger.txt"]}], \
        "the second check wrote the line, so it alone is named"
    assert gate["dirt_before"] == []
    assert any(WRITER in f for f in gate["failed"]), gate["failed"]
    assert all(c["outcome"] == "pass" for c in gate["parts"][0]["checks"]), "the check itself passed"


def test_a_writing_check_past_the_band_is_held_like_a_failing_check(project):
    """A writing check is a failure like a failing check at any spend: SEL-170 removed the gate's spend ceiling (the
    band since SEL-158, the estimate times 1.2 before it), so past the scaffold's 55M band the session is still
    refused, the writing check is named, and no stop is written."""
    from tests.test_friction002_stop_hook_gate import _usage
    _task(project, WRITER)
    project.joinpath("cc_tasks", "t.md").write_text(
        project.joinpath("cc_tasks", "t.md").read_text().replace("1000000 tokens", "1000 tokens"), encoding="utf-8")
    wt = _worktree(project)
    _part_complete(project, "A")
    _usage(project, 55_000_000)
    decision = _stop(project, cwd=wt)
    assert decision is not None and decision["decision"] == "block", decision
    gate = _gate(project)
    assert gate["verdict"] == "block"
    assert any(WRITER in f for f in gate["failed"]), gate["failed"]
    assert not _records(project, Q.EVENT_SESSION_STOP)


def test_a_check_that_writes_nothing_leaves_the_answer_unchanged(project):
    """The negative control (AD-038-R6)."""
    _task(project, READER)
    wt = _worktree(project)
    _part_complete(project, "A")
    assert _stop(project, cwd=wt) is None
    gate = _gate(project)
    assert gate["verdict"] == "pass" and gate["dirt"] == [] and gate["dirt_by_check"] == []


def test_dirt_present_before_the_checks_is_reported_as_before_without_naming_a_check(project):
    _task(project, READER)
    wt = _worktree(project)
    (wt / "stray.txt").write_text("x\n", encoding="utf-8")
    _part_complete(project, "A")
    decision = _stop(project, cwd=wt)
    assert decision is not None and decision["decision"] == "block", decision
    assert "commit or remove before ending: stray.txt" in decision["reason"], decision["reason"]
    assert READER not in decision["reason"].split("Part tree:")[-1]
    gate = _gate(project)
    assert gate["dirt"] == ["stray.txt"] and gate["dirt_before"] == ["stray.txt"] and gate["dirt_by_check"] == []


def test_both_kinds_of_dirt_are_reported_each_as_its_own(project):
    _task(project, WRITER)
    wt = _worktree(project)
    (wt / "stray.txt").write_text("x\n", encoding="utf-8")
    _part_complete(project, "A")
    decision = _stop(project, cwd=wt)
    reason = decision["reason"]
    assert "commit or remove before ending: stray.txt" in reason and WRITER in reason, reason
    gate = _gate(project)
    assert gate["dirt"] == ["ledger.txt", "stray.txt"]
    assert gate["dirt_by_check"] == [{"part": "A", "command": WRITER, "paths": ["ledger.txt"]}]


def test_outside_a_dispatched_worktree_dirt_is_not_judged(project):
    _task(project, WRITER)
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    (project / "ledger.txt").write_text("first\n", encoding="utf-8")
    git(project, "add", "ledger.txt")
    git(project, "commit", "-q", "-m", "the ledger")
    _part_complete(project, "A")
    assert _stop(project, cwd=project) is None
    gate = _gate(project)
    assert gate["verdict"] == "pass" and "dirt" not in gate and "dirt_by_check" not in gate
