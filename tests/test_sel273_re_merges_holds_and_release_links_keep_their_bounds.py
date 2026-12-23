"""SEL-273 (REVIEW-016 F-05 to F-12): a re-merge, a launch hold and a release link keep the bounds their rules state.

* F-05: a coordination-lane branch the pass re-merges is still held to its lane's `writes` (AD-038-R41).
* F-06: R42's re-gate runs its gate command with the filing lock released (AD-034-R18, AD-038-R20).
* F-07: a repository whose launch gates refuse leaves the machine's one usage-limit trial to the next (AD-038-R56).
* F-08: a scheduled run that keeps failing to start is recorded once per episode and rings (AD-034-R38).
* F-09: a kept branch holding a file that is not UTF-8 gets an answer, not a traceback (AD-038-R25).
* F-10: a failure-class register of the wrong shape is an `error`, never a raise (AD-034 ADDENDUM 36).
* F-11: a consumer link to a deleted release runs `current`, and can be replaced (AD-037-R33, R34).
* F-12: the README and the default say the spend stop is off until it is set (AD-037 ADDENDUM 18).
"""
from __future__ import annotations

import inspect
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_lane as LANE_CMD
from seldon.commands import dispatch_worktree as W
from seldon.commands import release as RC
from seldon.core import dispatch as D
from seldon.core import fix_first as FF
from seldon.core import gate_plan as GP
from seldon.core import lane as L
from seldon.core import stations as QS
from seldon.core import usage_limit as UL
from seldon.core.completion_gate import branch_on_main
from seldon.core.events import append_event, make_event, read_events
from tests import test_a_reconciled_kept_branch_reads_as_on_main_after_a_cherry_pick as KEPT
from tests.dispatch_scaffold import add_task, git, make_project, register, run_cli, task_states, write_stub
from tests.test_a_red_shared_with_main_is_mains_and_regates_by_code import (  # noqa: F401  (dc is a fixture)
    BROKEN, GATE as RED_GATE, _finished, _regated, _seed_green, _seed_other_red, dc)
from tests.test_a_usage_limit_hold_is_tried_and_retired import EVERY, PARALLEL, _events, _stale_record
from tests.test_sel114_promotion import _writable, home  # noqa: F401  (home is a fixture)
from tests.test_sel161_a_release_is_promoted_after_the_consumers_gate import _at, _commit, _cycle, _trial, _two_releases

REPO = Path(__file__).resolve().parents[1]
LANE = {"name_pattern": "^OODA-", "slots": 1, "writes": ["notes/**"], "merge_wait_s": 60}


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


def _once(p) -> str:
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _wait(pred, what: str, timeout: float = 120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        got = pred()
        if got:
            return got
        time.sleep(0.25)
    raise AssertionError(f"timed out waiting for {what}")


def _supervisor_ended(p: Path) -> None:
    """The lane's supervisor is another process: it commits its finish's records after it writes them."""
    cfg = D.load_dispatch_config(p)
    _wait(lambda: not [x for x in D.worktree_leases(p, cfg) if x["alive"]], "the lane's supervisor to end")


def _red_main(p: Path, broken: str = "RED\n") -> None:
    for rel, text in {BROKEN: broken, "tests/test_ok.py": "ok\n"}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "main's tests")


