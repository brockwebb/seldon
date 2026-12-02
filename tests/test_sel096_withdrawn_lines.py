"""SEL-096 Part C (AD-040-R4): a withdrawn task's lines in the shared store are compensated, never removed.

Under `event_store.placement: common_dir` a dispatched session writes straight to the one store in git's common
directory, so when its task ends withdrawn there is no branch copy to discard (SEL-034's discard branch). Its lines
stay; one `events_discarded` record with `withdrawn_in_store: true` names them, AD-038-R25's compensation of the live
graph runs as before, and replay skips the named lines' effects.

The property (task file, Part C step 2): replaying a store holding the withdrawn task's lines and its compensating
event gives the same graph as replaying the store without those lines. "The same graph" is every artifact's state,
type, labels and properties (wall-clock stamps aside) and every edge, read from Neo4j after each `full_replay`.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import kept_events as K
from seldon.core.artifacts import (create_artifact, create_link, remove_link, transition_state, transition_task,
                                   update_artifact)
from seldon.core.events import read_events, store_path
from seldon.core.sync import WITHDRAWN_IN_STORE_KEY, full_replay, withdrawn_ids
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, git, make_project
from tests.testdb import TEST_DATABASE as DB

pytestmark = pytest.mark.usefixtures("neo4j_available")

WT_REL = ".claude/worktrees/kept"
BRANCH = "worktree-kept"
SESSION = "child-sel096-1"
ISSUE = {"description": "d", "issue_type": "missing_content", "importance": "low", "urgency": "low",
         "detection_method": "incidental", "target": "content"}
CONFIG = {"event_store": {"path": "seldon_events.jsonl", "placement": "common_dir"}}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


def _issue(p, driver, dc, name, session_id=None):
    return create_artifact(project_dir=p, driver=driver, database=DB, domain_config=dc, artifact_type="Issue",
                           properties={**ISSUE, "name": name}, actor="cc", authority="accepted",
                           session_id=session_id)


def _setup(tmp_path, driver, dc):
    """A common_dir project: a task and an older open Issue E. The task's session, in a linked worktree, created Issue
    I, resolved E, renamed E, linked E and I to the task; then the task is withdrawn."""
    p = make_project(tmp_path, placement="common_dir")
    tid = create_artifact(project_dir=p, driver=driver, database=DB, domain_config=dc, artifact_type="ResearchTask",
                          properties={"description": "t", "name": "sel096-c-task", "source_file": "cc_tasks/kept.md"},
                          actor="desktop", authority="accepted")
    for cur, new, claim in (("proposed", "accepted", None), ("accepted", "in_progress", "dispatcher:h:1")):
        transition_task(project_dir=p, driver=driver, database=DB, domain_config=dc, artifact_id=tid,
                        current_state=cur, new_state=new, actor="dispatcher", claimed_by=claim)
    e = _issue(p, driver, dc, "older E")
    e2 = _issue(p, driver, dc, "older E2")
    create_link(project_dir=p, driver=driver, database=DB, domain_config=dc, from_id=e2, to_id=tid,
                from_type="Issue", to_type="ResearchTask", rel_type="remediated_by", actor="cc", authority="accepted")
    git(p, "worktree", "add", "-q", "-b", BRANCH, WT_REL)
    wt = p / WT_REL
    assert store_path(wt) == store_path(p)
    i = _issue(wt, driver, dc, "created by the session I", session_id=SESSION)
    transition_state(project_dir=wt, driver=driver, database=DB, domain_config=dc, artifact_id=e,
                     artifact_type="Issue", current_state="open", new_state="resolved", actor="cc",
                     authority="accepted", session_id=SESSION)
    update_artifact(project_dir=wt, driver=driver, database=DB, artifact_id=e, properties={"name": "renamed E"},
                    actor="cc", authority="accepted", session_id=SESSION)
    for frm in (e, i):
        create_link(project_dir=wt, driver=driver, database=DB, domain_config=dc, from_id=frm, to_id=tid,
                    from_type="Issue", to_type="ResearchTask", rel_type="remediated_by", actor="cc",
                    authority="accepted", session_id=SESSION)
    # A link main's log holds, removed by the session: AD-038-R25 leaves re-creating it to the operator, so no
    # compensation undoes it and only replay's skip keeps it out of the rebuilt graph's history.
    remove_link(project_dir=wt, driver=driver, database=DB, from_id=e2, to_id=tid, rel_type="remediated_by",
                actor="cc", authority="accepted", session_id=SESSION)
    transition_task(project_dir=p, driver=driver, database=DB, domain_config=dc, artifact_id=tid,
                    current_state="in_progress", new_state="withdrawn", actor="desktop",
                    terminal_reason="premise false")
    finish = {"task_id": tid, "worktree": WT_REL, "branch": BRANCH, "source_file": "cc_tasks/kept.md",
              "child_session_id": SESSION}
    return p, tid, e, e2, i, finish


def _graph(driver) -> dict:
    """The replayed graph: per artifact its labels and properties (stamps aside), and every edge."""
    with driver.session(database=DB) as s:
        nodes = {r["aid"]: (sorted(r["labels"]), {k: v for k, v in r["props"].items() if not k.endswith("_at")})
                 for r in s.run("MATCH (n:Artifact) RETURN n.artifact_id AS aid, labels(n) AS labels, "
                                "properties(n) AS props")}
        edges = sorted((r["a"], r["t"], r["b"]) for r in s.run(
            "MATCH (x:Artifact)-[r]->(y:Artifact) RETURN x.artifact_id AS a, type(r) AS t, y.artifact_id AS b"))
    return {"nodes": nodes, "edges": edges}


def _replay(tmp_path, name, lines, driver) -> dict:
    d = tmp_path / name
    d.mkdir()
    (d / "seldon_events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines), encoding="utf-8")
    full_replay(d, driver, DB)
    return _graph(driver)


def test_replay_of_the_withdrawn_lines_and_their_compensation_equals_replay_without_them(
        tmp_path, neo4j_driver, clean_test_db, dc):
    p, tid, e, e2, i, finish = _setup(tmp_path, neo4j_driver, dc)
    before = read_events(p)
    rec = W.reconcile_kept_events(p, CONFIG, neo4j_driver, DB, dc, None, finish, "session_failed")

    # One compensating record names the lines; none is removed from the store.
    assert rec[WITHDRAWN_IN_STORE_KEY] is True and rec["evidence"] is None
    after = read_events(p)
    assert [x["event_id"] for x in after[:len(before)]] == [x["event_id"] for x in before]
    (d,) = [x for x in after if x["event_type"] == K.EVENT_DISCARDED]
    withdrawn = set(d["payload"]["event_ids"])
    assert withdrawn == withdrawn_ids(after)
    # E's resolve, rename and link and E2's unlink are withdrawn; I's creation and its link are carried (a node is
    # never removed by an event).
    assert rec["count"] == 4 and rec["created"] == [i] and len(rec["carried_ids"]) == 2
    assert sorted(c["kind"] for c in rec["compensations"]) == ["transition", "unlink", "unlink", "update"]
    assert [u["from_id"] for u in rec["unreconciled"]] == [e2]

    with_lines = _replay(tmp_path, "with", after, neo4j_driver)
    without = _replay(tmp_path, "without", [x for x in after if x["event_id"] not in withdrawn], neo4j_driver)
    assert with_lines == without
    # And it is the graph the compensation left live: E open under its old name, unlinked; I closed.
    assert with_lines["nodes"][e][1]["state"] == "open" and with_lines["nodes"][e][1]["name"] == "older E"
    assert with_lines["nodes"][i][1]["state"] == "wont_fix"
    assert (e, "REMEDIATED_BY", tid) not in with_lines["edges"]
    assert (e2, "REMEDIATED_BY", tid) in with_lines["edges"]

    # The control: without the skip, the withdrawn unlink is replayed and the two rebuilds differ.
    import seldon.core.sync as SY
    real = SY.withdrawn_ids
    SY.withdrawn_ids = lambda events: set()
    try:
        unskipped = _replay(tmp_path, "unskipped", after, neo4j_driver)
    finally:
        SY.withdrawn_ids = real
    assert unskipped != without and (e2, "REMEDIATED_BY", tid) not in unskipped["edges"]

    # Idempotent: the lines are withdrawn once.
    assert W.reconcile_kept_events(p, CONFIG, neo4j_driver, DB, dc, None, finish, "session_failed") is None


def test_a_wanted_tasks_lines_in_the_shared_store_need_no_reconcile(tmp_path, neo4j_driver, clean_test_db, dc):
    p, tid, e, e2, i, finish = _setup(tmp_path, neo4j_driver, dc)
    with neo4j_driver.session(database=DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $id}) SET t.state = 'blocked'", id=tid)
    assert W.reconcile_kept_events(p, CONFIG, neo4j_driver, DB, dc, None, finish, "session_failed") is None
    assert not [x for x in read_events(p) if x["event_type"] in (K.EVENT_DISCARDED, K.EVENT_RECONCILED)]


def test_only_a_withdrawn_in_store_record_makes_replay_skip_lines():
    """Under the tracked placement a discard's lines never reached the store; its record is not a withdrawal, and
    replay of a tracked store is unchanged by this rule."""
    tracked = {"event_type": "events_discarded", "payload": {"event_ids": ["x"]}}
    shared = {"event_type": "events_discarded", "payload": {"event_ids": ["y"], WITHDRAWN_IN_STORE_KEY: True}}
    assert withdrawn_ids([tracked]) == set()
    assert withdrawn_ids([tracked, shared]) == {"y"}
