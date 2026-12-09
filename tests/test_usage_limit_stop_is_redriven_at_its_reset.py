"""SEL-155: a launch the account's usage limit refused is classed `usage_limit`, redriven by the dispatcher at the
limit's reset, and no launch is made into a refused limit (AD-038 ADDENDUM 26: AD-038-R53, R54).

The fixture `tests/fixtures/usage_limit_stop/sel147_refused_launch.jsonl` is SEL-147's launch of 2026-12-05T01:53:02Z
(`dispatch_finished` af9df3d0: exit 1, 3.2 s, served null, recorded `session_failed`), cut by
`docs/evidence/usage_limit_stop/cut_fixture.py`: its rejected `rate_limit_event` (verbatim, `resetsAt` 1796436000 =
2026-12-05T02:00:00Z), the CLI's synthetic "You've hit your weekly limit" turn and its `result` record. The stub CLI
prints it as the session's own stream and exits 1 with no work, as that launch did.

The integration tests compare against the strings the finish writes, not the new module's constants, so on main they
fail on what the dispatcher did (`session_failed`, no redrive), not on an import
(`docs/evidence/usage_limit_stop/red_before_fix.txt`).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from seldon.core import dispatch as D
from seldon.core.events import read_events
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub

FIXTURES = Path(__file__).parent / "fixtures" / "usage_limit_stop"
REFUSED = FIXTURES / "sel147_refused_launch.jsonl"
WARNING = FIXTURES / "allowed_warning_overage_rejected.jsonl"
RESET = "2026-12-05T02:00:00Z"
BEFORE_RESET = datetime(2026, 12, 5, 1, 55, tzinfo=timezone.utc)
AT_RESET = datetime(2026, 12, 5, 2, 0, tzinfo=timezone.utc)
#: The stub's spec for a launch the limit refuses: no work, no RESULT, the fixture as its stream, exit 1.
REFUSED_SPEC = {"result": False, "tail": str(REFUSED), "exit": 1}
PARALLEL = {"max_parallel": 2, "merge_lock_timeout_s": 60, "gate_timeout_s": 60,
            "resources": {"neo4j": {"paths": []}}}


def _touches(path: str) -> str:
    return f"**Exclusive:** no\n**Touches:** {path}\n"


def _lines(path: Path = REFUSED) -> list:
    return path.read_text(encoding="utf-8").splitlines()


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


def _clock(monkeypatch, at: datetime) -> None:
    monkeypatch.setattr("seldon.core.usage_limit.now", lambda: at)


def _once(p) -> str:
    from seldon.commands.dispatch import dispatch_group
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _finishes(p) -> list:
    return [e for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]


def _launched(p) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


def _redrives(p) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == "dispatch_redrive"]


def _last_pass(p) -> dict:
    return D.read_last_pass(p, D.load_dispatch_config(p))


# =========================================================================== the reading (no graph)

def test_the_sel147_stream_reads_as_a_refused_seven_day_limit_resetting_at_0200z():
    from seldon.core import usage_limit as UL
    reading = UL.read_stream(_lines())
    assert reading["worked"] is False
    assert reading["rejected"]["rate_limit_type"] == "seven_day"
    assert reading["rejected"]["resets_at"] == RESET and reading["rejected"]["resets_at_epoch"] == 1796436000
    assert UL.classify(_lines(), exit_code=1, result_committed=False, served=None)["resets_at"] == RESET


def test_an_allowed_warning_whose_overage_is_rejected_is_not_a_refusal():
    """`overageStatus: rejected` is on every event of an account with overage disabled (SEL-147's log line 52)."""
    from seldon.core import usage_limit as UL
    assert UL.read_stream(_lines(WARNING))["rejected"] is None
    assert UL.classify(_lines(WARNING), exit_code=1, result_committed=False, served=None) is None


def test_a_rejected_limit_in_a_session_that_did_work_is_not_reclassed():
    from seldon.core import usage_limit as UL
    worked = _lines() + [json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-5", "content": []}})]
    assert UL.classify(worked, exit_code=1, result_committed=False, served=None) is None, "a model turn"
    assert UL.classify(_lines(), exit_code=1, result_committed=False, served="claude-opus-5-5") is None, "served"
    assert UL.classify(_lines(), exit_code=1, result_committed=True, served=None) is None, "a RESULT"
    assert UL.classify(_lines(), exit_code=0, result_committed=False, served=None) is None, "exit 0"
    no_reset = [ln.replace('"resetsAt": 1796436000, ', "") for ln in _lines()]
    assert UL.classify(no_reset, exit_code=1, result_committed=False, served=None) is None, "no reset time"


def test_the_machine_record_keeps_the_later_reset_and_is_in_force_until_it(tmp_path, monkeypatch):
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, BEFORE_RESET)
    week = UL.classify(_lines(), exit_code=1, result_committed=False, served=None)
    UL.remember(week, {"task_id": "a"}, path)
    hour = {**week, "rate_limit_type": "five_hour", "resets_at": "2026-12-05T01:58:00Z"}
    assert UL.remember(hour, {"task_id": "b"}, path)["rate_limit_type"] == "seven_day", "the later reset stands"
    assert UL.in_force(path)["resets_at"] == RESET
    _clock(monkeypatch, AT_RESET)
    assert UL.in_force(path) is None, "at the reset the hold is over"
    assert UL.remember(hour, {"task_id": "b"}, path)["rate_limit_type"] == "five_hour", "an expired record yields"


def test_the_record_lives_beside_the_registrys_holds_dir(tmp_path):
    from seldon.core import usage_limit as UL
    from tests.models_fixture import write_models_home
    home = write_models_home(tmp_path / "mh")
    assert UL.record_path(home) == tmp_path / "mh" / UL.RECORD_FILE


def test_a_usage_limit_finish_does_not_count_as_a_resume_and_keeps_an_interrupted_tasks_kept_tree(tmp_path):
    """The redrive is not one of SEL-040's resumes, and a resumed launch the limit refused keeps the interrupted
    session's kept worktree for the launch after the reset."""
    from types import SimpleNamespace

    from seldon.core import interruption as INT
    wt = tmp_path / ".claude" / "worktrees" / "a"
    wt.mkdir(parents=True)

    def ev(kind, ts, **p):
        return {"event_id": f"{kind}-{ts}", "event_type": kind, "timestamp": ts, "payload": {"task_id": "t", **p}}

    kept = {"worktree": ".claude/worktrees/a", "branch": "worktree-a", "base": "b0"}
    events = [ev("dispatch_launched", "2026-12-05T00:00:00Z", child_session_id="s1"),
              ev("dispatch_finished", "2026-12-05T00:30:00Z", outcome="interrupted", **kept,
                 interruption={"carried_tokens": 7, "evidence": ["transport_error"]}),
              ev("dispatch_redrive", "2026-12-05T01:00:00Z"),
              ev("dispatch_launched", "2026-12-05T01:53:00Z", child_session_id="s2"),
              ev("dispatch_finished", "2026-12-05T01:53:06Z", outcome="usage_limit", failure="usage_limit", **kept,
                 child_session_id="s2"),
              ev("dispatch_redrive", "2026-12-05T02:00:01Z")]

    def git(path, *args):
        out = "worktree-a\n" if "--abbrev-ref" in args else "c1\x00a: work\n"
        return SimpleNamespace(returncode=0, stdout=out)

    assert len(INT.prior_interruptions(events, "t")) == 1, "the usage-limit finish is not an interruption"
    plan = INT.resume_plan(tmp_path, events, "t", git=git)
    assert plan is not None and plan["worktree"] == ".claude/worktrees/a" and plan["resumes"] == 1, plan
    assert plan["prior_tokens"] == 7


# =========================================================================== the dispatcher (graph)

@pytest.mark.usefixtures("neo4j_available")
def test_a_refused_launch_is_classed_usage_limit_with_its_reset_and_recorded_for_the_machine(tmp_path,
                                                                                            neo4j_driver, dc):
    """The reproduction: before SEL-155 this finish recorded `session_failed` (af9df3d0)."""
    p = make_project(tmp_path)
    add_task(p, "a")
    tid = register(p, neo4j_driver, dc, "a", "2026-12-05T00:00:00Z")
    write_stub(p, {"a": REFUSED_SPEC})
    _once(p)
    fin = _finishes(p)[-1]["payload"]
    assert fin["outcome"] == "usage_limit", fin.get("outcome")
    assert fin["failure"] == "usage_limit"
    assert fin["usage_limit"]["resets_at"] == RESET and fin["usage_limit"]["rate_limit_type"] == "seven_day"
    assert task_states(neo4j_driver)["a"] == "blocked"
    from seldon.core import usage_limit as UL
    rec = UL.read_record(UL.record_path())
    assert rec["resets_at"] == RESET and rec["source"]["task_id"] == tid, rec
    assert not [e for e in read_events(p) if e["event_type"] == "dispatch_finished"
                and e["payload"].get("outcome") in ("interrupted", "interrupted_thrice")]


def _refused_then_reset(p, neo4j_driver, dc, monkeypatch, parallel: bool):
    add_task(p, "a", _touches("out/a.txt"))
    add_task(p, "b", _touches("out/b.txt"))
    ta = register(p, neo4j_driver, dc, "a", "2026-12-05T00:00:00Z")
    _clock(monkeypatch, BEFORE_RESET)
    write_stub(p, {"a": REFUSED_SPEC})
    _once(p)
    if parallel:
        from tests.test_dispatch_parallel import _wait_settled
        _wait_settled(p, neo4j_driver, ["a"])
    assert _finishes(p)[-1]["payload"]["outcome"] == "usage_limit"
    assert task_states(neo4j_driver)["a"] == "blocked"

    # Before the reset: a's stop is not redriven, and b, eligible, is not launched into the refused limit.
    tb = register(p, neo4j_driver, dc, "b", "2026-12-05T00:00:01Z")
    out = _once(p)
    assert _redrives(p) == [], out
    assert [x["task_id"] for x in _launched(p)] == [ta], out
    assert task_states(neo4j_driver)["b"] == "proposed"
    last = _last_pass(p)
    assert last["outcome"] == "refused" and last["outcome_detail"] == "usage_limit", last
    assert last["usage_limit"]["resets_at"] == RESET and last["usage_limit"]["rate_limit_type"] == "seven_day"
    assert "seven_day" in out and RESET in out, out

    # At the reset: one redrive answering a's stop, and the launches go.
    _clock(monkeypatch, AT_RESET)
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}, "b": {"write": {"out/b.txt": "b\n"}}})
    out = _once(p)
    if parallel:
        _wait_settled(p, neo4j_driver, ["a", "b"])
    else:
        _once(p)
    red = _redrives(p)
    assert len(red) == 1 and red[0]["task_id"] == ta and red[0]["stop_reason"] == "usage_limit", (red, out)
    assert red[0]["automatic"] is True and red[0]["answers"] == _finishes(p)[0]["event_id"]
    a_launches = [x for x in _launched(p) if x["task_id"] == ta]
    assert len(a_launches) == 2 and not a_launches[-1].get("resume"), "a fresh launch, not a resume"
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    assert "usage_limit" not in _last_pass(p)
    _once(p)
    assert len(_redrives(p)) == 1, "once per stop"


