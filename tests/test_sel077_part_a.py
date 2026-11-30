"""SEL-077 Part A: the supervisor's inspection record and the premise timeouts (REVIEW-004 F-04, F-05, F-06).

`cc_tasks/2026-11-30_SEL-077_the_supervisors_inspection_record_premise_timeouts_and_the_smaller_review_004_findings.md`;
review record `docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/`.

* F-04: `recorded_inspector` records `supervisor_inspected` on the first call that inspected, not on a call that
  `inspect_in_flight` skipped because another inspector held the stations lock.
* F-05: a `premise_false` refusal ends the timeout streaks of the premises it names, and only theirs: each premise's
  consecutive timeouts are its own count, as each Kubernetes probe's `failureThreshold` is.
* F-06: one rule turns a check's run into a premise outcome for both paths (`stations.check_outcome`): a check killed
  at its timeout gave no reading, so a project premise is `unrunnable` (it was `false`), as a task premise is.
"""
from __future__ import annotations

import inspect

from seldon.commands import dispatch_worktree as W
from seldon.core import lane as LN
from seldon.core import stations as Q
from seldon.core.events import read_events

SKIPPED = {"task_id": "t", "skipped": "another inspector holds the stations lock", "reap": None}


# ================================================================== F-04: a skipped inspection is not on record

def _inspected_rows(project):
    return [e for e in read_events(project) if e["event_type"] == Q.EVENT_SUPERVISOR_INSPECTED]


def test_sel077_part_a_a_skipped_first_call_records_no_inspection(tmp_path):
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    outs = iter([SKIPPED, SKIPPED, {"reap": None}, {"reap": None}])
    inspector = W.recorded_inspector(lambda: next(outs), tmp_path, "t", "c")
    assert inspector() == SKIPPED
    assert inspector() == SKIPPED
    assert _inspected_rows(tmp_path) == [], "a call that inspected nothing is no inspection"
    assert inspector() == {"reap": None}
    assert inspector() == {"reap": None}
    rows = _inspected_rows(tmp_path)
    assert len(rows) == 1
    assert rows[0]["payload"] == {"task_id": "t", "child_session_id": "c", "error": None}


def test_sel077_part_a_an_inspection_that_errored_still_ran_and_is_recorded_with_its_error(tmp_path):
    """Control: `holder_inspector` returns an exception as `error`; that inspection ran, so it is on record."""
    (tmp_path / "seldon_events.jsonl").write_text("", encoding="utf-8")
    inspector = W.recorded_inspector(lambda: {"task_id": "t", "error": "boom", "reap": None}, tmp_path, "t", "c")
    inspector()
    (row,) = _inspected_rows(tmp_path)
    assert row["payload"]["error"] == "boom"


# ================================================================== F-05: one premise's streak is its own

def _timed_out(counts):
    return {"event_type": Q.EVENT_PREMISE_TIMED_OUT, "payload": {"task_id": "t", "counts": counts}}


def _refused_false(*rows):
    return {"event_type": "dispatch_refused",
            "payload": {"task_id": "t", "reason": Q.REFUSED_PREMISE_FALSE,
                        "false": [{"line": line, "statement": st, "kind": "check", "command": "x",
                                   "outcome": "false"} for line, st in rows]}}


def test_sel077_part_a_a_refusal_ends_only_the_streaks_of_the_premises_it_names(tmp_path):
    a = Q.premise_key({"line": 3, "statement": "A holds"})
    b = Q.premise_key({"line": 4, "statement": "B holds"})
    events = [_timed_out({b: 2}), _refused_false((3, "A holds"))]
    assert Q.premise_timeout_streaks(events, "t") == {b: 2}, "A's refusal does not restart B's count"
    events.append(_timed_out({a: 1, b: 2}))
    events.append(_refused_false((4, "B holds")))
    assert Q.premise_timeout_streaks(events, "t") == {a: 1}, "B's own escalation ends B's count"


def test_sel077_part_a_a_launch_and_a_pass_with_every_reading_still_end_every_streak():
    b = Q.premise_key({"line": 4, "statement": "B holds"})
    launched = {"event_type": "dispatch_launched", "payload": {"task_id": "t"}}
    assert Q.premise_timeout_streaks([_timed_out({b: 2}), launched], "t") == {}
    assert Q.premise_timeout_streaks([_timed_out({b: 2}), _timed_out({})], "t") == {}


def test_sel077_part_a_a_refusal_that_names_no_premises_ends_every_streak():
    """A `premise_false` refusal recorded without its `false` rows cannot say whose escalation it was, so it ends every
    count, as every refusal did before SEL-077."""
    b = Q.premise_key({"line": 4, "statement": "B holds"})
    bare = {"event_type": "dispatch_refused", "payload": {"task_id": "t", "reason": Q.REFUSED_PREMISE_FALSE}}
    assert Q.premise_timeout_streaks([_timed_out({b: 2}), bare], "t") == {}


def test_sel077_part_a_another_tasks_refusal_ends_nothing():
    b = Q.premise_key({"line": 4, "statement": "B holds"})
    other = _refused_false((4, "B holds"))
    other["payload"]["task_id"] = "u"
    assert Q.premise_timeout_streaks([_timed_out({b: 2}), other], "t") == {b: 2}


# ================================================================== F-06: one premise-outcome rule

RUNS = {
    "pass": {"outcome": "pass", "exit": 0, "tail": ""},
    "fail": {"outcome": "fail", "exit": 1, "tail": "no"},
    "unrunnable": {"outcome": "unrunnable", "exit": 127, "tail": "not found"},
    "timed_out": {"outcome": "fail", "exit": None, "timed_out": True, "tail": "timed out after 1s"},
}


def test_sel077_part_a_check_outcome_reads_a_timeout_as_no_reading():
    assert {k: Q.check_outcome(r) for k, r in RUNS.items()} == {
        "pass": "true", "fail": "false", "unrunnable": "unrunnable", "timed_out": "unrunnable"}


def test_sel077_part_a_a_project_premise_and_a_task_premise_read_one_run_alike(tmp_path):
    for name, r in RUNS.items():
        def run(*_a, _r=r, **_k):
            return dict(_r)
        task = Q.review_premises(tmp_path, "**Premises:**\n- premise: the thing holds | check: true\n",
                                 {"check_timeout_s": 5}, run=run)
        (task_row,) = task["premises"]
        project = LN.review_project_premises([{"statement": "the thing holds", "check": "true"}], run, tmp_path, 5)
        (project_row,) = project["premises"]
        assert project_row["outcome"] == task_row["outcome"], name
    assert project_row["timed_out"] is True, "the refusal says the check timed out, not that it failed"


def test_sel077_part_a_the_project_gate_says_why_its_timeout_is_not_counted():
    """F-06's other half: the consequence differs, and the gate's docstring records why (no Issue to escalate to; the
    stuck streak is its consecutive-pass threshold)."""
    from seldon.commands import dispatch as S
    doc = inspect.getdoc(S._project_premise_gate)
    assert "premise_timeouts_before_unrunnable" in doc and "stuck" in doc
