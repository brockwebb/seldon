"""SEL-237 Part A: a usage-limit hold is tried at an interval and retired when a launch is served, and a task it
refused is redriven when the hold ends (AD-038 ADDENDUM 28, amending AD-038-R53 and R54).

On 2026-12-12 the account's week was refused at 08:40Z and the record named a reset of 2026-12-19T02:00Z. He reset the
plan that morning; nothing launched under the hold, so nothing took a newer reading, and every dispatcher held until
he renamed the file at 22:10Z (`docs/evidence/diag010/evidence.md` sections 2 to 4). The provider's `resetsAt` did not
move with his reset (`docs/evidence/usage_limit_trial/before.md` section 2), so only a launch can tell.

Every unit test works on a record path of its own (`tmp_path`); the graph tests on the per-test models home
`make_project` gives (asserted below), never the machine's own file.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.core import dispatch as D
from seldon.core.events import read_events
from tests.dispatch_scaffold import add_task, make_project, register, run_cli, task_states, write_stub

FIXTURES = Path(__file__).parent / "fixtures" / "usage_limit_stop"
REFUSED = FIXTURES / "sel147_refused_launch.jsonl"
EVERY = 3600
T0 = datetime(2026, 12, 12, 8, 40, 27, tzinfo=timezone.utc)
#: The model turn of a session the limit served, as the real CLI writes it (the stub's turns name no model).
SERVED_TURN = json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-5", "role": "assistant",
                                                           "content": []}})
PARALLEL = {"max_parallel": 2, "merge_lock_timeout_s": 60, "gate_timeout_s": 60,
            "resources": {"neo4j": {"paths": []}}}


def _lines(path: Path = REFUSED) -> list:
    return path.read_text(encoding="utf-8").splitlines()


def _week(resets_at: str = "2026-12-19T02:00:00Z") -> dict:
    from seldon.core import usage_limit as UL
    return {**UL.classify(_lines(), exit_code=1, result_committed=False, served=None), "resets_at": resets_at}


def _clock(monkeypatch, at: datetime) -> None:
    monkeypatch.setattr("seldon.core.usage_limit.now", lambda: at)


def _iso(at: datetime) -> str:
    return at.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


# =========================================================================== the record (no graph)

def test_the_interval_is_one_machine_value_beside_holds_dir_in_the_model_registry(tmp_path):
    from seldon.core import usage_limit as UL
    from tests.models_fixture import write_models_home
    import yaml
    live = yaml.safe_load((Path(__file__).parent.parent / "models" / "registry.yaml").read_text(encoding="utf-8"))
    assert live["refresh"][UL.TRIAL_EVERY_KEY] == 3600, "the starting value (SEL-237 step 4)"
    home = write_models_home(tmp_path / "mh")
    assert UL.trial_every_s(home) == 3600
    reg = home / "registry.yaml"
    body = yaml.safe_load(reg.read_text(encoding="utf-8"))
    body["refresh"].pop(UL.TRIAL_EVERY_KEY)
    reg.write_text(yaml.safe_dump(body), encoding="utf-8")
    with pytest.raises(UL.UsageLimitError, match=UL.TRIAL_EVERY_KEY):
        UL.trial_every_s(home)


def test_a_record_whose_trial_is_not_due_holds_as_today(tmp_path, monkeypatch):
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    got = UL.hold(path, project="/x/seldon", every_s=EVERY, at=T0 + timedelta(seconds=EVERY - 1))
    assert got["trial"] is False and got["record"]["resets_at"] == "2026-12-19T02:00:00Z"
    assert got["next_trial_at"] == _iso(T0 + timedelta(seconds=EVERY))
    assert "trial" not in UL.read_record(path), "a hold that is not due claims nothing"


def test_a_due_trial_lets_one_launch_through_and_a_refused_one_rewrites_the_record_and_holds_again(tmp_path,
                                                                                                    monkeypatch):
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    due = T0 + timedelta(seconds=EVERY)
    got = UL.hold(path, project="/x/seldon", every_s=EVERY, at=due)
    assert got["trial"] is True
    assert UL.hold(path, project="/x/squiddy", every_s=EVERY, at=due)["trial"] is False, "one trial per interval"
    bound = UL.bind_trial(path, project="/x/seldon", task_id="aaaaaaaa-1", child_session_id="s1", at=due)
    assert bound["child_session_id"] == "s1" and bound["task_id"] == "aaaaaaaa-1"
    assert UL.bind_trial(path, project="/x/seldon", task_id="bbbbbbbb-1", child_session_id="s2", at=due) is None, \
        "the pass's first launch is the trial, not every launch"

    # Refused again, with a newer reading: the record carries it, its trial count and when the trial was refused.
    refused_at = due + timedelta(seconds=20)
    _clock(monkeypatch, refused_at)
    rec = UL.remember(_week("2026-12-19T02:00:00Z"), {"project": "/x/seldon", "task_id": "aaaaaaaa-1",
                                                       "child_session_id": "s1"}, path)
    assert rec["trials"] == 1 and rec["last_refused_trial_at"] == _iso(refused_at)
    assert rec["first_recorded_at"] == _iso(T0), "the hold's first refusal is kept"
    assert "trial" not in rec, "the trial is answered"
    assert rec["source"]["task_id"] == "aaaaaaaa-1", "the newer reading stands"
    nxt = UL.hold(path, project="/x/seldon", every_s=EVERY, at=refused_at + timedelta(seconds=60))
    assert nxt["trial"] is False, "the next pass holds"
    assert nxt["next_trial_at"] == _iso(refused_at + timedelta(seconds=EVERY))


def test_a_served_trial_retires_the_record_beside_itself_and_says_how_long_it_held(tmp_path, monkeypatch):
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    first = T0 + timedelta(seconds=EVERY)
    UL.hold(path, project="/x/seldon", every_s=EVERY, at=first)
    UL.bind_trial(path, project="/x/seldon", task_id="aaaaaaaa-1", child_session_id="s1", at=first)
    refused = first + timedelta(seconds=20)
    _clock(monkeypatch, refused)
    UL.remember(_week(), {"project": "/x/seldon", "task_id": "aaaaaaaa-1", "child_session_id": "s1"}, path)

    second = refused + timedelta(seconds=EVERY)
    assert UL.hold(path, project="/x/factory", every_s=EVERY, at=second)["trial"] is True
    UL.bind_trial(path, project="/x/factory", task_id="c0ffee00-2", child_session_id="s2", at=second)
    assert UL.observe_trial(path, child_session_id="s2", lines=_lines(), repository="factory",
                            task_id="c0ffee00-2", at=second) is None, "a refusal is not a serving"
    assert UL.observe_trial(path, child_session_id="other", lines=[SERVED_TURN], repository="factory",
                            task_id="c0ffee00-2", at=second) is None, "only the trial's own session decides"
    served = second + timedelta(seconds=300)
    lift = UL.observe_trial(path, child_session_id="s2", lines=[SERVED_TURN], repository="factory",
                            task_id="c0ffee00-2", at=served)
    assert lift is not None
    assert not path.exists() and UL.in_force(path) is None
    moved = Path(lift["lifted_to"])
    assert moved.parent == tmp_path and moved.is_file()
    assert moved.name == f"{UL.RECORD_FILE}.lifted_{served.strftime('%Y%m%dT%H%M%SZ')}_by_trial_factory_c0ffee00"
    assert UL.LIFTED_MARKER in moved.name and UL.LIFTED_BY in moved.name, "factory's stop_lifted_* forms"
    assert lift["trials"] == 2
    assert lift["held_s"] == int((served - T0).total_seconds())
    assert lift["stale_s"] == int((served - refused).total_seconds()), "since the last refused trial"
    assert lift["by"] == "trial_factory_c0ffee00" and lift["record"]["first_recorded_at"] == _iso(T0)


def test_served_reads_a_model_turn_or_a_result_naming_a_model_and_never_the_cli_s_own_turn():
    from seldon.core import usage_limit as UL
    assert UL.served(_lines()) is False, "the refusal: a synthetic turn, empty modelUsage"
    assert UL.served([SERVED_TURN]) is True
    result = json.dumps({"type": "result", "modelUsage": {"claude-opus-5-5": {"outputTokens": 1}}})
    assert UL.served([result]) is True


def test_a_trial_that_ends_neither_served_nor_refused_is_void_and_the_next_waits_one_interval(tmp_path,
                                                                                            monkeypatch):
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    due = T0 + timedelta(seconds=EVERY)
    UL.hold(path, project="/x/seldon", every_s=EVERY, at=due)
    UL.bind_trial(path, project="/x/seldon", task_id="aaaaaaaa-1", child_session_id="s1", at=due)
    assert UL.void_trial(path, child_session_id="s1") is True
    rec = UL.read_record(path)
    assert "trial" not in rec and rec["trials"] == 1 and rec["void_trials"] == 1
    assert UL.hold(path, project="/x/seldon", every_s=EVERY, at=due + timedelta(seconds=60))["trial"] is False
    assert UL.hold(path, project="/x/seldon", every_s=EVERY, at=due + timedelta(seconds=EVERY))["trial"] is True


def test_two_dispatchers_that_find_the_trial_due_in_the_same_second_make_one_trial(tmp_path, monkeypatch):
    """The seeded race: eight claimants released by one barrier at one instant; the lock beside the record admits one."""
    from seldon.core import usage_limit as UL
    path = tmp_path / UL.RECORD_FILE
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    due = T0 + timedelta(seconds=EVERY)
    gate = threading.Barrier(8)
    got, errors = [], []

    def claim(n):
        try:
            gate.wait()
            got.append(UL.hold(path, project=f"/x/repo{n}", every_s=EVERY, at=due)["trial"])
        except Exception as exc:                                    # noqa: BLE001 - asserted below
            errors.append(exc)
    threads = [threading.Thread(target=claim, args=(n,)) for n in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert not errors, errors
    assert sorted(got) == [False] * 7 + [True], got


def test_the_redrive_follows_the_hold_and_not_only_the_stated_reset(tmp_path, monkeypatch):
    """A `usage_limit` stop is redriven once no record is in force (retired by a trial or by hand), and not while
    one is; a finish whose record was never written keeps the stated reset (SEL-155)."""
    from seldon.core import redrive as RD
    from seldon.core import usage_limit as UL
    from tests.models_fixture import write_models_home
    monkeypatch.setenv("SELDON_MODELS_HOME", str(write_models_home(tmp_path / "mh")))
    path = UL.record_path()
    _clock(monkeypatch, T0)
    week = _week()
    UL.remember(week, {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    fin = {"event_id": "f1", "event_type": "dispatch_finished",
           "payload": {"task_id": "d0733a11-0000", "failure": "usage_limit", "usage_limit": week}}
    stop = {"event_id": "f1", "event_type": "dispatch_finished", "reason": "usage_limit"}
    assert RD._time_has_come([fin], stop) is False, "the record is in force"
    UL.retire(path, by="human", reason="the plan was reset")
    assert RD._time_has_come([fin], stop) is True, "the hold has ended"
    lost = {**fin, "payload": {**fin["payload"], "usage_limit_record_error": "OSError: read-only"}}
    assert RD._time_has_come([lost], stop) is False, "no record was written: the stated reset stands"


def test_the_trial_watch_retires_a_served_trial_at_the_first_inspection_while_the_session_runs(tmp_path,
                                                                                              monkeypatch):
    """Within one poll: the holder's or supervisor's inspector is wrapped, and its first tick after the session's first
    served turn retires the record and writes the event to the launching repository's store."""
    from seldon.commands import dispatch as S
    from seldon.core import usage_limit as UL
    from tests.models_fixture import write_models_home
    monkeypatch.setenv("SELDON_MODELS_HOME", str(write_models_home(tmp_path / "mh")))
    path = UL.record_path()
    project = tmp_path / "factory"
    project.mkdir()
    _clock(monkeypatch, T0)
    UL.remember(_week(), {"project": "/x/factory", "task_id": "d0733a11-0000"}, path)
    due = T0 + timedelta(seconds=EVERY)
    UL.hold(path, project=S._trial_project(project), every_s=EVERY, at=due)
    _clock(monkeypatch, due)
    assert S._bind_usage_limit_trial(project, "c0ffee00-2", "s2") is not None
    log = tmp_path / "s2.log"
    log.write_text("=== launch\n", encoding="utf-8")
    calls = []
    watch = S._trial_watch(lambda: calls.append(1) or {}, project, None, "c0ffee00-2", "s2", log, 0)
    watch()
    assert path.exists() and calls == [1], "no model turn yet: the record stands and the inspector still runs"
    with log.open("a", encoding="utf-8") as fh:
        fh.write(SERVED_TURN + "\n")
    watch()
    assert not path.exists()
    lifted = [e["payload"] for e in read_events(project) if e["event_type"] == UL.EVENT_LIFTED]
    assert len(lifted) == 1 and lifted[0]["trials"] == 1 and lifted[0]["stale_s"] == EVERY, lifted
    watch()
    assert len([e for e in read_events(project) if e["event_type"] == UL.EVENT_LIFTED]) == 1, "once"


