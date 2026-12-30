"""SEL-373 (REVIEW-028 F-01, F-03, F-04): three places where a finish said less than it knew.

One added test stood for any number of removed ones; a test switched off as it moved or was renamed was named in no way;
and a model the vendor refused was named only where the outcome was `session_failed`.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub,
)
from tests.test_a_finish_names_the_tests_a_branch_removed import KEPT, _repo, _unsaid
from tests.test_a_launch_names_the_four_settings import REFUSED

F = "tests/test_rows.py"
G = "tests/test_other.py"


# ------------------------------------------------------------------------- F-01: one added test, one removed test

def _refuses(who: str) -> str:
    return (f"def test_{who}_needs_a_login():\n    client = make_client()\n    answer = client.get('/{who}')\n"
            f"    assert answer.status_code == 403\n")


def test_one_new_test_does_not_stand_for_several_removed_ones(tmp_path):
    gone = ["admin", "users", "audit", "export"]
    p = _repo(tmp_path, {F: "".join(map(_refuses, gone)) + KEPT},
              {F: _refuses("health").replace("403", "200") + KEPT})
    assert len(_unsaid(p)) == len(gone) - 1, "one of them can be the new test under another name"


def test_an_unrelated_test_of_the_same_name_in_another_class_is_not_the_removed_one(tmp_path):
    p = _repo(tmp_path, {F: "class TestA:\n    def test_empty(self):\n        assert parse('') == []\n        assert log() == ['no rows']\n" + KEPT},
              {F: "class TestB:\n    def test_empty(self):\n        with pytest.raises(KeyError):\n            Store(tmp_path / 'x').load()\n" + KEPT})
    assert _unsaid(p) == [(f"{F}::TestA::test_empty", "removed")]


def test_the_same_body_is_paired_before_one_that_is_only_alike(tmp_path):
    """`users` moved word for word; `admin`, read first, is as near to it and must not take its place."""
    p = _repo(tmp_path, {F: _refuses("admin") + _refuses("users") + KEPT}, {F: KEPT, G: _refuses("users")})
    assert _unsaid(p) == [(f"{F}::test_admin_needs_a_login", "removed")]


def test_the_most_alike_pair_is_taken_first(tmp_path):
    changed = _refuses("users").replace("_needs_a_login", "_is_turned_away").replace("403", "401")
    p = _repo(tmp_path, {F: _refuses("admin") + _refuses("users") + KEPT}, {F: changed + KEPT})
    assert _unsaid(p) == [(f"{F}::test_admin_needs_a_login", "removed")]


def test_of_equal_bodies_the_one_of_the_same_name_is_the_moved_one(tmp_path):
    body = "    assert ready()\n    assert log() == []\n"
    p = _repo(tmp_path, {F: f"def test_a():\n{body}def test_b():\n{body}" + KEPT}, {F: KEPT, G: f"def test_b():\n{body}"})
    assert _unsaid(p) == [(f"{F}::test_a", "removed")]


# ------------------------------------------------------------------------- F-04: switched off as it moves

BODY = "    row = make('held')\n    assert admit(row) is False\n    assert log() == ['refused']\n"
OLD_NAME = "def test_old_name():\n" + BODY
SKIP = "import pytest\n\n@pytest.mark.skip\n"


@pytest.mark.parametrize("after, named", [
    ({F: SKIP + "def test_new_name():\n" + BODY}, f"{F}::test_new_name"),
    ({F: "x = 1\n", G: SKIP + OLD_NAME}, f"{G}::test_old_name"),
    ({F: "import pytest\npytestmark: list = [pytest.mark.skip]\n" + OLD_NAME}, f"{F}::test_old_name"),
    ({F: "import pytest\nlater: object = pytest.mark.skip\n@later\n" + OLD_NAME}, f"{F}::test_old_name"),
    ({F: "__test__ = False\n" + OLD_NAME}, f"{F}::test_old_name"),
], ids=["renamed", "moved", "annotated_pytestmark", "annotated_mark_name", "dunder_test"])
def test_a_test_switched_off_as_it_moves_is_named_as_skipped_under_its_new_id(tmp_path, after, named):
    p = _repo(tmp_path, {F: OLD_NAME}, after)
    assert _unsaid(p) == [(named, "skipped")]


def test_a_class_pytest_no_longer_collects_is_named(tmp_path):
    text = "class TestA:\n    {}\n    def test_x(self):\n        assert x\n"
    p = _repo(tmp_path, {F: text.format("__test__ = True")}, {F: text.format("__test__ = False")})
    assert _unsaid(p) == [(f"{F}::TestA::test_x", "skipped")]


def test_a_test_that_moves_with_the_skip_it_had_is_not_named(tmp_path):
    p = _repo(tmp_path, {F: SKIP + OLD_NAME + KEPT}, {F: KEPT, G: "import pytest\npytestmark = pytest.mark.skip\n" + OLD_NAME})
    assert _unsaid(p) == []


def test_an_annotation_with_no_value_is_read(tmp_path):
    p = _repo(tmp_path, {F: OLD_NAME + KEPT}, {F: "pytestmark: list\n__test__: bool\nother: int\n" + KEPT})
    assert _unsaid(p) == [(f"{F}::test_old_name", "removed")]


# ------------------------------------------------------------------------------------ F-03: the refused model

def test_a_refused_model_is_named_when_an_earlier_launch_recorded_a_part(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    tail = tmp_path / "refused.jsonl"
    tail.write_text("\n".join(json.dumps(x) for x in REFUSED))
    told = tmp_path / "told.txt"
    p = make_project(tmp_path, dispatch_extra={"notify": f'printf "%s\\n" "$SELDON_NOTIFY_MESSAGE" >> {told}'})
    add_task(p, "t1")
    write_stub(p, {"t1": {"result": False, "tail": str(tail), "exit": 1}})
    tid = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-09-15T00:00:01Z")
    append_event(p, make_event(event_type=Q.EVENT_PART_COMPLETE, actor="cc", authority="accepted", session_id="s0",
                               payload={"task_id": tid, "part": "A", "child_session_id": "an-earlier-launch"}))
    run_cli(p, dispatch_group, ["once"])
    events = read_events(p)
    fin = [e["payload"] for e in events if e["event_type"] == "dispatch_finished"][-1]
    assert fin["model_receipt"]["refused"]["status"] == 404
    assert fin["outcome"] == "stop_gate_unpassed", "what the block is answered with does not change"
    said = f"model_unavailable: the vendor refused {fin['model_receipt']['requested']} (404); no other model was used"
    kept = [e["payload"] for e in events if e["event_type"] == "worktree_kept"][-1]
    assert kept["reason"] == f"stop_gate_unpassed: {fin['stop_gate']['why']}; {said}"
    with neo4j_driver.session(database=NEO4J_DB) as s:
        block = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.block_reason AS r", id=tid).single()["r"]
    assert block.startswith(f"dispatcher: stop_gate_unpassed: {said} (exit 1; "), block
    assert said in told.read_text()
    assert task_states(neo4j_driver)["t1"] == "blocked"
