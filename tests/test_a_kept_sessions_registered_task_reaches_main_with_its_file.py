"""SEL-307 (AD-038 ADDENDUM 34): a task registered by a session whose branch is kept reaches main with its file.

arnold, 2026-12-25: ARN-012's session registered `5930a079`, the repair of Postgres, on its own branch; the branch was
kept because its gate needed Postgres. AD-038-R25 carried the registration line to main and left the file behind, so
19 passes said `source_file_missing` and neither task could move. The filing `cb542863` (squiddy REVIEW-011) is the same
shape ended by a fresh redrive. Each test plants a parent whose session, in a kept worktree, registered a child task.
Both store placements are covered: under `common_dir` the line is on main's store from the start and the gap is the same.
"""
from __future__ import annotations

import json
import os

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.config import load_project_config
from seldon.core import dispatch as D
from seldon.core import kept_events as K
from seldon.core import worktree as WT
from seldon.core.artifacts import create_artifact, create_link, transition_task
from seldon.core.events import read_events
from seldon.core.redrive import redrive
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (NEO4J_DB as DB, RESEARCH_YAML, TASK_BODY, add_task, git, make_project, register,
                                     run_cli, write_stub)

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

WT_REL = ".claude/worktrees/kept"
BRANCH = "worktree-kept"
SESSION = "child-sel307-1"
STORE = "seldon_events.jsonl"
CHILD = "cc_tasks/sel307_child.md"
ADDENDUM = "cc_tasks/sel307_child_ADDENDUM_01_more.md"
BOTH = pytest.mark.parametrize("placement", [None, "common_dir"], ids=["tracked", "common_dir"])


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _state(driver, tid):
    with driver.session(database=DB) as s:
        r = s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS state, t.terminal_reason AS why",
                  i=tid).single()
    return r["state"], r["why"]


def _records(p, kind=K.EVENT_REGISTRATIONS):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _on_main(p, rel):
    return WT.show(p, "main", rel)


def _commit_store(p):
    if git(p, "status", "--porcelain", "--", STORE, check=False).stdout.strip():
        git(p, "commit", "-q", "-m", "records", "--", STORE)


