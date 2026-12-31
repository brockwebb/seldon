"""SEL-390 (AD-034 ADDENDUM 71, Amendment 71.1 of AD-034-R42): a kept branch blocked on main's red is re-gated once every
file its own gate failed on, and every file main is recorded red on, has passed on main since. It no longer waits for
one whole run on main with nothing red in it.

SEL-374 was blocked at 2026-12-30T20:53Z on one file. SEL-385 repaired that file on main 35 minutes later, and the
branch still waited five hours on, since each whole run on main was red on some other file.

The first half reads planted records (no Neo4j); the second drives the dispatcher on a scaffold project.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core.events import make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

NOW = datetime(2026, 12, 30, 20, 53, tzinfo=timezone.utc)
MINE, OTHER = "tests/test_mine.py", "tests/test_other.py"
#: Main's history, oldest first: the block's base, the repair of MINE, a later landing, the repair of OTHER.
BASE, FIX, LATER, FIX2 = "a" * 40, "b" * 40, "c" * 40, "d" * 40
HISTORY = [BASE, FIX, LATER, FIX2]
MAIN = FIX2


def _at(minutes: float) -> datetime:
    return NOW + timedelta(minutes=minutes)


def _ev(kind: str, payload: dict, minutes: float, eid: str) -> dict:
    return {"event_type": kind, "timestamp": _at(minutes).isoformat().replace("+00:00", "Z"), "event_id": eid,
            "payload": payload}


def _anc(a: str, b: str) -> bool:
    return a in HISTORY and b in HISTORY and HISTORY.index(a) <= HISTORY.index(b)


def _block(*, cls=GP.RED_MAIN, failed=(MINE,), minutes=0, eid="f-me") -> list:
    """The base run that found MINE red on main, and the block a minute later."""
    return [_ev(GP.EVENT_GATE_RUN, {"task_id": "me", "call_site": GP.CALL_SITE_RED_ALONE, "tier": "scoped",
                                    "outcome": "fail", "failed_files": list(failed), "tests": list(failed),
                                    "commit": BASE, "base": BASE}, minutes - 1, f"base-{eid}"),
            _ev("dispatch_finished", {"task_id": "me", "outcome": "merge_blocked", "ok": False,
                                      "merge": {"reason": "regate_red", "base": BASE, "red_class": {"class": cls},
                                                "gate": {"ok": False, "gate_run": "g-me",
                                                         "failed_files": list(failed)}}}, minutes, eid)]


def _landing(name: str, commit: str, minutes: float, *, began: float | None = None) -> list:
    """A branch lands on a bounded gate that began ten minutes before (or at `began`)."""
    start = _at(minutes - 10 if began is None else began).isoformat().replace("+00:00", "Z")
    return [_ev(GP.EVENT_GATE_RUN, {"task_id": name, "call_site": "merge_gate", "tier": "scoped", "outcome": "pass",
                                    "failed_files": [], "commit": commit, "started_at": start}, minutes, f"g-{name}"),
            _ev("dispatch_finished", {"task_id": name, "outcome": "merged", "ok": True,
                                      "merge": {"commit": commit, "gate_evidence": {
                                          "source": "merge_gate", "gate": {"ok": True, "tier": "scoped",
                                                                           "gate_run": f"g-{name}"}}}},
                minutes, f"land-{name}")]


def _whole(eid: str, commit: str, minutes: float, failed=()) -> dict:
    return _ev(GP.EVENT_GATE_RUN, {"task_id": None, "call_site": "scheduled", "tier": "full",
                                   "outcome": "fail" if failed else "pass", "failed_files": list(failed),
                                   "commit": commit}, minutes, eid)


#: What the per-test rows of each landing's gate say it ran and passed.
ROWS = {"g-fix": {MINE}, "g-fix2": {OTHER}}


def _due(events, rows=None):
    rows = ROWS if rows is None else rows
    return GP.r42_due(events, "me", is_ancestor=_anc, main=MAIN, passed=lambda run: set(rows.get(run["event_id"], ())))


def _waits(got) -> bool:
    return not got["due"] and got.get("waiting") is True


SEL374 = [*_block(), *_landing("fix", FIX, 35), _whole("s1", LATER, 158, (OTHER,))]


# ================================================================================================ the red files decide

def test_due_once_the_blocks_file_and_the_file_main_went_red_on_later_have_both_passed_on_main():
    got = _due([*SEL374, *_landing("fix2", FIX2, 200)])
    assert got["due"] and got["green"] is None and "repairs" not in got, got
    assert got["answered"] == {MINE: "land-fix", OTHER: "land-fix2"}, "the record names what answered each file"
    assert MINE in got["why"] and OTHER in got["why"] and "AD-034-R42" in got["why"]


def test_due_at_the_landing_that_repairs_the_blocks_file_when_main_is_red_on_nothing_else():
    got = _due(SEL374[:-1])
    assert got["due"] and got["answered"] == {MINE: "land-fix"}, got


def test_waits_while_main_is_still_red_on_another_file_since_the_next_gate_would_run_that_one_too():
    assert _waits(_due(SEL374))


def test_waits_while_the_blocks_file_has_not_passed_on_main_since_the_block():
    assert _waits(_due(_block()))
    # Other files were red and answered; the block's own never was.
    assert _waits(_due([*_block(), _whole("s1", LATER, 158, (OTHER,)), *_landing("fix2", FIX2, 200)]))


def test_waits_when_only_one_of_the_blocks_two_files_has_passed():
    both = _block(failed=(MINE, OTHER))
    assert _waits(_due([*both, *_landing("fix", FIX, 35)]))
    assert _due([*both, *_landing("fix", FIX, 35), *_landing("fix2", FIX2, 200)])["due"]


def test_a_file_only_another_tasks_gate_met_red_must_have_passed_on_main_too():
    """Class main by `other_task`: no run on main is red, so `main_reds` is empty from the start and shows nothing."""
    block = _block()[1:]
    assert GP.main_reds(block, is_ancestor=_anc, main=MAIN, passed=lambda run: set()) == {}
    assert _waits(_due(block))
    assert _due([*block, *_landing("fix", FIX, 35)])["due"]


def test_a_landing_whose_gate_has_no_per_test_rows_shows_nothing(tmp_path):
    events = [*_block(), *_landing("fix", FIX, 35)]
    assert _waits(_due(events, rows={}))
    got = GP.r42_due(events, "me", is_ancestor=_anc, main=MAIN, passed=lambda run: GP.files_passed(run, tmp_path))
    assert _waits(got), "the event alone names no failed file, and that is no proof the file ran"


def test_a_pass_from_a_gate_that_began_before_the_block_or_off_main_shows_nothing():
    assert _waits(_due([*_block(), *_landing("fix", FIX, 35, began=-5)]))
    assert _waits(_due([*_block(), *_landing("fix", "e" * 40, 35)]))


def test_a_file_red_on_main_again_after_it_passed_waits_again():
    assert _waits(_due([*_block(), *_landing("fix", FIX, 35), _whole("s1", LATER, 158, (MINE,))]))


def test_a_whole_run_that_named_no_failed_file_waits_for_one_that_passes():
    crashed = _whole("s1", LATER, 158, (OTHER,))
    crashed["payload"]["failed_files"] = []
    assert _waits(_due([*_block(), *_landing("fix", FIX, 35), crashed]))


def test_a_block_that_named_no_failed_file_waits():
    assert _waits(_due([*_block(failed=()), *_landing("fix", FIX, 35)]))


# ================================================================================================= what does not change

@pytest.mark.parametrize("cls", [GP.RED_FLAKE, GP.RED_UNSHARED])
def test_a_flake_or_an_unshared_red_waits_for_a_whole_pass_as_before(cls):
    events = [*_block(cls=cls)[1:], *_landing("fix", FIX, 35)]
    assert _waits(_due(events))
    got = _due([*events, _whole("s2", FIX2, 300)])
    assert got["due"] and got["green"]["event_id"] == "s2" and "answered" not in got, got


def test_a_whole_pass_on_main_is_still_named_as_the_green_reading():
    got = _due([*SEL374, _whole("s2", FIX2, 300)])
    assert got["due"] and got["green"]["event_id"] == "s2" and "answered" not in got, got


def test_a_block_re_gated_once_is_never_re_gated_again():
    done = _ev(GP.EVENT_MAIN_RED_REGATED, {"task_id": "me", "answers": "f-me"}, 40, "x1")
    got = _due([*_block(), *_landing("fix", FIX, 35), done, *_block(minutes=60, eid="f-me2"),
                *_landing("fix2", FIX2, 200)], rows={"g-fix": {MINE}, "g-fix2": {MINE}})
    assert not got["due"] and not got.get("waiting") and "once" in got["why"], got


# ========================================================================================= the dispatcher, end to end

GATE = "python -m pytest -q -p no:cacheprovider tests"
FILES = {"state.txt": "bad\n",
         MINE: "from pathlib import Path\n\n\ndef test_state():\n"
               "    assert (Path(__file__).parents[1] / 'state.txt').read_text() == 'ok\\n'\n"}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _seed(p: Path, **payload) -> dict:
    """One gate record of main's head, committed as the dispatcher commits its own."""
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {"task_id": None, "commit": head, "base": head, "seconds": 1.0,
                                                         **payload})
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")
    git(p, "add", "seldon_events.jsonl")
    git(p, "commit", "-q", "-m", "a gate record")
    return ev


