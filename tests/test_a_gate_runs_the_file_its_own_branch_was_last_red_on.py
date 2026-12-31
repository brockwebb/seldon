"""SEL-391 (AD-034 ADDENDUM 72, Amendment 72.1 of AD-034-R31): a test file a gate of this branch failed on stays a
candidate of the branch's plans until a later gate of the same branch has run and passed it, whatever the gates of
other branches did between.

The case (SEL-387R, 2026-12-31): red three times on `tests/test_moving.py`; another lane's gate passed; the fourth Stop
round then passed without running the file, on a branch nobody had repaired. No Neo4j: a temporary git checkout.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core.events import make_event

NOW = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
MINE, OTHER, THIRD = "worktree-mine", "worktree-other", "worktree-third"
#: Nothing the branch changes selects `RED`: only a failure can make it a candidate.
RED, OWN = "tests/test_red.py", "tests/test_mod.py"
BODY = "def test_x():\n    assert True\n"


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True,
                       env=dict(os.environ))
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def commit(root: Path, files: dict, msg: str) -> str:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", msg)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    commit(r, {"pkg/mod.py": "X = 1\n", "README.md": "# r\n", RED: BODY, OWN: BODY}, "init")
    git(r, "checkout", "-q", "-b", MINE)
    commit(r, {"pkg/mod.py": "X = 2\n"}, "change")
    return r


def gate(hours_before: float, branch: str | None, *, tests=(), failed=(), outcome: str | None = None,
         site: str = "stop_gate", tier: str = "scoped", **payload) -> dict:
    e = make_event(GP.EVENT_GATE_RUN, "test", "accepted", {
        "call_site": site, "tier": tier, "tests": list(tests), "failed_files": list(failed), "branch": branch,
        "outcome": outcome or ("fail" if failed else "pass"), "seconds": 10.0, "tests_run": 9, **payload})
    e["timestamp"] = (NOW - timedelta(hours=hours_before)).isoformat().replace("+00:00", "Z")
    return e


def config(seconds: float = 1000, window: float = 0) -> dict:
    return GP.load_gate_config({
        "slices": [{"name": "mod", "paths": ["pkg/**"], "tests": [OWN]},
                   {"name": "docs", "paths": ["README.md"], "tests": "none"}],
        "test_command": "pytest {tests}", "file_cost_s": 10,
        "budget": {"seconds": seconds, "failure_window_s": window, "execution_window_s": 86400,
                   "recent_window_s": 604800, "min_points": 3}}, "pytest tests")


def plan(r: Path, events: list, *, branch: str | None = MINE, **cfg) -> dict:
    return GP.plan(r, config(**cfg), base="main", gate_command="pytest tests", events=events, branch=branch, now=NOW,
                   primary=r)


RED_HERE = dict(tests=[RED, OWN], failed=[RED])


def test_another_branchs_pass_does_not_answer_this_branchs_red(repo):
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[RED, OWN])])
    assert RED in p["tests"]
    assert p["always"]["own_red"] == [RED] and p["always"]["last_failed"] == []


def test_a_file_this_branch_has_since_run_and_passed_is_not_added(repo):
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, MINE, tests=[RED, OWN]), gate(1, OTHER, tests=[OWN])])
    assert p["tests"] == [OWN] and "own_red" not in p["always"]


def test_a_pass_of_this_branch_that_did_not_run_the_file_answers_nothing(repo):
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[RED]), gate(1, MINE, tests=[OWN])])
    assert RED in p["tests"]


@pytest.mark.parametrize("payload", [{"tests_run": None}, {"tests_run": 0}])
def test_a_pass_that_counted_no_test_answers_nothing(repo, payload):
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, MINE, tests=[RED], **payload)])
    assert RED in p["tests"]


def test_a_whole_run_of_this_branch_that_passed_answers_every_file(repo):
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, MINE, tier="full"), gate(1, OTHER, tests=[OWN])])
    assert RED not in p["tests"]


def test_a_red_of_another_branch_followed_by_a_pass_of_a_third_is_as_before(repo):
    past = [gate(3, OTHER, **RED_HERE)]
    p = plan(repo, past)
    assert p["always"]["last_failed"] == [RED] and "own_red" not in p["always"], "R31's last gate is still read"
    p = plan(repo, [*past, gate(2, THIRD, tests=[OWN])])
    assert p["tests"] == [OWN]


def test_a_file_that_no_longer_exists_is_not_added(repo):
    git(repo, "rm", "-q", RED)
    git(repo, "commit", "-q", "-m", "remove it")
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[OWN])])
    assert RED not in p["tests"] and "own_red" not in p["always"]


def test_a_rebase_between_the_gates_does_not_answer_it(repo):
    before = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "-q", "main")
    commit(repo, {"README.md": "# main moved\n"}, "main moves")
    git(repo, "checkout", "-q", MINE)
    git(repo, "rebase", "-q", "main")
    assert git(repo, "rev-parse", "HEAD") != before
    p = plan(repo, [gate(3, MINE, commit=before, **RED_HERE), gate(2, OTHER, tests=[RED, OWN])])
    assert RED in p["tests"]


def rows(root: Path, *passed: str) -> dict:
    """The `per_test` block of a gate whose pytest wrote one passed row per file."""
    path = root / "logs" / "g.order.jsonl"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(json.dumps({"nodeid": f"{f}::test_x", "outcome": "passed", "duration": 0.1}) + "\n"
                            for f in passed), encoding="utf-8")
    return {"status": "recorded", "processes": [{"exitstatus": 1, "order": {
        "path": "logs/g.order.jsonl", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}]}


def test_a_red_gate_that_passed_this_file_answers_it_by_its_rows_and_not_without_them(repo):
    """Under `-x` a red gate may stop before the file: only the row its pytest wrote shows that it ran."""
    first, last = gate(3, MINE, **RED_HERE), gate(1, OTHER, tests=[OWN])
    unshown = gate(2, MINE, tests=[RED, OWN], failed=[OWN])
    assert plan(repo, [first, unshown, last])["always"]["own_red"] == [OWN, RED]
    shown = gate(2, MINE, tests=[RED, OWN], failed=[OWN], per_test=rows(repo, RED))
    assert plan(repo, [first, shown, last])["always"]["own_red"] == [OWN]


def test_a_gate_of_this_branch_that_was_cut_short_answers_nothing(repo):
    """factory, 2026-12-14T04:38Z: a Stop gate was cut short and named no file, so the last gate held no red. The next
    passed without the file, on the commit that had been red on it six times; the merge gate met it 81 s later."""
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, MINE, tests=[RED, OWN], outcome="timeout")])
    assert RED in p["tests"] and p["always"]["last_failed"] == []


def test_a_red_after_a_pass_counts_again(repo):
    p = plan(repo, [gate(4, MINE, **RED_HERE), gate(3, MINE, tests=[RED]), gate(2, MINE, **RED_HERE),
                    gate(1, OTHER, tests=[OWN])])
    assert RED in p["tests"]


@pytest.mark.parametrize("branch", [None, "HEAD"])
def test_a_checkout_on_no_branch_has_no_reds_of_its_own(repo, branch):
    """Two detached checkouts share only the word `HEAD`."""
    p = plan(repo, [gate(3, branch, **RED_HERE), gate(2, OTHER, tests=[OWN])], branch=branch)
    assert RED not in p["tests"]


def test_a_run_that_is_no_gate_of_the_change_neither_opens_nor_answers_one(repo):
    quiet = gate(1, OTHER, tests=[OWN])
    for site in (GP.CALL_SITE_RED_ALONE, GP.CALL_SITE_SCHEDULED):
        assert RED not in plan(repo, [gate(3, MINE, site=site, **RED_HERE), quiet])["tests"]
        assert RED in plan(repo, [gate(3, MINE, **RED_HERE), gate(2, MINE, site=site, tests=[RED]), quiet])["tests"]


def test_it_comes_first_inside_the_budget(repo):
    """Amendment 62.1's place for a last failure, with the window at 0 so that nothing else puts it there."""
    past = [gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[OWN])]
    p = plan(repo, past, seconds=10)
    assert p["tests"] == [RED] and p["budget"]["always"][RED] == ["own_red"], "10 s each: room for one"


def test_one_that_does_not_fit_is_named_in_owed(repo):
    past = [gate(3, MINE, tests=[RED, OWN], failed=[RED, OWN]), gate(2, OTHER, tests=[RED, OWN])]
    p = plan(repo, past, seconds=10)
    assert len(p["tests"]) == 1 and len(p["budget"]["always_left_out"]) == 1
    assert any(x.startswith("budget: 1 file") for x in p["owed"]), p["owed"]


def test_a_plan_git_could_not_make_keeps_it_too(repo):
    p = GP.unplanned(repo, "main", "git said no", MINE, gcfg=config(seconds=10), now=NOW, primary=repo,
                     events=[gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[RED, OWN])])
    assert p["tests"] == [RED] and p["always"]["own_red"] == [RED]


def test_the_record_names_it(repo):
    """The reading ADDENDUM 72 asks for is made from the `gate_run` record."""
    p = plan(repo, [gate(3, MINE, **RED_HERE), gate(2, OTHER, tests=[OWN])])
    got = GP.record_payload(p, {"seconds": 1.0, "outcome": "pass", "exit_code": 0}, call_site="stop_gate", events=[],
                            branch=MINE)
    assert got["always"]["own_red"] == [RED]