# =========================================================================== the dispatcher (graph)

def _once(p) -> str:
    from seldon.commands.dispatch import dispatch_group
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _events(p, kind) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _stale_record(seconds_ago: int, resets_in_days: int = 5) -> Path:
    """A refusal recorded `seconds_ago` (real time: a parallel pass's supervisors are other processes) on this test's
    models home, resetting days ahead."""
    from seldon.core import usage_limit as UL
    path = UL.record_path()
    now = datetime.now(timezone.utc)
    rec = {**_week(_iso(now + timedelta(days=resets_in_days))), "recorded_at": _iso(now - timedelta(seconds=seconds_ago)),
           "source": {"project": "/x/factory", "task_id": "d0733a11-0000"}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path


def _age_record(path: Path, seconds: int) -> None:
    """Move every time on the record `seconds` back, as if that long had passed."""
    rec = json.loads(path.read_text(encoding="utf-8"))
    for key in ("recorded_at", "first_recorded_at", "last_trial_at", "last_refused_trial_at"):
        if rec.get(key):
            rec[key] = _iso(datetime.strptime(rec[key], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                            - timedelta(seconds=seconds))
    path.write_text(json.dumps(rec), encoding="utf-8")


def _refusal_tail(tmp_path: Path) -> Path:
    """SEL-147's refused stream with its `resetsAt` moved five days ahead of now, so the refusal is in force."""
    epoch = int((datetime.now(timezone.utc) + timedelta(days=5)).timestamp())
    out = tmp_path / "refused_now.jsonl"
    out.write_text(REFUSED.read_text(encoding="utf-8").replace("1796436000", str(epoch)), encoding="utf-8")
    return out


@pytest.mark.usefixtures("neo4j_available")
def test_the_serial_pass_tries_the_hold_and_a_served_trial_retires_it(tmp_path, neo4j_driver, dc):
    from seldon.core import usage_limit as UL
    p = make_project(tmp_path)
    assert str(UL.record_path()).startswith(str(tmp_path)), "this test's own models home, never the machine's"
    path = _stale_record(2 * EVERY)
    add_task(p, "a")
    ta = register(p, neo4j_driver, dc, "a", "2026-12-12T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    out = _once(p)
    assert "trial" in out, out
    assert [x["task_id"] for x in _events(p, D.EVENT_LAUNCHED)] == [ta]
    assert not path.exists(), "a served trial retires the record"
    lifted = _events(p, UL.EVENT_LIFTED)
    assert len(lifted) == 1, lifted
    assert lifted[0]["trials"] == 1 and lifted[0]["by"] == f"trial_{p.name}_{ta[:8]}"
    assert 2 * EVERY <= lifted[0]["held_s"] <= 2 * EVERY + 600 and lifted[0]["stale_s"] == lifted[0]["held_s"]
    assert list(path.parent.glob(f"{UL.RECORD_FILE}.lifted_*_by_trial_{p.name}_{ta[:8]}"))
    assert task_states(neo4j_driver)["a"] == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_refused_trial_holds_again_and_its_task_is_redriven_only_after_a_later_trial_retires_the_record(
        tmp_path, neo4j_driver, dc):
    from seldon.core import usage_limit as UL
    p = make_project(tmp_path)
    path = _stale_record(2 * EVERY)
    add_task(p, "a", "**Exclusive:** no\n**Touches:** out/a.txt\n")
    add_task(p, "b", "**Exclusive:** no\n**Touches:** out/b.txt\n")
    ta = register(p, neo4j_driver, dc, "a", "2026-12-12T00:00:00Z")
    write_stub(p, {"a": {"result": False, "tail": str(_refusal_tail(tmp_path)), "exit": 1}})

    # Pass 1: the trial is a's launch, and the limit still refuses it.
    _once(p)
    fin = [x for x in _events(p, D.EVENT_FINISHED) if x["task_id"] == ta]
    assert fin and fin[-1]["outcome"] == "usage_limit", fin
    rec = UL.read_record(path)
    assert rec["trials"] == 1 and rec.get("last_refused_trial_at") and "trial" not in rec, rec
    assert task_states(neo4j_driver)["a"] == "blocked"

    # Pass 2, inside the interval: held; a is not redriven and b is not launched.
    tb = register(p, neo4j_driver, dc, "b", "2026-12-12T00:00:01Z")
    out = _once(p)
    assert "usage limit:" in out and "next trial" in out, out
    assert _events(p, "dispatch_redrive") == []
    assert [x["task_id"] for x in _events(p, D.EVENT_LAUNCHED)] == [ta]
    last = D.read_last_pass(p, D.load_dispatch_config(p))
    assert last["outcome"] == "refused" and last["outcome_detail"] == "usage_limit", last

    # Pass 3, an interval later: the trial is b's launch, served; the record is retired. a stays blocked in this
    # pass, whose redrive ran while the record was in force.
    _age_record(path, EVERY + 60)
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}, "b": {"write": {"out/b.txt": "b\n"}}})
    _once(p)
    assert not path.exists()
    lifted = _events(p, UL.EVENT_LIFTED)
    assert len(lifted) == 1 and lifted[0]["trials"] == 2 and lifted[0]["by"] == f"trial_{p.name}_{tb[:8]}", lifted
    assert EVERY <= lifted[0]["stale_s"] < lifted[0]["held_s"], lifted
    assert task_states(neo4j_driver)["b"] == "completed"
    assert _events(p, "dispatch_redrive") == [], "no redrive while the record was in force"

    # Pass 4: the hold is over, so a is redriven and launched.
    _once(p)
    _once(p)
    red = _events(p, "dispatch_redrive")
    assert len(red) == 1 and red[0]["task_id"] == ta and red[0]["stop_reason"] == "usage_limit", red
    assert task_states(neo4j_driver)["a"] == "completed"


