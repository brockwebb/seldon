"""SEL-135: a landed merge's worktree is swept, and a failure after the session does not lose its finish.

`cc_tasks/2026-12-04_SEL-135_a_landed_merges_worktree_is_swept_and_a_failure_after_the_session_does_not_lose_its_finish.md`,
from REVIEW-012 F-01, F-02 and F-03. Governing: AD-034-R54 (SEL-112), AD-034-R41 as amended by ADDENDUM 25 (SEL-111),
AD-036-R17 as amended by AD-036 ADDENDUM 24, REVIEW-003 F-05.

F-01: "this finish landed on main" was defined four times (`stations.LANDED_OUTCOMES`, `optimistic.LANDED_OUTCOMES`,
`completion_gate.MERGED_FINISH_OUTCOMES` and the sweep's literal `"merged"`), and SEL-111's `parts_not_in_merge`
reached only the first. A merge whose completion waits writes no `worktree_kept`, so neither sweep reached its tree.
Prior art: single source of truth; git-worktree(1), `remove` loses no commit while a ref holds the tree's HEAD.

F-02: `_run` read the session's egress after its `EXIT=` line with only the log open guarded, so a store-lock timeout
raised out of `_run` and the worktree supervisor lost the session's finish. F-03: a non-`ReturnError` from the filing
closing at the merge reached the outer catch-all and blocked a merged task whose return is filed. Prior art:
CLAUDE.md section 4 and section 15.7, failures are rows, not crashes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import completion_gate as CG
from seldon.core import controls as C
from seldon.core import dispatch as D
from seldon.core import edge_writes as EW
from seldon.core import events as EV
from seldon.core import optimistic as OP
from seldon.core import returns as RT
from seldon.core import stations as QS
from seldon.core.events import append_event, make_event, read_events
from tests import stations_scaffold as F
from tests.dispatch_scaffold import git, make_project

PARTS_NOT_IN_MERGE = W.PARTS_NOT_IN_MERGE
WAITING_LANDINGS = [PARTS_NOT_IN_MERGE, RT.RETURN_UNFILED]


# ============================================================================ F-01: one landed predicate

def _wt(p: Path, name: str, *, commit: bool = True) -> tuple:
    rel, branch = f".claude/worktrees/{name}", f"worktree-{name}"
    git(p, "worktree", "add", "-q", rel, "-b", branch, "main")
    if commit:
        wt = p / rel
        (wt / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
        git(wt, "add", f"{name}.txt")
        git(wt, "commit", "-q", "-m", f"work {name}", "--", f"{name}.txt")
    return rel, branch


def _tip(p: Path, branch: str) -> str | None:
    r = git(p, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def _finished(p: Path, task_id: str, outcome: str, rel: str, branch: str, **extra) -> None:
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted",
                               {"task_id": task_id, "outcome": outcome, "ok": outcome == "merged",
                                "worktree": rel, "branch": branch, **extra}))


def _removed(p: Path) -> dict:
    return {e["payload"]["worktree"]: e["payload"] for e in read_events(p)
            if e["event_type"] == D.EVENT_WORKTREE_REMOVED}


def test_landed_on_main_is_defined_once_and_every_reader_takes_it():
    assert set(QS.LANDED_OUTCOMES) == {"merged", RT.RETURN_UNFILED, PARTS_NOT_IN_MERGE}
    assert OP.LANDED_OUTCOMES is QS.LANDED_OUTCOMES
    # What lands is not what completes (AD-034 ADDENDUM 25): the completion set is a named subset of the landed one.
    assert set(CG.MERGED_FINISH_OUTCOMES) < set(QS.LANDED_OUTCOMES)
    assert PARTS_NOT_IN_MERGE not in CG.MERGED_FINISH_OUTCOMES
    assert QS.finish_landed({"outcome": PARTS_NOT_IN_MERGE}) and not QS.finish_landed({"outcome": "merge_blocked"})
    assert not QS.finish_landed(None)


@pytest.mark.parametrize("outcome", WAITING_LANDINGS)
def test_a_merge_whose_completion_waits_loses_its_tree_and_keeps_its_branch(tmp_path, outcome):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "waits")
    git(p, "merge", "-q", "--ff-only", branch)
    tip = _tip(p, branch)
    _finished(p, "t-waits", outcome, rel, branch, merge={"commit": tip})

    swept = W.sweep(p)
    assert [r["worktree"] for r in swept] == [rel]
    assert not (p / rel).exists()
    assert _tip(p, branch) == tip, "the merged sweep never deletes a branch"
    assert _removed(p)[rel]["branch_kept"] is True and _removed(p)[rel]["branch_in_main"] is True


def test_a_kept_tree_whose_branch_later_landed_is_left_to_the_merged_sweep(tmp_path, monkeypatch):
    """The stale-kept sweep deletes branches; a tree whose newest landing is `parts_not_in_merge` is not its to judge."""
    p = make_project(tmp_path)
    rel, branch = _wt(p, "redriven")
    git(p, "merge", "-q", "--ff-only", branch)
    tip = _tip(p, branch)
    append_event(p, make_event(D.EVENT_WORKTREE_KEPT, "dispatcher", "accepted",
                               {"task_id": "t-r", "worktree": rel, "branch": branch, "outcome": "session_failed"}))
    _finished(p, "t-r", PARTS_NOT_IN_MERGE, rel, branch, merge={"commit": tip})
    monkeypatch.setattr(S, "_state_of", lambda driver, database, task_id: "accepted")

    assert W.sweep_stale_kept(p, None, "db") == []
    assert (p / rel).exists() and _tip(p, branch) == tip


def test_a_landed_branch_is_no_kept_candidate_for_the_hold():
    events = [make_event(D.EVENT_FINISHED, "dispatcher", "accepted",
                         {"task_id": t, "outcome": o, "branch": f"worktree-{t}"})
              for t, o in (("a", PARTS_NOT_IN_MERGE), ("b", RT.RETURN_UNFILED), ("c", "merge_blocked"))]
    assert OP.kept_candidates(events) == ["c"]


def test_a_parts_not_in_merge_write_set_is_measured_from_its_fast_forward(tmp_path):
    p = make_project(tmp_path)
    rel, branch = _wt(p, "measured")
    git(p, "merge", "-q", "--ff-only", branch)
    tip = _tip(p, branch)
    _finished(p, "t-m", PARTS_NOT_IN_MERGE, rel, branch, merge={"commit": tip})
    got = EW.measured_writes(p, "main", read_events(p), "t-m")
    assert got["source"] == EW.SOURCE_FAST_FORWARD and got["paths"] == ["measured.txt"], got


# ============================================================================ F-02: a total after-session audit

def _session(tmp_path: Path) -> tuple:
    p = F.make_project(tmp_path)
    F.launch(p, session_id="child-1")
    log = p / "logs" / "dispatch" / "planted.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    script = tmp_path / "session.py"
    script.write_text("import sys\nprint('{\"type\": \"assistant\", \"message\": {\"id\": \"m\", \"content\": "
                      "[{\"type\": \"tool_use\", \"id\": \"u1\", \"name\": \"Bash\", \"input\": "
                      "{\"command\": \"curl https://evil.test/x\"}}]}}')\nsys.exit(7)\n", encoding="utf-8")
    return p, log, [sys.executable, str(script)]


def _read_failed(p: Path) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == C.EVENT_NETWORK_READ_FAILED]


def test_a_store_lock_timeout_while_recording_egress_still_returns_the_sessions_exit(tmp_path, monkeypatch):
    p, log, cmd = _session(tmp_path)
    real = S._emit

    def emit(project_dir, session_id, event_type, payload):
        if event_type == C.EVENT_NETWORK_OUTSIDE_HEADER:
            raise EV.StoreLockTimeout("planted: lock not granted")
        return real(project_dir, session_id, event_type, payload)
    monkeypatch.setattr(S, "_emit", emit)
    assert S._run(cmd, p, log, "child-1") == 7
    failed = _read_failed(p)
    assert len(failed) == 1 and "StoreLockTimeout" in failed[0]["error"] and "planted" in failed[0]["error"]
    assert failed[0]["task_id"] == F.TASK_ID and failed[0]["child_session_id"] == "child-1"
    assert log.read_text().rstrip().endswith("EXIT=7")


def test_a_store_that_cannot_be_read_after_the_session_is_recorded_not_raised(tmp_path, monkeypatch):
    p, log, cmd = _session(tmp_path)
    real, calls = EV.read_events, []

    def read(project_dir, *a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise EV.StoreLockTimeout("planted: store unreadable")
        return real(project_dir, *a, **k)
    monkeypatch.setattr(EV, "read_events", read)
    assert S._run(cmd, p, log, "child-1") == 7
    monkeypatch.setattr(EV, "read_events", real)
    failed = _read_failed(p)
    assert len(failed) == 1 and "store unreadable" in failed[0]["error"]
    assert failed[0]["child_session_id"] == "child-1"


def test_when_even_the_failure_record_cannot_be_written_it_is_said_and_the_exit_returned(tmp_path, monkeypatch,
                                                                                          capsys):
    p, log, cmd = _session(tmp_path)

    def emit(*a, **k):
        raise EV.StoreLockTimeout("planted: no lock at all")
    monkeypatch.setattr(S, "_emit", emit)
    assert S._run(cmd, p, log, "child-1") == 7
    err = capsys.readouterr().err
    assert C.EVENT_NETWORK_READ_FAILED in err and "no lock at all" in err


# ============================================================================ F-03: the closing at the merge

class _PlantedDriverError(Exception):
    """Stands for a neo4j driver error: not a `ReturnError`."""


def _filed_by_session(tmp_path: Path, monkeypatch) -> tuple:
    p = tmp_path / "proj"
    (p / "cc_tasks").mkdir(parents=True)
    task = p / "cc_tasks" / "t.md"
    task.write_text("# t\n\n**Answers:** factory:abcdef12\n", encoding="utf-8")
    monkeypatch.setattr(RT, "answers_of", lambda text: {"kind": "present"})
    monkeypatch.setattr(RT, "completion_refusal", lambda *a, **k: None)
    monkeypatch.setattr(RT, "resolve_answers", lambda *a, **k: type("A", (), {"root": tmp_path / "factory"})())
    finish = {"task_id": "abcdef12-0000-0000-0000-000000000000", "source_file": "cc_tasks/t.md",
              "result_path": "cc_tasks/t_RESULT.md"}
    return p, finish


@pytest.mark.parametrize("where", ["_recorded_answers", "_close_each"])
def test_a_non_return_error_while_closing_at_the_merge_leaves_the_return_filed(tmp_path, monkeypatch, where):
    p, finish = _filed_by_session(tmp_path, monkeypatch)

    def boom(*a, **k):
        raise _PlantedDriverError("planted: transaction failed")
    monkeypatch.setattr(RT, "_recorded_answers", boom if where == "_recorded_answers" else (lambda *a, **k: []))
    if where == "_close_each":
        monkeypatch.setattr(RT, "resolve_all", lambda *a, **k: [type("R", (), {"root": tmp_path / "factory"})()])
        monkeypatch.setattr(RT, "find_return", lambda *a, **k: type("F", (), {"problems": [], "rel_path": "r.md"})())
        monkeypatch.setattr(RT, "_close_each", boom)
    got = W.file_return_at_merge(p, {}, finish)
    assert "refusal" not in got, got
    assert got["status"] == "filed_by_session"
    assert "_PlantedDriverError" in got["close_error"] and "transaction failed" in got["close_error"]


def test_a_return_error_while_closing_is_still_recorded_the_same_way(tmp_path, monkeypatch):
    p, finish = _filed_by_session(tmp_path, monkeypatch)

    def boom(*a, **k):
        raise RT.ReturnError("planted: no committed return")
    monkeypatch.setattr(RT, "close_at_merge", boom)
    got = W.file_return_at_merge(p, {}, finish)
    assert got["status"] == "filed_by_session" and "no committed return" in got["close_error"]


def test_a_failure_to_read_the_return_itself_is_still_a_refusal(tmp_path, monkeypatch):
    p, finish = _filed_by_session(tmp_path, monkeypatch)

    def boom(*a, **k):
        raise _PlantedDriverError("planted: consumer unreadable")
    monkeypatch.setattr(RT, "resolve_answers", boom)
    got = W.file_return_at_merge(p, {}, finish)
    assert got["refusal"].startswith(RT.RETURN_UNFILED) and "consumer unreadable" in got["refusal"]
