"""SEL-354: the note given when a task is closed is kept in the record, not only printed.

Read back from the event store and from the graph after a full rebuild, through both surfaces (AD-028: `seldon task
close` and the MCP `seldon_task_close` emit the same events). Requires Neo4j.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.commands.task import task_group
from seldon.core.artifacts import create_artifact
from seldon.core.events import read_events
from seldon.core.graph import get_artifact
from seldon.core.sync import full_replay
from seldon.domain.loader import load_domain_config
from seldon.mcp_server import seldon_task_close, seldon_task_list, seldon_task_update
from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

DOMAIN = load_domain_config(Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml")
NOTE = "answered by SEL-341 and SEL-342"
SURFACES = ["cli", "mcp"]


@pytest.fixture
def project(project_dir, monkeypatch):
    (project_dir / "seldon.yaml").write_text(
        "project:\n  name: test\n  domain: research\n"
        f"neo4j:\n  database: {TEST_DATABASE}\n  uri: bolt://localhost:7687\n"
        "event_store:\n  path: seldon_events.jsonl\n")
    monkeypatch.chdir(project_dir)
    return project_dir


@pytest.fixture
def new_task(project, neo4j_driver):
    def make(description="a filing"):
        return create_artifact(
            project_dir=project, driver=neo4j_driver, database=TEST_DATABASE, domain_config=DOMAIN,
            artifact_type="ResearchTask", properties={"description": description}, actor="human",
            authority="accepted")
    return make


def _cli(*args) -> str:
    result = CliRunner().invoke(task_group, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def _close(surface, project, task_id, note=None) -> str:
    if surface == "cli":
        return _cli("close", task_id, *(["--note", note] if note is not None else []))
    out = seldon_task_close(task_id=task_id, project_dir=str(project), note=note or "")
    assert not out.startswith("Error"), out
    return out


def _events(project, task_id) -> list:
    return [e for e in read_events(project) if e["payload"].get("artifact_id") == task_id]


def _stored_notes(project, task_id) -> list:
    return [e["payload"]["properties"]["closing_note"] for e in _events(project, task_id)
            if "closing_note" in e["payload"].get("properties", {})]


def _rebuilt(project, driver, task_id) -> dict:
    full_replay(project, driver, TEST_DATABASE)
    with driver.session(database=TEST_DATABASE) as session:
        return dict(get_artifact(session, task_id))


@pytest.mark.parametrize("surface", SURFACES)
def test_the_note_is_in_the_event_store_and_in_the_rebuilt_graph(surface, project, neo4j_driver, new_task):
    task_id = new_task()
    _close(surface, project, task_id, NOTE)
    assert _stored_notes(project, task_id) == [NOTE]
    node = _rebuilt(project, neo4j_driver, task_id)
    assert (node["state"], node["closing_note"]) == ("completed", NOTE)
    # A reader that takes `terminal_reason` to mean withdrawn or superseded still reads this task rightly.
    assert "terminal_reason" not in node


@pytest.mark.parametrize("surface", SURFACES)
def test_a_close_with_no_note_writes_the_walk_and_nothing_else(surface, project, new_task):
    task_id = new_task()
    before = len(_events(project, task_id))
    _close(surface, project, task_id)
    written = _events(project, task_id)[before:]
    assert [(e["event_type"], e["payload"].get("to_state")) for e in written] == [
        ("artifact_state_changed", "accepted"),
        ("artifact_updated", None),                    # the claim
        ("artifact_state_changed", "in_progress"),
        ("artifact_state_changed", "completed")]
    assert set(written[1]["payload"]["properties"]) == {"claimed_by", "claimed_at", "updated_at"}


@pytest.mark.parametrize("surface", SURFACES)
def test_a_refused_close_leaves_no_note(surface, project, new_task):
    task_id = new_task()
    _cli("withdraw", task_id, "--reason", "premise false")
    before = len(_events(project, task_id))
    if surface == "cli":
        assert CliRunner().invoke(task_group, ["close", task_id, "--note", NOTE]).exit_code != 0
    else:
        assert seldon_task_close(task_id=task_id, project_dir=str(project), note=NOTE).startswith("Error")
    assert len(_events(project, task_id)) == before


@pytest.mark.parametrize("surface", SURFACES)
def test_a_note_on_an_already_completed_task_is_stored(surface, project, neo4j_driver, new_task):
    task_id = new_task()
    _close(surface, project, task_id)
    out = _close(surface, project, task_id, NOTE)
    assert "Already completed" in out and f"note: {NOTE}" in out
    assert _rebuilt(project, neo4j_driver, task_id)["closing_note"] == NOTE


@pytest.mark.parametrize("surface", SURFACES)
def test_a_second_note_names_the_one_it_replaces_and_a_repeat_writes_nothing(surface, project, new_task):
    task_id = new_task()
    _close(surface, project, task_id, "first")
    before = len(_events(project, task_id))
    _close(surface, project, task_id, "first")
    _close(surface, project, task_id)
    assert len(_events(project, task_id)) == before
    assert "replaces: first" in _close(surface, project, task_id, NOTE)
    assert _stored_notes(project, task_id) == ["first", NOTE]


def test_show_and_the_full_list_print_the_note(project, new_task):
    task_id = new_task()
    _close("cli", project, task_id, NOTE)
    assert NOTE in _cli("show", task_id)
    assert NOTE in seldon_task_list(project_dir=str(project), state_filter="completed", brief=False)


def test_the_mcp_update_keeps_a_note_on_completion_and_says_when_it_does_not(project, new_task):
    task_id = new_task()
    out = seldon_task_update(task_id=task_id, state="accepted", project_dir=str(project), note="starting")
    assert "note (not stored): starting" in out
    seldon_task_update(task_id=task_id, state="in_progress", project_dir=str(project))
    out = seldon_task_update(task_id=task_id, state="completed", project_dir=str(project), note=NOTE)
    assert f"\n  note: {NOTE}" in out
    assert _stored_notes(project, task_id) == [NOTE]
