"""SEL-310 (AD-034 ADDENDUM 56): a project names, in `dispatch.one_at_a_time`, paths of which only one running task may
hold any part, and the planner keeps two tasks that both reach into one from running at once.

Before it the planner compared the two tasks' own paths, so two fixes in different files under `seldon/` ran side by
side unless someone had joined them by a `writes` edge. A code task that waits its turn holds back other code tasks only:
a diagnosis, a review or a release move still takes the free slot, also where it shares a record folder with it.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_worktree as DW
from seldon.core import dispatch as D

REPO = Path(__file__).resolve().parents[1]
CODE = ["seldon/"]
PENDING = "docs/decisions/register/pending/"


def _conc(*paths: str, exclusive: bool = False) -> dict:
    return {"exclusive": exclusive, "paths": list(paths), "resources": [], "declared": True, "error": None}


def _row(task_id: str, *paths: str, writes_with: tuple = (), exclusive: bool = False, lane: bool = False) -> dict:
    return {"task_id": task_id, "writes_with": list(writes_with), "lane": lane,
            "concurrency": _conc(*paths, exclusive=exclusive)}


def _plan(candidates: list, running: list, slots: int = 2, one=CODE, **kw) -> dict:
    return D.plan_launches(candidates, running, slots, {}, one_at_a_time=one, **kw)


# ------------------------------------------------------------------------------------------------- the rule

def test_seldons_own_setting_keeps_two_tasks_that_change_its_code_apart():
    """Through the pass's own `_plan` and the loaded seldon.yaml, so the setting, the loader and the call are held."""
    cfg = D.load_dispatch_config(REPO, yaml.safe_load((REPO / "seldon.yaml").read_text(encoding="utf-8")))
    rows = [{**_row("a", "seldon/core/moving.py"), "eligible": True, "failed": [], "criteria": {"c6": {"ok": True}}},
            {**_row("b", "seldon/core/governed.py"), "eligible": True, "failed": [], "criteria": {"c6": {"ok": True}}}]
    plan = DW._plan(rows, [], cfg, None)
    assert plan["launch"] == ["a"]
    assert plan["deferred"] == {"b": {"reason": D.DEFERRED_ONE_AT_A_TIME, "with": ["a"], "overlap": ["seldon/"]}}
    assert rows[1]["eligible"] is False and rows[1]["criteria"]["c6"]["deferred"]["overlap"] == ["seldon/"]


def test_a_code_task_waits_for_a_running_one_and_the_wait_names_the_path():
    p = _plan([_row("b", "seldon/core/governed.py")], [_row("a", "seldon/core/moving.py")])
    assert p == {"launch": [], "deferred": {
        "b": {"reason": D.DEFERRED_ONE_AT_A_TIME, "with": ["a"], "overlap": ["seldon/"]}}}


def test_a_pair_that_also_shares_a_file_is_an_overlap_that_names_the_file_and_the_path():
    p = _plan([_row("b", "seldon/core/qc.py")], [_row("a", "seldon/core/qc.py")])
    assert p["deferred"]["b"] == {"reason": "overlap", "with": ["a"],
                                  "overlap": ["seldon/core/qc.py ~ seldon/core/qc.py", "seldon/"]}


@pytest.mark.parametrize("touches", ["seldon/", "seldon", "./seldon/core/", "Seldon/core/x.py", "**/x.py", "*"])
def test_every_spelling_that_can_reach_into_the_path_counts(touches):
    p = _plan([_row("b", touches)], [_row("a", "seldon/core/moving.py")])
    assert p["launch"] == [] and "seldon/" in p["deferred"]["b"]["overlap"]


@pytest.mark.parametrize("touches", ["seldon.yaml", "tests/test_x.py", "docs/seldon/x.md"])
def test_a_path_beside_it_does_not(touches):
    assert _plan([_row("b", touches)], [_row("a", "seldon/core/moving.py")])["launch"] == ["b"]


def test_a_named_resource_reaches_in_by_its_paths():
    b = _row("b")
    b["concurrency"]["resources"] = ["planner"]
    p = D.plan_launches([b], [_row("a", "seldon/core/moving.py")], 2,
                        {"planner": {"paths": ["seldon/core/dispatch.py"]}}, one_at_a_time=CODE)
    assert p["deferred"]["b"]["reason"] == D.DEFERRED_ONE_AT_A_TIME


# ------------------------------------------------------------------------- the order, and the free slot

