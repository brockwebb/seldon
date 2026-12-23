"""REVIEW-016 Part B: three ways a pass went against the operator's own act, and one session left spending with no holder.

* F-01: the machine's one stop file (AD-038-R57) was ignored, with nothing said, when the model registry that says where
  it is did not validate.
* F-02: a declared block that named its wait and then the operator's word was lifted by its wait (AD-038-R55).
* F-03: a release rolled back by hand was promoted, or pinned, again by the next pass (AD-037-R27, R34).
* F-04: an in-place holder killed alone left its session running, and the pass that blocked the task never ended it.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import redrive as RD
from tests.dispatch_scaffold import add_task, git, make_project, register, run_cli, write_stub
from tests.test_a_declared_hold_is_not_lifted_by_its_waits import WAITED
from tests.test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone import (  # noqa: F401  (dc is a fixture)
    DEAD_PID, DEATH, HolderDied, _payloads, _project, _set_claim, _state, dc)
from tests.test_sel114_promotion import home  # noqa: F401  (a fixture)
from tests.test_sel161_a_release_is_promoted_after_the_consumers_gate import _at, _cycle, _trial, _two_releases


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


# ======================================================================== F-01: a stop file that cannot be looked for

def _break_registry():
    """The registry this project's processes read loses the one key the stop file's path comes from (SEL-279: a bad
    value anywhere else no longer hides that path)."""
    path = Path(os.environ["SELDON_MODELS_HOME"]) / "registry.yaml"
    reg = yaml.safe_load(path.read_text(encoding="utf-8"))
    del reg["refresh"]["holds_dir"]
    path.write_text(yaml.safe_dump(reg), encoding="utf-8")


def test_a_machine_stop_that_cannot_be_looked_for_is_said_and_dispatch_is_off(tmp_path):
    p = make_project(tmp_path)
    _break_registry()
    why = D.machine_stop_unread()
    assert why and "holds_dir" in why
    on = D.dispatch_state(p, loaded=lambda label: True)
    assert on["on"] is False and "stop file" in on["why"] and "holds_dir" in on["why"], on


@pytest.mark.usefixtures("neo4j_available")
def test_a_pass_that_cannot_look_for_the_machine_stop_evaluates_nothing(tmp_path, neo4j_driver, dc):  # noqa: F811
    p = make_project(tmp_path)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-22T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    _break_registry()
    for _ in range(2):
        res = run_cli(p, dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
        assert "stop file cannot be looked for" in res.output, res.output
    assert _payloads(p, D.EVENT_LAUNCHED) == []
    last = D.read_last_pass(p, D.load_dispatch_config(p))
    assert last["outcome"] == "refused" and last["outcome_detail"] == D.MACHINE_STOP_UNREAD, last
    assert D.standing_key(D.MACHINE_STOP_UNREAD) in D.read_stuck_state(p, D.load_dispatch_config(p))


def test_planted_control_a_readable_registry_with_no_stop_file_stops_nothing(tmp_path):
    p = make_project(tmp_path)
    assert D.machine_stop_unread() is None
    assert D.present_stop(p, D.load_dispatch_config(p)) is None


# ================================================================== F-02: a wait and the operator's word is a hold

@pytest.mark.parametrize("reason", [
    "waits on SEL-158, and on the operator's word before it runs",
    "waits on SEL-158; HOLD, do not lift until Brock rules",
    "waits on SEL-158 (and the operator's word)",
    "waits on SEL-158 to land, then the coordinator releases it",
])
def test_a_block_that_adds_anything_to_its_wait_is_a_hold(reason):
    assert RD.block_for_waits(reason, WAITED) is False


@pytest.mark.parametrize("reason", [
    "waits on SEL-158.",
    "waits on task SEL-158",
    "waits on seldon:e4087f82 and SEL-158",
    "waits on 2026-12-05_SEL-158_the_spend_look",
])
def test_planted_control_a_block_that_names_only_its_waits_is_still_lifted(reason):
    assert RD.block_for_waits(reason, WAITED) is True


# ================================================================== F-03: a rollback by hand stays until a hand or a fix

def _hand(*argv):
    from click.testing import CliRunner
    from seldon.cli import main
    r = CliRunner().invoke(main, ["release", *argv])
    assert r.exit_code == 0, r.output


def test_a_consumer_rolled_back_by_hand_is_not_moved_again_by_its_trial(tmp_path, home):  # noqa: F811
    from seldon import release as REL
    src, sha0, sha1, repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    where = ["--checkout", str(src), "--branch", "main"]
    _hand("promote", sha1, "--repository", "gated", *where)
    _hand("rollback", "--repository", "gated", *where)
    assert REL.consumer_release(home, repo).name == sha0
    assert _trial(src, repo, home, rec, _at("2026-12-09T06:00:00")) is None
    assert REL.consumer_release(home, repo).name == sha0, "the trial undid the operator's rollback"
    # His own hand on the same release ends it.
    _hand("promote", sha1, "--repository", "gated", *where)
    REL.pin_consumer(home, repo, sha0)
    assert _trial(src, repo, home, rec, _at("2026-12-09T18:00:00"))["outcome"] == "pass"


def test_a_current_rolled_back_by_hand_is_not_promoted_again_until_a_newer_commit(tmp_path, home):  # noqa: F811
    from seldon import release as REL
    from tests.test_sel114_promotion import _commit
    src, sha0, sha1, _repo, rec, _ = _two_releases(tmp_path, home, consumer_x=2)
    assert REL.current(home).name == sha1
    _hand("rollback", "--checkout", str(src), "--branch", "main")
    assert _cycle(src, home, rec)["outcome"] == "rolled_back"
    assert REL.current(home).name == sha0, "the next pass undid the operator's rollback"
    sha2 = _commit(src, {"seldon/mod.py": "X = 3\n"}, "the fix")
    assert _cycle(src, home, rec)["outcome"] == "promoted"
    assert REL.current(home).name == sha2


# ============================================================ F-04: a dead in-place holder's session is ended

def _died_leaving_its_session(tmp_path, neo4j_driver, dc, monkeypatch, stem):  # noqa: F811
    """The holder is killed alone: its session, in a process group of its own as `_run` starts it, lives on."""
    p, ids, cands = _project(tmp_path, neo4j_driver, dc, stem)
    left = {}

    def died(cmd, project_dir, log_path, child_session_id, **kw):
        proc = subprocess.Popen(["sleep", "300"], start_new_session=True)
        left["proc"] = proc
        if kw.get("on_spawn"):
            kw["on_spawn"](proc)
        name = f"left-{stem}"[:40]
        wt = Path(project_dir) / ".claude" / "worktrees" / name
        git(Path(project_dir), "worktree", "add", "-q", "-b", f"worktree-{name}", str(wt), "HEAD")
        init = {"type": "system", "subtype": "init", "cwd": str(wt.resolve()), "session_id": "stub"}
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"=== 2026-12-22T03:53:07Z | dispatch | {' '.join(cmd[:1])}\n{json.dumps(init)}\n")
        kw["on_init"](init)
        raise HolderDied(DEATH)
    with monkeypatch.context() as m:
        m.setattr(S, "_run", died)
        with pytest.raises(HolderDied):
            run_cli(p, dispatch_group, ["once"])
    _set_claim(neo4j_driver, ids[stem], D.holder_id(DEAD_PID))
    return p, ids[stem], left["proc"]


def _ended(proc, within_s: float = 10.0) -> bool:
    try:
        proc.wait(timeout=within_s)
        return True
    except subprocess.TimeoutExpired:
        return False


@pytest.mark.usefixtures("neo4j_available")
def test_the_session_a_dead_in_place_holder_left_is_ended_before_its_task_is_blocked(tmp_path, neo4j_driver, dc,  # noqa: F811
                                                                                      monkeypatch):
    p, tid, proc = _died_leaving_its_session(tmp_path, neo4j_driver, dc, monkeypatch, "r16_left")
    try:
        assert proc.poll() is None, "the plant: the session outlived its holder"
        assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
        assert _state(neo4j_driver, tid) == "blocked"
        assert _ended(proc), "the session still runs, with nothing inspecting it"
        (fin,) = _payloads(p, D.EVENT_FINISHED, tid)
        assert fin["orphaned_session_terminated"] is True, fin
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_process_that_reused_the_sessions_pid_is_never_signalled(tmp_path, neo4j_driver, dc,  # noqa: F811
                                                                                    monkeypatch):
    p, tid, proc = _died_leaving_its_session(tmp_path, neo4j_driver, dc, monkeypatch, "r16_reused")
    try:
        path = W.inplace_session_path(p, D.load_dispatch_config(p))
        body = json.loads(path.read_text(encoding="utf-8"))
        assert body["session_pgid"] == proc.pid
        path.write_text(json.dumps({**body, "started": "Mon Jan  1 00:00:00 2001"}), encoding="utf-8")
        assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
        assert _state(neo4j_driver, tid) == "blocked"
        time.sleep(0.5)
        assert proc.poll() is None, "a process that is not the session was signalled"
    finally:
        proc.kill()
        proc.wait()


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_that_ended_under_its_holder_leaves_no_record_to_signal(tmp_path, neo4j_driver, dc):  # noqa: F811
    p, ids, _ = _project(tmp_path, neo4j_driver, dc, "r16_clean")
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    assert _state(neo4j_driver, ids["r16_clean"]) == "completed"
    assert not W.inplace_session_path(p, D.load_dispatch_config(p)).exists()
