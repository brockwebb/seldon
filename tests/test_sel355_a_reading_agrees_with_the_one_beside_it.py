"""SEL-355 (REVIEW-025 F-03, F-05, F-07): three readings agree with the one beside them.

- `git merge-base --is-ancestor` answers no with exit 1; any other exit is no answer, and it spends no re-gate.
- A redrive reads the finish the relaunch goes on from, past a launch that did no work.
- `dispatch.stuck_after_passes_by_criterion` takes every name the stuck alarm prints.
"""
from __future__ import annotations

import ast
import inspect
import subprocess
import textwrap

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import interruption as INT
from seldon.core import redrive as RD
from seldon.core import worktree as WT
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import git, make_project, task_states, write_stub
from tests.test_a_redriven_merge_block_goes_on_from_its_kept_branch import (  # noqa: F401  (fixtures)
    _addendum, _ev, _flake, _gates, _kept, _no_api_key, _of, _once, _redrive, _route, blocked, dc,
)
from tests.test_usage_limit_stop_is_redriven_at_its_reset import AT_RESET, BEFORE_RESET, REFUSED_SPEC, _clock

GONE = "1" * 40


# ======================================================================= F-03: a failed git read is not "main lost the base"

def _block(p, task: str, base: str) -> None:
    """A kept tree, and the record of a merge blocked on a red that was main's."""
    (p / f"kept-{task}").mkdir()
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted", {
        "task_id": task, "outcome": "merge_blocked", "mode": "worktree", "worktree": f"kept-{task}",
        "branch": f"worktree-kept-{task}",
        "merge": {"reason": "regate_red", "base": base, "red_class": {"class": "main"}}}))


def _green(p, commit: str) -> None:
    append_event(p, make_event(GP.EVENT_GATE_RUN, "t", "accepted", {
        "task_id": None, "call_site": "scheduled", "tier": "full", "outcome": "pass", "failed_files": [],
        "commit": commit, "seconds": 1.0}))


def _regated(p) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_MAIN_RED_REGATED]


@pytest.fixture
def regate(tmp_path, monkeypatch):
    """`(project, pass)`: a project, and a pass's re-gate step that stops short of the merge itself."""
    p = make_project(tmp_path)
    monkeypatch.setattr(S, "_state_of", lambda *a: "blocked")
    monkeypatch.setattr(W, "_reopen", lambda *a, **k: False)
    return p, lambda: W.regate_main_red(p, {}, None, "db", None, None, {"branch": "main"}, run_record=True)


def _git_fails(monkeypatch, when) -> None:
    real = WT.git

    def git_(cwd, *args):
        if when(args):
            return subprocess.CompletedProcess(args, 128, "", "fatal: the object store could not be read")
        return real(cwd, *args)
    monkeypatch.setattr(WT, "git", git_)


@pytest.mark.parametrize("reads_fail", [("merge-base",), ("merge-base", "rev-list")], ids=["one_read", "every_read"])
def test_a_git_read_that_failed_does_not_spend_the_tasks_one_regate(regate, monkeypatch, reads_fail):
    p, once = regate
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    _block(p, "t", head)
    _green(p, head)
    with monkeypatch.context() as m:
        _git_fails(m, lambda args: args[0] in reads_fail)
        once()
    assert [r["refused"] for r in _regated(p) if r.get("refused")] == []
    once()
    (record,) = _regated(p)
    assert record["green"] and not record.get("refused"), "it comes once git answers"


def test_one_tasks_unread_commit_does_not_keep_the_pass_from_the_next_task(regate, monkeypatch, capsys):
    p, once = regate
    base = git(p, "rev-parse", "HEAD").stdout.strip()
    git(p, "commit", "-q", "--allow-empty", "-m", "main moves")
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    _block(p, "unread", base)
    _block(p, "read", head)
    _green(p, head)
    _git_fails(monkeypatch, lambda args: args[0] == "rev-list" or (args[0] == "merge-base" and args[2] == base))
    once()
    assert [r["task_id"] for r in _regated(p)] == ["read"]
    said = capsys.readouterr().err
    assert "unread" in said and "could not be read" in said, said


def test_a_base_that_is_gone_from_the_repository_is_refused_once_since_main_cannot_hold_it(regate):
    p, once = regate
    _block(p, "t", GONE)
    once()
    (record,) = _regated(p)
    assert record["refused"] == GP.REFUSED_BASE_NOT_ON_MAIN and GONE[:12] in record["why"]
    once()
    assert len(_regated(p)) == 1


def test_a_green_gate_of_a_commit_that_is_gone_says_nothing_and_stops_nothing(regate, capsys):
    """A round gates the rebased tip; when it does not land, git drops the commit in time and its record stays."""
    p, once = regate
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    _block(p, "t", head)
    _green(p, GONE)
    once()
    assert _regated(p) == [] and "could not be read" not in capsys.readouterr().err
    _green(p, head)
    once()
    assert _regated(p)[0]["green"], "a later green main is still read"


# ==================================================================== F-05: the redrive and the relaunch read one finish

