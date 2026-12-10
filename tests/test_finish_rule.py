"""SEL-205 (AD-041-R1, R2, R5; plan item 7): finish classification, tested where it lives.

`seldon/core/finish_rule.py:classify_finish` is the if/return cascade that `finish_session` ran inline: from the facts
the finish read, which outcome a worktree session's finish records. One test per outcome of the cascade, and one per
order the cascade keeps, all in process: no project, no graph, no git, no child process.

The rule claims of three whole-pass tests of `tests/test_dispatch_launch.py` are here: the failing session (a
non-zero exit), the zero exit with no RESULT, and the RESULT not committed on the branch (`committed` is False). Their
wiring (the RESULT read from the branch, the graph walked to `blocked`, the record written) is carried by the tests
named in that file where each retired test stood.
"""
from __future__ import annotations

import pytest

from seldon.core import finish_rule as FR

GATE_PASSED = {"passed": True, "runs": 1, "verdict": "pass", "why": None}
GATE_NOT_RUN = {"passed": True, "runs": 0, "verdict": None, "why": None}
GATE_UNPASSED = {"passed": False, "runs": 1, "verdict": "block", "why": "A: test -f out.txt"}
TERMINAL = ("withdrawn", "superseded", "rejected", "verified")


def facts(**over) -> dict:
    """A green finish: exit 0, RESULT committed, the Stop gate passed, the task still `in_progress`. `green` is the
    shell's `is_green` over those three, passed as a fact (the shell reads it first for the breaker's record)."""
    base = {"exit_code": 0, "committed": True, "gate": GATE_PASSED, "green": True, "breaker": False,
            "database_failed": False,
            "graph_state": "in_progress", "terminal_states": TERMINAL, "receipt_ok": True,
            "max_resumes": 2}
    return {**base, **over}


class Readers:
    """The four readers the cascade asks only when it reaches them, counting the asks."""

    def __init__(self, stops=(), andon=(), reading=None, worth=False, limit=None):
        self.asked = []
        self._stops, self._andon, self._limit = list(stops), list(andon), limit
        self._reading = reading or {"interrupted": False, "resumes_before": 0}
        self._worth = worth

    def hard_stops(self):
        self.asked.append("hard_stops")
        return self._stops

    def andon(self):
        self.asked.append("andon")
        return self._andon

    def interruption(self):
        self.asked.append("interruption")
        return self._reading, self._worth

    def usage_limit(self):
        self.asked.append("usage_limit")
        return self._limit

    def classify(self, f):
        return FR.classify_finish(f, hard_stops=self.hard_stops, andon=self.andon, interruption=self.interruption,
                                  usage_limit=self.usage_limit)


# ------------------------------------------------------------------------------------------------ the green path

def test_a_green_finish_merges_with_nothing_added():
    r = Readers()
    assert r.classify(facts()) == {"outcome": FR.MERGE, "record": {}}
    assert r.asked == ["hard_stops", "andon"]


def test_a_session_that_completed_its_task_itself_still_merges():
    assert Readers().classify(facts(graph_state="completed"))["outcome"] == FR.MERGE


def test_a_gate_that_never_ran_lets_an_ordinary_finish_through():
    """A gate that never ran is not green, yet a finish with no breaker trip merges: green decides only a trip."""
    assert Readers().classify(facts(gate=GATE_NOT_RUN, green=False))["outcome"] == FR.MERGE


# ----------------------------------------------------------- the plan's three tests' rule claims (test_dispatch_launch)

def test_a_failing_session_is_session_failed():
    """`test_a_failing_session_blocks_the_task_and_is_never_retried`'s rule claim: exit 3, no RESULT."""
    r = Readers()
    d = r.classify(facts(exit_code=3, committed=False))
    assert d == {"outcome": FR.SESSION_FAILED, "record": {}}
    # SEL-155: a non-zero exit is read for a refused usage limit before the interruption reading.
    assert r.asked == ["hard_stops", "andon", "usage_limit", "interruption"]


def test_a_non_zero_exit_with_its_result_committed_is_still_session_failed():
    """Exit is part of the evidence on its own: a RESULT on the branch does not merge a session that exited 1."""
    assert Readers().classify(facts(exit_code=1))["outcome"] == FR.SESSION_FAILED


def test_a_zero_exit_with_no_result_is_session_failed():
    """`test_a_zero_exit_with_no_result_file_still_blocks`'s rule claim: exit 0 is not completion."""
    r = Readers()
    assert r.classify(facts(committed=False)) == {"outcome": FR.SESSION_FAILED, "record": {}}
    assert "interruption" not in r.asked


