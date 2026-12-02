"""SEL-085: a review finding's trace link is written once, and a duplicate already in the store is collapsed through it.

`cc_tasks/2026-12-01_SEL-085_review005_f03_and_f04_are_linked_to_ad034_r44_and_the_second_remediated_by_edge_is_traced.md`.

REVIEW-005 created F-03 to F-09 with `REMEDIATED_BY` SEL-081 already set (`seldon_events.jsonl` lines 16492-16504,
session fe0d9d2a). SEL-081 then ran `seldon issue update --remediated-by <SEL-081>` on each (lines 16755-16783,
session d16f64e3), and `plan_trace_writes` planned the link again although the graph held it: seven Issues, each with
two `REMEDIATED_BY` edges to one task. W3C PROV-O has one generating activity per entity; a repeated assertion adds
nothing and doubles a count.

A. `seldon issue update` (and `issue create`) plans no link that the Issue already has, nor one named twice in a call.
B. `seldon issue dedupe-links` collapses a repeated edge to one, through the event store: a `link_removed` then one
   `link_created`, so a replay of the store gives the same single edge as the live graph.
"""
from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from seldon.commands.issue import issue_group
from seldon.core.sync import full_replay
from tests.test_sel021_review_findings import (  # noqa: F401  (cli_project and domain_config are fixtures)
    NEO4J_DB, TEST_REF, _decision, _finding, _ledger, _link, _task, _test_script, cli_project, domain_config,
)

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _edge_counts(driver, issue_id) -> dict:
    with driver.session(database=NEO4J_DB) as s:
        return {(r["rel"], r["to"]): r["n"] for r in s.run(
            "MATCH (i:Artifact:Issue {artifact_id: $id})-[r]->(t:Artifact) "
            "RETURN type(r) AS rel, t.artifact_id AS to, count(r) AS n", id=issue_id).data()}


def _link_events(project_dir, issue_id) -> list[tuple]:
    out = []
    for line in _ledger(project_dir):
        e = json.loads(line)
        p = e.get("payload", {})
        if e["event_type"] in ("link_created", "link_removed") and p.get("from_id") == issue_id:
            out.append((e["event_type"], p["rel_type"].upper(), p["to_id"]))
    return out


# ══════════════════════════════════════════════════════════════════════════════
# Part A: a link already present is not planned again
# ══════════════════════════════════════════════════════════════════════════════

@neo4j_tests
def test_sel085_update_naming_links_the_issue_already_has_adds_no_edge_and_no_event(
        neo4j_driver, cli_project, domain_config):
    iid = _finding(cli_project, neo4j_driver, domain_config)
    tid = _task(cli_project, neo4j_driver, domain_config)
    did = _decision(cli_project, neo4j_driver, domain_config)
    sid = _test_script(cli_project, neo4j_driver, domain_config)
    args = ["update", iid, "--disposition", "fixed", "--remediated-by", tid, "--verified-by", TEST_REF,
            "--changes", "test:AD-900-R1"]
    first = CliRunner().invoke(issue_group, args)
    assert first.exit_code == 0, first.output
    events_after_first = _link_events(cli_project, iid)

    second = CliRunner().invoke(issue_group, args)
    assert second.exit_code == 0, second.output
    assert "already present" in second.output
    assert _edge_counts(neo4j_driver, iid) == {
        ("REMEDIATED_BY", tid): 1, ("VERIFIED_BY", sid): 1, ("CHANGES", did): 1}
    assert _link_events(cli_project, iid) == events_after_first


@neo4j_tests
def test_sel085_update_naming_one_task_twice_in_one_call_adds_one_edge(neo4j_driver, cli_project, domain_config):
    iid = _finding(cli_project, neo4j_driver, domain_config)
    tid = _task(cli_project, neo4j_driver, domain_config)
    ok = CliRunner().invoke(issue_group, ["update", iid, "--remediated-by", tid, "--remediated-by", tid[:8]])
    assert ok.exit_code == 0, ok.output
    assert _edge_counts(neo4j_driver, iid) == {("REMEDIATED_BY", tid): 1}
    assert _link_events(cli_project, iid) == [("link_created", "REMEDIATED_BY", tid)]


