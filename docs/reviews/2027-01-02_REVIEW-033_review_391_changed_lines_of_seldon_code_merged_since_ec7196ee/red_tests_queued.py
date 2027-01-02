"""REVIEW-033: the tests that show F-01 to F-04, red on the reviewed code. The follow-up tasks move them into `tests/`.

`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest <this file> -q -p no:cacheprovider`
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from seldon.commands import init as I
from seldon.core import gate_plan as GP
from seldon.core import graph as G
from seldon.core.graph import create_artifact as graph_create_artifact
from tests import test_a_block_on_mains_red_is_regated_when_the_red_files_pass as R42
from tests.test_a_first_init_with_no_graph_can_be_finished import (  # noqa: F401
    NO_NEO4J,
    PAPER_TASKS,
    TEST_DATABASE,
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
from tests.test_sel055_scheduled_gate import GCFG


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


# --------------------------------------------- F-03: a whole pass on a tree with uncommitted files says nothing of main

def _dirty(event: dict) -> dict:
    event["payload"]["dirty"] = True
    return event


def test_f03_a_dirty_whole_pass_does_not_make_main_green():
    block = R42._block()
    assert R42._waits(R42._due(block))
    assert R42._waits(R42._due([*block, _dirty(R42._whole("d1", R42.LATER, 60))]))


def test_f03_a_dirty_whole_pass_does_not_answer_mains_red():
    red = R42._whole("s1", R42.FIX, 30, (R42.OTHER,))
    got = GP.main_reds([red, _dirty(R42._whole("d1", R42.LATER, 60))], is_ancestor=R42._anc, main=R42.MAIN,
                       passed=lambda run: set())
    assert got.get(R42.OTHER) == [red], got


def test_f03_a_dirty_whole_pass_does_not_put_off_the_scheduled_run():
    last = R42._whole("s1", R42.BASE, 0)
    now = R42.NOW + timedelta(seconds=GCFG["full_every_s"] + 60)
    assert GP.scheduled_due([last], GCFG, idle=True, now=now)
    dirty = _dirty(R42._whole("d1", R42.LATER, 60))
    dirty["payload"]["call_site"] = "cli"
    assert GP.scheduled_due([last, dirty], GCFG, idle=True, now=now)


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