def _main_goes_green(p: Path) -> None:
    (p / BROKEN).write_text("fixed\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "main is fixed")
    _seed_green(p)


# ============================================================================== F-05: a re-merge keeps the lane's rule

@pytest.mark.usefixtures("neo4j_available")
def test_a_lane_branch_that_wrote_outside_its_paths_is_refused_when_main_is_green_again(  # noqa: F811
        tmp_path, neo4j_driver, dc):
    """The kept branch's block is planted: a live `regate_red` before the lane check needs main to change a file the
    branch wrote while the session runs. Everything from the block on is the dispatcher's own."""
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE, "gate_command": RED_GATE})
    _red_main(p, "green\n")
    add_task(p, "OODA-003")
    register(p, neo4j_driver, dc, "OODA-003", "2026-12-22T00:00:00Z")
    write_stub(p, {"OODA-003": {"write": {"notes/ok.md": "o\n", "src/build.txt": "not mine\n"}}})
    _once(p)
    first = _wait(lambda: _finished(p, "OODA-003"), "OODA-003's finish")[-1]
    assert first["merge"]["reason"] == L.MERGE_LANE_WROTE_OUTSIDE, first
    _supervisor_ended(p)
    base = git(p, "merge-base", first["branch"], "main").stdout.strip()
    append_event(p, make_event(D.EVENT_FINISHED, "t", "accepted", {
        **first, "merge": {"reason": "regate_red", "files": [], "base": base, "main_red": "o1",
                           "red_class": {"class": GP.RED_MAIN}}}))
    git(p, "commit", "-q", "-am", "plant the block")
    _seed_green(p)
    out = _once(p)
    assert len(_regated(p)) == 1, out
    last = _finished(p, "OODA-003")[-1]
    assert last["outcome"] == "merge_blocked" and last["merge"]["reason"] == L.MERGE_LANE_WROTE_OUTSIDE, last
    assert last["merge"]["files"] == ["src/build.txt"]
    assert git(p, "show", "main:src/build.txt", check=False).returncode != 0, "main took the outside write"


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_lane_branch_inside_its_paths_is_merged_when_main_is_green_again(  # noqa: F811
        tmp_path, neo4j_driver, dc):
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE, "gate_command": RED_GATE})
    _red_main(p)
    _seed_other_red(p)
    add_task(p, "OODA-004")
    register(p, neo4j_driver, dc, "OODA-004", "2026-12-22T00:00:00Z")
    write_stub(p, {"OODA-004": {"write": {"notes/ok.md": "o\n"}}})
    _once(p)
    first = _wait(lambda: _finished(p, "OODA-004"), "OODA-004's finish")[-1]
    assert first["merge"]["reason"] == "regate_red", first
    _supervisor_ended(p)
    assert task_states(neo4j_driver)["OODA-004"] == "blocked"
    _main_goes_green(p)
    _once(p)
    last = _finished(p, "OODA-004")[-1]
    assert last["outcome"] == "merged", last.get("merge")
    assert last["merge"]["lane"] is True, "the merge record says it was a lane branch"


class _Handed(Exception):
    pass


@pytest.mark.parametrize("lane", [True, False])
@pytest.mark.parametrize("site", ["land_lost", "remerge_breaker_green", "regate", "regate_main_red"])
def test_every_merge_the_pass_makes_itself_says_whether_the_branch_is_a_lanes(tmp_path, monkeypatch, site, lane):
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    add_task(p, "t")
    git(p, "worktree", "add", "-q", "-b", "worktree-k", ".claude/worktrees/k")
    fin = {"task_id": "tid", "child_session_id": "c1", "mode": "worktree", "worktree": ".claude/worktrees/k",
           "branch": "worktree-k", "source_file": "cc_tasks/t.md", "linked": [], "exit_code": 0,
           "result_present": True, "stop_gate": {"verdict": "pass"}, "outcome": "classifier_breaker"}
    append_event(p, make_event(D.EVENT_LAUNCHED, "t", "accepted", {
        "task_id": "tid", "child_session_id": "c1", **({"lane": True} if lane else {})}))
    append_event(p, make_event(D.EVENT_FINISHED, "t", "accepted", fin))
    seen = []

    def merge(*a, **k):
        seen.append(a[9])
    monkeypatch.setattr(W, "_merge", merge)
    monkeypatch.setattr(W, "is_green", lambda *a: True)
    monkeypatch.setattr(W, "_task_name", lambda *a: "t")
    monkeypatch.setattr(S, "_state_of", lambda *a: "blocked")
    monkeypatch.setattr(S, "transition_task", lambda **k: None)
    monkeypatch.setattr(W, "regate_candidates", lambda *a: [fin])
    monkeypatch.setattr(W, "run_task_checks", lambda *a, **k: {"checks": [], "failed": [], "passed": True})
    monkeypatch.setattr(GP, "r42_due", lambda *a, **k: {"due": True, "block": {"payload": fin, "event_id": "b"},
                                                        "green": {"event_id": "g"}, "why": "green"})
    if site == "land_lost":
        W.land_lost(p, None, None, None, "s", cfg, "tid", "t", {
            **fin, "stem": "t", "base": None, "log_path": "l", "model_receipt": None, "state": "blocked"}, True)
    elif site == "regate_main_red":
        append_event(p, make_event(D.EVENT_FINISHED, "t", "accepted", {
            **fin, "outcome": "merge_blocked", "merge": {"reason": "regate_red"}}))
        W.regate_main_red(p, {}, None, None, None, "s", cfg)
    else:
        getattr(W, site)(p, {}, None, None, None, "s", cfg)
    (extra,) = seen
    assert bool(extra.get("lane")) is lane, (site, extra)


# ================================================================ F-06: no gate command while the filing lock is held

