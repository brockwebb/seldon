"""SEL-402 (REVIEW-033 F-01, F-02, F-04): init run again compares the graph it finds with this project's log.

`cc_tasks/2027-01-02_SEL-402_init_run_again_tells_this_projects_graph_from_another_and_from_a_half_seeded_one.md`.

Init took any artifact in the database as proof that this project's database was set up. The graph is a projection of
the log (AD-001), so a graph with artifacts of which the log holds none is another project's, and a graph without some
of the log's artifacts is short of it.
"""
from __future__ import annotations

import pytest

from seldon.commands import init as I
from seldon.core import graph as G
from seldon.core.graph import create_artifact as graph_create_artifact
from tests.test_a_first_init_with_no_graph_can_be_finished import (  # noqa: F401
    NO_NEO4J,
    PAPER_TASKS,
    TEST_DATABASE,
    _created,
    _git,
    _init,
    _init_line,
    _new,
    _point_at,
    _tasks,
    kit,
    launchctl,
    live_uri,
    unfinished,
)


def _plant_theirs(driver):
    """An artifact another project made in the database of this name."""
    with driver.session(database=TEST_DATABASE) as s:
        graph_create_artifact(s, "ResearchTask", {"artifact_id": "theirs", "state": "proposed"})


# ------------------------------------------------ F-01: another project's graph is not said to be this project's own

def test_f01_init_run_again_names_another_projects_graph(unfinished, neo4j_driver):  # noqa: F811
    _plant_theirs(neo4j_driver)
    again = _init("unfinished-probe")
    assert again.exit_code == 1
    assert "already contains artifacts" in again.output and "was set up before" not in again.output, again.output


def test_f01_project_new_refuses_another_projects_graph(
        tmp_path, kit, launchctl, monkeypatch, live_uri, neo4j_driver):  # noqa: F811
    target = tmp_path / "newproj"
    with monkeypatch.context() as m:
        m.setenv("NEO4J_URI", NO_NEO4J)
        assert _new(target).exit_code == 1
    _point_at(target, live_uri)
    _git(target, "commit", "-qam", "the address of the graph that is there")
    _plant_theirs(neo4j_driver)
    res = _new(target)
    assert _init_line(res.output).split()[1] == "refused", res.output


# ------------------------------------- F-02: a seeding cut off in the graph is finished, or the repair is named, each time

@pytest.mark.parametrize("before_the_cut", [0, 2])
def test_f02_a_graph_short_of_the_log_is_never_called_set_up(
        unfinished, neo4j_driver, monkeypatch, before_the_cut):  # noqa: F811
    real, made = G.create_artifact, []

    def cut_off(*a, **k):
        if len(made) == before_the_cut:
            raise OSError("the connection was cut")
        made.append(1)
        return real(*a, **k)

    from seldon.core import artifacts as A
    with monkeypatch.context() as m:
        for module in (G, A):
            for name in [n for n, v in vars(module).items() if v is real]:
                m.setattr(module, name, cut_off)
        assert "the connection was cut" in _init("unfinished-probe").output
    assert _tasks(neo4j_driver) == before_the_cut, "the cut fell where this case says"
    for _ in range(2):
        again = _init("unfinished-probe")
        assert _tasks(neo4j_driver) == PAPER_TASKS or "seldon rebuild" in again.output, again.output


# ------------------------------------------- F-04: a forced first init that found no Neo4j can be finished by force

def test_f04_force_reaches_the_database_step_of_a_second_init(unfinished, neo4j_driver):  # noqa: F811
    _plant_theirs(neo4j_driver)
    again = _init("unfinished-probe", "--force")
    assert again.exit_code == 0, again.output
    assert _tasks(neo4j_driver) == PAPER_TASKS + 1