def _events(p, kind):
    return [e for e in read_events(p) if e["event_type"] == kind]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output


@pytest.mark.usefixtures("neo4j_available")
def test_the_pass_re_gates_the_branch_while_mains_closure_still_holds_and_records_what_answered_the_file(
        tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, dispatch_extra={"gate_command": GATE})
    for rel, text in FILES.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    with (p / ".gitignore").open("a", encoding="utf-8") as fh:
        fh.write("__pycache__/\n")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "main is red on one file")
    _seed(p, call_site="scheduled", tier="full", outcome="fail", failed_files=[MINE])
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-30T00:00:01Z")
    write_stub(p, {"a": {"write": {"docs/a.md": "a\n"}, "worktree_name": "a"}})
    _once(p)
    block = _events(p, D.EVENT_FINISHED)[-1]
    merge = block["payload"]["merge"]
    assert merge["reason"] == "regate_red" and merge["red_class"]["class"] == GP.RED_MAIN, merge

    (p / "state.txt").write_text("ok\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "main's file is repaired")
    _once(p)
    assert _events(p, GP.EVENT_MAIN_RED_REGATED) == [], "nothing on record says the file passes on main"

    answer = _seed(p, call_site=GP.CALL_SITE_RED_ALONE, tier="scoped", outcome="pass", failed_files=[], tests=[MINE])
    assert GP.main_red(read_events(p)) is not None, "no whole run has passed: the closure still holds"
    _once(p)
    (rec,) = _events(p, GP.EVENT_MAIN_RED_REGATED)
    assert rec["payload"]["answers"] == block["event_id"] and rec["payload"]["green"] is None, rec
    assert rec["payload"]["answered"] == {MINE: answer["event_id"]}, rec
    fin = _events(p, D.EVENT_FINISHED)[-1]["payload"]
    assert fin["outcome"] == "merged", fin.get("merge")
    assert fin["merge"]["gate_evidence"]["source"] == "merge_gate", "it lands on a gate this round ran"
