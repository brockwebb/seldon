"""SEL-368 (REVIEW-027 F-01, F-02, F-05): one bad setting, one odd path and one held task each stop only themselves.

- A `cadence` on main that does not load is `load_dispatch_config`'s own error, as every other block's is, so a merge round
  keeps the session's settings (AD-034-R79) and the sweep after a merge leaves the tree to the next pass.
- A path that is not UTF-8 is carried as its bytes while it is read (SEL-349) and spelled out where it is recorded
  (`worktree.spelled`): the event store takes only UTF-8, and the write that refused it ended the step for every task.
- A task a person has just held is refused by itself, and the tasks after it are still redriven.

A failure message must not hold a carried byte: it would end a whole xdist run, not one test. Hence `recordable`.
"""
from __future__ import annotations

import subprocess
from contextlib import contextmanager

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import redrive as RD
from seldon.core import removed_tests as REMOVED
from seldon.core import stations as Q
from seldon.core import worktree as WT
from seldon.core.events import append_event, make_event, read_events
from tests import test_sel041_gate_plan as PLAN
from tests import test_sel112_sweep_keeps_the_branch as SWEEP
from tests import test_stop_gate_dirt_after_checks as STOP
from tests.dispatch_scaffold import NEO4J_DB, git, make_project, task_states
from tests.test_a_hold_a_person_set_is_lifted_by_no_pass import (  # noqa: F401
    HOLD, _flake, _hold, _no_api_key, _of, _once, _redrive, _two_blocked, blocked, dc)
from tests.test_a_kept_branch_with_bytes_that_are_not_utf8_is_read import _candidates, _kept, _payloads, _regate
from tests.test_a_kept_branch_with_bytes_that_are_not_utf8_is_read import project as kept_project  # noqa: F401
from tests.test_a_merge_gate_runs_under_mains_settings_now import _commit_yaml, _project, _settings_text
from tests.test_friction002_stop_hook_gate import project as stop_project  # noqa: F401
from tests.test_sel041_gate_plan import repo as plan_repo  # noqa: F401

#: How git names a Latin-1 `café.txt`, and how a record spells it.
RAW, SPELLED = b"caf\xe9.txt", "caf\\xe9.txt"


def _stage(wt, raw: bytes, data: bytes = b"x\n") -> None:
    """Stage `raw` without a file on disk: how a file system that takes only UTF-8 names shows such a path."""
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=wt, input=data, capture_output=True,
                          check=True).stdout.strip()
    subprocess.run(["git", "update-index", "-z", "--index-info"], cwd=wt, check=True,
                   input=b"100644 " + blob + b"\t" + raw + b"\0")


@contextmanager
def recordable(what: str):
    """The body raises no `UnicodeEncodeError`; its own message would hold the byte."""
    said = None
    try:
        yield
    except UnicodeEncodeError as exc:
        said = exc.reason
    assert said is None, f"{what}: {said}"


# ================================================================================ F-01: a setting that does not load

def test_f01_a_cadence_on_main_that_does_not_load_keeps_the_sessions_settings(tmp_path):
    p = _project(tmp_path)
    started = D.load_dispatch_config(p)
    sha = _commit_yaml(p, (p / "seldon.yaml").read_text(encoding="utf-8") + _settings_text(p, cadence=5))
    now = W.gate_settings_at(p, started, sha)
    said = now.pop(GP.SETTINGS_KEY)
    assert now == started and said["read_from"] == "session" and "cadence" in said["why"], said


#: Every block of `dispatch` that a loader of its own validates.
BLOCKS = ("cadence", "interruption", "gate_record", "verdict_work", "ooda", "coordination_lane", "premises",
          "protected_paths", "hive", "guard", "recurring_fix_first", "asked_first", "recurring_class_hold",
          "concurrency", "gate", "stations", "allow", "candidacy_headers", "evidence_commands", "evidence_env_names")


@pytest.mark.parametrize("key", BLOCKS)
def test_f01_a_block_that_does_not_load_is_the_loaders_own_error(tmp_path, key):
    p = make_project(tmp_path)
    (p / "seldon.yaml").write_text((p / "seldon.yaml").read_text(encoding="utf-8") + _settings_text(p, **{key: 5}),
                                   encoding="utf-8")
    with pytest.raises(D.DispatchConfigError, match=key):
        D.load_dispatch_config(p)


