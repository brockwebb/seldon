"""SEL-167: filing 61723744 is answered: a Stop gate's unrunnable checks are announced at the finish, and a check with
a leading `!` is refused at registration.

`cc_tasks/2026-12-06_SEL-167_filing_61723744_is_answered_an_unrunnable_check_is_announced_at_the_finish_and_a_leading_bang_is_refused.md`;
ruling in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 8. An unrunnable check never blocks the Stop
gate (`stations.stop_gate`), so its verdict says `pass`; ten such gates were announced to no one. The finish now reads
the launch's last `stop_gate` and records `checks_unrunnable` and `parts_with_no_check_run` on `dispatch_finished`,
opens one `check_unrunnable` huddle per launch, and the notify message names the count. The verdict and the merge are
unchanged. A leading `!` is the pipeline's reserved word (POSIX Shell Command Language §2.9.2): it means "negate" only
to a shell, and exec runs a program named `!` (exit 127), so `stations.shell_syntax` names it as kind `bang`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import cc as CC
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import read_events


def _project(tmp_path: Path) -> Path:
    (tmp_path / "seldon.yaml").write_text("project:\n  name: t\n", encoding="utf-8")
    return tmp_path


def _row(command: str, outcome: str, exit_code, **extra) -> dict:
    return {"command": command, "outcome": outcome, "exit": exit_code, "seconds": 0.1, "tail": "", **extra}


def _gate(project: Path, child: str, parts: list, task_id: str = "t1") -> None:
    S._emit(project, None, QS.EVENT_STOP_GATE,
            {"task_id": task_id, "child_session_id": child, "parts": parts, "failed": [], "verdict": "pass",
             "round": 1})


def _finish(project: Path, child: str, task_id: str = "t1") -> dict:
    S._emit(project, None, D.EVENT_LAUNCHED, {"task_id": task_id, "child_session_id": child})
    return {"task_id": task_id, "child_session_id": child, "outcome": "merged"}


def _finished(project: Path) -> list:
    return [e["payload"] for e in read_events(project) if e["event_type"] == D.EVENT_FINISHED]


def _huddles(project: Path) -> list:
    return [e["payload"] for e in read_events(project) if e["event_type"] == QS.EVENT_HUDDLE]


BANG_ROW = _row("! grep -q x f", "unrunnable", 127, tail="[Errno 2] No such file or directory: '!'")


def test_one_unrunnable_check_is_on_the_finish_and_opens_one_huddle(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c1")
    _gate(project, "c1", [{"part": "A", "answers": ["e1"], "checks": [_row("test -f a", "pass", 0), BANG_ROW]},
                          {"part": "B", "answers": ["e2"], "checks": [_row("test -f b", "pass", 0)]}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    row = _finished(project)[-1]
    assert row["checks_unrunnable"] == [{"part": "A", "command": "! grep -q x f", "exit": 127,
                                         "reason": "[Errno 2] No such file or directory: '!'"}]
    assert row["parts_with_no_check_run"] == []
    assert row["outcome"] == "merged"                                   # the finish's own fields are kept
    huddles = _huddles(project)
    assert len(huddles) == 1, huddles
    h = huddles[0]
    assert h["opened_by"] == "check_unrunnable" and h["task_id"] == "t1" and h["child_session_id"] == "c1"
    assert "1 check(s) could not run" in h["reading"] and "! grep -q x f" in h["reading"]


def test_a_launch_in_which_no_parts_check_ran_names_the_parts(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c2")
    _gate(project, "c2", [{"part": "A", "answers": ["e1"], "checks": [BANG_ROW]},
                          {"part": "B", "answers": ["e2"],
                           "checks": [_row("pytest -q --nope", "unrunnable", 4,
                                           reason=QS.REASON_MISSING_FILE, missing=["x.py"])]},
                          # A synthetic row (the scoped gate) is not a Part.
                          ])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    row = _finished(project)[-1]
    assert [r["part"] for r in row["checks_unrunnable"]] == ["A", "B"]
    assert row["checks_unrunnable"][1]["reason"] == QS.REASON_MISSING_FILE
    assert row["parts_with_no_check_run"] == ["A", "B"]
    huddles = _huddles(project)
    assert len(huddles) == 1 and "no check of Part A, B ran" in huddles[0]["reading"], huddles


def test_a_second_finish_of_the_same_launch_opens_no_second_huddle(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c3")
    _gate(project, "c3", [{"part": "A", "answers": ["e1"], "checks": [BANG_ROW]}])
    S._emit(project, None, D.EVENT_FINISHED, {**finish, "outcome": "merge_blocked"})
    S._emit(project, None, D.EVENT_FINISHED, finish)
    assert len(_finished(project)) == 2 and all(r["checks_unrunnable"] for r in _finished(project))
    assert len(_huddles(project)) == 1


def test_a_launch_whose_checks_all_ran_carries_empty_fields_and_no_huddle(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c4")
    _gate(project, "c4", [{"part": "A", "answers": ["e1"],
                           "checks": [_row("test -f a", "pass", 0), _row("test -f b", "fail", 1)]}])
    S._emit(project, None, D.EVENT_FINISHED, finish)
    row = _finished(project)[-1]
    assert row["checks_unrunnable"] == [] and row["parts_with_no_check_run"] == []
    assert _huddles(project) == []


def test_only_the_launchs_last_gate_is_read(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c5")
    _gate(project, "c5", [{"part": "A", "answers": ["e1"], "checks": [BANG_ROW]}])
    _gate(project, "c5", [{"part": "A", "answers": ["e1"], "checks": [_row("test -f a", "pass", 0)]}])
    _gate(project, "other", [{"part": "A", "answers": ["e9"], "checks": [BANG_ROW]}], task_id="t9")
    S._emit(project, None, D.EVENT_FINISHED, finish)
    row = _finished(project)[-1]
    assert row["checks_unrunnable"] == [] and _huddles(project) == []


def test_a_finish_with_no_gate_carries_empty_fields(tmp_path):
    project = _project(tmp_path)
    S._emit(project, None, D.EVENT_FINISHED, _finish(project, "c6"))
    row = _finished(project)[-1]
    assert row["checks_unrunnable"] == [] and row["parts_with_no_check_run"] == []
    assert _huddles(project) == []


def test_the_notify_message_names_the_count(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c7")
    _gate(project, "c7", [{"part": "A", "answers": ["e1"], "checks": [BANG_ROW, BANG_ROW]}])
    out = tmp_path / "notified.txt"
    cfg = {"notify": f'printf "%s|%s" "$SELDON_NOTIFY_MESSAGE" "$SELDON_NOTIFY_CHECKS_UNRUNNABLE" > {out}',
           "notify_timeout_s": 10}
    S._notify(project, None, cfg, {**finish, "ok": True, "result_path": "r", "log_path": "l", "wall_clock_s": 1},
              "a task", outcome="merged")
    assert out.read_text(encoding="utf-8") == "merged (2 check(s) could not run)|2"


def test_a_clean_finish_notifies_as_before(tmp_path):
    project = _project(tmp_path)
    finish = _finish(project, "c8")
    _gate(project, "c8", [{"part": "A", "answers": ["e1"], "checks": [_row("test -f a", "pass", 0)]}])
    out = tmp_path / "notified.txt"
    cfg = {"notify": f'printf "%s|%s" "$SELDON_NOTIFY_MESSAGE" "$SELDON_NOTIFY_CHECKS_UNRUNNABLE" > {out}',
           "notify_timeout_s": 10}
    S._notify(project, None, cfg, {**finish, "ok": True, "result_path": "r", "log_path": "l", "wall_clock_s": 1},
              "a task", outcome="merged")
    assert out.read_text(encoding="utf-8") == "merged|0"


# ------------------------------------------------------------------------------------------- the leading bang

@pytest.mark.parametrize("command", ["! grep -q x f", "  ! test -f a", "test -f a; ! test -f b",
                                     "a && ! b", "a || ! b", "a | ! b", "( ! b )"])
def test_the_reader_names_a_leading_bang(command):
    assert {"word": "!", "kind": "bang"} in QS.shell_syntax(command), QS.shell_syntax(command)


@pytest.mark.parametrize("command", ["grep -q '!' f", "test ! -f a", 'grep -q "!" f', r"grep -q \! f",
                                     "FOO=1 ! x", 'sh -c "! grep -q x f"', "[ ! -f a ]"])
def test_the_reader_never_names_a_bang_that_is_an_argument(command):
    assert not [h for h in QS.shell_syntax(command) if h["kind"] == "bang"], QS.shell_syntax(command)


BANG_TASK = """# TST-167: a task

**Parts:** A 1.

## Part A: the work

Acceptance:
- `check: test -f one.txt`
- `check: ! grep -q forbidden f.py`
"""

BASELINE = {"qc": {"parts_baseline": "baseline.txt"}}


@pytest.mark.parametrize("config", [{}, {"qc": {}}, BASELINE], ids=["no_qc", "qc_without_baseline", "baseline"])
def test_registration_refuses_a_bang_check_in_every_project(tmp_path, monkeypatch, config):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(BANG_TASK, encoding="utf-8")
    monkeypatch.setattr(QS, "parts_baseline", lambda *_a, **_k: set())
    refusal = CC.registration_static_refusal(task, tmp_path, config)
    assert refusal and refusal.startswith(QS.CHECK_NEEDS_SHELL + ":"), refusal
    assert "`! grep -q forbidden f.py`" in refusal and "`!` (bang)" in refusal
    assert 'sh -c "! ..."' in refusal and "inverted test" in refusal
    assert "test -f one.txt`:" not in refusal
