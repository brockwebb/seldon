"""REVIEW-020 F-01 to F-03: a stop that could not be recorded still stops, and main's pass record is not lost.

`cc_tasks/2026-12-25_REVIEW-020_review_2342_changed_lines_of_seldon_code_merged_since_5e118bed.md`.

- F-01: the tool gate wrote `andon_halted` before it printed the refusal. A write that failed made the hook exit 1, and
  the CLI lets a call through on any code but 0 or 2, so a withdrawn task's session went on.
- F-02: a pass that could not commit the line main's run left for it deleted the only copy.
- F-03: that line was written to disk only when the recording after the gate ended, so a child killed during the
  recording lost it, though its `gate_run` says a pass will commit it (AD-034-R72: only the recording is lost).
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_stations as DS
from seldon.core import controls as CT
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import StoreLockTimeout
from tests import stations_scaffold as F
from tests import test_sel266_a_gate_record_project_runs_the_scoped_gate_at_merge as S266
from tests.dispatch_scaffold import git
from tests.test_mains_whole_run_does_not_hold_the_queue import kinds, ledgered, left, main_module, small  # noqa: F401
from tests.test_sel034_terminal_task_stops_session import _gate, _state


# ================================================================================ F-01: the tool gate

def _refused(res) -> dict:
    assert res.exit_code == 0, f"the CLI admits the call: exit {res.exit_code}, {res.exception!r}"
    (line,) = [x for x in res.stdout.splitlines() if x.startswith("{")]
    out = json.loads(line)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    return out


@pytest.fixture
def session(tmp_path):
    p = F.make_project(tmp_path)
    F.launch(p, at=F.ago(300))
    return p


def _unwritable(monkeypatch):
    def locked(*_a, **_k):
        raise StoreLockTimeout("planted: the store's lock was not granted")
    monkeypatch.setattr(DS, "_emit", locked)


def test_a_withdrawn_tasks_call_is_refused_when_the_halt_cannot_be_recorded(session, monkeypatch):
    _state(session, "withdrawn")
    _unwritable(monkeypatch)
    out = _refused(_gate(session, monkeypatch))
    assert out["continue"] is False and "withdrawn" in out["stopReason"]
    assert "could not be written (StoreLockTimeout" in out["stopReason"]


def test_an_operators_hard_stop_is_delivered_when_the_halt_cannot_be_recorded(session, monkeypatch):
    F.record(session, QS.EVENT_SESSION_STOP, {"station": "operator", "kind": "hard", "by": "operator",
                                              "reason": "deletes the ledger"})
    _unwritable(monkeypatch)
    reason = _refused(_gate(session, monkeypatch))["hookSpecificOutput"]["permissionDecisionReason"]
    assert "deletes the ledger" in reason and "could not be written (StoreLockTimeout" in reason


@pytest.mark.parametrize("where, name", [(DS, "_tool_gate_read"), (CT, "own_task_refusal"), (QS, "pending_hard_stop")])
def test_a_store_or_a_check_that_raises_refuses_the_call(session, monkeypatch, where, name):
    fine = _gate(session, monkeypatch)
    assert (fine.exit_code, fine.stdout) == (0, ""), "the same call goes through while the check works"

    def broken(*_a, **_k):
        raise OSError("planted fault")
    monkeypatch.setattr(where, name, broken)
    reason = _refused(_gate(session, monkeypatch))["hookSpecificOutput"]["permissionDecisionReason"]
    assert "GUARD" in reason and "planted fault" in reason


# ================================================================================ F-02: what a pass takes in

def _commits(repo) -> list:
    return [json.loads(x)["payload"]["commit"] for x in git(repo, "show", f"main:{S266.LEDGER}").stdout.splitlines()]


def _once(monkeypatch, where, name, fail):
    """`where.name` fails on its first call and works after it."""
    real, calls = getattr(where, name), []

    def step(*a, **k):
        calls.append(a)
        return fail() if len(calls) == 1 else real(*a, **k)
    monkeypatch.setattr(where, name, step)


def _full_disk():
    raise OSError("planted: no space left on device")


@pytest.mark.parametrize("name, fail", [
    ("commit_paths", lambda: {"committed": False, "reason": "git_commit_failed", "stderr": "index.lock"}),
    ("commit_paths", _full_disk)], ids=["refused", "raised"])
def test_a_ledger_line_a_pass_could_not_commit_is_committed_by_the_next(ledgered, tmp_path, monkeypatch, name, fail):  # noqa: F811
    repo, cfg, sha = ledgered
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    M, key = main_module(), D.standing_key("main_run_not_taken_in")
    _once(monkeypatch, D, name, fail)
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old"] and left(repo, cfg)["ledger"], "the only copy is kept"
    assert git(repo, "status", "--porcelain").stdout == "", "and the primary is clean"
    assert D.read_stuck_state(repo, cfg)[key]["passes"] == 1, "counted, so one that lasts rings"
    monkeypatch.setattr(M, "_spawn", lambda *a: pytest.fail("a second run would write over it"))
    assert not M.maybe_start(repo, cfg, idle=True)
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old", sha] and not M.pending_path(repo, cfg).exists()
    assert kinds(repo, GATE.EVENT_LEDGER_RECORDED)[-1]["committed"]
    assert key not in D.read_stuck_state(repo, cfg)


def test_a_line_committed_by_a_pass_that_then_died_is_not_committed_again(ledgered):  # noqa: F811
    repo, cfg, sha = ledgered
    M = main_module()
    path = M.pending_path(repo, cfg)
    kept = path.read_text(encoding="utf-8")
    M.take_in(repo, cfg, None)
    head = git(repo, "rev-parse", "main").stdout.strip()
    path.write_text(kept, encoding="utf-8")                 # the pass died before it removed the file
    M.take_in(repo, cfg, None)
    assert _commits(repo) == ["old", sha] and git(repo, "rev-parse", "main").stdout.strip() == head
    last = kinds(repo, GATE.EVENT_LEDGER_RECORDED)[-1]
    assert last["committed"] and last["ledger_commit"] == head and not path.exists()


def test_a_file_that_cannot_be_read_is_recorded_and_does_not_stop_the_next_run(tmp_path):
    repo, cfg = small(tmp_path)
    M = main_module()
    path = M.pending_path(repo, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{half", encoding="utf-8")
    M.take_in(repo, cfg, None)
    (err,) = kinds(repo, GATE.EVENT_SCHEDULED_ERROR)
    assert err["why"] == "take_in" and not path.exists()


# ================================================================================ F-03: a child killed while it records

def test_a_child_killed_while_it_records_the_table_leaves_the_ledgers_line(tmp_path, monkeypatch):
    monkeypatch.setenv("SEL266_RAN", str(tmp_path / "ran.log"))
    monkeypatch.delenv("SEL266_FAIL", raising=False)
    repo, M = S266.make_repo(tmp_path), main_module()
    cfg = {**small(tmp_path, "x")[1], **S266.cfg(repo, tmp_path), "lease_file": ".seldon/dispatch.lock"}
    sha, path, on_disk = git(repo, "rev-parse", "main").stdout.strip(), M.pending_path(repo, cfg), []

    def recording(*_a, **_k):
        on_disk.append(path.read_text(encoding="utf-8") if path.is_file() else None)
    monkeypatch.setattr(GATE, "record_reach", recording)
    M.run_child(repo, lambda: cfg, idle=True)
    assert on_disk[0], "a kill here loses the line: nothing is on disk yet"
    path.write_text(on_disk[0], encoding="utf-8")           # what a SIGKILL during the recording leaves
    M.take_in(repo, cfg, None)
    assert _commits(repo)[-1] == sha
