"""SEL-326 (REVIEW-022 F-01, F-02 and F-04): three places where the record said less than what happened.

`cc_tasks/2026-12-26_SEL-326_the_newest_gate_is_the_merges_evidence_an_emptied_test_file_is_red_and_a_file_left_behind_is_on_record.md`.
The `test_f0N_...` tests are the review's.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import gate_plan as GP
from seldon.core import kept_events as K
from seldon.core.events import append_event, make_event
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests import test_sel315_a_red_main_stops_the_merge_under_way as S315
from tests import test_sel318_a_failed_commit_leaves_the_primary_clean as S318
from tests import test_two_lanes_on_a_scheduled_record as LANES
from tests.dispatch_scaffold import git, make_project
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401
from tests.test_sel318_a_failed_commit_leaves_the_primary_clean import suite  # noqa: F401
from tests.test_two_lanes_on_a_scheduled_record import two_lanes  # noqa: F401

NOT_LIVE = f"{S318.PYTEST} tests -q -p no:cacheprovider -m 'not live'"


# ================================================================ F-01: an emptied test file under a derived -m

def test_f01_a_chosen_file_that_holds_no_test_is_red_also_where_the_command_deselects(suite):  # noqa: F811
    """No test was deselected: there was none. Without `-m` the same file is red (SEL-318's own test)."""
    (suite / "tests" / "test_empty.py").write_text("")
    got = S318.gate(suite, NOT_LIVE, ["tests/test_empty.py"])
    assert not got["ok"], "a file with no test at all is not a deselected one"


@pytest.mark.parametrize("workers", ["", " -n 2"], ids=["one_process", "xdist"])
def test_an_empty_file_beside_a_deselected_one_is_red_and_the_step_names_it(suite, workers):  # noqa: F811
    (suite / "tests" / "test_empty.py").write_text("")
    got = S318.gate(suite, NOT_LIVE + workers, ["tests/test_empty.py", "tests/test_live.py"])
    assert not got["ok"] and got["exit_code"] == 5
    assert got["steps"][0]["without_tests"] == ["tests/test_empty.py"] and "none_collected" not in got["steps"][0]


def test_every_file_deselected_by_xdists_workers_is_still_not_red(suite):  # noqa: F811
    got = S318.gate(suite, NOT_LIVE + " -n 2", ["tests/test_live.py"])
    assert got["ok"] and got["steps"][0]["none_collected"] is True, got["tail"]


def test_a_gate_whose_deselection_was_not_recorded_is_red(suite, monkeypatch):  # noqa: F811
    """With no record of what pytest deselected, nothing shows that anything was."""
    monkeypatch.setattr(GP, "_recorder_env", lambda env, *_a: env)
    got = S318.gate(suite, NOT_LIVE, ["tests/test_live.py"])
    assert not got["ok"] and got["steps"][0]["without_tests"] == ["tests/test_live.py"]


# ================================================================ F-02: the re-gate of the newest attempt is the evidence

LINES = "".join(f"line {n}\n" for n in range(1, 21))


def _main_moves_in_the_first_gate(monkeypatch, p, *records) -> list:
    """While the round's first gate runs, main gets a change of the same file, lines away, and `records`."""
    real, ran = W._gate, []

    def gate(*a, **kw):
        out = real(*a, **kw)
        ran.append((kw["call_site"], out))
        if len(ran) == 1:
            path = p / "src" / "s.txt"
            path.write_text(path.read_text().replace("line 20\n", "main's 20\n"))
            git(p, "commit", "-q", "-m", "main's own change", "--", "src/s.txt")
            for r in records:
                append_event(p, make_event(GP.EVENT_GATE_RUN, "main", "accepted", r))
        return out
    monkeypatch.setattr(W, "_gate", gate)
    return ran


def _long_file(p) -> None:
    (p / "src" / "s.txt").write_text(LINES)
    git(p, "commit", "-q", "-am", "a longer file")


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("red", [True, False], ids=["main_went_red", "main_is_green"])
def test_f02_a_green_regate_is_the_rounds_evidence(tmp_path, neo4j_driver, dc, monkeypatch, red):  # noqa: F811
    p = S315.project(tmp_path)
    _long_file(p)
    records = [S315.whole("fail", S315.BROKEN)] if red else []
    ran = _main_moves_in_the_first_gate(monkeypatch, p, *records)
    fix = {"replace": {"src/s.txt": ["line 1\n", "branch's 1\n"], **({S315.BROKEN: ["RED", "fixed"]} if red else {})}}
    fin = S315.finish(p, neo4j_driver, dc, **fix)
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 2, fin["merge"]
    assert [site for site, _ in ran] == ["merge_gate", "regate"], "the tip of attempt 2 is gated once"
    assert fin["merge"]["gate_evidence"]["source"] == "regate", "the evidence is the gate of the tip that merged"
    assert fin["merge"]["gate_evidence"]["gate"]["gate_run"] == ran[-1][1]["gate_run"]


@pytest.mark.usefixtures("neo4j_available")
def test_an_owed_full_gate_is_the_newest_attempts_too(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    """SEL-132: the Stop gate deferred the full gate the task's header asked for."""
    p = S315.project(tmp_path)
    _long_file(p)
    monkeypatch.setattr(W, "stop_gate_record", lambda *_a: {
        "gate": {"tier": GP.TIER_FULL, "deferred": "merge_round", "reason": "requested: the header"}})
    ran = _main_moves_in_the_first_gate(monkeypatch, p)
    fin = S315.finish(p, neo4j_driver, dc, replace={"src/s.txt": ["line 1\n", "branch's 1\n"]})
    assert fin["outcome"] == "merged", fin["merge"]
    assert [(site, g["tier"]) for site, g in ran] == [("merge_gate", GP.TIER_FULL), ("regate", GP.TIER_FULL)]
    ev = fin["merge"]["gate_evidence"]
    assert ev["source"] == "regate" and ev["gate"]["gate_run"] == ran[-1][1]["gate_run"]


def test_a_tip_recorded_again_merges_on_the_line_main_holds(two_lanes):  # noqa: F811
    """AD-034-R78: the older gate's ledger line gave way to main's, so a merge that names it names nothing on main."""
    p = two_lanes({"a": {"write": {"src/a.txt": "a\n"}}, "b": {"write": {"src/b.txt": "b\n"}}}, peers=2,
                  header=LANES.FULL)
    assert two_lanes.states == LANES.BOTH, LANES._facts(two_lanes)
    held = {x["commit"] for x in LANES._ledger(p)}
    for fin in two_lanes.finished:
        ev = fin["merge"]["gate_evidence"]
        assert ev["gate"]["record"]["record"]["coverage"]["recorded"] in held, LANES._facts(two_lanes)
    assert sorted(f["merge"]["gate_evidence"]["source"] for f in two_lanes.finished) == ["merge_gate", "regate"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_record_made_at_every_merge_is_the_newest_attempts(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    """`gate_record.at: merge`: main moves in a file the branch did not touch, so no re-gate runs and a new line is made."""
    p = make_project(tmp_path, dispatch_extra={"gate_command": None,
                                               "gate_record": LANES.record_block(tmp_path, at="merge")})
    for rel, text in {"tools/record.py": LANES.RECORD, LANES.LEDGER: "", "src/s.txt": LINES}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "files")
    real, made = W._ensure_record, []

    def ensure(*a, **kw):
        out = real(*a, **kw)
        made.append(out)
        if len(made) == 1:
            (p / "src" / "main.txt").write_text("main's\n")
            git(p, "add", "src/main.txt")
            git(p, "commit", "-q", "-m", "main's own file", "--", "src/main.txt")
        return out
    monkeypatch.setattr(W, "_ensure_record", ensure)
    fin = S315.finish(p, neo4j_driver, dc, write={"src/a.txt": "a\n"})
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 2 == len(made), json.dumps(fin["merge"], indent=1)
    assert fin["merge"]["gate_evidence"]["record"] == made[-1]["record"] == fin["merge"]["gate_record"]


# ================================================================ F-04: files left behind are on the record

def _left(k) -> list:
    return [(r["path"], r["why"]) for rec in KEPT._records(k.p) for r in rec["not_landed"]]


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f04_an_addendum_left_behind_with_a_discarded_parent_is_on_the_record(tmp_path, neo4j_driver, dc):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    (k.p / KEPT.CHILD).write_text(k.text)
    git(k.p, "add", "--", KEPT.CHILD)
    git(k.p, "commit", "-q", "-m", "by hand", "--", KEPT.CHILD)
    k.end("withdrawn")
    assert KEPT._state(neo4j_driver, k.child)[0] == "proposed", "the task itself stays open"
    assert _left(k) == [(KEPT.ADDENDUM, K.PARENT_DISCARDED)], "what was not brought is in the one record"
    assert KEPT._on_main(k.p, KEPT.ADDENDUM) is None and not (k.p / KEPT.ADDENDUM).exists()


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_file_git_does_not_track_is_not_said_to_be_mains(tmp_path, neo4j_driver, dc, capsys):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    (k.p / KEPT.CHILD).write_text(k.text)
    (k.p / KEPT.ADDENDUM).write_text("# somebody's own\n")
    k.end("withdrawn")
    said = capsys.readouterr()
    assert KEPT._state(neo4j_driver, k.child)[0] == "proposed"
    assert _left(k) == [(KEPT.CHILD, K.PARENT_DISCARDED), (KEPT.ADDENDUM, K.PARENT_DISCARDED)]
    assert "main holds" not in said.out + said.err and "git does not track" in said.out


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_an_addendum_main_holds_with_other_bytes_keeps_that_reason(tmp_path, neo4j_driver, dc):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    (k.p / KEPT.CHILD).write_text(k.text)
    (k.p / KEPT.ADDENDUM).write_text("# main's own\n")
    git(k.p, "add", "--", KEPT.CHILD, KEPT.ADDENDUM)
    git(k.p, "commit", "-q", "-m", "by hand", "--", KEPT.CHILD, KEPT.ADDENDUM)
    k.end("withdrawn")
    assert _left(k) == [(KEPT.ADDENDUM, K.OTHER_BYTES)]
