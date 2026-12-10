"""SEL-214 (AD-034 ADDENDUM 40, Amendment 40.1 of AD-034-R42): a red merge gate runs its failed test files alone, once
on the merged tip and once on main's base, before it blocks, and the block's class is read from those two runs.

`cc_tasks/2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an.md`, filed by
DIAG-006. The table it builds:

    tip alone | base alone | the red is
    red       | green      | the branch's   (whatever the branch changed: SEL-168R's and SEL-204's shape)
    red       | red        | main's         (a `gate_run` on the base, which `red_class`'s base reading names)
    green     | either     | a flake        (one `gate_red_flake` record per test file; never a plain pass)

The first half reads planted records (no Neo4j); the second drives the dispatcher on a scaffold project with no slices,
SEL-163's shape, with a gate command and an alone-run command that read the tree.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core.events import make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
BROKEN = "tests/test_broken.py"
OTHER = "tests/test_other.py"


def _res(outcome="fail", failed=(BROKEN,), timed_out=False, eid="r"):
    return {"outcome": outcome, "failed_files": list(failed), "timed_out": timed_out, "gate_run": eid}


# ================================================================================ the class the two runs give

def test_red_alone_on_the_tip_and_green_alone_on_the_base_is_the_branchs():
    got = GP.alone_class([BROKEN], tip=_res(eid="t1"), base=_res("pass", (), eid="b1"), absent_on_base=())
    assert got["class"] == GP.RED_BRANCH and got["files"] == [BROKEN], got
    assert got["per_file"][BROKEN] == "branch"


def test_red_alone_on_both_is_mains():
    got = GP.alone_class([BROKEN], tip=_res(eid="t1"), base=_res(eid="b1"), absent_on_base=())
    assert got["class"] == GP.RED_MAIN and got["files"] == [BROKEN], got


def test_green_alone_on_the_tip_is_a_flake_whatever_the_base_gave():
    for base in (_res("pass", ()), _res(), None):
        got = GP.alone_class([BROKEN], tip=_res("pass", ()), base=base, absent_on_base=())
        assert got["class"] == GP.RED_FLAKE and got["flakes"] == [BROKEN], (base, got)


def test_a_file_the_base_does_not_hold_is_the_branchs():
    got = GP.alone_class([BROKEN], tip=_res(), base=None, absent_on_base=[BROKEN])
    assert got["class"] == GP.RED_BRANCH, got


def test_any_branch_file_makes_the_block_the_branchs_and_main_with_a_flake_is_mains():
    tip = _res(failed=(BROKEN, OTHER))
    assert GP.alone_class([BROKEN, OTHER], tip=tip, base=_res(failed=(BROKEN,)), absent_on_base=())["class"] \
        == GP.RED_BRANCH
    got = GP.alone_class([BROKEN, OTHER], tip=_res(failed=(BROKEN,)), base=_res(failed=(BROKEN,)), absent_on_base=())
    assert got["class"] == GP.RED_MAIN and got["flakes"] == [OTHER], got


def test_a_run_past_the_ceiling_or_a_red_that_names_no_file_gives_no_class():
    assert GP.alone_class([BROKEN], tip=_res(timed_out=True, outcome="timeout", failed=()), base=None,
                          absent_on_base=()) is None
    assert GP.alone_class([BROKEN], tip=_res(failed=()), base=None, absent_on_base=()) is None
    assert GP.alone_class([BROKEN], tip=_res(), base=_res(timed_out=True, outcome="timeout", failed=()),
                          absent_on_base=()) is None
    assert GP.alone_class([BROKEN], tip=_res(), base=None, absent_on_base=()) is None, "red on the tip, base not run"


def test_r42_regates_a_flake_and_not_a_branch_red():
    assert GP.RED_FLAKE in GP.R42_CLASSES and GP.RED_BRANCH not in GP.R42_CLASSES


# ================================================================================ the key and the records

def test_the_key_is_off_by_default_and_refuses_what_it_cannot_run():
    assert GP.load_gate_config(None, "true")["red_alone"] is None
    assert GP.load_gate_config({"red_alone": "none"}, "true")["red_alone"] is None
    got = GP.load_gate_config({"red_alone": {"timeout_s": 300, "test_command": "pytest {tests}"}}, "true")
    assert got["red_alone"] == {"timeout_s": 300.0, "test_command": "pytest {tests}"}
    for bad, msg in (({"timeout_s": 0, "test_command": "x {tests}"}, "timeout_s"),
                     ({"timeout_s": True, "test_command": "x {tests}"}, "timeout_s"),
                     ({"test_command": "x {tests}"}, "timeout_s"),
                     ({"timeout_s": 5, "test_command": "x"}, "{tests}"),
                     ({"timeout_s": 5}, "test_command"),
                     ({"timeout_s": 5, "test_command": "x {tests}", "tries": 2}, "unknown"),
                     ("yes", "mapping")):
        with pytest.raises(GP.GateConfigError, match=msg):
            GP.load_gate_config({"red_alone": bad}, "true")


def test_an_alone_run_is_never_evidence_never_the_last_failed_and_never_a_scoped_gate():
    alone = {"event_type": GP.EVENT_GATE_RUN, "event_id": "a1", "timestamp": "2026-12-10T12:00:00Z",
             "payload": {"call_site": GP.CALL_SITE_RED_ALONE, "tier": GP.TIER_SCOPED, "outcome": GP.OUTCOME_PASS,
                         "tree": "T", "dirty": False, "failed_files": [], "seconds": 3.0, "commit": "c" * 40}}
    assert GP.passing_record([alone], "T") is None, "a pass alone is not a gate of the tree (AD-034-R26)"
    assert GP.runs([alone]) == [] and GP.runs([alone], alone=True) == [alone]
    assert GP.scoped_seconds([alone]) == [] and GP.last_failed_files([{**alone, "payload": {
        **alone["payload"], "outcome": "fail", "failed_files": [BROKEN]}}]) == []


def test_a_red_alone_on_the_base_is_red_classs_base_reading():
    base = "b" * 40
    rec = {"event_type": GP.EVENT_GATE_RUN, "event_id": "a1", "timestamp": "2026-12-10T11:59:00Z",
           "payload": {"call_site": GP.CALL_SITE_RED_ALONE, "tier": GP.TIER_SCOPED, "outcome": "fail",
                       "failed_files": [BROKEN], "commit": base, "task_id": "me"}}
    got = GP.red_class([rec], task_id="me", failed_files=[BROKEN], writes=[], base=base, at=NOW, window_s=86400)
    assert got["class"] == GP.RED_MAIN and got["evidence"][BROKEN] == {
        "by": GP.RED_BY_BASE_RUN, "event_id": "a1", "task_id": "me", "at": "2026-12-10T11:59:00Z"}, got
    tip = {**rec, "event_id": "a2", "payload": {**rec["payload"], "commit": "t" * 40, "task_id": "other"}}
    assert GP.red_class([tip], task_id="me", failed_files=[BROKEN], writes=[], base=base, at=NOW,
                        window_s=86400)["class"] == GP.RED_UNSHARED, "an alone run off the base reads only as a base run"


# ============================================================================== the dispatcher, a project with no slices

#: The whole suite: `tests/test_broken.py` fails when it says RED, when the branch's `docs/a.md` says BREAK (the red is
#: the branch's though it changed no test file), or when a `FLAKY` file is in the tree (the alone command ignores it).
GATE = ("if grep -q RED tests/test_broken.py || grep -qs BREAK docs/a.md || test -f FLAKY; then "
        "echo 'FAILED tests/test_broken.py::test_x - RED'; echo '1 failed in 0.01s'; exit 1; fi; "
        "echo '2 passed in 0.01s'")
#: The failed files alone: the same reading of the tree, without the FLAKY condition.
ALONE = ("fail=0; for f in {tests}; do if grep -q RED \"$f\" || grep -qs BREAK docs/a.md; then "
         "echo \"FAILED $f::test_x - RED\"; fail=1; fi; done; exit $fail")
RA = {"timeout_s": 60, "test_command": ALONE}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path, *, main_red: bool, red_alone=RA, gate=GATE) -> Path:
    extra = {"gate_command": gate}
    if red_alone is not None:
        extra["gate"] = {"red_alone": red_alone}
    p = make_project(tmp_path, dispatch_extra=extra)
    for rel, text in {BROKEN: "RED\n" if main_red else "ok\n", "tests/test_ok.py": "ok\n"}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "the tests on main")
    return p


def _finished(p, stem):
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]


def _alone(p):
    return [e for e in read_events(p) if e["event_type"] == GP.EVENT_GATE_RUN
            and e["payload"].get("call_site") == GP.CALL_SITE_RED_ALONE]


def _regated(p):
    return [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_MAIN_RED_REGATED]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _blocked(p, neo4j_driver, dc, write: dict, stem: str = "a") -> dict:
    add_task(p, stem)
    register(p, neo4j_driver, dc, stem, "2026-12-10T00:00:01Z")
    write_stub(p, {stem: {"write": write, "worktree_name": stem}})
    _once(p)
    fin = _finished(p, stem)[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    return fin


def _seed_green(p: Path) -> dict:
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {"task_id": "later-task", "call_site": "merge_gate",
                                                         "tier": "full", "outcome": "pass", "failed_files": [],
                                                         "commit": head, "seconds": 1.0})
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")
    git(p, "add", "seldon_events.jsonl")
    git(p, "commit", "-q", "-m", "seed a green gate record")
    return ev


def _worktrees(p: Path) -> list:
    return [line for line in git(p, "worktree", "list", "--porcelain").stdout.splitlines()
            if line.startswith("worktree ")]


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_the_branch_caused_in_a_file_it_did_not_change_is_the_branchs_and_is_not_regated(tmp_path,
                                                                                              neo4j_driver, dc):
    """SEL-168R's and SEL-204's shape: today's reading classes it `unshared` and R42 would re-gate it."""
    p = _project(tmp_path, main_red=False)
    before = _worktrees(p)
    fin = _blocked(p, neo4j_driver, dc, {"docs/a.md": "BREAK\n"})
    merge = fin["merge"]
    assert merge["red_class"]["class"] == GP.RED_BRANCH, merge["red_class"]
    assert merge["red_class"]["by"] == GP.RED_BY_ALONE and merge["red_class"]["records_class"] == GP.RED_UNSHARED
    tip, base = merge["red_alone"]["tip"], merge["red_alone"]["base"]
    assert tip["outcome"] == "fail" and tip["failed_files"] == [BROKEN] and base["outcome"] == "pass", merge["red_alone"]
    assert base["commit"] == merge["base"] and tip["commit"] != merge["base"]
    assert {e["event_id"] for e in _alone(p)} == {tip["gate_run"], base["gate_run"]}
    after = _worktrees(p)
    assert set(before) <= set(after) and not [w for w in after if GP.ALONE_CHECKOUT_PREFIX in w], \
        "the two throwaway checkouts are removed; the primary and the session's kept worktree remain"
    _seed_green(p)
    _once(p)
    assert _regated(p) == [] and _finished(p, "a")[-1]["outcome"] == "merge_blocked"


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_that_fails_alone_on_both_is_mains_with_the_base_run_as_red_classs_evidence(tmp_path, neo4j_driver,
                                                                                         dc):
    p = _project(tmp_path, main_red=True)
    fin = _blocked(p, neo4j_driver, dc, {"docs/a.md": "a\n"})
    merge = fin["merge"]
    base_run = merge["red_alone"]["base"]["gate_run"]
    (rec,) = [e for e in _alone(p) if e["event_id"] == base_run]
    assert rec["payload"]["commit"] == merge["base"] and rec["payload"]["failed_files"] == [BROKEN]
    assert rec["payload"]["tests"] == [BROKEN] and rec["payload"]["tier"] == GP.TIER_SCOPED
    assert merge["red_class"]["class"] == GP.RED_MAIN, merge["red_class"]
    assert merge["red_class"]["evidence"][BROKEN]["by"] == GP.RED_BY_BASE_RUN
    assert merge["red_class"]["evidence"][BROKEN]["event_id"] == base_run and merge["main_red"] == base_run


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_that_passes_alone_on_the_tip_is_a_flake_recorded_per_file_and_never_a_plain_pass(tmp_path,
                                                                                               neo4j_driver, dc):
    p = _project(tmp_path, main_red=False)
    fin = _blocked(p, neo4j_driver, dc, {"FLAKY": "x\n"})
    merge = fin["merge"]
    assert merge["red_class"]["class"] == GP.RED_FLAKE and merge["red_class"]["flakes"] == [BROKEN], merge
    assert merge["red_alone"]["tip"]["outcome"] == "pass" and merge["red_alone"]["base"]["outcome"] == "pass"
    (flake,) = [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_RED_FLAKE]
    assert flake["test_file"] == BROKEN and flake["gate_run"] == merge["gate"]["gate_run"], flake
    assert flake["tip_run"] == merge["red_alone"]["tip"]["gate_run"] and flake["task_id"] == fin["task_id"]
    tip_tree = [e for e in _alone(p) if e["event_id"] == flake["tip_run"]][0]["payload"]["tree"]
    assert GP.passing_record(read_events(p), tip_tree) is None, "a pass alone is never merge evidence"
    # The round decided (ADDENDUM 40): a flake blocks, and R42 re-gates it once main is green, like `unshared` before.
    _seed_green(p)
    _once(p)
    (rec,) = _regated(p)
    assert rec["red_class"] == GP.RED_FLAKE


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_that_names_no_failed_file_runs_nothing_and_stays_unclassed(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path, main_red=False, gate="if test -f FLAKY; then echo 'killed'; exit 137; fi; echo ok")
    fin = _blocked(p, neo4j_driver, dc, {"FLAKY": "x\n"})
    assert fin["merge"]["red_class"]["class"] == GP.RED_UNCLASSED and "red_alone" not in fin["merge"]
    assert _alone(p) == []


