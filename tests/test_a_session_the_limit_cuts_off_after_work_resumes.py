"""SEL-252: a session the account's usage limit cuts off after it has worked is `interrupted`, redriven when the
limit's hold ends, and resumed in its kept worktree (AD-038 ADDENDUM 29; answers factory filing bfd97bf0).

The fixture `tests/fixtures/usage_limit_after_work/sq214_cut_off_after_work.jsonl` is the end of squiddy SQ-214's
first session (task b7888994, 2026-12-12, 249 turns), cut by `docs/evidence/usage_limit_after_work/cut_fixture.py`:
its last model turn, the rejected `rate_limit_event` (`resetsAt` 1797645600 = 2026-12-19T02:00:00Z), the CLI's
synthetic 429 `usage_limit_reached` turn and its `result` record (`terminal_reason: api_error`). Before SEL-252 that
session finished `session_failed` (`docs/evidence/usage_limit_after_work/before.md`), which nothing redrives, and its
relaunch did not resume its kept tree.

SEL-155's no-work fixture (`tests/fixtures/usage_limit_stop/sel147_refused_launch.jsonl`) still finishes
`usage_limit`: a launch the limit refused before any model turn did no work and resumes nothing of its own.

Every test here reads a models home of its own (`_own_models_home`), so the machine's usage-limit record one test
writes is never read by another.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from seldon.core import dispatch as D
from seldon.core import finish_rule as FR
from seldon.core import interruption as INT
from seldon.core import usage_limit as UL
from seldon.core.events import read_events
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, write_stub,
)

FIXTURE = Path(__file__).parent / "fixtures" / "usage_limit_after_work" / "sq214_cut_off_after_work.jsonl"
REFUSED_LAUNCH = Path(__file__).parent / "fixtures" / "usage_limit_stop" / "sel147_refused_launch.jsonl"
RESET = "2026-12-19T02:00:00Z"
BEFORE_RESET = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
AT_RESET = datetime(2026, 12, 19, 2, 0, tzinfo=timezone.utc)
SERVED = "claude-opus-5-5"
PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/a.txt`\n"
SETTINGS = INT.load_settings({"host_sleep_command": []})
#: SQ-214's own Stop-gate reading (squiddy `dispatch_finished` 96a63986): no Part declared, so no gate ran.
GATE_UNRUN = {"passed": True, "verdict": None, "runs": 0, "why": None}
#: A task that declares Parts and whose session the limit cut off before its Stop hook ran.
GATE_UNPASSED = {"passed": False, "verdict": None, "runs": 0, "why": "Parts declared and no stop gate ran"}


def _lines(path: Path = FIXTURE) -> list:
    return path.read_text(encoding="utf-8").splitlines()


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def _own_models_home(tmp_path, monkeypatch):
    """The session-wide fixture models home would keep this file's 2026-12-19 record for every later test."""
    from tests.models_fixture import write_models_home
    monkeypatch.setenv("SELDON_MODELS_HOME", str(write_models_home(tmp_path / "mh")))


def _clock(monkeypatch, at: datetime) -> None:
    monkeypatch.setattr("seldon.core.usage_limit.now", lambda: at)


def _reading(lines, *, committed=False, gate=GATE_UNRUN, code=1, resumes_before=0):
    def read():
        r = INT.classify(lines=lines, exit_code=code, result_committed=committed, gate=gate, stopped=[],
                         settings=SETTINGS)
        r.update({"ended_at": "2026-12-12T08:18:34Z", "tokens": 500, "prior_tokens": 0, "carried_tokens": 500,
                  "resumes_before": resumes_before})
        return r, INT.worth_recording(r)
    return read


def _decide(lines, *, code=1, committed=False, gate=GATE_UNRUN, served=SERVED, resumes_before=0):
    facts = {"exit_code": code, "committed": committed, "gate": gate,
             "green": FR.is_green(code, committed, gate),
             "breaker": False, "database_failed": False, "graph_state": "in_progress",
             "terminal_states": ("completed", "superseded", "withdrawn"), "receipt_ok": True,
             "max_resumes": INT.MAX_RESUMES}
    return FR.classify_finish(
        facts, hard_stops=lambda: [], andon=lambda: [],
        interruption=_reading(lines, committed=committed, gate=gate, code=code, resumes_before=resumes_before),
        usage_limit=lambda: UL.classify(lines, exit_code=code, result_committed=committed, served=served),
        limit_after_work=lambda: UL.classify_after_work(lines, exit_code=code, result_committed=committed,
                                                        served=served))


# =========================================================================== the reading (no graph)

def test_the_sq214_tail_reads_as_a_refused_week_after_work():
    reading = UL.read_stream(_lines())
    assert reading["worked"] is True
    assert reading["rejected"]["rate_limit_type"] == "seven_day" and reading["rejected"]["resets_at"] == RESET
    assert UL.classify(_lines(), exit_code=1, result_committed=False, served=SERVED) is None, \
        "SEL-155's class stays a launch refused before any model turn"
    limit = UL.classify_after_work(_lines(), exit_code=1, result_committed=False, served=SERVED)
    assert limit["resets_at"] == RESET and limit["rate_limit_type"] == "seven_day", limit


