"""SEL-286: a session the host's sleep cut off, that wakes to an expired sign-in, is `interrupted` and resumes in its
kept worktree (AD-034 ADDENDUM 49, AD-034-R69; answers factory filing a4a4b3e1).

The fixture is the end of critical-thinking-ai CTAI-134's first session (2026-12-22), cut by
`docs/evidence/expired_sign_in/cut_fixture.py`: its last model turn, seven `api_retry` records of ten, the CLI's
synthetic 401 "OAuth access token has expired" and its `result`. Before SEL-286 it finished `session_failed`
(`docs/evidence/expired_sign_in/before.md`), which nothing redrives.

A sign-in that is really gone is told apart by what the relaunch does: it ends on the 401 before any model turn.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from seldon.core import dispatch as D
from seldon.core import finish_rule as FR
from seldon.core import interruption as INT
from seldon.core.events import read_events
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, write_stub,
)

FIXTURE = Path(__file__).parent / "fixtures" / "expired_sign_in" / "ctai134_expired_sign_in_after_sleep.jsonl"
PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/a.txt`\n"
SETTINGS = INT.load_settings(None)
GATE_UNRUN = {"passed": True, "verdict": None, "runs": 0, "why": None}  # CTAI-134's own (finish 0a469fc2)
ENDED = datetime(2026, 12, 22, 20, 46, 43, tzinfo=timezone.utc)
SLEPT = {"read": True, "sleeps": [{"at": "2026-12-22T20:07:32Z", "what": "Entering Sleep state due to 'Clamshell "
                                                                         "Sleep'"}], "error": None}
AWAKE = {"read": True, "sleeps": [], "error": None}
UNREADABLE = {"read": False, "sleeps": [], "error": "FileNotFoundError: pmset"}


def _records() -> list:
    return [json.loads(ln) for ln in FIXTURE.read_text(encoding="utf-8").splitlines()]


def _lines(recs=None) -> list:
    return [json.dumps(r) for r in (_records() if recs is None else recs)]


def _is_401(rec: dict) -> bool:
    return rec["type"] == "assistant" and rec["message"]["model"] == "<synthetic>"


def _classify(recs=None, *, host=SLEPT, code=1, committed=False, gate=GATE_UNRUN, stopped=(), seen=None):
    def sleeps(start, end):
        if seen is not None:
            seen.append((start, end))
        return host
    return INT.classify(lines=_lines(recs), exit_code=code, result_committed=committed, gate=gate,
                        stopped=list(stopped), settings=SETTINGS, ended_at=ENDED, sleeps=sleeps)


def _outcome(reading: dict, *, committed=False, resumes_before=0) -> dict:
    facts = {"exit_code": 1, "committed": committed, "gate": GATE_UNRUN, "green": False, "breaker": False,
             "database_failed": False, "graph_state": "in_progress", "terminal_states": ("completed",),
             "receipt_ok": True, "max_resumes": INT.MAX_RESUMES}
    reading = {**reading, "resumes_before": resumes_before}
    return FR.classify_finish(facts, hard_stops=lambda: [], andon=lambda: [],
                              interruption=lambda: (reading, INT.worth_recording(reading)))


# =========================================================================== the reading (no graph)

def test_ctai134s_tail_after_a_sleep_is_interrupted():
    seen: list = []
    out = _classify(seen=seen)
    assert out["interrupted"] is True, out
    assert out["evidence"] == [INT.SIGN_IN_REFUSED, "host_slept"], out["evidence"]
    assert out["undecided"] is None
    assert out["tail"]["sign_in_refused"]["status"] == 401
    assert "OAuth access token has expired" in out["tail"]["sign_in_refused"]["text"]
    start, end = seen[0]
    assert start == datetime(2026, 12, 22, 20, 6, 46, 18000, tzinfo=timezone.utc), "the last real model turn"
    assert end == datetime(2026, 12, 22, 20, 46, 41, 284000, tzinfo=timezone.utc), \
        "the 401 itself: a sleep after it did not cause it"
    assert _outcome(out)["outcome"] == FR.INTERRUPTED


def test_the_third_such_cut_waits_for_a_person():
    assert _outcome(_classify(), resumes_before=INT.MAX_RESUMES)["outcome"] == FR.INTERRUPTED_THRICE


@pytest.mark.parametrize("host,says", [(AWAKE, "no sleep"), (UNREADABLE, "could not be read")],
                         ids=["no_sleep", "power_log_unreadable"])
def test_a_401_without_a_sleep_on_record_stays_failed_and_says_what_was_seen(host, says):
    out = _classify(host=host)
    assert out["interrupted"] is False
    assert says in out["undecided"] and "401" in out["undecided"], out["undecided"]
    decision = _outcome(out)
    assert decision["outcome"] == FR.SESSION_FAILED
    assert decision["record"]["interruption"]["undecided"] == out["undecided"], "the finish says it"


def test_a_401_before_any_model_turn_is_a_sign_in_that_is_gone():
    """The relaunch of a session whose sign-in is really gone: the first condition fails, sleep or no sleep."""
    seen: list = []
    out = _classify([r for r in _records() if r["type"] != "assistant" or _is_401(r)], seen=seen)
    assert out["interrupted"] is False and seen == [], "nothing to look up: no model turn to start from"
    assert "before any model turn" in out["undecided"]
    assert _outcome(out)["outcome"] == FR.SESSION_FAILED


def test_a_401_in_the_middle_of_a_stream_that_went_on_is_not_its_end():
    recs = _records()
    later = {"type": "assistant", "timestamp": "2026-12-22T20:50:00Z",
             "message": {"model": "claude-opus-5-6", "content": []}}
    out = _classify(recs[:-1] + [later, recs[-1]])
    assert out["interrupted"] is False and out["evidence"] == [] and out["undecided"] is None, out


def test_a_401_the_cli_retried_past_is_not_its_end():
    """factory OODA-378, seldon SEL-161, squiddy SQ-213: `api_retry` carried the 401, the next turn was served."""
    recs = [r for r in _records() if not _is_401(r)]
    recs[7] = {**recs[7], "error_status": 401, "error": "authentication_failed"}
    out = _classify(recs)
    assert out["interrupted"] is False and out["evidence"] == [], out


def test_a_login_that_cannot_be_renewed_is_not_an_expired_token():
    """hazbrief HB-165 (2026-11-11): the CLI itself said so, with no HTTP status, after 1,500 lines of work."""
    recs = _records()
    for r in recs:
        if _is_401(r):
            r["api_error_status"] = None
            r["message"]["content"][0]["text"] = ("Failed to authenticate: this login reached its time limit and "
                                                  "cannot be renewed.")
    out = _classify(recs)
    assert out["interrupted"] is False and out["evidence"] == [], out


@pytest.mark.parametrize("kw,why", [
    ({"committed": True}, "result_committed"),
    ({"stopped": [{"reason": "spend_ceiling"}]}, "stopped: spend_ceiling"),
    ({"gate": {"passed": False, "verdict": "no_progress", "runs": 2}}, "stop_gate_no_progress"),
    ({"gate": {"passed": False, "verdict": "ceiling", "runs": 1}}, "stop_gate_ceiling"),
], ids=["result", "station_stop", "gate_no_progress", "gate_ceiling"])
def test_the_exclusions_hold(kw, why):
    out = _classify(**kw)
    assert out["interrupted"] is False and out["excluded"] == why
    assert out["evidence"] == [INT.SIGN_IN_REFUSED], "seen and kept, as a transport error is"


def test_the_resumed_session_is_told_the_true_cause():
    plan = {"interrupted_at": "x", "evidence": [INT.SIGN_IN_REFUSED, "host_slept"], "resumes": 1, "branch": "b",
            "worktree": "w", "last_commit": None, "last_subject": None, "prior_tokens": 0}
    clause = INT.resume_clause(plan)
    assert INT.CAUSE_SIGN_IN in clause and "slept" in clause and "401" in clause, clause
    assert "usage limit" not in clause and "transport failed" not in clause, clause
    both = INT.resume_clause({**plan, "evidence": ["transport_error", INT.SIGN_IN_REFUSED, "host_slept"]})
    assert INT.CAUSE_TRANSPORT in both, "a transport error is decisive alone, so it names the cause"


# =========================================================================== the dispatcher (graph)

@pytest.fixture
def cut_off(tmp_path, neo4j_available, neo4j_driver, monkeypatch):
    """A project whose task `a` has committed work and ended on CTAI-134's tail, finished `interrupted`."""
    from seldon.commands.dispatch import dispatch_group
    from seldon.domain.loader import load_domain_config
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(INT, "host_sleeps", lambda settings, start, end, run=None: SLEPT)
    monkeypatch.setattr(INT, "probe", lambda settings, connect=None: {"ok": True, "host": "api", "port": 443,
                                                                       "error": None})
    p = make_project(tmp_path)
    add_task(p, "a", PARTS)
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-12-22T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/work1.txt": "work 1\n"}, "work_commit": "a: work 1", "result": False,
                         "tail": str(FIXTURE), "exit": 1, "worktree_name": "a"}})

    def once():
        assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
        return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
    first = once()[-1]
    assert first["outcome"] == INT.INTERRUPTED, first
    return p, once, lambda: task_states(neo4j_driver)["a"]


