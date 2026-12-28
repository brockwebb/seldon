"""REVIEW-025: the tests that show the queued findings, each red on the reviewed code. A follow-up moves its own into tests/.

    python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest <this file> -q -p no:cacheprovider

No shell command below is run. Each is text handed to the tool gate, which reads it and answers.
"""
from __future__ import annotations

import subprocess

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import events as EV
from seldon.core import gate_plan as GP
from seldon.core import interruption as INT
from seldon.core import worktree as WT
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import git, make_project
from tests.test_a_redriven_merge_block_goes_on_from_its_kept_branch import _ev, _kept, _route
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401


# ---------------------------------------------------------------- F-03: a failed git read is not "main lost the base"

def test_f03_a_git_read_that_failed_does_not_spend_the_tasks_one_regate(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    (p / "kept").mkdir()
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted", {
        "task_id": "t", "outcome": "merge_blocked", "mode": "worktree", "worktree": "kept", "branch": "worktree-kept",
        "merge": {"reason": "regate_red", "base": head, "red_class": {"class": "main"}}}))
    real = WT.git

    def failing(cwd, *args):
        if args[:2] == ("merge-base", "--is-ancestor"):
            return subprocess.CompletedProcess(args, 128, "", "fatal: the object store could not be read")
        return real(cwd, *args)
    monkeypatch.setattr(WT, "git", failing)
    monkeypatch.setattr(S, "_state_of", lambda *a: "blocked")
    try:
        W.regate_main_red(p, {}, None, "db", None, None, {"branch": "main"}, run_record=True)
    except Exception:                                       # noqa: BLE001  `_main_red_regate` reports it; the next pass asks again
        pass
    assert [e["payload"]["refused"] for e in read_events(p) if e["event_type"] == GP.EVENT_MAIN_RED_REGATED] == []


# ---------------------------------------------------------------- F-04: an unreadable commit is not "no cut-over"

def test_f04_a_cut_over_commit_git_cannot_show_is_not_read_as_no_cut_over():
    def git_(*args):
        if args[0] == "log":
            return 0, f"{'a' * 40} {EV.CUT_OVER_SUBJECT}\n", ""
        return 128, "", "fatal: unable to read tree"
    with pytest.raises(EV.EventStoreConfigError):
        EV.cut_over_commit(git_)


# ---------------------------------------------------------------- F-05: the redrive and the relaunch read one finish

@pytest.mark.parametrize("outcome", ["launch_failed", "usage_limit"])
def test_f05_a_person_can_name_the_route_after_a_launch_that_did_no_work(tmp_path, outcome):
    p, events = _kept(tmp_path, cls="branch")
    events += [_ev("dispatch_redrive", 3, route="session"), _ev("dispatch_launched", 4, child_session_id="c4"),
               _ev("dispatch_finished", 5, child_session_id="c4", outcome=outcome, ok=False)]
    assert INT.resume_plan(p, events, "t")["name"] == "kept", "the relaunch goes on from the merge block"
    got = _route(p, events, ask="fresh")
    assert got is not None and got["route"] == "fresh"


# ---------------------------------------------------------------- F-06: bash takes its long options with one dash too

@pytest.mark.parametrize("command", [
    "bash -rcfile /dev/null -c 'pkill claude'",
    "bash -rcfile /dev/null <<< 'pkill -f pytest'",
    "bash -init-file /dev/null <<< 'pkill -f pytest'",
    "echo 'pkill -f pytest' | sh -init-file /dev/null",
    # The control, refused already: `bash -norc -c "pkill -f pytest"`.
])
def test_f06_a_long_option_with_one_dash_is_read_as_the_shell_reads_it(session, command):  # noqa: F811
    assert _why(session, command)


# ---------------------------------------------------------------- F-07: the alarm's own name is a key of its setting

@pytest.mark.parametrize("reason", ["no_header:Spend", "model_not_in_lock"])
def test_f07_a_criterion_the_stuck_alarm_names_can_be_given_its_own_threshold(tmp_path, reason):
    row = {"task_id": "t", "candidate": False, "not_a_candidate_reason": reason}
    criterion = S._stuck_refusals([row])["t"]["criterion"]
    p = make_project(tmp_path, dispatch_extra={"stuck_after_passes_by_criterion": {criterion: 2}})
    assert D.load_dispatch_config(p)["stuck_after_passes_by_criterion"][criterion] == 2