@pytest.mark.parametrize("how", ["cadence", "a_list"])
def test_f01_the_sweep_after_a_merge_leaves_the_tree_to_the_next_pass(tmp_path, capsys, how):
    p = make_project(tmp_path)
    text = (p / "seldon.yaml").read_text(encoding="utf-8")
    (p / "seldon.yaml").write_text(text + _settings_text(p, cadence=5) if how == "cadence" else "- a list\n",
                                   encoding="utf-8")
    W.sweep_at_finish(p, None, {"writes": []}, {}, None)
    assert "main's settings do not load (DispatchConfigError" in capsys.readouterr().err


# =========================================================================== F-02: a path that is not UTF-8, recorded

def test_f02_a_record_is_spelled_whole_and_what_is_utf8_is_left_as_it_is():
    odd = RAW.decode("utf-8", "surrogateescape")
    assert WT.spelled({odd: [odd, 3, None, {"p": (odd,)}], "é": "é"}) == {
        SPELLED: [SPELLED, 3, None, {"p": (SPELLED,)}], "é": "é"}
    assert WT.spelled("a lone \ud800") == "a lone \\ud800", "a surrogate that stands for no byte cannot be stored either"
    assert W._error_text(OSError(odd)) == f"OSError: {SPELLED}", "a message and a path are spelled one way"


def test_f02_a_dirty_path_that_is_not_utf8_stops_only_its_own_candidate(kept_project, monkeypatch):  # noqa: F811
    p = kept_project
    bad, good = _kept(p, "bad", {"b.txt": b"b\n"}), _kept(p, "good", {"g.txt": b"g\n"})
    _stage(p / bad["worktree"], RAW)
    assert [x.encode("utf-8", "surrogateescape") for x in WT.dirty_paths(p / bad["worktree"])] == [RAW], \
        "the reading keeps the bytes, so the path still opens"
    _candidates(monkeypatch, bad, good)
    with recordable("the path ended the step"):
        _regate(p)
    recs = {r["task_id"]: r for r in _payloads(p, W.EVENT_REGATED)}
    assert recs[good["task_id"]]["reason"] == "check_failed"
    assert recs[bad["task_id"]]["reason"] == "uncommitted_changes"
    assert recs[bad["task_id"]]["files"] == [SPELLED]