@pytest.mark.usefixtures("neo4j_available")
def test_the_parallel_pass_lets_one_trial_launch_through_and_launches_the_rest_once_it_is_served(
        tmp_path, neo4j_driver, dc, monkeypatch):
    from seldon.core import qc
    from seldon.core import usage_limit as UL
    from tests.test_dispatch_parallel import _wait_settled
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    path = _stale_record(2 * EVERY)
    add_task(p, "a", "**Exclusive:** no\n**Touches:** out/a.txt\n")
    add_task(p, "b", "**Exclusive:** no\n**Touches:** out/b.txt\n")
    ta = register(p, neo4j_driver, dc, "a", "2026-12-12T00:00:00Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-12-12T00:00:01Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}, "b": {"write": {"out/b.txt": "b\n"}}})
    out = _once(p)
    assert len(_events(p, D.EVENT_LAUNCHED)) == 1, ("a trial is one launch", out)
    trial = _events(p, D.EVENT_LAUNCHED)[0]["task_id"]
    # The trial's supervisor retires the record and then merges under the pass lease; the next pass waits for that
    # merge to settle, or it is refused for the lease and launches nothing.
    _wait_settled(p, neo4j_driver, [n for n, i in (("a", ta), ("b", tb)) if i == trial])
    assert not path.exists(), "the supervisor of the served trial retired the record"
    _once(p)
    _wait_settled(p, neo4j_driver, ["a", "b"])
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    assert len(_events(p, UL.EVENT_LIFTED)) == 1
