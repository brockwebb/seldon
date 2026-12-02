"""SEL-097 Part A: a `precedes` edge says its kind (AD-034-R48).

`reads` (a flow dependence; finish-to-start, as AD-029), `writes` (an output dependence: never at once, either first)
or `order` (no data reason; finish-to-start), after Bernstein (1966). An edge with no kind is `order`, so every edge
written before the kind existed keeps its meaning and none is rewritten. The kind is declared on the relationship in
`seldon/domain/research.yaml`, named in the After header as `<task> (reads|writes|order)`, and given to
`seldon task precede --kind`.

Layers: the declaration and the grammar (no Neo4j), then the write paths and the readiness view (Neo4j).
"""
from __future__ import annotations

import json
import os
import textwrap
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands.cc import AFTER_UNRESOLVED, cc_group
from seldon.commands.task import task_group
from seldon.core import dispatch as D
from seldon.core import precedence as P
from seldon.core.artifacts import create_artifact, open_states
from seldon.core.sync import full_replay
from seldon.domain.loader import load_domain_config, validate_relationship_properties
from tests.testdb import TEST_DATABASE

NEO4J_DB = TEST_DATABASE
RESEARCH_YAML = Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml"
STORE = "seldon_events.jsonl"

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture
def domain_config():
    return load_domain_config(RESEARCH_YAML)


# ════════════════════════════════════════════════════════════════════════ the declaration

def test_the_domain_declares_the_three_kinds_and_their_default(domain_config):
    """The vocabulary lives on the relationship; the code's names are pinned to it, so neither drifts alone."""
    kind = domain_config.get_relationship_properties("precedes")["kind"]
    assert kind.values == list(P.EDGE_KINDS) == ["reads", "writes", "order"]
    assert kind.default == P.KIND_DEFAULT == "order"
    assert kind.required is False, "an edge with no kind must stay valid: no migration rewrites them"


def test_the_schema_version_moved_for_the_new_property(domain_config):
    assert tuple(int(x) for x in domain_config.version.split(".")) >= (0, 5)


def test_the_writer_refuses_a_kind_outside_the_vocabulary(domain_config):
    validate_relationship_properties(domain_config, "precedes", {"kind": "writes", "reason": "r"})
    validate_relationship_properties(domain_config, "precedes", {"reason": "r"})   # no kind: valid, reads `order`
    with pytest.raises(ValueError, match="must be one of"):
        validate_relationship_properties(domain_config, "precedes", {"kind": "sometimes"})


def test_an_edge_with_no_kind_reads_as_order():
    assert P.edge_kind(None) == "order"
    assert P.edge_kind("") == "order"
    assert P.edge_kind("writes") == "writes"
    edge = P.PrecedesEdge(from_id="a", to_id="b", from_type="ResearchTask", to_type="ResearchTask")
    assert edge.kind is None and edge.effective_kind == "order"


# ════════════════════════════════════════════════════════════════════════ the After grammar

@pytest.mark.parametrize("kind", ["reads", "writes", "order"])
def test_the_grammar_parses_each_kind(kind):
    parsed = D.parse_after(f"2026-12-01_first ({kind})")
    assert parsed["kind"] == "refs" and parsed["error"] is None
    assert parsed["refs"] == ["2026-12-01_first"]
    assert parsed["edge_kinds"] == {"2026-12-01_first": kind}


def test_a_bare_entry_parses_as_today_with_no_kind():
    parsed = D.parse_after("`a_b`, c_d.md")
    assert parsed["refs"] == ["a_b", "c_d"]
    assert parsed["edge_kinds"] == {"a_b": None, "c_d": None}
    assert P.edge_kind(parsed["edge_kinds"]["a_b"]) == "order"


def test_kinds_mix_with_bare_entries_backticks_ids_and_cross_project_refs():
    parsed = D.parse_after("`cc_tasks/2026-12-01_a.md` (writes), abcdef12 (reads), squiddy:SQ-1 (order), b.")
    assert parsed["refs"] == ["2026-12-01_a", "abcdef12", "squiddy:SQ-1", "b"]
    assert parsed["edge_kinds"] == {"2026-12-01_a": "writes", "abcdef12": "reads", "squiddy:SQ-1": "order",
                                    "b": None}


def test_an_unknown_kind_is_refused_naming_the_entry():
    parsed = D.parse_after("a_b (writes), c_d (later)")
    assert parsed["kind"] is None
    assert "'c_d (later)'" in parsed["error"] and "'later'" in parsed["error"]
    assert "reads, writes, order" in parsed["error"]