def test_a_result_not_committed_on_the_branch_is_session_failed():
    """`test_a_result_not_committed_on_the_branch_still_blocks`'s rule claim. The fact is `committed`, read from the
    branch by the shell; a RESULT on the worktree's disk only is `committed=False` here."""
    assert Readers().classify(facts(committed=False, graph_state="in_progress"))["outcome"] == FR.SESSION_FAILED


@pytest.mark.parametrize("state", ["accepted", "blocked", "proposed", None])
def test_a_task_in_a_state_other_than_running_or_done_is_session_failed(state):
    assert Readers().classify(facts(graph_state=state))["outcome"] == FR.SESSION_FAILED


# --------------------------------------------------------------------------------------- the cascade, in its order

def test_an_unreadable_graph_is_database_unavailable_before_anything_else():
    r = Readers(stops=[{"reason": "disk_ceiling"}])
    d = r.classify(facts(database_failed=True, breaker=True, exit_code=1, committed=False, graph_state=None))
    assert d == {"outcome": FR.DATABASE_UNAVAILABLE, "record": {}}
    assert r.asked == []


def test_a_breaker_trip_on_work_not_green_is_classifier_breaker():
    """SEL-165: the transport is asked first (and only it); with no transport evidence the breaker decides."""
    r = Readers()
    assert r.classify(facts(breaker=True, gate=GATE_NOT_RUN, green=False))["outcome"] == FR.CLASSIFIER_BREAKER
    assert r.asked == ["interruption"]


@pytest.mark.parametrize("resumes_before,outcome", [(0, FR.INTERRUPTED), (2, FR.INTERRUPTED_THRICE)])
def test_a_breaker_trip_on_a_session_the_transport_cut_off_is_interrupted(resumes_before, outcome):
    """SEL-165 (filing dc4c5ad8, AD-034-R21): the transport is read before the breaker, and R22's cap still holds."""
    reading = {"interrupted": True, "evidence": ["retries_exhausted"], "resumes_before": resumes_before}
    d = Readers(reading=reading, worth=True).classify(facts(breaker=True, gate=GATE_NOT_RUN, green=False,
                                                            exit_code=1, committed=False))
    assert d == {"outcome": outcome, "record": {"interruption": reading, "failure": outcome}}


def test_a_breaker_trip_on_green_work_merges():
    """DISP-002 (AD-034 ADDENDUM 02): green is exit 0, the RESULT committed, and a Stop gate that RAN and passed."""
    assert Readers().classify(facts(breaker=True))["outcome"] == FR.MERGE



@pytest.mark.parametrize("code,committed,gate,green", [
    (0, True, GATE_PASSED, True), (1, True, GATE_PASSED, False), (0, False, GATE_PASSED, False),
    (0, True, GATE_NOT_RUN, False), (0, True, GATE_UNPASSED, False), (0, True, None, False)])
def test_green_is_exit_zero_a_committed_result_and_a_gate_that_ran_and_passed(code, committed, gate, green):
    assert FR.is_green(code, committed, gate) is green


@pytest.mark.parametrize("state", TERMINAL)
def test_a_task_that_ended_under_its_session_is_session_failed_whatever_else(state):
    """SEL-034 Part A: nothing merges whatever its gate said, and no stop is read."""
    r = Readers(stops=[{"reason": "disk_ceiling"}])
    assert r.classify(facts(graph_state=state)) == {"outcome": FR.SESSION_FAILED, "record": {"task_terminal": state}}
    assert r.asked == []


def test_a_hard_stop_is_hard_stopped_with_its_reasons_and_the_andon_is_not_read():
    stops = [{"reason": "spend_ceiling", "kind": "hard"}, {"reason": "disk_ceiling", "kind": "hard"}]
    r = Readers(stops=stops, andon=[{"reason": "operator"}])
    d = r.classify(facts())
    assert d == {"outcome": FR.HARD_STOPPED,
                 "record": {"hard_stop": {"reasons": ["spend_ceiling", "disk_ceiling"], "stops": stops}}}
    assert r.asked == ["hard_stops"]


def test_an_andon_is_session_stopped_with_its_reasons():
    andon = [{"reason": "the operator pulled it", "kind": "andon"}]
    r = Readers(andon=andon)
    d = r.classify(facts(exit_code=1, gate=GATE_UNPASSED))
    assert d == {"outcome": FR.SESSION_STOPPED,
                 "record": {"andon": {"reasons": ["the operator pulled it"], "stops": andon}}}
    assert r.asked == ["hard_stops", "andon"]


@pytest.mark.parametrize("before,outcome", [(0, "interrupted"), (1, "interrupted"), (2, "interrupted_thrice"),
                                            (5, "interrupted_thrice")])