class Kept:
    """A parent whose session registered CHILD (and wrote other work) on its own branch, then was not merged."""

    def __init__(self, tmp_path, driver, dc, placement, *, after=False, committed=True, addendum=False, **opts):
        self.driver, self.dc = driver, dc
        self.p = p = make_project(tmp_path, placement=placement, **opts)
        add_task(p, "sel307_parent")
        self.parent = register(p, driver, dc, "sel307_parent", "2026-12-25T10:00:00Z")
        self.move("proposed", "accepted")
        self.move("accepted", "in_progress", claimed_by="dispatcher:h:1")
        _commit_store(p)
        git(p, "worktree", "add", "-q", "-b", BRANCH, WT_REL)
        self.wt = wt = p / WT_REL
        (wt / "out.txt").write_text("the kept session's own work\n")
        self.text = TASK_BODY.format(stem="sel307_child", extra="")
        (wt / CHILD).write_text(self.text)
        paths = ["out.txt"] + ([CHILD] if committed else [])
        if addendum:
            (wt / ADDENDUM).write_text("# more\n")
            paths.append(ADDENDUM)
        self.child = create_artifact(
            project_dir=wt, driver=driver, database=DB, domain_config=dc, artifact_type="ResearchTask",
            properties={"description": "found by the session", "name": "sel307_child", "source_file": CHILD},
            actor="cc", authority="accepted", session_id=SESSION)
        if after:
            create_link(project_dir=wt, driver=driver, database=DB, domain_config=dc, from_id=self.parent,
                        to_id=self.child, from_type="ResearchTask", to_type="ResearchTask", rel_type="precedes",
                        actor="cc", authority="accepted", session_id=SESSION)
        git(wt, "add", "--", *paths)
        git(wt, "commit", "-q", "-m", "session work", "--", *paths)
        _commit_store(wt)
        self.finish = {"task_id": self.parent, "worktree": WT_REL, "branch": BRANCH, "child_session_id": SESSION,
                       "source_file": "cc_tasks/sel307_parent.md"}

    def move(self, cur, new, **kw):
        transition_task(project_dir=self.p, driver=self.driver, database=DB, domain_config=self.dc,
                        artifact_id=self.parent, current_state=cur, new_state=new, actor="dispatcher", **kw)

    def end(self, state="blocked"):
        """The parent's end and the kept finish's own call."""
        kw = ({"block_reason": "dispatcher: stop_gate_unpassed"} if state == "blocked"
              else {"terminal_reason": "premise false"})
        self.move("in_progress", state, **kw)
        self.reconcile()
        _commit_store(self.p)

    def reconcile(self):
        W._reconcile_at_finish(self.p, load_project_config(self.p), self.driver, DB, self.dc, None, self.finish,
                               "stop_gate_unpassed")

    def once(self):
        res = run_cli(self.p, dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
        return res.output

    def clean(self):
        return git(self.p, "status", "--porcelain").stdout.strip()


@BOTH
def test_the_registered_task_is_a_candidate_on_the_pass_after_the_kept_finish(tmp_path, neo4j_driver, dc, placement):
    """arnold's case. Only the task's own files reach main, byte for byte."""
    k = Kept(tmp_path, neo4j_driver, dc, placement, addendum=True)
    k.end()
    assert _on_main(k.p, CHILD) == k.text.encode() == (k.p / CHILD).read_bytes()
    assert _on_main(k.p, ADDENDUM) == b"# more\n"
    assert _on_main(k.p, "out.txt") is None, "no other file of the kept branch reaches main"
    (rec,) = _records(k.p)
    assert rec["task_id"] == k.parent and rec["branch"] == BRANCH
    (row,) = rec["landed"]
    assert row["task_id"] == k.child and row["paths"] == [CHILD, ADDENDUM] and row["commit"]
    assert rec["withdrawn"] == [] and rec["not_landed"] == []
    assert k.clean() == ""
    write_stub(k.p, {"sel307_child": {"exit": 0}})
    out = k.once()
    assert "source_file_missing" not in out, out
    launched = [e["payload"]["task_id"] for e in read_events(k.p) if e["event_type"] == D.EVENT_LAUNCHED]
    assert launched == [k.child], out
    # The finish's step again finds nothing to do.
    k.reconcile()
    assert len(_records(k.p)) == 1


@BOTH
def test_a_task_that_names_its_parent_in_after_waits_for_it(tmp_path, neo4j_driver, dc, placement):
    k = Kept(tmp_path, neo4j_driver, dc, placement, after=True)
    k.end()
    assert _on_main(k.p, CHILD) == k.text.encode()
    out = k.once()
    assert "source_file_missing" not in out and "predecessor_unfinished" in out, out
    assert not [e for e in read_events(k.p) if e["event_type"] == D.EVENT_LAUNCHED]


@BOTH
@pytest.mark.parametrize("state", ["withdrawn", "superseded"])
def test_an_unwanted_parents_registered_task_is_withdrawn_on_record(tmp_path, neo4j_driver, dc, placement, state):
    k = Kept(tmp_path, neo4j_driver, dc, placement)
    k.end(state)
    got, why = _state(neo4j_driver, k.child)
    assert got == "withdrawn" and k.parent[:8] in why and BRANCH in why and state in why, why
    assert _on_main(k.p, CHILD) is None and not (k.p / CHILD).exists()
    (rec,) = _records(k.p)
    assert [r["task_id"] for r in rec["withdrawn"]] == [k.child] and rec["landed"] == []
    # The log projects what the graph holds.
    assert K.log_state(read_events(k.p))[k.child]["state"] == "withdrawn"


@BOTH
def test_an_unwanted_parents_task_whose_file_main_already_holds_is_left_open(tmp_path, neo4j_driver, dc, placement):
    """A hand landed it (arnold `95c4152c`): it is main's own task now."""
    k = Kept(tmp_path, neo4j_driver, dc, placement)
    (k.p / CHILD).write_text(k.text)
    git(k.p, "add", "--", CHILD)
    git(k.p, "commit", "-q", "-m", "by hand", "--", CHILD)
    k.end("withdrawn")
    assert _state(neo4j_driver, k.child)[0] == "proposed" and _records(k.p) == []


@BOTH
@pytest.mark.parametrize("tracked", [True, False], ids=["committed", "untracked"])
def test_a_file_main_holds_with_other_bytes_is_never_overwritten(tmp_path, neo4j_driver, dc, placement, tracked):
    k = Kept(tmp_path, neo4j_driver, dc, placement, addendum=True)
    (k.p / CHILD).write_text("# another text\n")
    if tracked:
        git(k.p, "add", "--", CHILD)
        git(k.p, "commit", "-q", "-m", "another", "--", CHILD)
    k.end()
    assert (k.p / CHILD).read_text() == "# another text\n"
    assert _on_main(k.p, ADDENDUM) is None, "an addendum is not joined to a text it was not written for"
    (rec,) = _records(k.p)
    (row,) = rec["not_landed"]
    assert row["task_id"] == k.child and row["path"] == CHILD and row["why"] == "main_holds_other_bytes"
    assert _state(neo4j_driver, k.child)[0] == "proposed"


def test_an_addendum_main_holds_with_other_bytes_is_said_and_the_task_still_lands(tmp_path, neo4j_driver, dc):
    k = Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    (k.p / ADDENDUM).write_text("# main's own\n")
    git(k.p, "add", "--", ADDENDUM)
    git(k.p, "commit", "-q", "-m", "another addendum", "--", ADDENDUM)
    k.end()
    (rec,) = _records(k.p)
    assert [r["paths"] for r in rec["landed"]] == [[CHILD]]
    assert [(r["path"], r["why"]) for r in rec["not_landed"]] == [(ADDENDUM, "main_holds_other_bytes")]
    assert _on_main(k.p, ADDENDUM) == b"# main's own\n"


@BOTH
def test_a_file_the_session_never_committed_is_said_on_record(tmp_path, neo4j_driver, dc, placement):
    k = Kept(tmp_path, neo4j_driver, dc, placement, committed=False)
    k.end()
    assert _on_main(k.p, CHILD) is None
    (row,) = _records(k.p)[0]["not_landed"]
    assert row["task_id"] == k.child and row["why"] == "not_on_the_branch"


@BOTH
def test_a_commit_mains_hooks_refuse_is_recorded_and_the_finish_stands(tmp_path, neo4j_driver, dc, placement, capsys):
    k = Kept(tmp_path, neo4j_driver, dc, placement)
    hook = k.p / ".githooks" / "pre-commit"
    kept_hook = hook.read_text()
    hook.write_text("#!/bin/sh\necho planted refusal >&2\nexit 1\n")
    k.move("in_progress", "blocked", block_reason="dispatcher: stop_gate_unpassed")
    k.reconcile()
    (row,) = _records(k.p)[0]["not_landed"]
    assert row["why"] == "commit_refused" and "planted refusal" in row["stderr"]
    assert "NOT landed" in capsys.readouterr().err
    assert not (k.p / CHILD).exists() and CHILD not in k.clean(), "nothing is left to dirty the tree"
    if placement is None:
        assert _records(k.p, K.EVENT_RECONCILED), "the reconcile's own record stands"
    # The hook repaired, `reconcile-kept` lands it, though no event line is left to carry.
    hook.write_text(kept_hook)
    _commit_store(k.p)
    from seldon.commands import dispatch as S
    S._emit(k.p, None, D.EVENT_LAUNCHED, {"task_id": k.parent, "source_file": k.finish["source_file"],
                                          "child_session_id": SESSION})
    S._emit(k.p, None, D.EVENT_WORKTREE_KEPT, {"task_id": k.parent, "worktree": WT_REL, "branch": BRANCH,
                                               "outcome": "stop_gate_unpassed"})
    res = run_cli(k.p, dispatch_group, ["reconcile-kept", k.parent])
    assert res.exit_code == 0, res.output
    assert _on_main(k.p, CHILD) == k.text.encode()


@BOTH
def test_a_fresh_redrive_leaves_no_task_without_its_file(tmp_path, neo4j_driver, dc, placement):
    """The filing's case (squiddy REVIEW-011): the second launch starts again from main and the first branch is left."""
    k = Kept(tmp_path, neo4j_driver, dc, placement, after=True)
    k.end()
    redrive(k.p, neo4j_driver, DB, dc, k.parent, actor="desktop")
    _commit_store(k.p)
    second = ".claude/worktrees/second"
    git(k.p, "worktree", "add", "-q", "-b", "worktree-second", second)
    assert (k.p / second / CHILD).read_text() == k.text, "the second session finds the first one's task filed"
    k.finish = {**k.finish, "worktree": second, "branch": "worktree-second", "child_session_id": "child-sel307-2"}
    k.reconcile()
    assert len(_records(k.p)) == 1, "the second kept finish has nothing of the first to bring"
    adds = git(k.p, "log", "--diff-filter=A", "--format=%h", "main", "--", CHILD).stdout.split()
    assert len(adds) == 1 and _state(neo4j_driver, k.child)[0] == "proposed"


def test_the_kept_branch_merged_by_a_regate_lands_the_file_once(tmp_path, neo4j_driver, dc):
    """End to end through the dispatcher: the parent's check fails, it is kept, the file lands; the check then passes
    and the regate merges the branch that carries the same file."""
    p = make_project(tmp_path)
    add_task(p, "sel307_parent", "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n"
                                 "- `check: test -f fix/landed.txt`\n")
    parent = register(p, neo4j_driver, dc, "sel307_parent", "2026-12-25T10:00:00Z")
    text = TASK_BODY.format(stem="sel307_child", extra="**After:** sel307_parent\n")
    write_stub(p, {"sel307_parent": {"write": {CHILD: text, "out.txt": "work\n"}, "part_complete": ["A"],
                                     "stop_hook": True, "exit": 0}})
    child = register(p, neo4j_driver, dc, "sel307_child", "2026-12-25T10:30:00Z")
    create_link(project_dir=p, driver=neo4j_driver, database=DB, domain_config=dc, from_id=parent, to_id=child,
                from_type="ResearchTask", to_type="ResearchTask", rel_type="precedes", actor="cc",
                authority="accepted")
    out = run_cli(p, dispatch_group, ["once"]).output
    assert _state(neo4j_driver, parent)[0] == "blocked", out
    assert _on_main(p, CHILD) == text.encode(), out
    (p / "fix").mkdir()
    (p / "fix" / "landed.txt").write_text("fixed\n")
    git(p, "add", "fix/landed.txt")
    git(p, "commit", "-q", "-m", "fix lands on main", "--", "fix/landed.txt")
    res = run_cli(p, dispatch_group, ["regate", parent])
    assert res.exit_code == 0 and _state(neo4j_driver, parent)[0] == "completed", res.output
    assert _on_main(p, CHILD) == text.encode() and _on_main(p, "out.txt") == b"work\n"
    adds = git(p, "log", "--diff-filter=A", "--format=%h", "main", "--", CHILD).stdout.split()
    assert len(adds) == 1, "one copy, brought once"
    assert len(_records(p)) == 1


@BOTH
def test_a_kept_branch_rebases_over_the_landed_file(tmp_path, neo4j_driver, dc, placement):
    k = Kept(tmp_path, neo4j_driver, dc, placement, addendum=True)
    k.end()
    assert WT.rebase(k.wt, "main")["ok"]
    changed = WT.changed_files(k.wt, "main", "HEAD")
    assert "out.txt" in changed and CHILD not in changed and ADDENDUM not in changed


def test_a_task_without_its_file_on_two_passes_is_raised_once(tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path)
    tid = register(p, neo4j_driver, dc, "sel307_gone", "2026-12-25T10:00:00Z")
    outs = [run_cli(p, dispatch_group, ["once"]).output for _ in range(3)]
    stuck = _records(p, D.EVENT_STUCK)
    assert [(s["task_id"], s["criterion"], s["passes"]) for s in stuck] == [(tid, "source_file_missing", 2)], outs
    assert "STUCK" not in outs[0] and "cc_tasks/sel307_gone.md is not on main" in outs[1], outs


def test_a_task_a_live_session_registered_is_not_raised(tmp_path, neo4j_driver, dc):
    """Its file is on a branch still being worked on: it comes with the merge, and nothing is stuck."""
    k = Kept(tmp_path, neo4j_driver, dc, "common_dir")
    cfg = D.load_dispatch_config(k.p)
    rows = [{"task_id": k.child, "candidate": False, "not_a_candidate_reason": "source_file_missing",
             "source_file": CHILD}]
    from seldon.commands import dispatch as S
    assert set(S._stuck_refusals(rows, S._live_trees_of(k.p, cfg))) == {k.child}
    lease = D.config_path(k.p, cfg.get("lease_dir", ".seldon/leases")) / "kept.lock"
    lease.parent.mkdir(parents=True, exist_ok=True)
    lease.write_text(json.dumps({"holder": "h:1", "pid": os.getppid(), "worktree": WT_REL}))
    assert S._stuck_refusals(rows, S._live_trees_of(k.p, cfg)) == {}
