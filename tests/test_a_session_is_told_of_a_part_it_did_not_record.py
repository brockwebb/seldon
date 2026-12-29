"""SEL-298 (AD-037-R38, filing ad943b1d): a session that ends with a RESULT and an unrecorded Part is told once.

squiddy SQ-257 finished both its Parts, wrote its RESULT and ended without `seldon dispatch part-complete`. The Stop
gate read only the Parts a session had recorded, so it had nothing to run and passed; the merge then found the records
missing and blocked the task `parts_not_in_merge`, when the session that could have written them was gone.

The Stop hook is driven as the CLI drives it (the launch settings' command line, the hook's JSON on stdin,
`SELDON_SESSION_ID` in the environment), and `part-complete` is the real command. No model call, no Neo4j.
"""
from __future__ import annotations

import json
import shlex
import subprocess
import sys

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import SELDON_REPO, git, make_project

CHILD = "11111111-2222-3333-4444-555555555555"
EARLIER = "99999999-2222-3333-4444-555555555555"
TASK_ID = "task-0001-t"
TWO_PARTS = """# T

**Date:** 2026-12-25
**Spend:** est. 1000 tokens. **Network:** none.
**Parts:** A 0.5, B 0.5.

## Part A: the first

Acceptance:
- `check: test -f done_a.txt`

## Part B: the second

Acceptance:
- `check: test -f done_b.txt`
"""
NO_HEADER = TWO_PARTS.replace("**Parts:** A 0.5, B 0.5.\n", "")


#: Port 1 never listens. The hook runs here with no password, and each wrong one it would offer counts toward Neo4j's
#: lockout, which refuses every process on the machine for 5 s (as `tests/test_init.py` records).
NO_NEO4J = "bolt://127.0.0.1:1"


def _launch(p, child=CHILD):
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": TASK_ID, "source_file": "cc_tasks/t.md", "child_session_id": child,
                                "log_path": "logs/dispatch/t.log", "permission_mode": "auto"}))


def _project(tmp_path, text=TWO_PARTS, result=True, launch=True):
    with pytest.MonkeyPatch.context() as env:
        env.setenv("NEO4J_URI", NO_NEO4J)
        p = make_project(tmp_path)
    (p / "cc_tasks" / "t.md").write_text(text, encoding="utf-8")
    (p / "logs" / "dispatch").mkdir(parents=True)
    (p / "logs" / "dispatch" / "t.log").write_text("", encoding="utf-8")
    for name in ("done_a.txt", "done_b.txt"):
        (p / name).write_text("x", encoding="utf-8")
    if result:
        (p / S.finish_result_rel("t")).write_text("# RESULT\n", encoding="utf-8")
    if launch:
        _launch(p)
    return p


def _env(p):
    return {"PATH": "/usr/bin:/bin", "SELDON_SESSION_ID": CHILD, "PYTHONPATH": str(SELDON_REPO), "HOME": str(p)}


def _stop(p):
    """Run the Stop hook as the CLI runs it: the decision it prints, or None when the session may end."""
    cmd = S._session_settings(p, D.load_dispatch_config(p))["hooks"]["Stop"][0]["hooks"][0]["command"]
    r = subprocess.run(shlex.split(cmd), capture_output=True, text=True, env=_env(p), cwd=p, input=json.dumps(
        {"hook_event_name": "Stop", "cwd": str(p), "stop_hook_active": False, "session_id": "x"}))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def _record_part(p, part):
    r = subprocess.run([sys.executable, "-m", "seldon", "dispatch", "part-complete", "--part", part],
                       capture_output=True, text=True, env=_env(p), cwd=p)
    assert r.returncode == 0, r.stdout + r.stderr


def _gates(p):
    return [e["payload"] for e in read_events(p) if e["event_type"] == Q.EVENT_STOP_GATE]


def _command(part):
    return f"`seldon dispatch part-complete --part {part}`"


def test_a_result_and_no_part_recorded_is_refused_once_naming_each_part_and_its_command(tmp_path):
    p = _project(tmp_path)
    decision = _stop(p)
    assert decision is not None and decision["decision"] == "block", decision
    assert _command("A") in decision["reason"] and _command("B") in decision["reason"], decision
    assert "RESULT" in decision["reason"], "the message says how a session that stopped early ends"
    assert _gates(p)[-1]["parts_unrecorded"] == {"missing": ["A", "B"], "asked": True}


def test_only_the_part_not_recorded_is_named(tmp_path):
    p = _project(tmp_path)
    _record_part(p, "A")
    decision = _stop(p)
    assert decision is not None and _command("B") in decision["reason"], decision
    assert _command("A") not in decision["reason"], decision


def test_a_session_that_records_its_parts_has_their_checks_run_and_ends(tmp_path):
    p = _project(tmp_path)
    assert _stop(p) is not None
    _record_part(p, "A")
    _record_part(p, "B")
    assert _stop(p) is None
    gate = _gates(p)[-1]
    assert [c["command"] for part in gate["parts"] for c in part["checks"]] == ["test -f done_a.txt",
                                                                               "test -f done_b.txt"]
    assert gate["verdict"] == "pass" and gate["parts_unrecorded"] == {"missing": [], "asked": False}


def test_a_session_that_stops_again_without_recording_ends_and_the_record_names_what_was_left(tmp_path):
    """The second Stop passes: a session told to stop after Part A ends, and its branch merges as it does today."""
    p = _project(tmp_path)
    _record_part(p, "A")
    assert _stop(p) is not None
    assert _stop(p) is None
    gate = _gates(p)[-1]
    assert gate["verdict"] == "pass" and gate["parts_unrecorded"] == {"missing": ["B"], "asked": False}
    assert S._gate_reading(p, TASK_ID, CHILD)["passed"] is True


