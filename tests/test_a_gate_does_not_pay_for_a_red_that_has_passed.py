"""SEL-337 (AD-034 ADDENDUM 62, Amendment 62.1 of AD-034-R56): a test file that failed lately runs inside the gate's
budget, first in it, and no longer whatever it costs.

The case (critical-thinking-ai's filing 3a88eccc): one red of 16 files, another task's, made the next merge gate plan
3,618 test-seconds against a budget of 250. The files the change edits and those main is red on still run whatever they
cost. No Neo4j: each repository is a temporary git checkout.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import make_event

HOUR, DAY = 3600, 86400
T0 = 1_780_000_000
NOW = datetime.fromtimestamp(T0 + 3600, tz=timezone.utc)
TABLE = "reach/table.json.gz"
BUDGET = 100
#: What each file costs. All of them reach the function the branch changes: 330 test-seconds against 100.
SECONDS = {"tests/test_slow.py": 150.0, "tests/test_red.py": 60.0, "tests/test_red_too.py": 50.0,
           "tests/test_a.py": 25.0, "tests/test_b.py": 25.0, "tests/test_c.py": 20.0}
SLOW, RED, RED_TOO, A, B, C = SECONDS
BODY = "def test_x():\n    assert True\n"


def git(cwd: Path, *args: str, when: int | None = None) -> str:
    env = dict(os.environ)
    if when is not None:
        env.update(GIT_COMMITTER_DATE=f"@{when} +0000", GIT_AUTHOR_DATE=f"@{when} +0000")
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def commit(root: Path, msg: str, when: int) -> str:
    git(root, "add", "-A")
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg, when=when)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    for d in ("pkg", "tests", "reach"):
        (r / d).mkdir(parents=True)
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    (r / "pkg/mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    for t in SECONDS:
        (r / t).write_text(BODY, encoding="utf-8")
    recorded = commit(r, "code", T0)
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], source="the test fixture",
                   units={t: {"reach": {"pkg/mod.py": ["<module>", "f"]}, "seconds": s} for t, s in SECONDS.items()})
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    (r / "pkg/mod.py").write_text("def f():\n    return 0 + 1\n", encoding="utf-8")
    commit(r, "change f", T0 + 120)
    return r


def gate(hours_before: float, *, tests=(), failed=(), site: str = "stop_gate", tier: str = "scoped",
         branch: str = "worktree-another") -> dict:
    e = make_event("gate_run", "test", "accepted", {
        "call_site": site, "tier": tier, "tests": list(tests), "failed_files": list(failed), "branch": branch,
        "outcome": "fail" if failed else "pass", "seconds": 10.0, "tests_run": 9})
    e["timestamp"] = (NOW - timedelta(hours=hours_before)).isoformat().replace("+00:00", "Z")
    return e


def ran_all(hours_before: float = 1) -> dict:
    return gate(hours_before, site="scheduled", tier="full", branch="main")


def plan(r: Path, events: list, *, closure: dict | None = None, must_run: dict | None = None,
         window: float = 12 * HOUR, seconds: float = BUDGET) -> dict:
    cfg = GP.load_gate_config({
        "slices": [], "test_command": "pytest {tests}",
        "coverage_map": {"table": TABLE, "copies": {}, "forced": [], "source_readers": {}},
        "budget": {"seconds": seconds, "failure_window_s": window, "execution_window_s": 2 * DAY,
                   "recent_window_s": 7 * DAY, "min_points": 3, "must_run": must_run or {}}}, "pytest tests")
    return GP.plan(r, cfg, base="main", gate_command="pytest tests", events=events, branch="feat", now=NOW, primary=r,
                   closure=closure)


def test_a_red_that_has_passed_since_does_not_take_the_gate_over_its_budget(repo):
    p = plan(repo, [gate(3, tests=[SLOW], failed=[SLOW]), ran_all()])
    assert SLOW not in p["tests"], "150 test-seconds do not fit in 100"
    assert p["budget"]["planned_s"] <= BUDGET
    assert p["tests"], "the room goes to the other files the change reaches"


def test_a_red_that_has_not_passed_is_inside_the_budget_too(repo):
    p = plan(repo, [ran_all(4), gate(3, tests=[SLOW, RED], failed=[SLOW, RED])])
    assert SLOW not in p["tests"] and RED in p["tests"]
    assert p["budget"]["planned_s"] <= BUDGET


def test_the_last_gates_red_is_inside_the_budget_where_the_window_is_zero(repo):
    """critical-thinking-ai's setting, and the 3,618 s of its filing."""
    p = plan(repo, [ran_all(), gate(0.5, tests=[SLOW], failed=[SLOW])], window=0)
    assert p["budget"]["always"][SLOW] == ["last_failed"]
    assert SLOW not in p["tests"] and p["budget"]["planned_s"] <= BUDGET


def test_a_recent_red_comes_before_everything_else_inside_the_budget(repo):
    """Before the project's own `must_run` too: 60 s for the red leave no room for the 50 s of the other."""
    p = plan(repo, [gate(3, tests=[RED], failed=[RED]), ran_all()], must_run={RED_TOO: {"record": "a.txt"}})
    assert RED in p["tests"] and RED_TOO not in p["tests"]


def test_a_recent_red_the_budget_leaves_out_is_owed_to_mains_run(repo):
    p = plan(repo, [gate(3, tests=[SLOW], failed=[SLOW]), ran_all()])
    assert SLOW in p["budget"]["always_left_out"]
    assert any(x.startswith("budget: 1 file") for x in p["owed"]), p["owed"]


def test_a_file_the_change_edits_still_runs_whatever_it_costs(repo):
    (repo / SLOW).write_text(BODY + "\n\ndef test_y():\n    assert True\n", encoding="utf-8")
    commit(repo, "edit the slow test", T0 + 180)
    p = plan(repo, [gate(3, tests=[SLOW], failed=[SLOW]), ran_all()])
    assert SLOW in p["tests"] and p["budget"]["planned_s"] >= SECONDS[SLOW]


def test_a_file_main_is_red_on_still_runs_whatever_it_costs(repo):
    """R39: the merge round answers to main's red, and the budget does not trim it."""
    red = gate(1, site="scheduled", tier="full", branch="main", failed=[SLOW])
    p = plan(repo, [red], closure=red)
    assert SLOW in p["tests"] and "main_red" in p["budget"]["always"][SLOW]


def test_a_selection_that_fits_runs_whole_with_its_reds(repo):
    p = plan(repo, [gate(3, tests=[SLOW], failed=[SLOW]), ran_all()], seconds=1000)
    assert p["tests"] == sorted(SECONDS) and p["budget"]["binding"] is False


def test_the_plan_still_says_which_files_failed_lately(repo):
    p = plan(repo, [gate(3, tests=[RED], failed=[RED]), ran_all()])
    assert p["budget"]["always"][RED] == ["last_failed", "failed_within_wf"]
    assert json.dumps(p["budget"]), "the block goes into the gate's record"