def _launches(p) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


def test_it_resumes_in_its_kept_tree_and_merges(cut_off):
    p, once, state = cut_off
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "part_complete": ["A"], "stop_hook": True}})
    fin = once()[-1]
    launch = _launches(p)[-1]
    assert launch["resume"]["worktree"] == ".claude/worktrees/a"
    assert "--worktree a" in launch["command"] and INT.CAUSE_SIGN_IN in launch["command"]
    assert fin["outcome"] == "merged" and state() == "completed", fin
    assert git(p, "show", "main:out/work1.txt").stdout == "work 1\n", "the cut-off session's work merged"


def test_a_sign_in_that_is_really_gone_blocks_after_one_relaunch(cut_off, tmp_path):
    """The relaunch ends on the 401 before any model turn. Its log is appended to the first session's file, whose
    model turns must not be read as its own (`_segment` reads from the launch's own offset)."""
    p, once, state = cut_off
    gone = tmp_path / "gone.jsonl"
    gone.write_text("\n".join(_lines([r for r in _records() if _is_401(r) or r["type"] == "result"])) + "\n",
                    encoding="utf-8")
    write_stub(p, {"a": {"result": False, "tail": str(gone), "exit": 1}})
    stub = p / "bin" / "claude"
    turn = [ln for ln in stub.read_text(encoding="utf-8").splitlines() if '"id": "stub-1"' in ln]
    assert len(turn) == 1, "the stub's own first model turn, which this session never had"
    stub.write_text(stub.read_text(encoding="utf-8").replace(turn[0], ""), encoding="utf-8")
    finishes = once()
    assert len(finishes) == 2 and finishes[-1]["outcome"] == "session_failed", finishes[-1]
    assert finishes[-1]["log_path"] == finishes[0]["log_path"], "one file holds both sessions"
    assert "before any model turn" in finishes[-1]["interruption"]["undecided"]
    assert finishes[-1]["interruption"]["tail"]["last_model_at"] is None, "the first session's turns are not its own"
    once()
    assert len(_launches(p)) == 2 and state() == "blocked", "no third launch: a person acts"