def test_a_waiting_code_task_leaves_the_slot_to_a_record_task_that_shares_its_folder():
    """SEL-311 (a reading) and most code tasks both name the register's pending folder."""
    p = _plan([_row("b", "seldon/core/governed.py", PENDING), _row("reading", "docs/evidence/x/", PENDING)],
              [_row("a", "seldon/core/moving.py")])
    assert p["launch"] == ["reading"] and list(p["deferred"]) == ["b"]


def test_so_does_one_that_an_old_writes_edge_holds():
    p = _plan([_row("b", "seldon/core/governed.py", PENDING, writes_with=("a",)), _row("reading", PENDING)],
              [_row("a", "seldon/core/moving.py")])
    assert p["deferred"]["b"]["reason"] == D.DEFERRED_WRITES_EDGE and p["launch"] == ["reading"]


def test_a_later_code_task_does_not_overtake_a_waiting_one():
    p = _plan([_row("b", "seldon/core/governed.py"), _row("c", "seldon/core/lane.py")],
              [_row("a", "seldon/core/moving.py")], slots=3)
    assert p["launch"] == [] and p["deferred"]["c"]["with"] == ["a", "b"]
    after = _plan([_row("b", "seldon/core/governed.py"), _row("c", "seldon/core/lane.py")], [], slots=3)
    assert after["launch"] == ["b"], "the one filed first goes first once the running one has ended"


def test_a_code_task_held_only_by_a_shared_folder_keeps_its_whole_place():
    """So the slot it left costs it one task's length at most: once no code task runs, nothing that shares a path with
    it is launched ahead of it."""
    p = _plan([_row("b", "seldon/core/governed.py", PENDING), _row("later", PENDING)],
              [_row("reading", PENDING)], slots=3)
    assert p["launch"] == [] and p["deferred"]["b"]["reason"] == "overlap"
    assert p["deferred"]["later"]["with"] == ["reading", "b"]


def test_a_waiting_code_task_still_holds_every_other_named_path_it_reaches():
    p = _plan([_row("b", "seldon/x.py", "kit/x.py"), _row("c", "kit/y.py")], [_row("a", "seldon/y.py")],
              slots=3, one=["seldon/", "kit/"])
    assert p["deferred"]["b"]["overlap"] == ["seldon/"]
    assert p["deferred"]["c"] == {"reason": D.DEFERRED_ONE_AT_A_TIME, "with": ["b"], "overlap": ["kit/"]}


def test_a_coordination_lane_whose_writes_reach_in_is_held_too():
    lane = {"slots": 1, "writes": ["seldon/lane_notes/"]}
    p = _plan([_row("check_in", lane=True)], [_row("a", "seldon/core/moving.py")], lane=lane)
    assert p["deferred"]["check_in"]["reason"] == D.DEFERRED_ONE_AT_A_TIME
    p = _plan([_row("check_in", lane=True)], [_row("a", "seldon/core/moving.py")],
              lane={"slots": 1, "writes": ["cc_tasks/"]})
    assert p["launch"] == ["check_in"]


# --------------------------------------------------------------------------- a project that names none

def test_a_project_that_names_no_path_plans_as_before():
    rows = [_row("b", "seldon/core/governed.py", PENDING), _row("c", PENDING), _row("d", "docs/x/")]
    running = [_row("a", "seldon/core/moving.py")]
    want = {"launch": ["b", "d"], "deferred": {"c": {
        "reason": "overlap", "with": ["b"], "overlap": [f"{PENDING}** ~ {PENDING}"]}}}
    assert D.plan_launches(rows, running, 3, {}) == want
    assert _plan(rows, running, slots=3, one=[]) == want


def _config(**over) -> dict:
    return {"dispatch": {"enabled": True, "branch": "main", "standing_band_ref": "c.yaml#a", "poll_interval_s": 300,
                         "permission_mode": "bypassPermissions", "stop_file": ".seldon/STOP", "log_dir": "logs",
                         "lease_file": ".seldon/l", **over}}


def test_the_key_is_optional_and_a_malformed_one_is_refused_at_load(tmp_path):
    assert D.load_dispatch_config(tmp_path, _config())["one_at_a_time"] == []
    assert D.load_dispatch_config(tmp_path, _config(one_at_a_time=["seldon/"]))["one_at_a_time"] == ["seldon/"]
    for bad in ("seldon/", ["/abs/"], ["../other/"], [""], None):
        with pytest.raises(D.DispatchConfigError, match="one_at_a_time"):
            D.load_dispatch_config(tmp_path, _config(one_at_a_time=bad))