#: Run as the first half of the gate command: says whether anyone holds the project's filing lock at that moment.
PROBE = """\
import fcntl, sys
lock, log = sys.argv[1:]
with open(lock, "a+") as fh:
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        said = "free"
    except BlockingIOError:
        said = "held"
with open(log, "a") as fh:
    fh.write(said + "\\n")
"""


@pytest.mark.parametrize("extra", [{}, PARALLEL], ids=["serial", "parallel"])
@pytest.mark.usefixtures("neo4j_available")
def test_the_r42_re_gate_runs_its_gate_command_with_the_filing_lock_released(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, extra):
    from seldon.core import filing as F
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    probe, log = tmp_path / "probe.py", tmp_path / "lock.log"
    probe.write_text(PROBE, encoding="utf-8")
    lock = F.lock_path((tmp_path / "proj").resolve(), None)
    p = make_project(tmp_path, dispatch_extra={
        **extra, "gate_command": f"{sys.executable} {probe} {lock} {log}; {RED_GATE}"})
    assert F.lock_path(p.resolve(), None) == lock, "the probe reads this project's own lock"
    _red_main(p)
    _seed_other_red(p)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-22T00:00:00Z")
    write_stub(p, {"a": {"write": {"docs/a.md": "a\n"}}})
    _once(p)
    assert _finished(p, "a")[-1]["merge"]["reason"] == "regate_red"
    _main_goes_green(p)
    before = len(log.read_text().split())
    out = _once(p)
    assert _finished(p, "a")[-1]["outcome"] == "merged", out
    readings = log.read_text().split()[before:]
    assert readings and set(readings) == {"free"}, readings


def test_planted_control_the_probe_says_held_while_the_filing_lock_is_held(tmp_path):
    import subprocess
    from seldon.core import filing as F
    p = make_project(tmp_path)
    probe, log = tmp_path / "probe.py", tmp_path / "lock.log"
    probe.write_text(PROBE, encoding="utf-8")
    argv = [sys.executable, str(probe), str(F.lock_path(p, None)), str(log)]
    with F.filing_lock(p, None, holder="the test"):
        subprocess.run(argv, check=True)
    subprocess.run(argv, check=True)
    assert log.read_text().split() == ["held", "free"]


# ============================================================ F-07: the machine's one trial goes to a pass that launches

FALSE_PREMISE = {"premises": [{"statement": "the grant has room", "check": "false"}]}


@pytest.mark.parametrize("extra", [{}, PARALLEL], ids=["serial", "parallel"])
@pytest.mark.usefixtures("neo4j_available")
def test_a_project_whose_launch_gates_refuse_leaves_the_trial_to_the_next_project(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, extra):
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    p = make_project(tmp_path, dispatch_extra={**extra, **FALSE_PREMISE})
    path = _stale_record(2 * EVERY)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-22T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    out = _once(p)
    assert _events(p, D.EVENT_LAUNCHED) == [], out
    last = D.read_last_pass(p, D.load_dispatch_config(p))
    assert last["outcome_detail"] == S.LAUNCH_GATES_DETAIL, last
    assert "last_trial_at" not in UL.read_record(path), "a pass that launched nothing used the machine's trial"
    assert UL.hold(path, project="/x/next", every_s=EVERY)["trial"] is True, "the next project gets the trial"


@pytest.mark.parametrize("extra", [{}, PARALLEL], ids=["serial", "parallel"])
@pytest.mark.usefixtures("neo4j_available")
def test_a_pass_that_loses_the_trial_after_its_gate_launches_nothing(  # noqa: F811
        tmp_path, neo4j_driver, dc, monkeypatch, extra):
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    p = make_project(tmp_path, dispatch_extra=extra)
    path = _stale_record(2 * EVERY)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-22T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    real = S.review_launches

    def review(*a, **k):
        assert UL.hold(path, project="/x/other", every_s=EVERY)["trial"] is True, "the trial was still open"
        return real(*a, **k)
    monkeypatch.setattr(S, "review_launches", review)
    out = _once(p)
    assert _events(p, D.EVENT_LAUNCHED) == [], out
    last = D.read_last_pass(p, D.load_dispatch_config(p))
    assert last["outcome"] == "refused" and last["outcome_detail"] == S.USAGE_LIMIT_DETAIL, last
    assert UL.read_record(path)["trial"]["project"] == "/x/other", "the claim that won stands"
    assert task_states(neo4j_driver)["a"] != "in_progress"


