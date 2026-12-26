"""SEL-323 (AD-040-R1, R4, R5; AD-038-R25): a project whose event store git ignores keeps what its sessions record.

arnold's `.gitignore` holds `*.jsonl`, so `seldon_events.jsonl` is in no commit. A session in a worktree wrote to a
store of its own, no merge carried it, and the removal of the merged tree deleted it: on 2026-12-26 33 of its tasks
were in the graph with no creating event. Here a merged session's lines reach main's store before its tree goes, the
tree stays when they cannot, `seldon events cut-over` takes such a store to the common directory (where the fault
cannot happen), and `seldon events uncreated` lists what was lost before, for `seldon artifact adopt`. The red run on
main is `docs/evidence/ignored_event_store/red_on_main.txt`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.artifact import artifact_group
from seldon.commands.dispatch import dispatch_group
from seldon.commands.events import events_group
from seldon.core import dispatch as D
from seldon.core import event_ref as ER
from seldon.core import kept_events as K
from seldon.core.artifacts import create_artifact, create_link
from seldon.core.events import StoreMissing, append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (NEO4J_DB as DB, RESEARCH_YAML, TASK_BODY, add_task, git, make_project, register,
                                     run_cli, task_states, wait_settled, write_stub)
from tests.test_sel103_cut_over import (NONEXCL, PARALLEL, STORE, _common_store, _cut, _origin_rev, _placement)

WT_REL = ".claude/worktrees/merged"
BRANCH = "worktree-merged"
CHILD = "cc_tasks/child.md"
#: What a stub session does here and the shared stub has no word for: register a task from its worktree, as
#: `seldon cc register` does, and leave a line that is not JSON in its store.
REGISTERS = '''if spec.get("registers"):
    from seldon.config import get_neo4j_driver
    from seldon.core.artifacts import create_artifact
    from seldon.domain.loader import load_domain_config
    d = get_neo4j_driver({{"neo4j": {{"uri": {uri!r}, "database": {db!r}}}}})
    create_artifact(project_dir=cwd, driver=d, database={db!r},
                    domain_config=load_domain_config(Path({research!r})), artifact_type="ResearchTask",
                    properties={{"description": "found", "name": "child", "source_file": spec["registers"]}},
                    actor="cc", authority="accepted")
    d.close()
    with open(cwd / "seldon_events.jsonl", "a") as fh:
        fh.write(spec.get("raw", ""))
if spec.get("append_event"):'''


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _alone(monkeypatch):
    """No API key, and the worktree mechanics without AD-037-R9's hold (as in `tests/test_sel103_cut_over.py`)."""
    from seldon.core import qc
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _note(p, stem):
    e = make_event("note_recorded", "cc", "accepted", {"stem": stem})
    append_event(p, e)
    return e["event_id"]


def _ids(p):
    return [e["event_id"] for e in read_events(p)]