def test_f04_the_command_to_run_again_keeps_force(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NEO4J_URI", NO_NEO4J)
    said = _init("forced-probe", "--force").output
    assert "Neo4j setup failed" in said and "--force" in said, said


# --------------------------------------------------------------------------------------------- the edges of the comparison

def _log_without_graph(project, driver):
    """This project's tasks are in its log, and its graph is empty."""
    assert _init("unfinished-probe").exit_code == 0
    with driver.session(database=TEST_DATABASE) as s:
        s.run("MATCH (n) DETACH DELETE n")
    assert _created(project) == PAPER_TASKS


def test_another_projects_graph_is_refused_and_nothing_is_written(unfinished, neo4j_driver):  # noqa: F811
    _plant_theirs(neo4j_driver)
    files = {p: p.read_bytes() for p in unfinished.rglob("*") if p.is_file()}
    assert _init("unfinished-probe").exit_code == 1
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        assert [r["id"] for r in s.run("MATCH (n) RETURN n.artifact_id AS id")] == ["theirs"]
    assert {p: p.read_bytes() for p in unfinished.rglob("*") if p.is_file()} == files


def test_project_new_goes_no_further_on_another_projects_graph_until_it_is_forced(
        tmp_path, kit, launchctl, monkeypatch, live_uri, neo4j_driver):  # noqa: F811
    """A later step may write to the graph (a commit hook) or switch on a dispatcher that does."""
    target = tmp_path / "newproj"
    with monkeypatch.context() as m:
        m.setenv("NEO4J_URI", NO_NEO4J)
        assert _new(target, "--template", "paper").exit_code == 1
    _point_at(target, live_uri)
    _git(target, "commit", "-qam", "the address of the graph that is there")
    _plant_theirs(neo4j_driver)
    res = _new(target)
    assert res.exit_code == 1 and "--force-init" in res.output, res.output
    assert not [ln for ln in res.output.splitlines() if ln.split()[:1] == ["hooks"]], res.output
    assert _tasks(neo4j_driver) == 1 and _created(target) == 0
    res = _new(target, "--force-init")
    assert res.exit_code == 0 and _init_line(res.output).split()[1] == "changed", res.output
    assert _tasks(neo4j_driver) == PAPER_TASKS + 1


def test_a_forced_project_is_not_seeded_again(unfinished, neo4j_driver):  # noqa: F811
    _plant_theirs(neo4j_driver)
    assert _init("unfinished-probe", "--force").exit_code == 0
    again = _init("unfinished-probe", "--force")
    assert again.exit_code == 1 and "was set up before" in again.output, again.output
    assert _tasks(neo4j_driver) == PAPER_TASKS + 1 and _created(unfinished) == PAPER_TASKS


@pytest.mark.parametrize("ours", [0, 2])
def test_rebuild_is_not_named_where_it_would_delete_another_projects_artifacts(
        unfinished, neo4j_driver, ours):  # noqa: F811
    """Short of the log, in a graph that also holds another project's artifacts."""
    assert _init("unfinished-probe").exit_code == 0
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        s.run("MATCH (t:ResearchTask) WITH t SKIP $n DETACH DELETE t", n=ours)
    _plant_theirs(neo4j_driver)
    again = _init("unfinished-probe", "--force")
    assert f"lacks {PAPER_TASKS - ours} of the {PAPER_TASKS}" in again.output, again.output
    assert "seldon rebuild" not in again.output
    assert _tasks(neo4j_driver) == ours + 1 and _created(unfinished) == PAPER_TASKS


def test_ontology_terms_are_no_sign_of_another_project(unfinished, neo4j_driver):  # noqa: F811
    """They are `Artifact` nodes, pulled from the shared ontology, and no project's log holds them."""
    _log_without_graph(unfinished, neo4j_driver)
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        graph_create_artifact(s, "OntologyTerm", {"artifact_id": "term", "state": "active"})
    again = _init("unfinished-probe")
    assert "already contains artifacts" not in again.output
    assert f"lacks {PAPER_TASKS} of the {PAPER_TASKS}" in again.output and "seldon rebuild" in again.output, again.output


def test_project_new_says_the_graph_is_short_of_the_log(
        tmp_path, kit, launchctl, neo4j_driver, monkeypatch, live_uri):  # noqa: F811
    target = tmp_path / "newproj"
    monkeypatch.setenv("NEO4J_URI", live_uri)
    assert _new(target, "--template", "paper", "--database", TEST_DATABASE).exit_code == 0
    with neo4j_driver.session(database=TEST_DATABASE) as s:
        s.run("MATCH (t:ResearchTask) WITH t LIMIT 1 DETACH DELETE t")
    res = _new(target)
    assert res.exit_code == 0, res.output
    line = _init_line(res.output)
    assert line.split()[1] == "ok" and "lacks 1 of the" in line and "seldon rebuild" in line, line
