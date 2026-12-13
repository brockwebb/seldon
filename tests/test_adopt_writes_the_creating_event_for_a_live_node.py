"""SEL-236 Part B: a live node with no creating event is adopted into the store by command (AD-040-R4).

The cases are SEL-228's and factory FAC-389's: nodes the live graph holds and the store never creates (written by raw
Cypher, or whose `artifact_created` a revert removed), with edges to nodes the store does create, and an edge whose
`link_created` sits in the store BEFORE any creation of its end, which replay drops (SEL-228 cause 2).
"""
from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from seldon.commands import artifact as ART
from seldon.core import adopt_node as AN
from seldon.core.events import _events_path, append_event, make_event, read_events
from seldon.core.replay_check import replay_check
from seldon.core.sync import full_replay

from tests.testdb import TEST_DATABASE


def _created(aid: str, atype: str = "ResearchTask", state: str = "proposed") -> dict:
    return make_event("artifact_created", "cc", "accepted",
                      {"artifact_id": aid, "artifact_type": atype, "properties": {"name": f"n-{aid[:8]}"},
                       "from_state": None, "to_state": state})


def _linked(f: str, t: str, rel: str) -> dict:
    return make_event("link_created", "cc", "accepted",
                      {"from_id": f, "to_id": t, "rel_type": rel, "properties": {}})


def _raw(session, cypher: str, **kw) -> None:
    session.run(cypher, **kw).consume()


@pytest.fixture
def world(neo4j_driver, project_dir):
    """A store that creates X and Y, replayed live; then, out of the store's path, live-only nodes L (completed, with
    a Neo4j datetime property) and M, edges L->X, Y->L and L->M, and a store line Y-[PRECEDES]->L written before any
    creation of L (it replays to nothing)."""
    x, y, l, m = (str(uuid.uuid4()) for _ in range(4))
    append_event(project_dir, _created(x, "DesignNote"))
    append_event(project_dir, _created(y))
    full_replay(project_dir, neo4j_driver, TEST_DATABASE)
    append_event(project_dir, _linked(y, l, "PRECEDES"))
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        _raw(s, "CREATE (n:Artifact:ResearchTask {artifact_id: $id, artifact_type: 'ResearchTask', "
                "state: 'completed', name: 'FAC-100', created_by: 'cc', authority: 'accepted', "
                "created_at: datetime('2026-11-29T14:07:20.319651Z'), tags: ['a', 'b']})", id=l)
        _raw(s, "CREATE (n:Artifact:DesignNote {artifact_id: $id, state: 'proposed', name: 'm'})", id=m)
        _raw(s, "MATCH (a {artifact_id: $l}), (b {artifact_id: $x}) CREATE (a)-[:CONSTRAINED_BY "
                "{created_at: datetime()}]->(b)", l=l, x=x)
        _raw(s, "MATCH (a {artifact_id: $y}), (b {artifact_id: $l}) CREATE (a)-[:PRECEDES]->(b)", y=y, l=l)
        _raw(s, "MATCH (a {artifact_id: $l}), (b {artifact_id: $m}) CREATE (a)-[:INFORMS]->(b)", l=l, m=m)
    return SimpleNamespace(x=x, y=y, l=l, m=m)


def _store_bytes(project_dir) -> bytes:
    return _events_path(project_dir).read_bytes()


def _adopt(neo4j_driver, project_dir, ids, **kw):
    return AN.adopt(project_dir, neo4j_driver, TEST_DATABASE, ids, actor="cc", reason="test: out-of-path state", **kw)


def test_replay_check_names_the_live_only_items_first(neo4j_driver, project_dir, world):
    cmp = replay_check(project_dir, neo4j_driver, TEST_DATABASE)
    assert sorted(cmp.missing_artifacts) == sorted([world.l, world.m])
    assert len(cmp.missing_edges) == 3


def test_adoption_appends_creations_then_links_and_replay_check_then_matches(neo4j_driver, project_dir, world):
    before = _store_bytes(project_dir)
    out = _adopt(neo4j_driver, project_dir, [world.l, world.m])
    assert out["refusals"] == [] and out["written"] is True
    after = _store_bytes(project_dir)
    assert after.startswith(before), "a store line was removed or reordered (AD-040-R4)"
    new = read_events(project_dir)[-len(out["append"]):]
    kinds = [e["event_type"] for e in new]
    assert kinds == ["artifact_created"] * 2 + ["link_created"] * 3
    by_id = {e["payload"]["artifact_id"]: e["payload"] for e in new if e["event_type"] == "artifact_created"}
    assert by_id[world.l]["to_state"] == "completed"
    assert by_id[world.l]["properties"]["name"] == "FAC-100"
    assert by_id[world.l]["properties"]["created_at"].startswith("2026-11-29T14:07:20.319651")
    assert by_id[world.l]["properties"]["tags"] == ["a", "b"]
    assert by_id[world.m]["artifact_type"] == "DesignNote"        # from its label: the node has no type property
    assert all(e["payload"][AN.ADOPTED_KEY] is True and e["payload"][AN.REASON_KEY] for e in new)

    cmp = replay_check(project_dir, neo4j_driver, TEST_DATABASE)
    assert cmp.error is None, cmp.error
    assert cmp.matches, cmp.summary_lines()