def test_the_ask_alone_does_not_keep_the_branch_off_main(tmp_path):
    """The ask is not a failed check: a session that ends on it reads to the finish as it did before, and the finish's
    own Parts rule (SEL-111) judges what is missing."""
    p = _project(tmp_path)
    assert _stop(p) is not None
    assert S._gate_reading(p, TASK_ID, CHILD)["passed"] is True


def test_a_failing_check_and_an_unrecorded_part_are_told_together_and_no_progress_still_ends(tmp_path):
    p = _project(tmp_path)
    (p / "done_a.txt").unlink()
    _record_part(p, "A")
    first = _stop(p)
    assert "test -f done_a.txt" in first["reason"] and _command("B") in first["reason"], first
    assert _gates(p)[-1]["verdict"] == "block"
    assert _stop(p) is None
    assert _gates(p)[-1]["verdict"] == "no_progress"


@pytest.mark.parametrize("case", ["no_result", "andon", "no_header"])
def test_what_is_not_asked_ends_on_its_first_stop_as_before(tmp_path, case):
    p = _project(tmp_path, text=NO_HEADER if case == "no_header" else TWO_PARTS, result=case != "no_result")
    if case == "andon":
        append_event(p, make_event(Q.EVENT_SESSION_STOP, "cc", "accepted",
                                   {"task_id": TASK_ID, "kind": "andon", "reason": "stop the line", "by": "session"}))
    assert _stop(p) is None
    gate = _gates(p)[-1]
    assert gate["verdict"] == "pass" and "parts_unrecorded" not in gate


def test_an_andon_of_an_earlier_launch_does_not_silence_the_ask(tmp_path):
    p = _project(tmp_path, launch=False)
    _launch(p, EARLIER)
    append_event(p, make_event(Q.EVENT_SESSION_STOP, "cc", "accepted",
                               {"task_id": TASK_ID, "kind": "andon", "reason": "stop the line", "by": "session"}))
    _launch(p)
    assert _stop(p) is not None


@pytest.mark.parametrize("landed", [True, False], ids=["on_main", "kept"])
def test_a_part_an_earlier_launch_recorded_is_owed_only_when_its_branch_is_not_on_main(tmp_path, landed):
    """The finish's own reading (`parts_reading`, SEL-111 and SEL-233), so the gate asks for exactly what would block."""
    p = _project(tmp_path, launch=False)
    git(p, "checkout", "-q", "-b", "worktree-earlier")
    if not landed:
        (p / "work.txt").write_text("not on main\n", encoding="utf-8")
        git(p, "add", "work.txt")
        git(p, "commit", "-q", "-m", "work")
    git(p, "checkout", "-q", "main")
    _launch(p, EARLIER)
    append_event(p, make_event(Q.EVENT_PART_COMPLETE, "cc", "accepted",
                               {"task_id": TASK_ID, "part": "A", "branch": "worktree-earlier"}))
    _launch(p)
    reason = _stop(p)["reason"]
    assert _command("B") in reason
    assert (_command("A") in reason) is (not landed), reason
    finish = {"task_id": TASK_ID, "source_file": "cc_tasks/t.md", "child_session_id": CHILD}
    assert W.parts_reading(p, D.load_dispatch_config(p), finish)["missing"] == _gates(p)[-1]["parts_unrecorded"][
        "missing"]


@pytest.mark.parametrize("how", ["cherry-pick", "merge"])
def test_a_part_whose_kept_branch_this_session_carries_is_not_asked_for(tmp_path, how):
    """SEL-204 and SEL-205's shape: a resumed session brings the cut-off launch's commits in and does not record that
    launch's Part again. Main does not hold them yet at the Stop; after the merge the finish counts the Part (SEL-233),
    so the gate reads the session's own HEAD beside main."""
    p = _project(tmp_path, launch=False)
    git(p, "checkout", "-q", "-b", "worktree-earlier")
    (p / "work.txt").write_text("part A\n", encoding="utf-8")
    git(p, "add", "work.txt")
    git(p, "commit", "-q", "-m", "work")
    git(p, "checkout", "-q", "main")
    _launch(p, EARLIER)
    append_event(p, make_event(Q.EVENT_PART_COMPLETE, "cc", "accepted",
                               {"task_id": TASK_ID, "part": "A", "branch": "worktree-earlier"}))
    _launch(p)
    git(p, "checkout", "-q", "-b", "worktree-now")
    if how == "cherry-pick":
        (p / "own.txt").write_text("this session's\n", encoding="utf-8")      # so the pick is another commit
        git(p, "add", "own.txt")
        git(p, "commit", "-q", "-m", "own")
        git(p, "cherry-pick", "worktree-earlier")
    else:
        git(p, "merge", "-q", "--ff-only", "worktree-earlier")
    reason = _stop(p)["reason"]
    assert _command("B") in reason and _command("A") not in reason, reason


def test_the_launch_line_names_the_option_and_the_rule(tmp_path):
    line = W.worktree_prompt("cc_tasks/t.md", tmp_path)
    assert "for each Part you finish" in line.replace("For each", "for each")
    assert "`seldon dispatch part-complete --part <name>`" in line
    assert "Run `seldon dispatch part-complete` from" not in line