def test_f02_a_merge_round_that_finds_such_a_path_uncommitted_blocks_and_names_it(blocked, neo4j_driver):  # noqa: F811
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p)
    _stage(p / ".claude" / "worktrees" / "a", RAW)
    said = _once(p)
    assert "NOT done" not in said, said
    fin = _of(p, D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "merge_blocked"
    assert (fin["merge"]["reason"], fin["merge"]["files"]) == ("uncommitted_changes", [SPELLED])
    assert task_states(neo4j_driver)["a"] == "blocked"
    with neo4j_driver.session(database=NEO4J_DB) as s:
        named = [r["f"] for r in s.run("MATCH (i:Issue {merge_reason: 'uncommitted_changes'}) RETURN i.files AS f")]
    assert named == [[SPELLED]]


def test_f02_the_stop_gate_tells_the_session_of_such_a_path(stop_project):  # noqa: F811
    STOP._task(stop_project, STOP.READER)
    wt = STOP._worktree(stop_project)
    _stage(wt, RAW)
    STOP._part_complete(stop_project, "A")
    decision = STOP._stop(stop_project, cwd=wt)
    assert decision is not None and SPELLED in decision["reason"], decision
    assert STOP._records(stop_project, Q.EVENT_STOP_GATE)[-1]["payload"]["dirt"] == [SPELLED]


@pytest.mark.parametrize("which", ["merged", "stale_kept"])
def test_f02_a_tree_that_held_such_a_path_is_removed_with_its_record(tmp_path, monkeypatch, which):
    p = make_project(tmp_path)
    rel, branch = SWEEP._wt(p, "odd")
    real = W._tree_reading
    # An untracked file has to be on disk, and a file system that takes only UTF-8 names holds none: the reading is given.
    monkeypatch.setattr(W, "_tree_reading", lambda *a: {
        **real(*a), "untracked": [RAW.decode("utf-8", "surrogateescape")]})
    monkeypatch.setattr(W.S, "_state_of", lambda *a: "superseded")
    (SWEEP._merged if which == "merged" else SWEEP._kept)(p, "t-odd", rel, branch)
    with recordable("the tree went and its record did not come"):
        W.sweep(p) if which == "merged" else W.sweep_stale_kept(p, None, "db")
    assert not (p / rel).exists()
    assert SWEEP._removed(p)[rel]["discarded_untracked"] == [SPELLED]


def test_f02_a_gate_run_over_such_a_path_is_recorded(plan_repo):  # noqa: F811
    repo = plan_repo
    _stage(repo, RAW)
    plan = PLAN.plan(repo)
    result = {"seconds": 1.0, "outcome": "pass", "exit_code": 0, "log_path": "l"}
    with recordable("the gate ran and its record did not come"):
        GP.emit(repo, GP.record_payload(plan, result, call_site="cli", events=[]), actor="t")
    rec = _payloads(repo, GP.EVENT_GATE_RUN)[-1]
    assert rec["unmatched"] == [SPELLED] and rec["dirty"] is True


def test_f02_a_removed_test_in_such_a_file_is_named_in_a_record(tmp_path):
    p = make_project(tmp_path)
    raw = b"tests/test_caf\xe9.py"
    _stage(p, raw, b"def test_one():\n    assert 1 + 1 == 2\n")
    with_it = git(p, "commit-tree", git(p, "write-tree").stdout.strip(), "-p", "HEAD", "-m", "a test").stdout.strip()
    without = git(p, "commit-tree", "HEAD^{tree}", "-p", with_it, "-m", "the test is gone").stdout.strip()
    assert REMOVED.compare(p, with_it, without) == [
        {"test": "tests/test_caf\\xe9.py::test_one", "how": REMOVED.REMOVED, "file_gone": True}]


# ==================================================================================== F-05: a task held in the meantime

@pytest.mark.usefixtures("neo4j_available")
def test_f05_one_task_held_during_its_probe_does_not_end_the_redrive_of_the_next(tmp_path, neo4j_driver, dc,  # noqa: F811
                                                                                 monkeypatch, capsys):
    w = _two_blocked(tmp_path, neo4j_driver, dc, monkeypatch, "interrupted")
    lifted, probed = [], []
    monkeypatch.setattr(RD, "lift_satisfied_waits", lambda *a, **k: lifted.append(1) or [])

    def probe():
        if not probed:
            _hold(w.p, w.ids["a"])
        probed.append(1)
        return {"ok": True}
    refused = None
    try:
        RD.auto_redrive(w.p, neo4j_driver, NEO4J_DB, dc, probe=probe)
    except RD.RedriveRefused as exc:
        refused = str(exc)
    assert refused is None, refused
    assert task_states(neo4j_driver) == {"a": "blocked", "b": "accepted"}
    assert lifted, "the declared blocks are read after it"
    assert [e["payload"]["task_id"] for e in read_events(w.p) if e["event_type"] == RD.EVENT_REDRIVE] == [w.ids["b"]]
    err = capsys.readouterr().err
    assert w.ids["a"][:8] in err and HOLD in err, "the pass says whose word stopped it"


@pytest.mark.usefixtures("neo4j_available")
def test_f05_one_task_held_while_its_route_is_read_does_not_end_the_merges_after_it(tmp_path, neo4j_driver, dc,  # noqa: F811
                                                                                    monkeypatch, capsys):
    """Both kept branches now need a session, so each redriven task is put back on the queue; the first is held as its
    route is read."""
    w = _two_blocked(tmp_path, neo4j_driver, dc, monkeypatch, "merge_blocked")
    first, second = sorted(w.ids.values())              # the order the step takes them in
    for tid in (first, second):
        append_event(w.p, make_event(RD.EVENT_REDRIVE, "human", "accepted", {"task_id": tid, "route": RD.ROUTE_MERGE}))
    read = []

    def route_of(_p, _events, tid, *a, **k):
        if not read:
            _hold(w.p, tid)
        read.append(tid)
        return {"route": RD.ROUTE_SESSION, "why": "an addendum was filed", "worktree": "kept", "branch": "b",
                "addenda": [], "answers": None, "reason": "regate_red"}
    monkeypatch.setattr(RD, "route_of", route_of)
    refused, taken = None, None
    try:
        taken = W.merge_redriven(w.p, {}, neo4j_driver, NEO4J_DB, dc, None, w.cfg, run_record=True)
    except RD.RedriveRefused as exc:
        refused = str(exc)
    assert refused is None, refused
    assert read[0] == first and taken == [second]
    names = {tid: stem for stem, tid in w.ids.items()}
    assert task_states(neo4j_driver) == {names[first]: "blocked", names[second]: "accepted"}
    err = capsys.readouterr().err
    assert first[:8] in err and HOLD in err