@neo4j_tests
def test_sel085_create_naming_the_same_test_twice_creates_one_script_and_one_edge(
        neo4j_driver, cli_project, domain_config):
    ok = CliRunner().invoke(issue_group, [
        "create", "--description", "a finding", "--type", "review_finding", "--importance", "medium", "--urgency", "medium",
        "--detection", "review", "--target", "code", "--found-in", "factory:reviews/x.md#1",
        "--verified-by", TEST_REF, "--verified-by", TEST_REF])
    assert ok.exit_code == 0, ok.output
    with neo4j_driver.session(database=NEO4J_DB) as s:
        rows = s.run("MATCH (i:Artifact:Issue)-[r:VERIFIED_BY]->(t:Artifact:Script) RETURN count(r) AS n, "
                     "count(DISTINCT t) AS scripts").single()
    assert (rows["n"], rows["scripts"]) == (1, 1)


# ══════════════════════════════════════════════════════════════════════════════
# Part B: a duplicate already in the store is collapsed through it
# ══════════════════════════════════════════════════════════════════════════════

@neo4j_tests
def test_sel085_dedupe_links_collapses_a_repeated_edge_and_a_replay_agrees(neo4j_driver, cli_project, domain_config):
    iid = _finding(cli_project, neo4j_driver, domain_config)
    tid = _task(cli_project, neo4j_driver, domain_config)
    sid = _test_script(cli_project, neo4j_driver, domain_config)
    _link(cli_project, neo4j_driver, domain_config, iid, tid, "ResearchTask", "remediated_by")
    _link(cli_project, neo4j_driver, domain_config, iid, tid, "ResearchTask", "remediated_by")
    _link(cli_project, neo4j_driver, domain_config, iid, sid, "Script", "verified_by")
    # SEL-101 (REVIEW-008 F-13): `link_created` now projects idempotently, so the second line above adds no edge. The
    # copy `dedupe-links` exists to repair is one an older projection (`CREATE`) left in the graph: planted as that.
    assert _edge_counts(neo4j_driver, iid)[("REMEDIATED_BY", tid)] == 1
    with neo4j_driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (i:Artifact {artifact_id: $i}), (t:Artifact {artifact_id: $t}) CREATE (i)-[:REMEDIATED_BY]->(t)",
              i=iid, t=tid)
    assert _edge_counts(neo4j_driver, iid)[("REMEDIATED_BY", tid)] == 2
    before = _link_events(cli_project, iid)

    ok = CliRunner().invoke(issue_group, ["dedupe-links", iid])
    assert ok.exit_code == 0, ok.output
    assert "REMEDIATED_BY" in ok.output and "2 -> 1" in ok.output
    assert _edge_counts(neo4j_driver, iid) == {("REMEDIATED_BY", tid): 1, ("VERIFIED_BY", sid): 1}
    assert _link_events(cli_project, iid) == before + [
        ("link_removed", "REMEDIATED_BY", tid), ("link_created", "REMEDIATED_BY", tid)]

    full_replay(cli_project, neo4j_driver, NEO4J_DB)
    assert _edge_counts(neo4j_driver, iid) == {("REMEDIATED_BY", tid): 1, ("VERIFIED_BY", sid): 1}


@neo4j_tests
def test_sel085_dedupe_links_on_an_issue_with_no_duplicate_writes_nothing(neo4j_driver, cli_project, domain_config):
    iid = _finding(cli_project, neo4j_driver, domain_config)
    tid = _task(cli_project, neo4j_driver, domain_config)
    _link(cli_project, neo4j_driver, domain_config, iid, tid, "ResearchTask", "remediated_by")
    before = _ledger(cli_project)
    ok = CliRunner().invoke(issue_group, ["dedupe-links", iid])
    assert ok.exit_code == 0, ok.output
    assert "no repeated edge" in ok.output
    assert _ledger(cli_project) == before


@neo4j_tests
def test_sel085_dedupe_links_refuses_an_unknown_issue(neo4j_driver, cli_project, domain_config):
    before = _ledger(cli_project)
    out = CliRunner().invoke(issue_group, ["dedupe-links", "00000000-0000-0000-0000-000000000000"])
    assert out.exit_code == 1 and "not found" in out.output
    assert _ledger(cli_project) == before