def _no_work(outcome: str, minute: int = 3, **redrive) -> list:
    return [_ev("dispatch_redrive", minute, **{"route": "session", **redrive}),
            _ev("dispatch_launched", minute + 1, child_session_id="c4"),
            _ev("dispatch_finished", minute + 2, child_session_id="c4", outcome=outcome, ok=False)]


@pytest.mark.parametrize("ask", ["fresh", "merge"])
@pytest.mark.parametrize("outcome", ["launch_failed", "usage_limit"])
def test_a_person_can_name_the_route_after_a_launch_that_did_no_work(tmp_path, outcome, ask):
    p, events = _kept(tmp_path, cls="branch")
    events += _no_work(outcome)
    assert INT.resume_plan(p, events, "t")["name"] == "kept", "the relaunch goes on from the merge block"
    got = _route(p, events, ask=ask)
    assert got is not None and got["route"] == ask and got["answers"] == "e2"


def test_with_no_route_named_the_redrive_says_what_the_relaunch_does(tmp_path):
    p, events = _kept(tmp_path, cls="branch")
    assert _route(p, events + _no_work("launch_failed"))["route"] == "session"
    asked = events + _no_work("launch_failed", route="fresh", asked=True)
    assert INT.resume_plan(p, asked, "t") is None
    assert _route(p, asked)["route"] == "fresh", "the fresh start a person asked for has not been made yet"


@pytest.mark.parametrize("asked", [{}, {"route": "fresh", "asked": True}], ids=["to_a_session", "to_a_fresh_start"])
def test_the_automatic_redrive_of_a_refused_launch_never_becomes_a_merge(tmp_path, asked):
    """A new gate can answer the block by now, but what was asked for, and refused by the limit, was a launch."""
    p, events = _kept(tmp_path, cls="unshared")
    events += _no_work("usage_limit", **asked)
    want = asked.get("route", "session")
    assert _route(p, events, automatic=True)["route"] == want
    assert (INT.resume_plan(p, events, "t") is None) is (want == "fresh")


def test_a_fresh_start_the_limit_refused_is_a_fresh_start_at_the_reset(blocked, neo4j_driver, monkeypatch):  # noqa: F811
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p, "--fresh")
    _clock(monkeypatch, BEFORE_RESET)
    write_stub(p, {"a": {**REFUSED_SPEC, "worktree_name": "a2"}})
    _once(p)
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "usage_limit"
    gates = len(_gates(p))
    _clock(monkeypatch, AT_RESET)
    write_stub(p, {"a": {"result": False, "exit": 1, "worktree_name": "a3"}})
    _once(p)
    redriven = _of(p, RD.EVENT_REDRIVE)[-1]
    assert redriven["automatic"] and redriven["stop_reason"] == "usage_limit" and redriven["route"] == "fresh"
    assert len(_of(p, D.EVENT_LAUNCHED)) == 3 and "resume" not in _of(p, D.EVENT_LAUNCHED)[-1]
    assert len(_gates(p)) == gates and task_states(neo4j_driver)["a"] != "completed", "nothing was merged"


# ===================================================================== F-07: the alarm's own name is a key of its setting

@pytest.mark.parametrize("reason", ["no_header:Spend", "model_not_in_lock"])
def test_a_criterion_the_stuck_alarm_names_can_be_given_its_own_threshold(tmp_path, reason):
    row = {"task_id": "t", "candidate": False, "not_a_candidate_reason": reason}
    criterion = S._stuck_refusals([row])["t"]["criterion"]
    p = make_project(tmp_path, dispatch_extra={"stuck_after_passes_by_criterion": {criterion: 2}})
    assert D.load_dispatch_config(p)["stuck_after_passes_by_criterion"][criterion] == 2


def _codes_written(*functions) -> set:
    """Every code the functions put under a `code` key, read from their source: the part before the colon."""
    from seldon.core import stations
    names = {**vars(D), "S": stations}
    out = set()
    for f in functions:
        for node in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(f)))):
            if not isinstance(node, ast.Dict):
                continue
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == "code":
                    if isinstance(value, ast.JoinedStr):        # f"{NO_HEADER}:{...}": what is before the colon
                        value = value.values[0]
                        value = value.value if isinstance(value, ast.FormattedValue) else value
                    out.add(str(eval(compile(ast.Expression(value), "code", "eval"), names)).partition(":")[0])  # noqa: S307
    return out


def test_every_code_a_static_check_can_return_is_a_key_the_setting_takes(tmp_path):
    codes = _codes_written(D.static_checks, D.repeated_headers)
    assert {"no_header", "header_repeated", "model_not_in_lock", "check_needs_shell"} <= codes, "the reading reads"
    p = make_project(tmp_path, dispatch_extra={"stuck_after_passes_by_criterion": {c: 2 for c in sorted(codes)}})
    assert set(D.load_dispatch_config(p)["stuck_after_passes_by_criterion"]) >= codes


def test_a_name_no_check_writes_is_still_refused(tmp_path):
    p = make_project(tmp_path, dispatch_extra={"stuck_after_passes_by_criterion": {"no_heder": 2}})
    with pytest.raises(D.DispatchConfigError, match="no_heder"):
        D.load_dispatch_config(p)