@pytest.mark.parametrize("gate", [GATE_UNRUN, GATE_UNPASSED], ids=["no_parts", "parts_gate_unrun"])
def test_the_finish_is_interrupted_with_the_limits_reset(gate):
    """SQ-214 finished `session_failed` (no Parts); a task with Parts would have finished `stop_gate_unpassed`."""
    decision = _decide(_lines(), gate=gate)
    assert decision["outcome"] == FR.INTERRUPTED, decision
    rec = decision["record"]
    assert rec["failure"] == FR.INTERRUPTED
    assert rec["usage_limit"]["resets_at"] == RESET
    assert rec["interruption"]["interrupted"] is True
    assert FR.USAGE_LIMIT in rec["interruption"]["evidence"], rec["interruption"]
    assert rec["interruption"]["carried_tokens"] == 500, "AD-034-R22: its tokens are carried toward the cap"


def test_the_third_such_cut_is_interrupted_thrice_as_any_interruption():
    decision = _decide(_lines(), resumes_before=INT.MAX_RESUMES)
    assert decision["outcome"] == FR.INTERRUPTED_THRICE
    assert decision["record"]["usage_limit"]["resets_at"] == RESET, "the machine still learns of the refusal"


def test_a_session_that_met_the_limit_and_committed_its_result_or_exited_0_keeps_its_finish():
    assert UL.classify_after_work(_lines(), exit_code=1, result_committed=True, served=SERVED) is None
    assert UL.classify_after_work(_lines(), exit_code=0, result_committed=False, served=SERVED) is None
    assert _decide(_lines(), committed=True)["outcome"] == FR.SESSION_FAILED, "a RESULT: the regate answers it"
    assert _decide(_lines(), code=0, committed=True, gate={"passed": True, "verdict": "pass"})["outcome"] == FR.MERGE


def test_a_model_turn_after_the_refusal_is_not_the_limits_stop():
    """The limit refused one turn and a later one was served: the session ended for some other reason."""
    later = _lines() + [json.dumps({"type": "assistant", "message": {"model": SERVED, "content": []}})]
    assert UL.classify_after_work(later, exit_code=1, result_committed=False, served=SERVED) is None
    assert _decide(later)["outcome"] == FR.SESSION_FAILED


def test_sel155s_refused_launch_is_unchanged():
    lines = _lines(REFUSED_LAUNCH)
    assert UL.classify_after_work(lines, exit_code=1, result_committed=False, served=None) is None
    decision = _decide(lines, served=None)
    assert decision["outcome"] == FR.USAGE_LIMIT and decision["record"]["usage_limit"]["resets_at"] == \
        "2026-12-05T02:00:00Z"


def test_the_finish_rule_without_the_new_reader_decides_as_before():
    """A caller with no log passes no limit readers; the cascade is SEL-205's."""
    facts = {"exit_code": 1, "committed": False, "gate": GATE_UNRUN, "green": False, "breaker": False,
             "database_failed": False, "graph_state": "in_progress", "terminal_states": (), "receipt_ok": True,
             "max_resumes": INT.MAX_RESUMES}
    out = FR.classify_finish(facts, hard_stops=lambda: [], andon=lambda: [], interruption=_reading(_lines()))
    assert out["outcome"] == FR.SESSION_FAILED


# =========================================================================== the redrive and the resume (no graph)

def _events(**extra):
    def ev(kind, ts, **p):
        return {"event_id": f"{kind}-{ts}", "event_type": kind, "timestamp": ts, "payload": {"task_id": "t", **p}}
    decision = _decide(_lines())
    kept = {"worktree": ".claude/worktrees/a", "branch": "worktree-a", "base": "b0"}
    return [ev("dispatch_launched", "2026-12-12T07:30:35Z", child_session_id="s1"),
            ev("dispatch_finished", "2026-12-12T08:18:34Z", outcome=decision["outcome"], ok=False,
               child_session_id="s1", **kept, **decision["record"], **extra)]


def test_the_redrive_waits_for_the_limits_hold_not_the_probe(monkeypatch):
    from seldon.core import redrive as R
    events = _events()
    stop = R.answered_stop(events, "t")
    assert stop["reason"] == INT.INTERRUPTED
    assert R.waits_for_usage_limit(events, stop) is True, "timed, not probed"
    _clock(monkeypatch, BEFORE_RESET)
    UL.remember(events[-1]["payload"]["usage_limit"], {"task_id": "t", "child_session_id": "s1"})
    assert R._time_has_come(events, stop) is False, "the hold is in force"
    UL.retire(by="test")
    assert R._time_has_come(events, stop) is True, "a served trial or a hand ended the hold (SEL-237)"
    _clock(monkeypatch, AT_RESET)
    assert R._time_has_come(events, stop) is True, "the reset came"


