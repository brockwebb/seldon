"""SEL-309 (seldon:SEL-309-OPT-IN): seldon runs two tasks at once, on his word of 2026-12-24 and 2026-12-25.

Held here: the setting; that seldon's own reader accepts the record behind it, with the baseline worded as `seldon
dispatch status` printed it (otherwise a pass runs one lane, SEL-113); and, with the planner every pass uses, what runs
beside what. The check over every project's settings is `tests/test_dispatch_parallel_held.py`'s.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from seldon.core import dispatch as D
from seldon.core import qc

REPO = Path(__file__).resolve().parents[1]
RECORD = "seldon:SEL-309-OPT-IN"
STATUS = REPO / "docs/evidence/second_lane/dispatch_status_2026-12-25T1920Z.txt"


def _config() -> dict:
    return yaml.safe_load((REPO / "seldon.yaml").read_text(encoding="utf-8"))


def _row(task_id: str, *paths: str) -> dict:
    return {"task_id": task_id,
            "concurrency": {"exclusive": False, "paths": list(paths), "resources": [], "declared": True}}


def _plan(candidates: list, running: list) -> dict:
    block = D.load_dispatch_config(REPO, _config())
    return D.plan_launches(candidates, running, block["max_parallel"], block["resources"],
                           one_at_a_time=block["one_at_a_time"])


def test_the_record_opts_seldon_in_with_the_baseline_the_status_command_printed():
    config = _config()
    assert config["dispatch"]["max_parallel"] == 2
    readings = qc.parallel_readings(qc.parallel_records(REPO, config))
    # In seldon the project's register and seldon's own are one, so `parallel_records` lists each record twice.
    mine = next(r for r in readings["seldon"] if r["id"] == RECORD)
    assert mine["problem"] is None
    assert mine["baseline"] == qc.parse_baseline_words(STATUS.read_text(encoding="utf-8"))
    # The record is enough by itself: the earlier opt-in and return are not what lets seldon run two.
    assert qc.parallel_cap([mine]) == 2
    assert qc.parallel_findings(REPO / "seldon.yaml", readings, config) == []


def test_a_review_launches_beside_a_running_code_task_and_a_third_task_waits():
    p = _plan([_row("review", "docs/reviews/x/"), _row("diagnosis", "docs/evidence/y/")],
              [_row("fix", "seldon/core/moving.py")])
    assert p["launch"] == ["review"]
    assert p["deferred"]["diagnosis"]["reason"] == "max_parallel"


def test_two_code_tasks_that_share_a_file_run_one_after_the_other():
    p = _plan([_row("b", "seldon/core/qc.py")], [_row("a", "seldon/core/qc.py", "tests/test_a.py")])
    assert p["launch"] == [] and p["deferred"]["b"]["reason"] == "overlap"


def test_two_code_tasks_that_share_no_file_are_held_apart_with_no_writes_edge():
    """SEL-310 (AD-034-R75): by `dispatch.one_at_a_time`; until then each pair needed an edge."""
    p = _plan([_row("b", "seldon/core/governed.py"), _row("review", "docs/reviews/x/")],
              [_row("a", "seldon/core/moving.py")])
    assert p["deferred"]["b"]["reason"] == D.DEFERRED_ONE_AT_A_TIME
    assert p["launch"] == ["review"], "a held code task does not hold the slot from work that changes no code"