def test_a_cross_project_writes_entry_is_refused_naming_it():
    parsed = D.parse_after("squiddy:abcd1234 (writes)")
    assert parsed["kind"] is None
    assert "'squiddy:abcd1234 (writes)'" in parsed["error"] and "cross-project" in parsed["error"]


def test_one_ref_with_two_kinds_is_refused():
    parsed = D.parse_after("a_b (writes), a_b (reads)")
    assert parsed["kind"] is None and "second kind" in parsed["error"]


def test_prose_is_still_not_a_ref():
    assert D.parse_after("after the scan")["kind"] is None
    assert D.parse_after("the tasks in §2, none else")["kind"] is None
    assert "8 or more hex" in D.parse_after("a b")["error"]


# ════════════════════════════════════════════════════════════════════════ the write paths (Neo4j)

BODY = textwrap.dedent("""\
    # CC Task — {stem}

    **Date:** 2026-12-02
    **Framework layer served (DN-005 §5 rule 1):** none.
    **Spend:** zero model calls. **Network:** none.
    {after}

    ## 1. Do the thing.
    """)


@pytest.fixture
def project(tmp_path, monkeypatch):
    p = tmp_path / "proj"
    (p / "cc_tasks").mkdir(parents=True)
    (p / STORE).write_text("", encoding="utf-8")
    (p / "seldon.yaml").write_text(yaml.safe_dump({
        "event_store": {"path": STORE},
        "neo4j": {"database": NEO4J_DB, "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687")},
        "project": {"domain": "research", "name": "t", "slug": "t"},
    }, sort_keys=False), encoding="utf-8")
    monkeypatch.chdir(p)
    return p


def _task(project, driver, domain_config, stem) -> str:
    path = project / "cc_tasks" / f"{stem}.md"
    path.write_text(BODY.format(stem=stem, after=""), encoding="utf-8")
    return create_artifact(
        project_dir=project, driver=driver, database=NEO4J_DB, domain_config=domain_config,
        artifact_type="ResearchTask",
        properties={"description": stem, "name": stem, "source_file": f"cc_tasks/{stem}.md"},
        actor="desktop", authority="accepted")


def _register(project, stem, after):
    (project / "cc_tasks" / f"{stem}.md").write_text(
        BODY.format(stem=stem, after=f"**After:** {after}"), encoding="utf-8")
    return CliRunner().invoke(cc_group, ["register", f"cc_tasks/{stem}.md", "--allow-untracked"],
                              catch_exceptions=False)


def _edges(driver) -> dict:
    with driver.session(database=NEO4J_DB) as s:
        return {e.pair: e for e in P.read_edges(s)}


def _id_of(driver, stem) -> str:
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (t:Artifact:ResearchTask {source_file: $f}) RETURN t.artifact_id AS id",
                     f=f"cc_tasks/{stem}.md").single()["id"]


@neo4j_tests
def test_register_writes_each_entrys_kind_and_a_bare_entry_none(project, neo4j_driver, domain_config):
    w = _task(project, neo4j_driver, domain_config, "2026-12-01_w")
    r = _task(project, neo4j_driver, domain_config, "2026-12-01_r")
    o = _task(project, neo4j_driver, domain_config, "2026-12-01_o")
    bare = _task(project, neo4j_driver, domain_config, "2026-12-01_bare")
    out = _register(project, "2026-12-02_next",
                    "2026-12-01_w (writes), 2026-12-01_r (reads), 2026-12-01_o (order), 2026-12-01_bare")
    assert out.exit_code == 0, out.output
    assert "(writes)" in out.output
    new = _id_of(neo4j_driver, "2026-12-02_next")
    edges = _edges(neo4j_driver)
    assert edges[(w, new)].kind == "writes"
    assert edges[(r, new)].kind == "reads"
    assert edges[(o, new)].kind == "order"
    assert edges[(bare, new)].kind is None, "a bare entry writes no kind, exactly as before R48"
    assert edges[(bare, new)].effective_kind == "order"


@neo4j_tests
def test_register_refuses_an_unknown_kind_and_writes_nothing(project, neo4j_driver, domain_config):
    _task(project, neo4j_driver, domain_config, "2026-12-01_w")
    out = _register(project, "2026-12-02_next", "2026-12-01_w (sometimes)")
    assert out.exit_code != 0
    assert AFTER_UNRESOLVED in out.output and "'2026-12-01_w (sometimes)'" in out.output
    assert _edges(neo4j_driver) == {}
    with neo4j_driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH (t:ResearchTask) RETURN count(t) AS n").single()["n"] == 1