def test_the_live_graph_is_not_written(neo4j_driver, project_dir, world):
    def count(s):
        return s.run("MATCH (n:Artifact) OPTIONAL MATCH (n)-[r]->() RETURN count(DISTINCT n) AS n, "
                     "count(r) AS r").single()
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        was = tuple(count(s))
    _adopt(neo4j_driver, project_dir, [world.l, world.m])
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        assert tuple(count(s)) == was


def test_run_twice_it_appends_nothing_the_second_time(neo4j_driver, project_dir, world):
    _adopt(neo4j_driver, project_dir, [world.l, world.m])
    once = _store_bytes(project_dir)
    out = _adopt(neo4j_driver, project_dir, [world.l, world.m])
    assert out["append"] == [] and out["written"] is False
    assert sorted(out["already"]) == sorted([world.l, world.m])
    assert _store_bytes(project_dir) == once


def test_it_refuses_a_node_the_store_creates(neo4j_driver, project_dir, world):
    before = _store_bytes(project_dir)
    out = _adopt(neo4j_driver, project_dir, [world.x])
    assert [r["id"] for r in out["refusals"]] == [world.x]
    assert "already creates it" in out["refusals"][0]["why"]
    assert _store_bytes(project_dir) == before


def test_it_refuses_an_id_not_in_the_live_graph(neo4j_driver, project_dir, world):
    before = _store_bytes(project_dir)
    ghost = str(uuid.uuid4())
    out = _adopt(neo4j_driver, project_dir, [world.l, world.m, ghost])
    assert [r["id"] for r in out["refusals"]] == [ghost]
    assert out["written"] is False
    assert _store_bytes(project_dir) == before, "a refusal appends nothing, for the other ids either"


def test_an_edge_to_a_live_only_node_not_adopted_with_it_is_refused(neo4j_driver, project_dir, world):
    before = _store_bytes(project_dir)
    out = _adopt(neo4j_driver, project_dir, [world.l])
    assert out["refusals"] and "INFORMS" in out["refusals"][0]["why"]
    assert _store_bytes(project_dir) == before


def test_a_dry_run_appends_nothing(neo4j_driver, project_dir, world):
    before = _store_bytes(project_dir)
    out = _adopt(neo4j_driver, project_dir, [world.l, world.m], dry_run=True)
    assert len(out["append"]) == 5 and out["written"] is False
    assert _store_bytes(project_dir) == before


def test_the_command(neo4j_driver, project_dir, world, monkeypatch):
    """`seldon artifact adopt` over the same core, with `--project`; the session's driver is not closed by it."""
    shared = SimpleNamespace(session=neo4j_driver.session, close=lambda: None)
    monkeypatch.setattr(ART, "load_project_config", lambda p=None: {"neo4j": {"database": TEST_DATABASE}})
    monkeypatch.setattr(ART, "get_neo4j_driver", lambda config: shared)
    runner = CliRunner()
    args = ["adopt", world.l, world.m, "--reason", "test", "--project", str(project_dir), "--actor", "cc"]
    r = runner.invoke(ART.artifact_group, [*args, "--dry-run"])
    assert r.exit_code == 0, r.output
    assert "would append 5 line(s)" in r.output
    r = runner.invoke(ART.artifact_group, args)
    assert r.exit_code == 0, r.output
    assert "appended 5 line(s)" in r.output
    r = runner.invoke(ART.artifact_group, args)
    assert r.exit_code == 0 and "appended 0 line(s)" in r.output and "already adopted" in r.output
    r = runner.invoke(ART.artifact_group, ["adopt", world.x, "--reason", "t", "--project", str(project_dir)])
    assert r.exit_code == 1 and "nothing was appended" in r.output


def test_a_value_the_store_cannot_hold_is_refused_by_name():
    with pytest.raises(AN.AdoptError, match="x.p is a object"):
        AN.json_value(object(), "x.p")


def test_a_withdrawn_creation_is_not_a_creating_event():
    c = _created(str(uuid.uuid4()))
    w = make_event("events_discarded", "dispatcher", "accepted",
                   {"event_ids": [c["event_id"]], "withdrawn_in_store": True})
    assert AN.creating_events([c, w]) == {}