def test_a_transport_interruption_is_still_probed():
    from seldon.core import redrive as R
    events = _events()
    events[-1]["payload"].pop("usage_limit")
    assert R.waits_for_usage_limit(events, R.answered_stop(events, "t")) is False


def test_the_relaunch_after_the_redrive_resumes_the_kept_tree(tmp_path):
    (tmp_path / ".claude" / "worktrees" / "a").mkdir(parents=True)
    events = _events() + [{"event_id": "r1", "event_type": "dispatch_redrive", "timestamp": "2026-12-19T02:00:05Z",
                           "payload": {"task_id": "t"}}]

    def fake_git(path, *args):
        out = "worktree-a\n" if "--abbrev-ref" in args else "c1\x00a: work\n"
        return SimpleNamespace(returncode=0, stdout=out)

    plan = INT.resume_plan(tmp_path, events, "t", git=fake_git)
    assert plan is not None and plan["worktree"] == ".claude/worktrees/a" and plan["prior_tokens"] == 500, plan
    clause = INT.resume_clause(plan)
    assert "usage limit" in clause and "transport failed" not in clause, clause


def test_the_evidence_name_is_one_name_across_the_modules():
    """`finish_rule` and `interruption` may not import `usage_limit` at load; the name they share is pinned here."""
    assert FR.USAGE_LIMIT == UL.USAGE_LIMIT == "usage_limit"
    plan = {"interrupted_at": "x", "evidence": [UL.USAGE_LIMIT], "resumes": 1, "branch": "b", "worktree": "w",
            "last_commit": None, "last_subject": None, "prior_tokens": 0}
    assert INT.CAUSE_USAGE_LIMIT in INT.resume_clause(plan)
    assert INT.CAUSE_TRANSPORT in INT.resume_clause({**plan, "evidence": ["transport_error"]})


# =========================================================================== the dispatcher (graph)

@pytest.mark.usefixtures("neo4j_available")
def test_sq214s_cut_is_interrupted_redriven_at_the_reset_and_resumed_in_its_kept_tree(tmp_path, neo4j_driver, dc,
                                                                                     monkeypatch):
    """The reproduction, end to end: a session that commits work and ends on SQ-214's tail finishes `interrupted`
    with the limit's reset, the machine holds launches, the probe does not redrive it, the reset does, and the
    relaunch resumes the kept worktree and merges the first session's work."""
    from seldon.commands.dispatch import dispatch_group
    monkeypatch.setattr(INT, "probe", lambda settings, connect=None: {"ok": True, "host": "api", "port": 443,
                                                                       "error": None})
    p = make_project(tmp_path)
    add_task(p, "a", PARTS)
    tid = register(p, neo4j_driver, dc, "a", "2026-12-12T00:00:00Z")
    _clock(monkeypatch, BEFORE_RESET)
    write_stub(p, {"a": {"write": {"out/work1.txt": "work 1\n"}, "work_commit": "a: work 1", "result": False,
                         "tail": str(FIXTURE), "exit": 1, "worktree_name": "a"}})
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    fin = [e for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]["payload"]
    assert fin["outcome"] == "interrupted" and fin["failure"] == "interrupted", fin.get("outcome")
    assert fin["usage_limit"]["resets_at"] == RESET
    assert "usage_limit" in fin["interruption"]["evidence"]
    assert task_states(neo4j_driver)["a"] == "blocked"
    assert (p / ".claude" / "worktrees" / "a").is_dir(), "the work is kept for the resume"
    rec = UL.read_record(UL.record_path())
    assert rec["resets_at"] == RESET and rec["source"]["task_id"] == tid, "every dispatcher on the machine holds"
    work_sha = git(p, "rev-parse", "worktree-a").stdout.strip()

    # Before the reset: the API's host answers the probe, but the account would refuse the turn. Not redriven.
    out = run_cli(p, dispatch_group, ["once"]).output
    assert not [e for e in read_events(p) if e["event_type"] == "dispatch_redrive"], out
    assert task_states(neo4j_driver)["a"] == "blocked"

    # At the reset: redriven automatically, relaunched in the kept worktree with the cut stated, merged.
    _clock(monkeypatch, AT_RESET)
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "part_complete": ["A"], "stop_hook": True}})
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    red = [e["payload"] for e in read_events(p) if e["event_type"] == "dispatch_redrive"]
    assert len(red) == 1 and red[0]["stop_reason"] == "interrupted" and red[0]["automatic"] is True, red
    launch = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED][-1]
    assert launch["resume"]["worktree"] == ".claude/worktrees/a" and launch["resume"]["last_commit"] == work_sha
    assert launch["resume"]["prior_tokens"] == fin["interruption"]["carried_tokens"]
    assert "--worktree a" in launch["command"] and "usage limit" in launch["command"]
    last = [e for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]["payload"]
    assert last["outcome"] == "merged", last.get("outcome")
    assert task_states(neo4j_driver)["a"] == "completed"
    assert git(p, "show", "main:out/work1.txt").stdout == "work 1\n", "the cut-off session's work merged"