@neo4j_tests
def test_task_precede_kind_writes_records_it(project, neo4j_driver, domain_config):
    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    result = CliRunner().invoke(task_group, ["precede", a[:8], b[:8], "--kind", "writes"])
    assert result.exit_code == 0, result.output
    assert "kind: writes" in result.output
    assert _edges(neo4j_driver)[(a, b)].kind == "writes"
    # The event carries it, so a replay rebuilds it.
    lines = [json.loads(x) for x in (project / STORE).read_text(encoding="utf-8").splitlines() if x.strip()]
    link = [e for e in lines if e["event_type"] == "link_created"]
    assert link and link[-1]["payload"]["properties"]["kind"] == "writes"


@neo4j_tests
def test_task_precede_without_kind_records_none(project, neo4j_driver, domain_config):
    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    result = CliRunner().invoke(task_group, ["precede", a[:8], b[:8]])
    assert result.exit_code == 0, result.output
    edge = _edges(neo4j_driver)[(a, b)]
    assert edge.kind is None and edge.effective_kind == "order"


@neo4j_tests
def test_task_precede_refuses_an_unknown_kind(project, neo4j_driver, domain_config):
    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    result = CliRunner().invoke(task_group, ["precede", a[:8], b[:8], "--kind", "later"])
    assert result.exit_code != 0
    assert "later" in result.output
    assert _edges(neo4j_driver) == {}


@neo4j_tests
def test_re_recording_an_edge_with_another_kind_is_refused_not_skipped(project, neo4j_driver, domain_config):
    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    assert CliRunner().invoke(task_group, ["precede", a[:8], b[:8]]).exit_code == 0
    again = CliRunner().invoke(task_group, ["precede", a[:8], b[:8], "--kind", "order"])
    assert again.exit_code == 0 and "already recorded" in again.output   # an unkinded edge IS `order`
    changed = CliRunner().invoke(task_group, ["precede", a[:8], b[:8], "--kind", "writes"])
    assert changed.exit_code != 0
    assert "already recorded as 'order'" in changed.output and "unprecede" in changed.output
    assert _edges(neo4j_driver)[(a, b)].kind is None


@neo4j_tests
def test_the_mcp_tool_records_the_kind(project, neo4j_driver, domain_config):
    from seldon.mcp_server import seldon_task_precede

    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    out = seldon_task_precede(a[:8], b[:8], project_dir=str(project), kind="reads")
    assert "kind: reads" in out, out
    assert _edges(neo4j_driver)[(a, b)].kind == "reads"


@neo4j_tests
def test_a_writes_successor_is_not_reported_waiting_but_a_reads_one_is(project, neo4j_driver, domain_config):
    """`task list` and `seldon go` read the view the dispatcher's c2 agrees with: a `writes` edge orders nothing."""
    a = _task(project, neo4j_driver, domain_config, "a")
    w = _task(project, neo4j_driver, domain_config, "w")
    r = _task(project, neo4j_driver, domain_config, "r")
    P.add_chain(project_dir=project, driver=neo4j_driver, database=NEO4J_DB, domain_config=domain_config,
                task_ids=[a, w], kind="writes")
    P.add_chain(project_dir=project, driver=neo4j_driver, database=NEO4J_DB, domain_config=domain_config,
                task_ids=[a, r], kind="reads")
    with neo4j_driver.session(database=NEO4J_DB) as s:
        view = P.precedence_view(s, open_states(domain_config, "ResearchTask"))
    assert view["waits_on"][w] == []
    assert view["waits_on"][r] == [a]
    assert (a, w) in view["pairs"], "the edge is still shown; only the wait is not"
    assert P.transition_warnings(neo4j_driver, NEO4J_DB, w, "in_progress") == []
    assert P.transition_warnings(neo4j_driver, NEO4J_DB, r, "in_progress")


@neo4j_tests
def test_the_kind_survives_a_replay(project, neo4j_driver, domain_config):
    a = _task(project, neo4j_driver, domain_config, "a")
    b = _task(project, neo4j_driver, domain_config, "b")
    c = _task(project, neo4j_driver, domain_config, "c")
    P.add_chain(project_dir=project, driver=neo4j_driver, database=NEO4J_DB, domain_config=domain_config,
                task_ids=[a, b], kind="writes")
    P.add_chain(project_dir=project, driver=neo4j_driver, database=NEO4J_DB, domain_config=domain_config,
                task_ids=[b, c])
    with neo4j_driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (n) DETACH DELETE n")
    full_replay(project, neo4j_driver, NEO4J_DB)
    edges = _edges(neo4j_driver)
    assert edges[(a, b)].kind == "writes"
    assert edges[(b, c)].kind is None
