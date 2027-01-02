"""SEL-400 (filing f3d0eece): the AD-030-R9 reading counts what a session decided, not what code filed while it was open.

Every test writes real events to a real project folder and reads them back through the same functions `seldon go` and
`seldon handoff` use. No graph is needed: the reading is over the event log and the task files.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from seldon.commands.cc import enforce_design_reference
from seldon.commands.go import R9_PREVIOUS_SESSION_NOTICE, _get_r9_notice
from seldon.config import load_project_config
from seldon.core.events import append_event, make_event
from seldon.core.handoff import (
    SessionWindow,
    WINDOW_SOURCE_FALLBACK,
    build_handoff,
    check_r9,
    code_actors,
    events_in_window,
)

from tests.testdb import TEST_DATABASE

NOW = datetime.now(timezone.utc)
FILING = "# Filing from factory: something was seen\n\n**Kind:** filing\n**Filed by:** factory\n"
TASK = "# FAC-1: change something\n\n**Status:** proposed\n"


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project that names one code actor, with two handoffs bounding a previous session."""
    _configure(tmp_path, ["tick"])
    for sub in ("handoffs", "docs/design", "cc_tasks"):
        (tmp_path / sub).mkdir(parents=True)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _configure(root, actors=None):
    text = (
        "project:\n  name: test\n  domain: research\n"
        f"neo4j:\n  database: {TEST_DATABASE}\n  uri: bolt://localhost:7687\n"
        "event_store:\n  path: seldon_events.jsonl\n"
        "handoff:\n  require_design_note: true\n"
    )
    if actors is not None:
        text += f"  code_actors: {json.dumps(actors)}\n"
    (root / "seldon.yaml").write_text(text)


def _file(root, task_id, actor, text=TASK, *, when=None, written=True):
    """Record a task created by `actor`, with its task file on disk unless `written` is False."""
    source = f"cc_tasks/{task_id}.md"
    if written:
        (root / source).write_text(text)
    event = make_event(
        event_type="artifact_created",
        actor=actor,
        authority="accepted",
        payload={"artifact_id": task_id, "artifact_type": "ResearchTask", "properties": {"source_file": source}},
    )
    event["timestamp"] = (when or NOW - timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    append_event(root, event)


def _counted(root):
    """The ids `check_r9` counts, with the project's own configuration."""
    window = SessionWindow(start=NOW - timedelta(hours=12), end=NOW + timedelta(minutes=5),
                           source=WINDOW_SOURCE_FALLBACK, marker="test")
    verdict = check_r9(root, window, events_in_window(root, window),
                       code_actors=code_actors(load_project_config(root)))
    assert verdict.violated is bool(verdict.gated_task_ids)
    return list(verdict.gated_task_ids)


def test_a_listed_code_actors_task_is_not_counted(project):
    _file(project, "aaaaaaaa", "tick")
    assert _counted(project) == []


def test_with_no_list_the_same_task_is_counted(project):
    """The default is empty: seldon's code names nobody's tick."""
    _configure(project)
    _file(project, "aaaaaaaa", "tick")
    assert _counted(project) == ["aaaaaaaa"]


def test_an_unlisted_unknown_actors_task_is_counted(project):
    _file(project, "aaaaaaaa", "hermes")
    assert _counted(project) == ["aaaaaaaa"]


def test_a_desktop_filing_is_not_counted(project):
    _file(project, "aaaaaaaa", "desktop", FILING)
    assert _counted(project) == []


def test_a_desktop_task_that_is_not_a_filing_is_counted(project):
    _file(project, "aaaaaaaa", "desktop")
    assert _counted(project) == ["aaaaaaaa"]


def test_a_task_whose_file_is_missing_is_counted(project):
    _file(project, "aaaaaaaa", "desktop", FILING, written=False)
    assert _counted(project) == ["aaaaaaaa"]


def test_a_task_whose_file_is_not_text_is_counted(project):
    _file(project, "aaaaaaaa", "desktop")
    (project / "cc_tasks" / "aaaaaaaa.md").write_bytes(FILING.encode() + b"\xff\xfe")
    assert _counted(project) == ["aaaaaaaa"]


@pytest.mark.parametrize("bad", ["tick", {"tick": True}, [""], ["  "], [3], [None], ["tick", "desktop"], ["human"]])
def test_a_bad_code_actors_value_is_refused_by_its_key(project, bad):
    _configure(project, bad)
    with pytest.raises(ValueError, match="handoff.code_actors"):
        code_actors(load_project_config(project))


def test_seldon_handoff_refuses_a_bad_value_before_it_reads_anything(project):
    _configure(project, ["desktop"])
    with pytest.raises(ValueError, match="handoff.code_actors"):
        build_handoff(project_dir=project, config=load_project_config(project), driver=None, database=None,
                      domain_config=None, slug="x", summary="y", next_action="z")


def _bound_a_previous_session(root):
    """Two handoffs, so `seldon go` reads the session between them; returns an instant inside it."""
    import os

    for age, name in ((timedelta(days=2), "earlier"), (timedelta(hours=1), "latest")):
        moment = NOW - age
        path = root / "handoffs" / f"{moment:%Y-%m-%d}_{name}.md"
        path.write_text(f"# {name}\n")
        os.utime(path, (moment.timestamp(), moment.timestamp()))
    # Inside the window also just after midnight UTC, when `latest` ends its session at its own mtime.
    return NOW - timedelta(hours=4)


def test_the_notice_names_only_the_sessions_own_tasks(project):
    when = _bound_a_previous_session(project)
    _file(project, "aaaaaaaa", "tick", when=when)
    _file(project, "bbbbbbbb", "desktop", FILING, when=when)
    _file(project, "cccccccc", "desktop", when=when)
    notice = _get_r9_notice(str(project))
    assert R9_PREVIOUS_SESSION_NOTICE in notice
    assert "cccccccc" in notice and "filed 1 task(s) itself" in notice
    assert "aaaaaaaa" not in notice and "bbbbbbbb" not in notice
    assert "leaving out filings" in notice and "`tick`" in notice


def test_the_notice_is_silent_when_only_code_filed(project):
    when = _bound_a_previous_session(project)
    _file(project, "aaaaaaaa", "tick", when=when)
    assert _get_r9_notice(str(project)) is None


def test_seldon_go_says_a_bad_list_was_not_used_and_counts_everything(project):
    """Orientation must still render, and a list nobody can read must not exempt anyone in silence."""
    when = _bound_a_previous_session(project)
    _configure(project, ["tick", "desktop"])
    _file(project, "aaaaaaaa", "tick", when=when)
    notice = _get_r9_notice(str(project))
    assert "handoff.code_actors" in notice and "aaaaaaaa" in notice


@pytest.mark.parametrize("actors", [["tick"], ["desktop"]])
def test_registration_does_not_read_the_list(project, actors):
    """A listed actor still owes a design reference when it registers a task, and a bad list changes nothing there."""
    _configure(project, actors)
    task = project / "cc_tasks" / "t.md"
    task.write_text(TASK)
    assert "AD-030-R9" in enforce_design_reference(task, load_project_config(project), "tick")