@pytest.mark.usefixtures("neo4j_available")
def test_the_serial_pass_redrives_at_the_reset_and_holds_launches_until_it(tmp_path, neo4j_driver, dc, monkeypatch):
    _refused_then_reset(make_project(tmp_path), neo4j_driver, dc, monkeypatch, parallel=False)


@pytest.mark.usefixtures("neo4j_available")
def test_the_parallel_pass_redrives_at_the_reset_and_holds_launches_until_it(tmp_path, neo4j_driver, dc,
                                                                             monkeypatch):
    """seldon runs the parallel pass (two lanes since SEL-181), which ran no automatic redrive at all before SEL-155."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    _refused_then_reset(make_project(tmp_path, dispatch_extra=PARALLEL), neo4j_driver, dc, monkeypatch,
                        parallel=True)


def test_the_hold_names_the_limit_and_an_unreadable_record_holds_nothing(tmp_path, monkeypatch, capsys):
    """The pass's check (`_usage_limit_holds`), on a models home of this test's own."""
    from seldon.commands import dispatch as S
    from seldon.core import usage_limit as UL
    from tests.models_fixture import write_models_home
    monkeypatch.setenv("SELDON_MODELS_HOME", str(write_models_home(tmp_path / "mh")))
    path = UL.record_path()
    assert S._usage_limit_holds(tmp_path, {}, dry_run=True) is None, "no record: nothing held"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")
    assert S._usage_limit_holds(tmp_path, {}, dry_run=True) is None
    assert "could not be read" in capsys.readouterr().err
    _clock(monkeypatch, BEFORE_RESET)
    UL.remember(UL.classify(_lines(), exit_code=1, result_committed=False, served=None),
                {"project": "/x/squiddy", "task_id": "6c147b0b-0000"})
    held = S._usage_limit_holds(tmp_path, {}, dry_run=True)
    assert held["resets_at"] == RESET
    out = capsys.readouterr().out
    assert "seven_day refused until 2026-12-05T02:00:00Z" in out and "squiddy 6c147b0b" in out, out