@pytest.mark.usefixtures("neo4j_available")
def test_a_run_past_the_ceiling_is_recorded_and_leaves_the_class_red_class_gives(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path, main_red=False, red_alone={"timeout_s": 1, "test_command": "sleep 30; echo {tests}"})
    fin = _blocked(p, neo4j_driver, dc, {"docs/a.md": "BREAK\n"})
    merge = fin["merge"]
    assert merge["red_alone"]["tip"]["timed_out"] is True and merge["red_alone"]["tip"]["outcome"] == "timeout"
    assert merge["red_alone"]["base"] is None and "ceiling" in merge["red_alone"]["why"], merge["red_alone"]
    assert merge["red_class"]["class"] == GP.RED_UNSHARED and "by" not in merge["red_class"], merge["red_class"]
    assert merge["red_alone"]["tip"]["seconds"] < 15, "the ceiling killed the run"


@pytest.mark.usefixtures("neo4j_available")
def test_a_project_without_the_key_records_exactly_what_it_did(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path, main_red=False, red_alone=None)
    fin = _blocked(p, neo4j_driver, dc, {"docs/a.md": "BREAK\n"})
    assert "red_alone" not in fin["merge"] and _alone(p) == []
    assert fin["merge"]["red_class"]["class"] == GP.RED_UNSHARED and "by" not in fin["merge"]["red_class"]


# ============================================================================== `seldon gate alone`, a hand's reading

def test_seldon_gate_alone_prints_the_class_the_pair_gives_and_writes_no_record(tmp_path):
    from seldon.commands.gate import gate_group
    p = _project(tmp_path, main_red=False)
    main = git(p, "rev-parse", "HEAD").stdout.strip()
    git(p, "checkout", "-q", "-b", "side")
    (p / "docs").mkdir(exist_ok=True)
    (p / "docs/a.md").write_text("BREAK\n", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "a change that breaks test_broken.py")
    n = len(read_events(p))
    res = run_cli(p, gate_group, ["alone", BROKEN, "--base", main])
    assert res.exit_code == 0, res.output
    assert "class: branch" in res.output and "tip " in res.output and "base " in res.output, res.output
    assert len(read_events(p)) == n, "a hand's reading writes no record"
    res = run_cli(p, gate_group, ["alone", BROKEN, "--base", main, "--tip", main])
    assert "class: flake" in res.output, res.output
