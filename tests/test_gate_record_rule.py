"""SEL-196 (AD-041-R2, R5; plan item 6): the gate record's rules, tested in process by the decisions they return.

`seldon/core/gate_record_rule.py` holds the record half of the gate stage: which ledger line decides whether a tip's
tree is recorded (`coverage_decision`), and the merge round's record step (`must_run`, `without_running`,
`after_running`). Each test here is the rule half of a test in `tests/test_sel024_gate_record.py`, on that test's own
facts, or a rule claim no test made before (named in the test). No git, no project, no graph: the readers
`coverage_decision` takes are dictionaries.
"""
from __future__ import annotations

import pytest

from seldon.core import gate_record as GR
from seldon.core import gate_record_rule as RR

LEDGER = "ledger/passes.jsonl"
CODE, CODE2, TIP = "c0de" * 10, "c0d2" * 10, "71b0" * 10


def _decide(ledger_lines, diffs, read=(), union=("events.jsonl",)):
    """`coverage_decision` with `difference` read from `diffs` (a commit missing from it is not a commit here) and the
    `merge=union` files as housekeeping."""
    return RR.coverage_decision(TIP, ledger_lines, read, LEDGER, diffs.get,
                                lambda paths: {p for p in paths if p in union})


# ── coverage: which line decides (test_sel024's scratch-repository tests, on facts) ──────────────────────────────

def test_no_line_is_no_line():
    assert _decide([], {}) == {"covered": False, "tip": TIP, "recorded": None, "lines": 0, "reason": RR.NO_LINE}


def test_a_pass_line_covers_a_tip_that_differs_from_its_commit_by_the_ledger_and_housekeeping_only():
    cov = _decide([(CODE, True)], {CODE: [LEDGER]})
    assert cov == {"covered": True, "tip": TIP, "recorded": CODE, "lines": 1, "reason": None,
                   "recorded_kind": RR.FROM_LEDGER}
    # a merge=union file appended after the record keeps the tree identity
    assert _decide([(CODE, True)], {CODE: [LEDGER, "events.jsonl"]})["covered"]


def test_a_code_change_after_the_record_is_a_tree_nobody_recorded():
    cov = _decide([(CODE, True)], {CODE: [LEDGER, "code.py"]})
    assert cov["covered"] is False and cov["reason"] == RR.NO_LINE and cov["recorded"] is None


def test_a_newer_fail_for_the_same_tree_is_not_a_pass():
    cov = _decide([(CODE, True), (CODE, False)], {CODE: [LEDGER]})
    assert cov["covered"] is False and cov["reason"] == RR.RECORDED_FAIL and cov["recorded"] == CODE


def test_a_newer_pass_after_a_fail_covers():
    assert _decide([(CODE, False), (CODE, True)], {CODE: [LEDGER]})["covered"]


def test_a_line_naming_an_unknown_commit_decides_nothing_and_an_older_line_still_can():
    assert _decide([("0" * 40, True)], {})["reason"] == RR.NO_LINE
    cov = _decide([(CODE, True), ("0" * 40, False)], {CODE: [LEDGER]})
    assert cov["covered"] and cov["recorded"] == CODE


def test_the_newest_line_for_the_tip_tree_decides_and_a_line_for_another_tree_is_passed_over():
    cov = _decide([(CODE, True), (CODE2, False)], {CODE: [LEDGER], CODE2: ["code.py"]})
    assert cov["covered"] and cov["recorded"] == CODE and cov["lines"] == 2


def test_a_read_line_is_newer_than_the_ledger_and_names_its_event():
    """SEL-076 (REVIEW-004 F-09): a line read from a `gate_recorded` event, under `branch_line: discard`."""
    cov = _decide([(CODE, False)], {CODE: [LEDGER]}, read=[(CODE, True, "ev-1")])
    assert cov == {"covered": True, "tip": TIP, "recorded": CODE, "lines": 2, "reason": None,
                   "recorded_kind": RR.FROM_EVENT, "recorded_event": "ev-1"}
    assert _decide([], {CODE: []}, read=[(CODE, True)])["recorded_event"] is None


def test_the_rule_is_what_gate_record_coverage_answers():
    """`GR.coverage` is the rule over git's answers; the refusal names are the rule's."""
    assert GR.PASS_UNRECORDED == RR.PASS_UNRECORDED and GR.GATE_UNRUNNABLE == RR.GATE_UNRUNNABLE


# ── the record step ─────────────────────────────────────────────────────────────────────────────────────────────

COVERED = {"covered": True, "tip": TIP, "recorded": CODE, "lines": 1, "reason": None}
UNCOVERED = {"covered": False, "tip": TIP, "recorded": None, "lines": 0, "reason": RR.NO_LINE}