def test_a_lane_look_whose_launch_gates_refuse_leaves_the_trial(tmp_path, monkeypatch):
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE})
    path = _stale_record(2 * EVERY)
    launched = _lane_look(p, monkeypatch, gates=False)
    assert launched == [] and "last_trial_at" not in UL.read_record(path)


def test_a_lane_look_that_launches_claims_the_trial(tmp_path, monkeypatch):
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": LANE})
    path = _stale_record(2 * EVERY)
    launched = _lane_look(p, monkeypatch, gates=True)
    assert launched == ["o"] and UL.read_record(path)["trial"]["project"] == S._trial_project(p)


def _lane_look(p, monkeypatch, gates: bool) -> list:
    """`launch_beside` with the graph's answers planted: one eligible lane task, and launch gates that say `gates`."""
    cfg, launched = D.load_dispatch_config(p), []
    row = {"task_id": "o", "name": "OODA-1", "eligible": True, "source_file": "cc_tasks/OODA-1.md"}
    monkeypatch.setattr(S, "_claims_in_flight", lambda *a: [])
    monkeypatch.setattr(S, "_tasks", lambda *a: [row])
    monkeypatch.setattr(S, "_record_own_lines", lambda *a: None)
    monkeypatch.setattr(S, "evaluate_queue", lambda *a, **k: ({}, [row]))
    monkeypatch.setattr(S, "_launch_gates", lambda *a, **k: gates)
    monkeypatch.setattr(S, "review_launches", lambda *a, **k: ([row], False))
    monkeypatch.setattr(LANE_CMD, "launch", lambda *a: launched.append(a[-1]["task_id"]))
    lease = type("Lease", (), {"path": p / "lease"})()
    monkeypatch.setattr(D, "mark_phase", lambda *a, **k: None)
    LANE_CMD.launch_beside(p, {}, None, None, None, "s", cfg, lease, "holder")
    return launched


# ================================================== F-08: a scheduled run that cannot start rings, as a refused one does