def test_an_interrupted_session_is_redriven_twice_then_interrupted_thrice(before, outcome):
    """AD-034-R21, R22: at most two redrives; the reading is recorded and the outcome is the failure."""
    reading = {"interrupted": True, "resumes_before": before, "evidence": ["stream cut"]}
    d = Readers(reading=reading, worth=True).classify(facts(exit_code=1, committed=False))
    assert d == {"outcome": outcome, "record": {"interruption": reading, "failure": outcome}}


LIMIT = {"rate_limit_type": "seven_day", "resets_at": "2026-12-05T02:00:00Z"}


def test_a_launch_the_usage_limit_refused_is_usage_limit_with_its_reset_and_no_interruption_read():
    """SEL-155 (AD-038-R53): a non-zero exit whose log carries a refused limit and no model turn is the account's
    stop, classed before SEL-040's interruption reading, with the limit the redrive answers at its reset."""
    r = Readers(limit=LIMIT, reading={"interrupted": True, "resumes_before": 0}, worth=True)
    d = r.classify(facts(exit_code=1, committed=False, gate=GATE_NOT_RUN))
    assert d == {"outcome": FR.USAGE_LIMIT, "record": {"failure": FR.USAGE_LIMIT, "usage_limit": LIMIT}}
    assert r.asked == ["hard_stops", "andon", "usage_limit"]


def test_the_usage_limit_is_read_after_the_andon_and_never_for_a_zero_exit():
    andon = [{"reason": "operator"}]
    r = Readers(andon=andon, limit=LIMIT)
    assert r.classify(facts(exit_code=1))["outcome"] == FR.SESSION_STOPPED
    assert "usage_limit" not in r.asked
    r = Readers(limit=LIMIT)
    assert r.classify(facts(gate=GATE_UNPASSED))["outcome"] == FR.STOP_GATE_UNPASSED
    assert "usage_limit" not in r.asked


def test_a_failed_session_with_no_refused_limit_goes_on_to_the_interruption_reading():
    r = Readers(limit=None)
    assert r.classify(facts(exit_code=1))["outcome"] == FR.SESSION_FAILED
    assert r.asked == ["hard_stops", "andon", "usage_limit", "interruption"]


def test_an_unpassed_stop_gate_is_stop_gate_unpassed_with_the_reading_when_it_says_something():
    reading = {"interrupted": False, "resumes_before": 0, "undecided": True}
    d = Readers(reading=reading, worth=True).classify(facts(gate=GATE_UNPASSED))
    assert d == {"outcome": FR.STOP_GATE_UNPASSED, "record": {"interruption": reading}}


def test_an_ordinary_failure_carries_no_reading():
    """SEL-040: only a reading that says more than "an ordinary failure" is recorded."""
    d = Readers(worth=False).classify(facts(gate=GATE_UNPASSED, exit_code=1))
    assert d == {"outcome": FR.STOP_GATE_UNPASSED, "record": {}}


def test_a_failed_session_carries_the_reading_when_it_says_something():
    reading = {"interrupted": False, "resumes_before": 0, "evidence": ["host slept"]}
    d = Readers(reading=reading, worth=True).classify(facts(exit_code=1))
    assert d == {"outcome": FR.SESSION_FAILED, "record": {"interruption": reading}}


def test_an_unverified_model_is_model_substituted_and_never_merged():
    """AD-035-R6."""
    d = Readers().classify(facts(receipt_ok=False))
    assert d == {"outcome": FR.MODEL_SUBSTITUTED, "record": {"failure": FR.MODEL_SUBSTITUTED}}


def test_a_failed_session_with_an_unverified_model_is_session_failed_first():
    assert Readers().classify(facts(receipt_ok=False, committed=False))["outcome"] == FR.SESSION_FAILED


# ------------------------------------------------------------------------- the names the rest of seldon reads

def test_the_outcome_names_are_the_ones_the_records_carry():
    """The rule imports no seldon module (AD-041-R1), so the names it shares are pinned here."""
    from seldon import models
    from seldon.commands import dispatch_worktree as W
    from seldon.core import interruption as INT
    from seldon.core import stations as QS
    from seldon.core import usage_limit as UL
    assert (FR.INTERRUPTED, FR.INTERRUPTED_THRICE) == (INT.INTERRUPTED, INT.INTERRUPTED_THRICE)
    assert FR.USAGE_LIMIT == UL.USAGE_LIMIT
    assert FR.MODEL_SUBSTITUTED == models.SUBSTITUTED
    assert (W.HARD_STOPPED, W.SESSION_STOPPED) == (FR.HARD_STOPPED, FR.SESSION_STOPPED)
    assert W.is_green is FR.is_green
    assert tuple(QS.TERMINAL_TASK_STATES) == TERMINAL


def test_the_rule_imports_only_the_standard_library():
    import ast
    from pathlib import Path
    tree = ast.parse(Path(FR.__file__).read_text(encoding="utf-8"))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | \
        {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert "seldon" not in names, names
