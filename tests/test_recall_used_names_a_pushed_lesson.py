"""SEL-249: `Recall used:` may name a lesson the context manager pushed, kept in a field of its own.

Since SEL-246 a launch pushes lessons two ways: the context manager's sections at launch
(`dispatch_launched.context.source_ids`) and its reader at a failed call (`recall_pushed.lessons[].lesson_id`). Before
this task `parse_used` accepted only the task's listed recall hits, so a line naming only a pushed id was refused and
a line naming both dropped the pushed id (factory FAC-430's RESULT). The pushed ids are now accepted and recorded in
`used_pushed`, beside `used`, whose meaning (listed hits only) is unchanged so RECALL-001's series stays comparable.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.core import recall as R
from seldon.core import recall_audit as RA
from seldon.core.dispatch import EVENT_LAUNCHED
from seldon.core.events import make_event, read_events

TID = "5e1249aa-0000-4000-8000-000000000001"
OTHER = "5e1249bb-0000-4000-8000-000000000002"
HIT = "test:2026-01-05_frobnicator_pin_RESULT"
STEM = "2026-12-13_T-1_a_task"
RESULT_REL = f"cc_tasks/{STEM}_RESULT.md"


def _append(repo: Path, event_type: str, payload: dict) -> None:
    with (repo / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(make_event(event_type, "test", "accepted", payload)) + "\n")


def _listed(repo: Path, tid: str = TID) -> None:
    _append(repo, R.EVENT_LISTED, {"task_id": tid, "source_file": f"cc_tasks/{STEM}.md", "query": "q",
                                   "hits": [{"kind": "result", "id": HIT}], "notes": [], "repositories": {}})


def _launched(repo: Path, source_ids: list, tid: str = TID) -> None:
    _append(repo, EVENT_LAUNCHED, {"task_id": tid, "source_file": f"cc_tasks/{STEM}.md", "child_session_id": "c-1",
                                   "context": {"context_command": "ctx", "exit": 0, "source_ids": source_ids}})


def _pushed(repo: Path, lesson_ids: list, tid: str = TID) -> None:
    _append(repo, R.EVENT_PUSHED, {"task_id": tid, "child_session_id": "c-1", "pushed": len(lesson_ids),
                                   "lessons": [{"lesson_id": i} for i in lesson_ids], "failures": {}})


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "cc_tasks").mkdir()
    (tmp_path / "cc_tasks" / f"{STEM}.md").write_text("# T-1: a task\n", encoding="utf-8")
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    return tmp_path


@pytest.fixture
def pushed_repo(repo: Path) -> Path:
    """A task registered with a recall list, launched with `L1` in its sections and pushed `L2` at a failed call;
    another task's push of `L9` is in the same store."""
    _listed(repo)
    _launched(repo, ["L1"])
    _pushed(repo, ["L2"])
    _pushed(repo, ["L9"], tid=OTHER)
    return repo


def _result(repo: Path, line: str) -> None:
    (repo / RESULT_REL).write_text(f"# RESULT\n\nDone.\n\n{line}\n", encoding="utf-8")


def test_pushed_ids_are_the_union_of_the_launch_sections_and_the_reader_for_that_task(pushed_repo):
    events = read_events(pushed_repo)
    assert R.pushed_ids(events, TID) == {"L1", "L2"}
    assert R.pushed_ids(events, OTHER) == {"L9"}
    assert R.pushed_ids(events, "no-such-task") == set()


def test_a_line_naming_only_pushed_ids_is_accepted_in_its_own_field(pushed_repo):
    _result(pushed_repo, "Recall used: L1, L2")
    row = R.used_at_merge(pushed_repo, TID, RESULT_REL)
    assert row["used"] == [] and row["used_pushed"] == ["L1", "L2"] and "refused" not in row
    task = pushed_repo / "cc_tasks" / f"{STEM}.md"
    done = R.used_for_completion(pushed_repo, task, TID)
    assert done["used"] == [] and done["used_pushed"] == ["L1", "L2"]


def test_a_line_naming_a_listed_hit_and_a_pushed_lesson_gives_both_fields(pushed_repo):
    _result(pushed_repo, f"Recall used: {HIT} (pinned first), L2 (the guard's form)")
    row = R.used_at_merge(pushed_repo, TID, RESULT_REL)
    assert row["used"] == [HIT] and row["used_pushed"] == ["L2"]


def test_an_id_neither_listed_nor_pushed_is_refused_and_the_refusal_names_both(pushed_repo):
    _result(pushed_repo, "Recall used: L9")
    row = R.used_at_merge(pushed_repo, TID, RESULT_REL)
    assert row["used"] is None and row["used_pushed"] is None
    assert HIT in row["refused"] and "L1, L2" in row["refused"] and "L9" not in row["refused"].split("names")[1]
    task = pushed_repo / "cc_tasks" / f"{STEM}.md"
    with pytest.raises(R.RecallError, match="pushed"):
        R.used_for_completion(pushed_repo, task, TID)


def test_none_names_nothing_in_either_field(pushed_repo):
    _result(pushed_repo, "Recall used: none")
    row = R.used_at_merge(pushed_repo, TID, RESULT_REL)
    assert row["used"] == [] and row["used_pushed"] == []


def test_a_task_with_no_pushes_behaves_exactly_as_before(repo):
    _listed(repo)
    _launched(repo, [])
    assert R.used_at_merge(repo, TID, RESULT_REL) == {"task_id": TID, "result_path": RESULT_REL, "used": None,
                                                       "missing": True}
    _result(repo, f"Recall used: {HIT}")
    assert R.used_at_merge(repo, TID, RESULT_REL) == {"task_id": TID, "result_path": RESULT_REL, "used": [HIT],
                                                       "missing": False}
    task = repo / "cc_tasks" / f"{STEM}.md"
    assert R.used_for_completion(repo, task, TID) == {"task_id": TID, "used": [HIT], "result_path": RESULT_REL,
                                                       "missing": False}
    _result(repo, "Recall used: L2")
    refused = R.used_at_merge(repo, TID, RESULT_REL)["refused"]
    assert "names no hit registration listed" in refused and "pushed" not in refused


def test_the_audit_reads_a_pushed_id_from_a_result_the_dispatcher_has_not_read(pushed_repo):
    _result(pushed_repo, "Recall used: L2")
    events = read_events(pushed_repo)
    out = RA._used_from_result(pushed_repo, STEM, {HIT}, R.pushed_ids(events, TID))
    assert out == {"used": [], "used_pushed": ["L2"], "missing": False}
    assert RA._used_from_result(pushed_repo, STEM, {HIT}, set())["refused"]