def test_a_scheduled_run_that_keeps_failing_is_one_record_per_episode_and_rings(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    monkeypatch.setattr(GP, "declared", lambda g: True)
    monkeypatch.setattr(GATE.RR, "full_tier", lambda *a: "gate_command")
    monkeypatch.setattr(GP, "reach_age", lambda *a: {"recorded_on": "2026-12-01", "untrusted": None})
    monkeypatch.setattr(GP, "scheduled_due", lambda events, g, idle: None)
    monkeypatch.setattr(GP, "table_age_due", lambda events, g, reach: "table_age: stale")
    monkeypatch.setattr(GP, "scheduled_hold", lambda events, g, reach: "table_age_held: stale")
    tries = []

    def boom(*a, **k):
        tries.append(1)
        raise OSError(f"disk full: /tmp/scratch-{len(tries)}")      # what varies from try to try is not a new episode
    monkeypatch.setattr(GATE, "run_scheduled", boom)
    threshold = D.stuck_threshold(cfg, GATE.REFUSED_SCHEDULED_CHECKOUT)
    for _ in range(threshold + 2):
        assert GATE.maybe_run(p, cfg, idle=True, session_id="s") is None
        assert GATE.launch_hold(p, cfg), "the stale table holds every new launch meanwhile"
    errors = _events(p, GATE.EVENT_SCHEDULED_ERROR)
    assert len(errors) == 1 and "OSError: disk full" in errors[0]["error"], errors
    assert "refused" not in errors[0], "the run was tried and failed; the configuration did not refuse it"
    stuck = _events(p, D.EVENT_STUCK)
    assert [s["criterion"] for s in stuck] == [GATE.REFUSED_SCHEDULED_CHECKOUT], stuck
    assert "disk full" in stuck[0]["error"] and stuck[0]["passes"] == threshold, stuck
    # A run that starts ends the episode; the next failure is a new one.
    monkeypatch.setattr(GATE, "run_scheduled", lambda *a, **k: {"ok": True})
    GATE.maybe_run(p, cfg, idle=True, session_id="s")
    monkeypatch.setattr(GATE, "run_scheduled", boom)
    GATE.maybe_run(p, cfg, idle=True, session_id="s")
    assert len(_events(p, GATE.EVENT_SCHEDULED_ERROR)) == 2


# =========================================================== F-09: a kept branch with a file that is not UTF-8 is read

def _latin1_kept_branch(p, reconciled: bool) -> str:
    """The kept branch's one commit: a Latin-1 text file and two store lines, which main then holds (`reconciled`)."""
    lines = KEPT._session_lines("kept")
    git(p, "checkout", "-q", "-b", KEPT.OLD, "main")
    (p / "out").mkdir(exist_ok=True)
    (p / "out" / "a.txt").write_bytes(b"caf\xe9\n")
    KEPT._append_store(p, lines)
    sha = KEPT._commit(p, "kept session's work", "out/a.txt", KEPT.STORE)
    git(p, "checkout", "-q", "main")
    if reconciled:
        KEPT._reconcile_on_main(p, lines, KEPT._ids(lines))
        KEPT._advance_main(p)
    return sha


def test_a_kept_branch_holding_a_latin_1_file_reads_as_on_main_once_its_work_is(tmp_path):
    p = KEPT._project(tmp_path)
    sha = _latin1_kept_branch(p, reconciled=True)
    git(p, "cherry-pick", sha)
    assert branch_on_main(p, "main", KEPT.OLD) == (True, [], None)


def test_a_kept_branch_holding_a_latin_1_file_reads_as_unmerged_until_then(tmp_path):
    p = KEPT._project(tmp_path)
    sha = _latin1_kept_branch(p, reconciled=True)
    # Main holds the same file with another byte that is not UTF-8 either: a different change, told apart.
    (p / "out").mkdir(exist_ok=True)
    (p / "out" / "a.txt").write_bytes(b"caf\xe8\n")
    KEPT._commit(p, "another change", "out/a.txt")
    assert branch_on_main(p, "main", KEPT.OLD) == (False, [sha], None)


# ===================================================================== F-10: a register of the wrong shape is an error

GOOD = {"id": "c1", "keys": ["k"], "instance_tasks": 2, "cause": {"in_place": "2026-12-01T00:00:00Z"},
        "instance_list": [{"repo": "seldon", "code": "x", "at": "2026-12-02T00:00:00Z"}]}


@pytest.mark.parametrize("body", [
    [],
    {"classes": None},
    {"classes": {"c1": GOOD}},
    {"classes": ["c1"]},
    {"classes": [{**GOOD, "instance_tasks": "three"}]},
    {"classes": [{**GOOD, "instance_tasks": True}]},
    {"classes": [{**GOOD, "instance_list": 5}]},
    {"classes": [{**GOOD, "instance_list": ["x"]}]},
    {"classes": [{**GOOD, "keys": 7}]},
    {"classes": [{**GOOD, "keys": "abc"}]},
    {"classes": [{**GOOD, "id": ["c1"]}]},
    {"classes": [{**GOOD, "cause": "a word"}]},
], ids=lambda b: json.dumps(b)[:60])
def test_a_register_of_the_wrong_shape_is_its_error_and_offers_no_key(tmp_path, body):
    path = tmp_path / "failure_classes.json"
    path.write_text(json.dumps(body), encoding="utf-8")
    got = FF.read_register(path)
    assert got["error"] and str(path) in got["error"], got
    assert got["keys"] == {} and got["classes"] == [], "half a register is not read"


def test_planted_control_a_good_register_is_read_and_a_candidate_group_is_still_left_out(tmp_path):
    path = tmp_path / "failure_classes.json"
    path.write_text(json.dumps({"generated": "g", "classes": [
        GOOD, {"id": "c2", "candidate": True, "keys": ["z"]}, {"id": "c3", "cause": None}]}), encoding="utf-8")
    got = FF.read_register(path)
    assert got["error"] is None and got["generated"] == "g"
    assert got["keys"]["k"] == {"id": "c1", "tasks": 2} and "z" not in got["keys"]
    assert [c["id"] for c in got["classes"]] == ["c1", "c3"]
    assert got["classes"][0]["instances"] == GOOD["instance_list"]


# ================================================================== F-11: a consumer link to a release that is not there

def _delete_release(home_dir: Path, sha: str) -> None:
    import shutil
    _writable(home_dir)
    shutil.rmtree(home_dir / sha)


def _broken_link(tmp_path, home_dir):
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home_dir, consumer_x=2)
    assert REL.consumer_release(home_dir, repo).name == sha0
    _delete_release(home_dir, sha0)
    return src, sha0, sha1, repo, rec


def test_a_consumer_whose_release_was_deleted_runs_current_and_the_note_names_its_link(tmp_path, home):  # noqa: F811
    _src, sha0, sha1, repo, _rec = _broken_link(tmp_path, home)
    got = REL.resolve({}, home, cwd=repo)
    assert got["sha"] == sha1 and got["root"].name == sha1 and got["consumer"] is None, got
    assert REL.consumer_key(repo) in got["note"] and sha0 in got["note"], got
    both = REL.resolve({REL.RELEASE_ENV: "f" * 40}, home, cwd=repo)
    assert both["sha"] == sha1 and "f" * 40 in both["note"] and REL.consumer_key(repo) in both["note"], both


