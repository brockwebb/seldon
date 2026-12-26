"""SEL-329 (AD-034 ADDENDUM 60, Amendment 60.1 of AD-034-R56): a test file the reach table and the newest whole run do
not hold is charged what its newest scoped gate took, not the mean of every file, and among the new files those the
change itself names are taken first.

The case: factory's FAC-668 gate of 2026-12-26T11:17:36Z charged a guard test of about 2 s the table's mean, 37.8 s, and
left it out, though it is a declared reader of the file the change edited. No Neo4j: each repository is a temporary git
checkout.
"""
from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import make_event

DAY = 86400
T0 = 1_780_000_000
NOW = datetime.fromtimestamp(T0 + 3600, tz=timezone.utc)
TABLE = "reach/table.json.gz"
OLD = [f"tests/test_old_{i}.py" for i in range(4)]
#: One slow file pulls the table's mean to 40 s; its median is 15 s.
SECONDS = dict(zip(OLD, (10.0, 10.0, 20.0, 120.0)))
NEW = [f"tests/test_new_{i}.py" for i in range(6)]
GUARD = NEW[3]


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
    (r / ".gitignore").write_text("__pycache__/\nlogs/\n", encoding="utf-8")
    (r / "pkg/mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    for t in OLD:
        (r / t).write_text("def test_x():\n    assert True\n", encoding="utf-8")
    recorded = commit(r, "code", T0)
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], source="the test fixture",
                   units={t: {"reach": {"pkg/mod.py": ["<module>", "f"]}, "seconds": s} for t, s in SECONDS.items()})
    for t in NEW:       # added after the table was recorded
        (r / t).write_text("def test_x():\n    assert True\n", encoding="utf-8")
    commit(r, "table and new tests", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    (r / "pkg/mod.py").write_text("def f():\n    return 0 + 1\n", encoding="utf-8")
    commit(r, "change f", T0 + 120)
    return r


def gate(r: Path, times: dict, *, hours_before: float, tier: str = "scoped", outcome: str = "pass", status="recorded",
         exitstatus=0, failed=()) -> dict:
    """A recorded gate whose order file holds two tests of each file, half of its seconds each."""
    rel = f"logs/{tier}_{hours_before}.order.jsonl"
    (r / "logs").mkdir(exist_ok=True)
    (r / rel).write_text("".join(json.dumps({"nodeid": f"{f}::test_{i}", "duration": s / 2}) + "\n"
                                 for f, s in times.items() for i in (1, 2)), encoding="utf-8")
    e = make_event("gate_run", "test", "accepted", {
        "call_site": "stop_gate", "tier": tier, "tests": list(times), "failed_files": list(failed), "outcome": outcome,
        "seconds": 10.0, "tests_run": 2 * len(times),
        "per_test": {"status": status, "processes": [{"exitstatus": exitstatus, "order": {"path": rel}}]}})
    e["timestamp"] = (NOW - timedelta(hours=hours_before)).isoformat().replace("+00:00", "Z")
    return e


def ran_all() -> dict:
    """Main's whole run a moment ago, with no per-test record: nothing is stale and nothing is timed by it."""
    e = make_event("gate_run", "test", "accepted", {"call_site": "scheduled", "tier": "full", "outcome": "pass",
                                                    "tests": [], "failed_files": [], "tests_run": 9, "seconds": 9.0})
    e["timestamp"] = NOW.isoformat().replace("+00:00", "Z")
    return e


def plan(r: Path, events: list, seconds: float = 100, readers: dict | None = None) -> dict:
    cfg = GP.load_gate_config({
        "slices": [], "test_command": "pytest {tests}",
        "coverage_map": {"table": TABLE, "copies": {}, "forced": [], "source_readers": readers or {},
                         "max_age_s": 2 * DAY},
        "budget": {"seconds": seconds, "failure_window_s": 0, "execution_window_s": 2 * DAY,
                   "recent_window_s": 7 * DAY, "min_points": 3}}, "pytest tests")
    return GP.plan(r, cfg, base="main", gate_command="pytest tests", events=events, branch="feat", now=NOW, primary=r)


def cost(r: Path, events: list, f: str = GUARD) -> float:
    """What the planner charges `f`, asked the way `gate_plan` asks it."""
    table = GR.read_table(r / TABLE)
    return GB.costs_of(OLD + NEW, table, events, r, 17.2)(f)


# ================================================================================================ the cost

def test_a_new_file_is_charged_what_it_took_and_so_fits(repo):
    p = plan(repo, [gate(repo, {f: 2.0 for f in NEW}, hours_before=2), ran_all()], seconds=40)
    assert set(NEW) <= set(p["tests"]), "six files of 2 s fit in 40; at the mean, 40 s each, one would"
    assert p["budget"]["planned_s"] <= 40 and p["budget"]["binding"]


def test_the_newest_run_is_the_one_charged(repo):
    events = [gate(repo, {GUARD: 30.0}, hours_before=5), gate(repo, {GUARD: 2.0}, hours_before=3),
              gate(repo, {NEW[0]: 9.0}, hours_before=1)]
    assert cost(repo, events) == 2.0


@pytest.mark.parametrize("cut", [{"outcome": "timeout"}, {"status": "partial"}, {"exitstatus": 2},
                                 {"outcome": "fail", "exitstatus": 1, "failed": [GUARD]}])
def test_a_run_that_was_cut_short_is_not_read(repo, cut):
    events = [gate(repo, {GUARD: 8.0}, hours_before=5), gate(repo, {GUARD: 0.5}, hours_before=3, **cut)]
    assert cost(repo, events) == 8.0


def test_another_files_failure_does_not_spoil_the_reading(repo):
    red = gate(repo, {GUARD: 3.0, NEW[0]: 1.0}, hours_before=3, outcome="fail", exitstatus=1, failed=[NEW[0]])
    assert cost(repo, [red]) == 3.0


def test_a_run_whose_log_was_cleared_is_passed_over(repo):
    gone = gate(repo, {GUARD: 1.0}, hours_before=1)
    (repo / gone["payload"]["per_test"]["processes"][0]["order"]["path"]).unlink()
    assert cost(repo, [gate(repo, {GUARD: 6.0}, hours_before=5), gone]) == 6.0


def test_the_table_then_the_whole_run_come_before_the_files_own_gates(repo):
    whole = gate(repo, {OLD[0]: 1.0, GUARD: 5.0}, hours_before=9, tier="full")
    events = [whole, gate(repo, {OLD[0]: 2.0, GUARD: 2.0}, hours_before=1)]
    assert cost(repo, events, OLD[0]) == SECONDS[OLD[0]]
    assert cost(repo, events) == 5.0


# ================================================================================================ no run at all

def test_a_file_never_timed_is_charged_the_median_of_the_other_new_files(repo):
    events = [gate(repo, {NEW[0]: 1.0, NEW[1]: 2.0, NEW[2]: 90.0}, hours_before=2)]
    assert cost(repo, events) == 2.0


def test_with_no_new_file_timed_it_is_the_median_of_the_known_costs(repo):
    assert cost(repo, []) == 15.0, "not the mean, 40 s, which one slow file makes"


def test_with_no_table_and_no_whole_run_the_configured_seconds_stand(repo):
    events = [gate(repo, {NEW[0]: 0.1}, hours_before=2)]
    costs = GB.costs_of(OLD + NEW, None, events, repo, 17.2)
    assert costs(NEW[0]) == 0.1
    assert costs(GUARD) == 17.2, "one quick file does not price a whole suite nothing has timed"


# ================================================================================================ the order

def test_the_new_files_the_change_names_come_first(repo):
    """Every new file is taken as 30 s, so 40 holds one of the six: the declared reader of the changed path, each time."""
    events = [gate(repo, {f: 30.0 for f in NEW}, hours_before=2), ran_all()]
    for f in NEW:
        p = plan(repo, events, seconds=40, readers={f: ["pkg/*.py"], NEW[0]: ["other/*.py"]} if f != NEW[0]
                 else {f: ["pkg/*.py"]})
        assert set(p["tests"]) & set(NEW) == {f}
        assert "new_named" in p["budget"]["always"][f]


def test_a_named_new_file_still_stops_at_the_budget(repo):
    events = [gate(repo, {**{f: 5.0 for f in NEW}, GUARD: 60.0}, hours_before=2), ran_all()]
    p = plan(repo, events, seconds=40, readers={GUARD: ["pkg/*.py"]})
    assert GUARD in p["budget"]["always_left_out"]


def test_a_tabled_reader_is_not_moved_ahead_of_the_new_files(repo):
    p = plan(repo, [ran_all()], readers={OLD[0]: ["pkg/*.py"]})
    assert "new_named" not in p["always"]
