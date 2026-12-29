"""REVIEW-028: the tests that show the queued findings, red on a94027c4. SEL-373 and SEL-374 move them into their own files.

Run from the repository root (they sit outside `tests/`, so its fixtures are named):
`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest -p no:cacheprovider <this file>`
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import decisions as dr
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub
from tests.test_a_finish_names_the_tests_a_branch_removed import KEPT, _repo, _unsaid
from tests.test_a_launch_names_the_four_settings import REFUSED
from tests.test_loop001_register_seq import _accept, _cfg, repo  # noqa: F401

F = "tests/test_rows.py"


# ------------------------------------------------------------------------- F-01, F-04: the tests a branch removed

def _refuses(who: str) -> str:
    return (f"def test_{who}_needs_a_login():\n    client = make_client()\n    answer = client.get('/{who}')\n"
            f"    assert answer.status_code == 403\n")


def test_f01_one_new_test_does_not_stand_for_several_removed_ones(tmp_path):
    gone = ["admin", "users", "audit", "export"]
    p = _repo(tmp_path, {F: "".join(map(_refuses, gone)) + KEPT},
              {F: _refuses("health").replace("403", "200") + KEPT})
    assert len(_unsaid(p)) >= len(gone) - 1, "at most one of them can be the new test under another name"


def test_f01_an_unrelated_test_of_the_same_name_in_another_class_is_not_the_removed_one(tmp_path):
    p = _repo(tmp_path, {F: "class TestA:\n    def test_empty(self):\n        assert parse('') == []\n        assert log() == ['no rows']\n" + KEPT},
              {F: "class TestB:\n    def test_empty(self):\n        with pytest.raises(KeyError):\n            Store(tmp_path / 'x').load()\n" + KEPT})
    assert _unsaid(p) == [(f"{F}::TestA::test_empty", "removed")]


BODY = "    row = make('held')\n    assert admit(row) is False\n    assert log() == ['refused']\n"


@pytest.mark.parametrize("after", [
    {F: "import pytest\n\n@pytest.mark.skip\ndef test_new_name():\n" + BODY + KEPT},
    {F: KEPT, "tests/test_other.py": "import pytest\n\n@pytest.mark.skip\ndef test_old_name():\n" + BODY},
    {F: "import pytest\npytestmark: list = [pytest.mark.skip]\ndef test_old_name():\n" + BODY + KEPT},
], ids=["renamed", "moved", "annotated_pytestmark"])
def test_f04_a_test_switched_off_as_it_moves_is_named(tmp_path, after):
    p = _repo(tmp_path, {F: "def test_old_name():\n" + BODY + KEPT}, after)
    assert [t for t, _how in _unsaid(p) if t.endswith("_name")], "neither removed nor skipped"


# ----------------------------------------------------------------------- F-02, F-05: the register over checkouts

def _deprecate(root: Path) -> None:
    dr.transition(dr.universe(root, _cfg(root)), "deprecate", "proj:R-1", date="2026-10-20", decided_by="desktop",
                  reason="gone")


def _amend(root: Path) -> None:
    dr.amend(dr.universe(root, _cfg(root)), "proj:R-1", date="2026-10-20", decided_by="desktop", reason="more",
             amendment={"clause": "all", "text": "A new duty."})


@pytest.mark.parametrize("first, second", [(_deprecate, _amend), (_amend, _deprecate)],
                         ids=["closed_then_amended", "amended_then_closed"])
def test_f02_one_branch_does_not_amend_the_record_another_closes(repo, first, second):  # noqa: F811
    first(repo.parent / "wt-a")
    with pytest.raises(dr.RegisterError, match=r"proj:R-1"):
        second(repo.parent / "wt-b")


def test_f05_a_worktree_removed_while_the_ids_are_read_does_not_end_the_reading(repo, monkeypatch):  # noqa: F811
    wa, wb = repo.parent / "wt-a", repo.parent / "wt-b"
    note = wa / "docs/design/2026-10-20_DN-002_new.md"
    note.write_text("# DN-002\n\n## R-7 Not yet recorded\n\nText.\n", encoding="utf-8")
    real = Path.read_text

    def read(self, *a, **k):
        if self == note.resolve() or self == note:
            note.unlink(missing_ok=True)            # the dispatcher removed the tree after the listing
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", read)
    try:
        got = dr.next_id(dr.universe(wb, _cfg(wb)), "R-")
    except FileNotFoundError as exc:
        got = repr(exc)
    assert got == "R-4"


# ------------------------------------------------------------------------------------ F-03: the refused model

def test_f03_a_refused_model_is_named_when_an_earlier_launch_recorded_a_part(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    tail = tmp_path / "refused.jsonl"
    tail.write_text("\n".join(json.dumps(x) for x in REFUSED))
    p = make_project(tmp_path)
    add_task(p, "t1")
    write_stub(p, {"t1": {"result": False, "tail": str(tail), "exit": 1}})
    tid = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "t1", "2026-09-15T00:00:01Z")
    append_event(p, make_event(event_type=Q.EVENT_PART_COMPLETE, actor="cc", authority="accepted", session_id="s0",
                               payload={"task_id": tid, "part": "A", "child_session_id": "an-earlier-launch"}))
    run_cli(p, dispatch_group, ["once"])
    events = read_events(p)
    fin = [e["payload"] for e in events if e["event_type"] == "dispatch_finished"][-1]
    assert fin["model_receipt"]["refused"]["status"] == 404
    kept = [e["payload"] for e in events if e["event_type"] == "worktree_kept"][-1]
    assert "model_unavailable" in kept["reason"], kept["reason"]