def test_pin_and_rollback_replace_a_consumer_link_to_a_deleted_release(tmp_path, home):  # noqa: F811
    src, sha0, sha1, repo, _rec = _broken_link(tmp_path, home)
    assert REL.pin_consumer(home, repo, sha1) == {"from": None, "to": sha1}
    assert REL.consumer_release(home, repo).name == sha1
    assert REL.consumer_previous(home, repo) is None, "a release that is gone is not kept as the one to go back to"
    # The link broken again, with a previous that is good.
    sha2 = _commit(src, {"seldon/mod.py": "X = 3\n"}, "a second package change")
    REL.build(src, sha2, home)
    REL.pin_consumer(home, repo, sha2)
    _delete_release(home, sha2)
    assert REL.rollback_consumer(home, repo) == {"from": None, "to": sha1}
    assert REL.consumer_release(home, repo).name == sha1


def test_one_broken_consumer_link_holds_no_promotion_and_is_recorded(tmp_path, home):  # noqa: F811
    src, _sha0, _sha1, repo, rec = _broken_link(tmp_path, home)
    sha2 = _commit(src, {"seldon/mod.py": "X = 2\nY = 1\n"}, "another package change")
    out = _cycle(src, home, rec)
    assert out["outcome"] == "promoted" and REL.current(home).name == sha2, out
    (broken,) = [p for t, p in rec.events if t == REL.EVENT_RELEASE_LINK_BROKEN]
    assert broken["repository"] == "gated" and REL.consumer_key(repo) in broken["error"], broken
    promoted = [p for t, p in rec.events if t == REL.EVENT_RELEASE_PROMOTED][-1]
    assert promoted["pinned"] == [], "it runs current, so it is not counted as pinned"
    assert "gated" in promoted["smoke"]["ran"], "and the promotion that reaches it is smoked in it"
    # What protects a deletion still refuses: nothing is removed while a link cannot be read.
    with pytest.raises(REL.ReleaseError):
        REL.pinned_releases(home)
    assert out["retention"].get("skipped"), out["retention"]


def test_a_pass_of_a_consumer_with_a_broken_link_has_no_trial_to_run(tmp_path, home):  # noqa: F811
    src, _sha0, _sha1, repo, rec = _broken_link(tmp_path, home)
    assert _trial(src, repo, home, rec, _at("2026-12-22T06:00:00")) is None
    assert RC.follow_current(home, repo, rec.record, "why") is None, "it already runs current"


def test_release_status_names_the_broken_link_and_still_shows_the_others(tmp_path, home):  # noqa: F811
    from click.testing import CliRunner
    from seldon.cli import main
    src, sha0, _sha1, _repo, rec = _broken_link(tmp_path, home)
    _commit(src, {"seldon/mod.py": "X = 2\nY = 1\n"}, "another package change")
    _cycle(src, home, rec)                      # `previous` named the deleted release too; it moves on
    r = CliRunner().invoke(main, ["release", "status", "--checkout", str(src), "--branch", "main"])
    assert r.exit_code == 0, r.output
    assert "gated: LINK BROKEN" in r.output and sha0 in r.output, r.output
    assert "follower: follows current" in r.output, r.output


# ============================================================================= F-12: what is said of the one spend stop

def test_the_spend_stop_is_off_by_default_and_the_readme_and_the_ruling_say_so():
    assert QS.STATIONS_DEFAULTS["spend_kill_multiple"] is None
    readme = " ".join((REPO / "README.md").read_text(encoding="utf-8").split())
    assert "spend ceilings" not in readme, "the README promises a stop that is not on"
    assert "`dispatch.stations.spend_kill_multiple`" in readme and "off until it is set" in readme
    doc = " ".join((REPO / "docs" / "design" / ("AD-037_ADDENDUM_18_spend_is_recorded_and_stops_no_session_until_the_"
                                               "kill_multiple_is_set.md")).read_text(encoding="utf-8").split())
    for ruling in ("AD-037-R6", "AD-037-R11"):
        assert ruling in doc
    assert "off until it is set" in doc
    said = inspect.getdoc(QS.stop_gate)
    assert "same ceiling" not in said, "the gate has no ceiling"
    assert "off until it is set" in " ".join(said.split())
