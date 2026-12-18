"""SEL-262: filing 79ef7fd2 (factory OODA-455) is answered.

`seldon cc return` for SEL-258 wrote factory FAC-462 `After:` OODA-381, a check-in the dispatcher had blocked
`session_failed` three days before. Nothing moves such a task but a hand, so FAC-462 and FAC-463 behind it waited
until a check-in superseded OODA-381. `latest_open` now passes over a blocked task unless the machine itself lifts the
block (`docs/evidence/return_after_blocked/decision.md`):

- kept: a dispatcher block whose outcome the dispatcher redrives on its own (`redrive.AUTO_REDRIVE_REASONS`), and a
  declared block written for its cross-project waits (AD-038-R9, R55), which the pass lifts when they are met;
- passed over: every other block, `session_failed`, `merge_blocked`, `stop_gate_unpassed`, a hold in a person's
  words, a block with no reason.

The block is read from what the graph stores (`block_reason`, AD-038-R7; `claimed_by`; `waits_on_external`), with no
database: a stand-in driver returns the rows the graph would, newest first, as SEL-258's test does.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from seldon.core import returns as RT

TODAY = date(2026, 12, 18)
LOG = "logs/dispatch/x.log"


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def data(self):
        return list(self._rows)


class _Session:
    def __init__(self, rows):
        self._rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def run(self, *_a, **_k):
        return _Result(self._rows)


class _Driver:
    def __init__(self, rows):
        self._rows = rows

    def session(self, database=None):
        return _Session(self._rows)


def _task(root: Path, stem: str, *, state: str = "proposed", reason: str | None = None,
          claimed_by: str | None = None, waits: list | None = None, premises: list | None = None) -> dict:
    lines = [f"# {stem}", "", f"**Status:** {state}"]
    if premises is not None:
        lines += ["**Premises:**", *premises]
    lines += ["", "## Part A", "", "Do it."]
    (root / "cc_tasks").mkdir(parents=True, exist_ok=True)
    (root / "cc_tasks" / f"{stem}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"f": f"cc_tasks/{stem}.md", "d": stem, "s": state, "r": reason, "c": claimed_by, "w": waits}


def _dispatcher(outcome_label: str) -> str:
    return f"dispatcher: {outcome_label} (exit 1; log {LOG})"


def _older(root: Path) -> dict:
    return _task(root, "2026-12-10_FAC-414_live_work")


# --- passed over --------------------------------------------------------------------------------------------------

def test_a_task_blocked_session_failed_is_passed_over_to_the_next_open_task(tmp_path):
    # The filing's case: OODA-381, blocked `dispatcher: session_failed (exit 1; ...)` and held once a day since.
    blocked = _task(tmp_path, "2026-12-12_OODA-381_check_in", state="blocked",
                    reason=_dispatcher("session_failed"), claimed_by="dispatcher:abc")
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == older["d"]


def test_none_when_the_only_open_task_is_blocked_where_nothing_moves_it(tmp_path):
    blocked = _task(tmp_path, "2026-12-12_OODA-381_check_in", state="blocked",
                    reason=_dispatcher("session_failed"), claimed_by="dispatcher:abc")
    assert RT.latest_open(_Driver([blocked]), "db", tmp_path, today=TODAY) is None


def test_a_hold_in_a_persons_words_is_passed_over(tmp_path):
    hold = _task(tmp_path, "2026-12-13_FAC-450_held", state="blocked",
                 reason="held on the operator's word until the plan is read")
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([hold, older]), "db", tmp_path, today=TODAY) == older["d"]


def test_a_hold_with_waits_whose_reason_is_not_written_for_them_is_passed_over(tmp_path):
    # AD-038-R55: R9 lifts a declared block only when its reason opens "waits on"; this one never lifts on its own.
    hold = _task(tmp_path, "2026-12-13_FAC-451_held_with_waits", state="blocked",
                 reason="a fault under diagnosis", waits=["seldon:0123456789abcdef"])
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([hold, older]), "db", tmp_path, today=TODAY) == older["d"]


def test_a_merge_blocked_task_is_passed_over(tmp_path):
    # The decision's answer to the filing's question: a merge block waits on a person resolving its Issue, then a
    # redrive (`held_remedy`); nothing in the machine moves it, finished work on its branch or not.
    for label in ("merge_blocked", "stop_gate_unpassed", "hard_stopped: disk_ceiling",
                  "session_stopped: andon", "interrupted_thrice", "return_unfiled (merged): x"):
        blocked = _task(tmp_path, "2026-12-14_FAC-460_blocked", state="blocked",
                        reason=f"dispatcher: {label}" if label.startswith("return_unfiled") else _dispatcher(label),
                        claimed_by="dispatcher:abc")
        older = _older(tmp_path)
        assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == older["d"], label


def test_a_block_with_no_reason_is_passed_over(tmp_path):
    blocked = _task(tmp_path, "2026-12-14_FAC-461_no_reason", state="blocked")
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == older["d"]


# --- kept ---------------------------------------------------------------------------------------------------------

def test_a_block_the_dispatcher_redrives_itself_is_still_chosen(tmp_path):
    for label in ("usage_limit: seven_day refused until 2026-12-19T00:00:00Z", "interrupted", "database_unavailable"):
        blocked = _task(tmp_path, "2026-12-14_FAC-470_redriven", state="blocked", reason=_dispatcher(label),
                        claimed_by="dispatcher:abc")
        older = _older(tmp_path)
        assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == blocked["d"], label


def test_a_declared_block_written_for_its_waits_is_still_chosen(tmp_path):
    blocked = _task(tmp_path, "2026-12-14_FAC-471_waits", state="blocked",
                    reason="waits on seldon:0123456789abcdef", waits=["seldon:0123456789abcdef-0000"])
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == blocked["d"]


def test_a_wait_block_the_dispatcher_set_is_read_by_its_outcome_not_its_waits(tmp_path):
    # R9 lifts only declared blocks (no `dispatcher:` claim); a session the dispatcher halted keeps AD-038-R2's rule.
    blocked = _task(tmp_path, "2026-12-14_FAC-472_halted", state="blocked", reason=_dispatcher("session_failed"),
                    claimed_by="dispatcher:abc", waits=["seldon:0123456789abcdef"])
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([blocked, older]), "db", tmp_path, today=TODAY) == older["d"]


def test_open_states_other_than_blocked_are_unchanged(tmp_path):
    for state in ("proposed", "accepted", "in_progress"):
        newest = _task(tmp_path, f"2026-12-14_FAC-480_{state}", state=state, reason=None)
        older = _older(tmp_path)
        assert RT.latest_open(_Driver([newest, older]), "db", tmp_path, today=TODAY) == newest["d"], state
    assert RT.OPEN_STATES == ("proposed", "accepted", "in_progress", "blocked")


# --- SEL-052 and SEL-258 unchanged -------------------------------------------------------------------------------

def test_sel052_future_and_sel258_dated_wait_are_still_passed_over(tmp_path):
    future = {"f": "cc_tasks/2026-12-16_FAC-2_parked.md", "d": "FUTURE: a parked idea", "s": "proposed"}
    dated = _task(tmp_path, "2026-12-15_FAC-415_dated_wait",
                  premises=['- premise: it is 2026-12-20 or later | check: sh -c "test $(date +%Y%m%d) -ge 20261220"'
                            ' | at: launch'])
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([future, dated, older]), "db", tmp_path, today=TODAY) == older["d"]


def test_a_blocked_row_from_a_graph_without_the_new_fields_reads_as_a_block_nothing_moves(tmp_path):
    # A row the query returns with state blocked and no reason property at all (AD-038-R7 requires one; an old graph
    # may lack it) is passed over, as a block with no reason is.
    row = {"f": "cc_tasks/2026-12-14_FAC-490_old.md", "d": "old", "s": "blocked"}
    older = _older(tmp_path)
    assert RT.latest_open(_Driver([row, older]), "db", tmp_path, today=TODAY) == older["d"]