@pytest.mark.parametrize("cov, run_record, runs", [
    (COVERED, True, False), (COVERED, False, False), (UNCOVERED, True, True), (UNCOVERED, False, False)])
def test_the_command_runs_only_for_an_uncovered_tip_and_a_caller_that_may_run_it(cov, run_record, runs):
    """AD-034-R18: a caller holding the filing lock passes `run_record=False` and never runs the command."""
    assert RR.must_run(cov, run_record) is runs


def test_a_covered_tip_merges_as_it_is_and_nothing_ran():
    assert RR.without_running(COVERED, TIP, None, LEDGER) == {"ok": True, "tip": TIP,
                                                             "record": {"coverage": COVERED, "ran": False}}


def test_without_a_run_a_tree_whose_last_run_could_not_run_the_gate_is_gate_unrunnable():
    """A rule claim no scaffold test made: the round under the filing lock names the unrunnable run it found."""
    got = RR.without_running(UNCOVERED, TIP, {"outcome": "unrunnable", "gate": {"missing": ["ruff"]}}, LEDGER)
    assert got == {"ok": False, "reason": RR.GATE_UNRUNNABLE, "files": [LEDGER],
                   "detail": {"record": UNCOVERED, "gate": {"missing": ["ruff"]}}}


def test_without_a_run_a_tree_whose_last_run_failed_is_pass_unrecorded_naming_that_run():
    got = RR.without_running(UNCOVERED, TIP, {"outcome": "fail", "gate": {"exit": 1}}, LEDGER)
    assert got["reason"] == RR.PASS_UNRECORDED and got["detail"] == {"record": UNCOVERED, "gate": {"exit": 1},
                                                                    "deferred": None}


def test_without_a_run_and_with_no_run_recorded_the_record_is_deferred_to_the_pass():
    """A rule claim no scaffold test made: AD-034-R18's deferral is named, so the block says why nothing ran."""
    got = RR.without_running(UNCOVERED, TIP, None, LEDGER)
    assert got["reason"] == RR.PASS_UNRECORDED and got["files"] == [LEDGER]
    assert got["detail"] == {"record": UNCOVERED, "gate": None, "deferred": RR.FILING_LOCK}


def _rec(outcome, ledger_commit=None, **extra):
    return {"outcome": outcome, "gate": {"outcome": outcome}, "ledger_commit": ledger_commit, **extra}


def test_a_gate_that_could_not_run_is_gate_unrunnable_and_never_a_pass():
    """test_sel024's huddle test, its rule half: an unrunnable run blocks `gate_unrunnable` on the coverage before."""
    got = RR.after_running(UNCOVERED, _rec("unrunnable"), None, None, None, LEDGER)
    assert got == {"ok": False, "reason": RR.GATE_UNRUNNABLE, "files": [LEDGER],
                   "detail": {"record": UNCOVERED, "gate": {"outcome": "unrunnable"}}}


def test_a_run_that_left_anything_uncommitted_blocks_naming_the_paths():
    got = RR.after_running(UNCOVERED, _rec("pass"), ["out/stray.txt"], None, None, LEDGER)
    assert got == {"ok": False, "reason": RR.UNCOMMITTED_CHANGES, "files": ["out/stray.txt"],
                   "detail": {"gate": {"outcome": "pass"}}}


@pytest.mark.parametrize("after_reason, passed", [(RR.RECORDED_FAIL, False), (RR.NO_LINE, None)])
def test_a_run_whose_line_does_not_cover_the_new_tip_is_pass_unrecorded(after_reason, passed):
    """test_sel024's `[fail-recorded_fail]` and `[none-no_line]`, their rule half: the coverage after decides, and the
    block carries it with any error committing the line."""
    after = {"covered": False, "tip": "n" * 40, "recorded": CODE if passed is False else None, "lines": 1,
             "reason": after_reason}
    got = RR.after_running(UNCOVERED, _rec("fail", commit_error="index.lock"), [], after, "n" * 40, LEDGER)
    assert got == {"ok": False, "reason": RR.PASS_UNRECORDED, "files": [LEDGER],
                   "detail": {"record": after, "gate": {"outcome": "fail"}, "commit_error": "index.lock"}}


def test_a_run_whose_line_covers_the_new_tip_merges_the_new_tip():
    after = {**COVERED, "tip": "n" * 40}
    got = RR.after_running(UNCOVERED, _rec("pass", ledger_commit="l" * 40), [], after, "n" * 40, LEDGER)
    assert got == {"ok": True, "tip": "n" * 40, "record": {"coverage": after, "ran": True,
                                                           "gate": {"outcome": "pass"}, "ledger_commit": "l" * 40}}