def _payloads(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _seeded(tmp_path, *, track_store=False, n=3, **opts):
    """A project with `n` lines in its store; by default git ignores the store, as arnold's does."""
    p = make_project(tmp_path, track_store=track_store, union_store=track_store, **opts)
    for i in range(n):
        _note(p, f"seed{i}")
    if track_store:
        git(p, "commit", "-q", "-m", "test: seed the store", "--", STORE)
    assert git(p, "status", "--porcelain").stdout == ""
    return p


def _tree(p, *, kind=D.EVENT_FINISHED, task_id="11111111-1111-4111-8111-111111111111", **more):
    """A worktree whose session wrote one line, and main's record of how that session ended."""
    git(p, "worktree", "add", "-q", "-b", BRANCH, WT_REL)
    line = _note(p / WT_REL, "from the session")
    append_event(p, make_event(kind, "dispatcher", "accepted",
                               {"task_id": task_id, "worktree": WT_REL, "branch": BRANCH,
                                "child_session_id": "child-sel323", **more}))
    return line


# ------------------------------------------------------------------------------------------- the merged session's lines

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("raw", ["", "{cut off\n"], ids=["whole", "with_a_broken_line"])
def test_a_task_a_merged_session_registered_has_its_creating_event_on_mains_store(tmp_path, neo4j_driver, dc,
                                                                                 monkeypatch, raw):
    """arnold's case, by a real pass, supervisor, worktree, merge and removal. A line that cannot be carried keeps the
    tree, and the finish says why."""
    from tests import dispatch_scaffold
    monkeypatch.setattr(dispatch_scaffold, "STUB",
                        dispatch_scaffold.STUB.replace('if spec.get("append_event"):', REGISTERS, 1))
    p = _seeded(tmp_path, dispatch_extra=PARALLEL)
    add_task(p, "a", NONEXCL.format(touches="cc_tasks/child.md"))
    parent = register(p, neo4j_driver, dc, "a", "2026-12-26T00:00:01Z")
    write_stub(p, {"a": {"write": {CHILD: TASK_BODY.format(stem="child", extra="")}, "registers": CHILD, "raw": raw}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0 and res.output.count("launching") == 1, res.output
    wait_settled(p, neo4j_driver, ["a"])

    (fin,) = _payloads(p, D.EVENT_FINISHED)
    assert fin["outcome"] == "merged" and task_states(neo4j_driver)["a"] == "completed", fin
    with neo4j_driver.session(database=DB) as s:
        child = s.run("MATCH (t:ResearchTask {name: 'child'}) RETURN t.artifact_id AS i").single()["i"]
    created = [x["artifact_id"] for x in _payloads(p, "artifact_created")]
    assert created.count(child) == 1, "the live graph holds the task and main's store never creates it"
    (rec,) = _payloads(p, K.EVENT_RECONCILED)
    assert rec["task_id"] == parent and rec["outcome"] == "merged" and rec["count"] == len(rec["event_ids"]) == 1
    kinds = [e["event_type"] for e in read_events(p)]
    assert kinds.index(K.EVENT_RECONCILED) < kinds.index(D.EVENT_FINISHED)
    lines = fin["merge"]["event_lines"]
    assert lines["carried"] == 1
    if raw:
        assert "1 line(s)" in lines["why"] and "not JSON" in lines["why"], lines
        assert (p / fin["worktree"] / STORE).is_file()
        assert rec["malformed"] == ["{cut off"]
    else:
        assert "why" not in lines
        assert not (p / fin["worktree"]).exists()


def test_the_sweep_carries_the_lines_a_finish_left_and_only_once(tmp_path, capsys):
    """A tree merged before this was built, or by a finish that could not carry: the next sweep does."""
    p = _seeded(tmp_path)
    line = _tree(p, outcome="merged")
    (would,) = W.sweep(p, dry_run=True)
    assert would["dry_run"] and line not in _ids(p), "a dry run writes nothing"
    assert len(W.sweep(p)) == 1
    assert _ids(p).count(line) == 1
    assert not (p / WT_REL).exists()
    assert W.sweep(p) == []


def test_a_tree_stays_when_its_lines_cannot_be_written(tmp_path, monkeypatch, capsys):
    p = _seeded(tmp_path)
    line = _tree(p, outcome="merged")

    def refuse(*_a, **_k):
        raise OSError("disk full")
    with monkeypatch.context() as m:
        m.setattr(K, "append_raw", refuse)
        assert W.carry_ignored_store(p, None, "t", WT_REL, BRANCH) == {
            "carried": 0, "why": "its ignored store's lines were not carried: OSError: disk full"}
        assert W.sweep(p) == []
    assert (p / WT_REL / STORE).is_file()
    assert "kept" in capsys.readouterr().err
    assert len(W.sweep(p)) == 1 and line in _ids(p)


def test_a_tracked_store_is_left_to_git(tmp_path):
    """No line is read from a tracked store's tree here: the merge carries what was committed, and a modified store
    keeps the tree, as before."""
    p = _seeded(tmp_path, track_store=True)
    line = _tree(p, outcome="merged")
    assert K.ignored_store_lines(p, WT_REL) == []
    assert W.carry_ignored_store(p, None, "t", WT_REL, BRANCH) is None
    assert W.sweep(p) == [] and (p / WT_REL).is_dir()
    assert line not in _ids(p) and _payloads(p, K.EVENT_RECONCILED) == []


def test_an_ended_tasks_kept_tree_stays_while_it_alone_holds_lines(tmp_path, monkeypatch, capsys):
    """The kept finish reconciles; where that failed, the tree is the only copy, so the stale sweep leaves it."""
    p = _seeded(tmp_path)
    line = _tree(p, kind=D.EVENT_WORKTREE_KEPT, outcome="session_failed")
    monkeypatch.setattr(S, "_state_of", lambda *a: "completed")
    assert W.sweep_stale_kept(p, None, DB) == [] and (p / WT_REL).is_dir()
    assert "reconcile-kept 11111111" in capsys.readouterr().err
    K.append_raw(p, STORE, (p / WT_REL / STORE).read_text().splitlines())
    assert len(W.sweep_stale_kept(p, None, DB)) == 1 and not (p / WT_REL).exists()
    assert line in _ids(p)


# ------------------------------------------------------------------------------------- the cut-over of an ignored store

def test_an_ignored_store_cuts_over_and_back(tmp_path):
    p = _seeded(tmp_path)
    before, head = (p / STORE).read_bytes(), git(p, "rev-parse", "HEAD").stdout.strip()
    said = _cut(p, "--dry-run").output
    assert "ignored by git" in said and "for the first time" in said, said
    assert (p / STORE).read_bytes() == before and git(p, "rev-parse", "HEAD").stdout.strip() == head

    res = _cut(p)
    assert res.exit_code == 0, res.output
    assert _common_store(p).read_bytes() == before == ER.blob_bytes(p, ER.rev(p))
    assert not (p / STORE).exists() and _placement(p) == "common_dir"
    assert git(p, "diff", "--name-only", head, "HEAD").stdout.split() == ["seldon.yaml"]
    assert git(p, "status", "--porcelain").stdout == ""
    assert _origin_rev(tmp_path, ER.REF) == ER.rev(p)
    assert _origin_rev(tmp_path, "refs/heads/main") == git(p, "rev-parse", "HEAD").stdout.strip()

    # A session's worktree now writes the one store: the fault has nowhere to happen.
    git(p, "worktree", "add", "-q", "-b", BRANCH, WT_REL)
    line = _note(p / WT_REL, "from a session")
    assert line in _ids(p) and not (p / WT_REL / STORE).exists()

    assert "git ignores" in _cut(p, "--back", "--dry-run").output
    res = _cut(p, "--back")
    assert res.exit_code == 0, res.output
    assert (p / STORE).read_bytes().startswith(before) and line in _ids(p)
    assert _placement(p) == "working_tree"
    assert STORE not in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()
    assert git(p, "status", "--porcelain").stdout == ""
    assert "git ignores the file" in git(p, "log", "-1", "--format=%B").stdout


def test_a_dry_run_on_a_tracked_store_does_not_say_ignored(tmp_path):
    p = _seeded(tmp_path, track_store=True)
    assert "ignore" not in _cut(p, "--dry-run").output


def test_no_store_at_all_still_refuses(tmp_path):
    p = _seeded(tmp_path)
    (p / STORE).unlink()
    res = _cut(p)
    assert res.exit_code != 0 and "no store to cut over" in res.output, res.output
    assert _placement(p) == "working_tree" and ER.rev(p) is None


def test_the_cut_over_waits_for_a_worktree_that_holds_ignored_lines(tmp_path):
    p = _seeded(tmp_path)
    _tree(p, outcome="session_failed")
    res = _cut(p)
    assert res.exit_code != 0 and "merged (1)" in res.output and "reconcile-kept" in res.output, res.output
    assert _placement(p) == "working_tree"


def test_a_clone_without_the_ref_refuses_to_start_a_second_store(tmp_path):
    """The branch's history never held an ignored store, so the cut-over's commit is what says there is one."""
    p = _seeded(tmp_path)
    assert _cut(p).exit_code == 0
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(tmp_path / "origin.git"), str(clone)], check=True, capture_output=True)
    with pytest.raises(StoreMissing):
        _note(clone, "a fork")


# ------------------------------------------------------------------------------------------------- what was lost before

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_the_lost_creations_are_listed_and_adopt_takes_the_ids(tmp_path, neo4j_driver, dc):
    p = _seeded(tmp_path)

    def make(where, name, atype="ResearchTask", **props):
        return create_artifact(project_dir=where, driver=neo4j_driver, database=DB, domain_config=dc,
                               artifact_type=atype, properties={"description": name, "name": name, **props},
                               actor="cc", authority="accepted")
    kept = make(p, "kept")
    lost_store = tmp_path / "deleted_tree"
    lost_store.mkdir()
    lost, other = make(lost_store, "lost", source_file="cc_tasks/lost.md"), make(
        lost_store, "other", "Issue", issue_type="missing_content", importance="low", urgency="low",
        detection_method="audit", target="content")
    create_link(project_dir=lost_store, driver=neo4j_driver, database=DB, domain_config=dc, from_id=other, to_id=lost,
                from_type="Issue", to_type="ResearchTask", rel_type="resolved_by", actor="cc", authority="accepted")
    git(p, "worktree", "add", "-q", "-b", BRANCH, WT_REL)
    running = make(p / WT_REL, "running")
    gone = "22222222-2222-4222-8222-222222222222"
    for tid in (lost, gone):
        append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted", {"task_id": tid}))
    before = (p / STORE).read_bytes()

    out = run_cli(p, events_group, ["uncreated"]).output
    listing, command = out.split("seldon artifact adopt")
    section = {part.split(":")[0]: part for part in listing.replace("\n  ", "\r").split("\n")}
    find = lambda aid: [title for title, text in section.items() if aid in text]      # noqa: E731
    assert find(lost) == ["ResearchTask with no creating event, in the live graph"], out
    assert find(other) == ["Needed in the same call (an edge ends there, and the store does not create it either)"], out
    assert find(running) == ["Its creation is still in a linked worktree's store; not to be adopted"], out
    assert find(gone) == ["Named by events and absent from the live graph"], out
    assert kept not in out and running not in command and gone not in command
    assert "of these, launched: 1" in out
    assert (p / STORE).read_bytes() == before, "the listing writes nothing"

    ids = [w for w in command.split() if w in (lost, other)]
    assert sorted(ids) == sorted([lost, other])
    res = run_cli(p, artifact_group, ["adopt", *ids, "--reason", "test"])
    assert res.exit_code == 0, res.output
    out = run_cli(p, events_group, ["uncreated"]).output
    assert "in the live graph: 0" in out and "seldon artifact adopt" not in out, out
