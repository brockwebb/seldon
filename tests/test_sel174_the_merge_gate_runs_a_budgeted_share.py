"""SEL-174R: the merge gate runs a budgeted share of the selected tests, and the scheduled run on main runs the rest
(AD-034 ADDENDUM 34, AD-034-R56 to R59).

`cc_tasks/2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does.md`
Part B step 1 names three behaviours, each a test below, written before the plan step was wired in: a selection larger
than the budget plans the always-run set plus the highest-ranked tests up to the budget; a selection under the budget
is unchanged; the tests left out are written to the plan record by name. The rest pin Elbaum 2014's priority 1 (failed
within Wf, not run within We, new), the order, the configuration, and the sensors of Part B step 3 and ADDENDUM 01
(the escape events, the predicted-against-actual rows, the reading of the range and its drift). No Neo4j: every
repository is a temporary git checkout.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import make_event

PY = sys.executable
PYTEST = f"{PY} -m pytest -q -p no:cacheprovider -o addopts="
ROOT = Path(__file__).resolve().parents[1]
DAY = 86400
HOUR = 3600
T0 = 1_780_000_000

MOD = '''"""The module under test."""


def shared():
    return 1


def lone():
    return 2
'''
#: Six test files reach `shared`; one reaches `lone`. Seconds are each file's unit seconds in the table.
UNITS = {
    "tests/test_a.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 10.0},
    "tests/test_b.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 20.0},
    "tests/test_c.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 30.0},
    "tests/test_d.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 40.0},
    "tests/test_e.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 50.0},
    "tests/test_f.py": {"reach": {"pkg/mod.py": ["<module>", "shared"]}, "seconds": 60.0},
    "tests/test_lone.py": {"reach": {"pkg/mod.py": ["<module>", "lone"]}, "seconds": 5.0},
}
FILES = {"pkg/__init__.py": "", "pkg/mod.py": MOD, ".gitignore": "__pycache__/\n",
         **{u: "def test_x():\n    assert True\n" for u in UNITS}}
TABLE = "reach/table.json.gz"
SHARED = sorted(u for u in UNITS if u != "tests/test_lone.py")   # 210 test-seconds


def git(cwd: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def write(root: Path, files: dict) -> None:
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")


def commit(root: Path, msg: str, when: int | None = None) -> str:
    git(root, "add", "-A")
    env = {}
    if when is not None:
        env = {"GIT_COMMITTER_DATE": f"@{when} +0000", "GIT_AUTHOR_DATE": f"@{when} +0000"}
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg, env=env)
    return git(root, "rev-parse", "HEAD")


def budget(**over) -> dict:
    b = {"seconds": 100, "failure_window_s": 12 * HOUR, "execution_window_s": 24 * HOUR,
         "recent_window_s": 7 * DAY, "min_points": 3}
    b.update(over)
    return b


def gcfg(budget_block="none") -> dict:
    block = {"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
             "test_command": f"{PYTEST} {{tests}}",
             "coverage_map": {"table": TABLE, "copies": {}, "forced": [], "source_readers": {},
                              "max_age_s": 2 * DAY},
             "budget": budget_block}
    return GP.load_gate_config(block, f"{PYTEST} tests")


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    write(r, FILES)
    recorded = commit(r, "code", T0)
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="the test fixture")
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def change(r: Path, func: str = "shared") -> None:
    text = (r / "pkg/mod.py").read_text(encoding="utf-8")
    old = "    return 1\n" if func == "shared" else "    return 2\n"
    (r / "pkg/mod.py").write_text(text.replace(old, old.replace("return", "return 0 +")), encoding="utf-8")
    commit(r, f"change {func}", T0 + 120)


NOW = datetime.fromtimestamp(T0 + 3600, tz=timezone.utc)


def stamp(hours_before: float) -> str:
    return (NOW - timedelta(hours=hours_before)).isoformat().replace("+00:00", "Z")


def run_event(*, hours_before: float, tier: str = "full", tests=(), failed=(), call_site: str = "merge_gate",
              outcome: str | None = None, **payload) -> dict:
    e = make_event("gate_run", "test", "accepted", {
        "call_site": call_site, "tier": tier, "tests": list(tests), "failed_files": list(failed),
        "outcome": outcome or ("fail" if failed else "pass"), "seconds": payload.pop("seconds", 100.0),
        "tests_run": 3, **payload})
    e["timestamp"] = stamp(hours_before)
    return e


def full_recent() -> list:
    """A full gate an hour ago: every file ran within We, nothing failed."""
    return [run_event(hours_before=1)]


def plan(r: Path, cfg: dict, events: list | None = None, now: datetime = NOW) -> dict:
    return GP.plan(r, cfg, base="main", gate_command=f"{PYTEST} tests", events=events or [], branch="feat", now=now)


# ======================================================================================== Part B step 1, as named

def test_a_selection_larger_than_the_budget_plans_the_always_run_set_plus_the_highest_ranked_up_to_the_budget(repo):
    change(repo)
    p = plan(repo, gcfg(budget(seconds=100)), events=full_recent())
    b = p["budget"]
    assert p["tier"] == GP.TIER_SCOPED and b["binding"] is True
    assert b["selected_s"] == 210.0 and b["planned_s"] <= 100
    assert set(p["tests"]) | set(b["left_out"]) == set(SHARED)
    assert not set(p["tests"]) & set(b["left_out"])
    assert p["files_selected"] == len(p["tests"])
    # Nothing could have fitted that was left out: each left-out file costs more than the room that was left.
    room = 100 - b["planned_s"]
    assert all(GR.read_table(repo / TABLE).seconds[f] > room for f in b["left_out"])


def test_the_always_run_set_runs_whatever_it_costs(repo):
    """The files the change edits. SEL-337 (Amendment 62.1) took recent failures out of this set:
    tests/test_a_gate_does_not_pay_for_a_red_that_has_passed.py."""
    change(repo)
    write(repo, {f: FILES[f] + "    assert 1\n" for f in ("tests/test_e.py", "tests/test_f.py")})
    commit(repo, "edit two tests", T0 + 180)
    p = plan(repo, gcfg(budget(seconds=60)), events=full_recent())
    b = p["budget"]
    assert {"tests/test_e.py", "tests/test_f.py"} <= set(p["tests"])
    assert b["planned_s"] == 110.0 and b["always_s"] == 110.0     # over the budget: a changed test is not trimmed
    assert b["always"]["tests/test_e.py"] == ["changed_tests"]


def test_a_selection_under_the_budget_is_unchanged(repo):
    change(repo)
    without = plan(repo, gcfg(), events=full_recent())
    with_b = plan(repo, gcfg(budget(seconds=1000)), events=full_recent())
    assert with_b["tests"] == without["tests"] == SHARED
    assert with_b["budget"]["binding"] is False and with_b["budget"]["left_out"] == []
    assert with_b["reason"] == without["reason"]


def test_the_tests_left_out_are_written_to_the_plan_record_by_name(repo):
    change(repo)
    p = plan(repo, gcfg(budget(seconds=60)), events=full_recent())
    result = {"seconds": 12.0, "outcome": "pass", "exit_code": 0, "failed_files": [], "tests_run": 3}
    rec = GP.record_payload(p, result, call_site="merge_gate", events=[], branch="feat")
    assert rec["budget"]["left_out"] == p["budget"]["left_out"] and rec["budget"]["left_out"]
    assert rec["selection"] == GR.KIND and rec["budget"]["seconds"] == 60
    assert rec["tests"] == p["tests"]


# ======================================================================================== Elbaum's priority 1

def test_a_selected_file_that_failed_within_wf_is_marked_and_one_outside_wf_does_not(repo):
    change(repo)
    events = [run_event(hours_before=30, tier="scoped", tests=["tests/test_e.py"], failed=["tests/test_e.py"]),
              run_event(hours_before=3, tier="scoped", tests=["tests/test_f.py"], failed=["tests/test_f.py"]),
              run_event(hours_before=1, tier="scoped", tests=["tests/test_a.py"])] + full_recent()
    b = plan(repo, gcfg(budget(seconds=10)), events=events)["budget"]
    assert b["always"].get("tests/test_f.py") == ["failed_within_wf"]
    assert "tests/test_e.py" not in b["always"]


def test_a_failure_in_the_scheduled_run_counts_for_wf(repo):
    """Elbaum p. 5: the windows read pre-submit and post-submit results alike."""
    change(repo)
    events = full_recent() + [run_event(hours_before=2, call_site="scheduled", failed=["tests/test_d.py"])]
    b = plan(repo, gcfg(budget(seconds=10)), events=events)["budget"]
    assert "failed_within_wf" in b["always"]["tests/test_d.py"]


def test_a_selected_file_no_gate_ran_within_we_comes_first_inside_the_budget(repo):
    change(repo)
    events = [run_event(hours_before=48),                               # the last full gate: outside We (24 h)
              run_event(hours_before=2, tier="scoped", tests=["tests/test_a.py", "tests/test_b.py"])]
    b = plan(repo, gcfg(budget(seconds=10)), events=events)["budget"]
    late = {"tests/test_c.py", "tests/test_d.py", "tests/test_e.py", "tests/test_f.py"}
    assert set(b["always_left_out"]) == late, "SEL-293 (R57 as amended): they stop at the budget, and are owed"
    # Inside the budget they come before the files a gate ran within We.
    b2 = plan(repo, gcfg(budget(seconds=200)), events=events)["budget"]
    assert len(b2["left_out"]) == 1 and b2["left_out"][0] in ("tests/test_a.py", "tests/test_b.py")
    assert 180.0 < b2["planned_s"] <= 200.0


def test_with_no_record_every_selected_file_is_unrun_and_stops_at_the_budget(repo):
    """SEL-293 (R57 as amended): with nothing known to have run, every file is late. One runs, the rest are owed."""
    change(repo)
    p = plan(repo, gcfg(budget(seconds=1)), events=[])
    assert len(p["tests"]) == 1 and p["budget"]["always_left_out"] == p["budget"]["left_out"]
    assert p["owed"][0].startswith(f"budget: {len(SHARED) - 1} file(s)")


def test_a_changed_test_file_always_runs_under_the_budget(repo):
    (repo / "tests/test_f.py").write_text("def test_x():\n    assert 1\n", encoding="utf-8")
    change(repo)
    b = plan(repo, gcfg(budget(seconds=10)), events=full_recent())["budget"]
    assert "changed_tests" in b["always"]["tests/test_f.py"]


def test_the_order_is_the_same_for_the_same_change(repo):
    change(repo)
    a = plan(repo, gcfg(budget(seconds=70)), events=full_recent())
    b = plan(repo, gcfg(budget(seconds=70)), events=full_recent())
    assert a["tests"] == b["tests"] and a["budget"]["order_seed"] == b["budget"]["order_seed"]


# ======================================================================================== the configuration

def test_no_budget_declared_is_the_default_budget(repo):
    change(repo)
    p = plan(repo, gcfg(), events=full_recent())
    assert p["budget"]["seconds"] == 250 and p["tests"] == SHARED


def test_the_budget_has_a_default_and_a_declared_one_needs_every_key():
    assert GP.load_gate_config(None, "x")["budget"]["seconds"] == 250
    assert GB.load_config("none") is None and GB.load_config(None) is None
    with pytest.raises(GB.BudgetConfigError, match="missing key"):
        GB.load_config({"seconds": 10})
    with pytest.raises(GB.BudgetConfigError, match="unknown key"):
        GB.load_config({**budget(), "share": 0.5})
    with pytest.raises(GB.BudgetConfigError, match="positive"):
        GB.load_config(budget(seconds=0))
    with pytest.raises(GB.BudgetConfigError, match="min_points"):
        GB.load_config(budget(min_points=1))
    assert GB.load_config(budget(failure_window_s=0))["failure_window_s"] == 0


def test_a_budget_needs_no_reach_table():
    cfg = GP.load_gate_config({"slices": [{"name": "d", "paths": ["docs/**"], "tests": "none"}],
                               "test_command": "pytest {tests}", "budget": budget()}, "pytest")
    assert cfg["budget"]["seconds"] == 100 and cfg["coverage_map"] is None


def test_the_hypothesis_block_is_checked():
    hyp = {"after_merges": 10, "gate_s_centre": 600, "gate_s_lnpl": 0, "gate_s_unpl": 1500}
    assert GB.load_config(budget(hypothesis=hyp))["hypothesis"]["after_merges"] == 10
    with pytest.raises(GB.BudgetConfigError, match="hypothesis"):
        GB.load_config(budget(hypothesis={"after_merges": 10}))


#: AD-034-R56's range for `seconds`: the long run's natural limits floored at 0 and capped by the whole suite's unit
#: seconds (ADDENDUM 34 section 3, docs/evidence/sel174/budget_replay.md).
R56_RANGE = (0, 18682)


def test_seldons_own_configuration_sets_a_budget_inside_r56s_range():
    """SEL-186 switched the budget on (ADDENDUM 02's own change, after the release that reads it was promoted). The block
    must load through the planner's own checks, and `seconds` must lie inside R56's range."""
    doc = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    gate = doc["dispatch"].get("gate") or {}
    assert "budget" in gate
    cfg = GB.load_config(gate["budget"])
    assert R56_RANGE[0] < cfg["seconds"] <= R56_RANGE[1]
    assert cfg.get("hypothesis") is not None


# ======================================================================================== the sensors

def _budgeted(hours_before: float, branch: str, left_out: list, *, selected_s: float = 200.0, seconds: float = 300.0,
              predicted: float | None = 280.0, change_set: str | None = None) -> dict:
    return run_event(hours_before=hours_before, tier="scoped", tests=["tests/test_a.py"], branch=branch,
                     task_id=f"task-{branch}", change_set=change_set or f"cs-{branch}", seconds=seconds,
                     budget={"seconds": 100, "left_out": left_out, "binding": bool(left_out), "selected_s": selected_s,
                             "planned_s": 100.0, "predicted_wall_s": predicted})


def _landed(hours_before: float, branch: str) -> dict:
    e = make_event("dispatch_finished", "test", "accepted", {"outcome": "merged", "branch": branch,
                                                            "task_id": f"task-{branch}"})
    e["timestamp"] = stamp(hours_before)
    return e


def test_a_red_scheduled_run_writes_one_escape_per_failed_file_a_landed_budgeted_gate_left_out():
    green = run_event(hours_before=20, call_site="scheduled")
    old = _budgeted(30, "old", ["tests/test_c.py"])                   # before the last green run: not this run's
    x = _budgeted(10, "x", ["tests/test_c.py", "tests/test_d.py"])
    y = _budgeted(8, "y", ["tests/test_c.py"])                         # never landed
    red = run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py", "tests/test_e.py"])
    events = [old, _landed(29, "old"), green, x, _landed(9, "x"), y, red]
    got = GB.escapes(events, red)
    assert [(g["test"], g["branch"]) for g in got] == [("tests/test_c.py", "x")]
    assert got[0]["budget_seconds"] == 100 and got[0]["scheduled_run"] == red["event_id"]
    assert got[0]["budgeted_gate"] == x["event_id"] and got[0]["task_id"] == "task-x"


def test_a_green_scheduled_run_writes_no_escape():
    x = _budgeted(10, "x", ["tests/test_c.py"])
    green = run_event(hours_before=1, call_site="scheduled")
    assert GB.escapes([x, _landed(9, "x"), green], green) == []


def test_the_monitor_rows_carry_predicted_actual_and_the_difference_with_limits_once_drawn():
    events = [_budgeted(10 - i, f"b{i}", [], seconds=300 + 10 * i, predicted=280) for i in range(4)]
    m = GB.monitor_rows(events, min_points=3)
    assert [r["difference_s"] for r in m["rows"]] == [20.0, 30.0, 40.0, 50.0]
    assert m["difference_chart"]["drawn"] and all("in_limits" in r for r in m["rows"])
    assert GB.monitor_rows(events[:2], min_points=3)["difference_chart"]["drawn"] is False


def test_the_reading_states_the_range_from_the_long_run_and_whether_the_recent_window_drifted():
    events = [_budgeted(24 * 10 - i, f"old{i}", [], selected_s=100.0 + (i % 2) * 10) for i in range(6)]
    events += [_budgeted(10 - i, f"new{i}", [], selected_s=400.0 + (i % 2) * 10) for i in range(4)]
    cfg = GB.load_config(budget(seconds=150, recent_window_s=DAY,
                                hypothesis={"after_merges": 3, "gate_s_centre": 300, "gate_s_lnpl": 250,
                                            "gate_s_unpl": 350}))
    r = GB.reading(events, cfg, now=NOW)
    assert r["long_run"]["n"] == 10 and r["recent"]["n"] == 4
    assert r["range"]["lower"] >= 0 and r["range"]["upper"] > r["long_run"]["mean"]
    assert r["drift"]["inside_long_run_limits"] in (True, False)
    assert r["comparison"]["n"] == 3 and r["comparison"]["centre_inside_predicted_limits"] is True


def test_the_scheduled_run_writes_the_escapes_and_the_reading(tmp_path, monkeypatch):
    """`dispatch_gate.budget_records` is what the scheduled run calls after its own record: it appends the escapes
    and, where a budget is set, one reading; it stops nothing and raises nothing for an empty record."""
    from seldon.commands import dispatch_gate as DG
    appended = []
    monkeypatch.setattr(DG, "_append", lambda project_dir, ev: appended.append(ev))
    x = _budgeted(10, "x", ["tests/test_c.py"])
    red = run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py"])
    events = [x, _landed(9, "x"), red]
    out = DG.budget_records(tmp_path, {"budget": GB.load_config(budget())}, events, red, session_id=None)
    kinds = [e["event_type"] for e in appended]
    assert kinds == [GB.EVENT_ESCAPE, GB.EVENT_READING] and out["escapes"] == 1
    appended.clear()
    DG.budget_records(tmp_path, {"budget": None}, events, red, session_id=None)
    assert [e["event_type"] for e in appended] == [GB.EVENT_ESCAPE]
