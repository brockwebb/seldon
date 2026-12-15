"""SEL-257 (filing 9cdae1cd and its ADDENDUM 01): a Stop round whose only difference is volatile output reads as no
progress.

`cc_tasks/2026-12-15_SEL-257_filing_9cdae1cd_is_answered_a_stop_round_whose_only_difference_is_volatile_output_reads_as_no_progress.md`.
Two instances held a session for ten and eleven rounds: icsp_notebook ICSP-019, whose passing `make ci-local` printed a
different `pip-build-env-<8 random chars>` every round, and factory DIAG-028, whose only failing row was the scoped
gate, hashed as its raw last 300 characters, which moved with pytest's `in 92.45s (0:01:32)` summary. LOOP-001's
cases (`tests/test_loop001_no_progress.py`) stay as they are.

Prior art (decision: `docs/evidence/no_progress_volatile_rounds/decision.md`): ApprovalTests' scrubbers, a list of
regular expressions replacing a run-varying token by a placeholder before comparison; and the Reproducible Builds
practice of normalising paths and times before a hash. No model call, no Neo4j.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import stations as Q
from seldon.core.dispatch import load_dispatch_config
from tests import stations_scaffold as F

VOLATILE = Q.STATIONS_DEFAULTS["no_progress_volatile"]

#: setuptools' warning from the editable install `make ci-local` performs, as icsp_notebook's rounds 9 and 10 printed
#: it (filing 9cdae1cd section 1); only the 8 characters after `pip-build-env-` differ.
PIP_LINE = ("/private/var/folders/x1/abcd1234/T/pip-build-env-{rand}/overlay/lib/python3.12/site-packages/setuptools/"
            "_distutils/dist.py:261: BuildBackendWarning: Unknown distribution option: 'tests_require'\n")
CI_OUT = "ruff check .\nAll checks passed!\n{pip}" + "pytest -q\n123 passed in 4.20s\n"

#: The scoped gate's output ahead of its summary line: long enough that the row's 300-character window is cut.
GATE_BODY = ("".join(f"tests/test_module_{n:03d}.py ........................................ [ {n:3d}%]\n"
                     for n in range(1, 12))
             + "=========================== short test summary info ============================\n"
             + "FAILED tests/test_factory_code_selection_coverage_map.py::test_every_code_has_a_map - AssertionError\n")
GATE_ROW_CHARS = 300  # `dispatch_stations._stop_gate_plan` keeps the gate result's last 300 characters.


def gate_tail(summary: str, body: str = GATE_BODY) -> str:
    return (body + f"======================== 1 failed, 2017 passed {summary} =========================\n")[
        -GATE_ROW_CHARS:]


def passing_ci_row(rand: str, extra: str = "") -> dict:
    text = CI_OUT.format(pip=PIP_LINE.format(rand=rand)) + extra
    return {"command": "make ci-local", "outcome": "pass", "exit": 0, "tail": text[-1500:],
            "output_sha256": Q.output_fingerprint(0, text, "", VOLATILE)}


FAILING_ROW = {"command": "test -f docs/evidence/icsp019/live_gates.txt", "outcome": "fail", "exit": 1, "tail": "",
               "output_sha256": Q.output_fingerprint(1, "", "", VOLATILE)}


def gate_row(tail: str, exit_code: int = 1, outcome: str = "fail") -> dict:
    """The scoped gate's row as `stop_gate` builds it: no `output_sha256`, the row's raw `tail`."""
    return {"command": "seldon gate run (scoped; scoped: lane, reach)", "exit": exit_code, "outcome": outcome,
            "tail": tail}


def icsp_round(rand: str, extra: str = "") -> list:
    return [{"part": "A", "checks": [FAILING_ROW, passing_ci_row(rand, extra)]}]


def diag_round(tail: str, **kw) -> list:
    return [{"part": "A", "checks": [{**FAILING_ROW, "outcome": "pass", "exit": 0}]},
            {"part": "gate", "checks": [gate_row(tail, **kw)]}]


# -- instance 1: a passing check's pip build directory (icsp_notebook ICSP-019) ---------------------------------------

def test_a_passing_checks_pip_build_directory_alone_is_not_progress():
    assert Q.output_fingerprint(0, PIP_LINE.format(rand="0zgjw4kr"), "", VOLATILE) == \
        Q.output_fingerprint(0, PIP_LINE.format(rand="xupwbf45"), "", VOLATILE)
    assert Q.round_fingerprint(icsp_round("0zgjw4kr")) == Q.round_fingerprint(icsp_round("xupwbf45"))


@pytest.mark.parametrize("kind", ["build-env", "req-build", "ephem-wheel-cache", "install", "unpack", "wheel"])
def test_every_pip_temporary_directory_kind_is_masked(kind):
    """pip names each temporary directory `tempfile.mkdtemp(prefix=f"pip-{kind}-")`: 8 characters from
    `[a-z0-9_]` after the kind (`pip/_internal/utils/temp_dir.py`)."""
    a, b = f"/T/pip-{kind}-0zgjw4kr/x.py", f"/T/pip-{kind}-xupw_f45/x.py"
    assert Q.output_fingerprint(0, a, "", VOLATILE) == Q.output_fingerprint(0, b, "", VOLATILE)


def test_a_changed_line_in_a_passing_check_is_still_progress():
    assert Q.round_fingerprint(icsp_round("0zgjw4kr")) != \
        Q.round_fingerprint(icsp_round("xupwbf45", extra="ruff: 1 file reformatted\n"))


def test_a_word_after_pip_that_is_not_a_temporary_directory_is_not_masked():
    assert Q.output_fingerprint(0, "pip-audit-reported", "", VOLATILE) != \
        Q.output_fingerprint(0, "pip-audit-different", "", VOLATILE)


# -- instance 2: the scoped gate's own row (factory DIAG-028) ---------------------------------------------------------

def test_the_gate_rows_pytest_time_alone_is_not_progress_though_the_window_shifts():
    """DIAG-028 rounds 1 and 3: `in 92.45s (0:01:32)` against `in 134.35s (0:02:14)`; the longer text moves the
    300-character window one character into the stable body, so the raw tails differ outside the summary too."""
    one, three = gate_tail("in 92.45s (0:01:32)"), gate_tail("in 134.35s (0:02:14)")
    assert len(one) == len(three) == GATE_ROW_CHARS and one[:20] != three[:20], "the window must shift for this case"
    assert Q.round_fingerprint(diag_round(one)) == Q.round_fingerprint(diag_round(three))
    assert Q.round_fingerprint(diag_round(one)) == Q.round_fingerprint(diag_round(gate_tail("in 88.60s (0:01:28)")))


def test_pytests_clock_form_is_masked():
    assert Q.output_fingerprint(1, "1 failed in 92.45s (0:01:32)", "", VOLATILE) == \
        Q.output_fingerprint(1, "1 failed in 134.35s (0:02:14)", "", VOLATILE)
    assert Q.output_fingerprint(1, "in 90061.00s (1 day, 1:01:01)", "", VOLATILE) == \
        Q.output_fingerprint(1, "in 90062.00s (1 day, 1:01:02)", "", VOLATILE)


def test_a_gate_row_whose_failing_test_changes_is_still_progress():
    other = GATE_BODY.replace("test_every_code_has_a_map", "test_every_code_has_a_row")
    assert Q.round_fingerprint(diag_round(gate_tail("in 92.45s (0:01:32)"))) != \
        Q.round_fingerprint(diag_round(gate_tail("in 92.45s (0:01:32)", body=other)))


def test_a_gate_row_whose_counts_change_is_still_progress():
    a = gate_tail("in 92.45s (0:01:32)")
    b = a.replace("1 failed, 2017 passed", "2 failed, 2016 passed")
    assert Q.round_fingerprint(diag_round(a)) != Q.round_fingerprint(diag_round(b))


def test_a_gate_row_whose_exit_or_outcome_changes_is_still_progress():
    t = gate_tail("in 92.45s (0:01:32)")
    base = Q.round_fingerprint(diag_round(t))
    assert base != Q.round_fingerprint(diag_round(t, exit_code=2))
    assert base != Q.round_fingerprint(diag_round(t, exit_code=0, outcome="pass"))


def test_a_short_row_without_output_is_hashed_whole():
    """The gate's other synthetic rows (tree dirt, merges, sections) carry a one-line tail shorter than the window:
    every character of it still counts."""
    row = lambda tail: [{"part": "tree", "checks": [{"command": "git status --porcelain", "exit": 1, "outcome": "fail",
                                                      "tail": tail}]}]
    assert Q.round_fingerprint(row("commit or remove before ending: a.txt")) != \
        Q.round_fingerprint(row("commit or remove before ending: b.txt"))


def test_the_tail_window_is_configurable_and_validated(tmp_path):
    assert isinstance(Q.STATIONS_DEFAULTS["no_progress_tail_chars"], int)
    assert 0 < Q.STATIONS_DEFAULTS["no_progress_tail_chars"] < GATE_ROW_CHARS
    p = F.make_project(tmp_path)
    cfg = load_dispatch_config(p)
    for bad in (0, -5, "200", 2.5, True):
        cfg.setdefault("stations", {})["no_progress_tail_chars"] = bad
        with pytest.raises(Q.StationsConfigError, match="no_progress_tail_chars"):
            Q.load_stations_config(cfg)


# -- the Stop gate end to end, with the scoped gate's row -------------------------------------------------------------

def _gate(p: Path, gate: dict) -> dict:
    evs = F.events(p)
    out = Q.stop_gate(p, Q.last_launch(evs, F.TASK_ID), evs, Q.load_stations_config(load_dispatch_config(p)), p, None,
                      gate=gate)
    F.append_event(p, F.make_event(Q.EVENT_STOP_GATE, "cc", "accepted", out["record"]))
    return out


def _project(tmp_path):
    p = F.make_project(tmp_path)  # Part A's check passes: the gate row is the only failure, as in DIAG-028.
    F.launch(p, session_id="child-1")
    F.write_log(p, 1000)
    F.record(p, Q.EVENT_PART_COMPLETE, {"part": "A", "planned_share": 0.5, "tokens": 10})
    return p


def _red(summary: str, body: str = GATE_BODY) -> dict:
    return {"tier": "scoped", "reason": "scoped: lane, reach", "outcome": "fail", "exit_code": 1,
            "tail": gate_tail(summary, body)}


def test_the_stop_gate_lets_a_session_go_when_only_the_gate_rows_time_moved(tmp_path):
    p = _project(tmp_path)
    assert _gate(p, _red("in 92.45s (0:01:32)"))["record"]["verdict"] == "block"
    second = _gate(p, _red("in 134.35s (0:02:14)"))
    assert second["record"]["verdict"] == "no_progress", second["record"]
    assert second["record"]["no_progress"] == {"rounds": [1, 2]}


def test_the_stop_gate_holds_a_session_whose_gate_row_changed(tmp_path):
    p = _project(tmp_path)
    assert _gate(p, _red("in 92.45s (0:01:32)"))["record"]["verdict"] == "block"
    other = GATE_BODY.replace("test_every_code_has_a_map", "test_every_code_has_a_row")
    assert _gate(p, _red("in 134.35s (0:02:14)", body=other))["record"]["verdict"] == "block"
