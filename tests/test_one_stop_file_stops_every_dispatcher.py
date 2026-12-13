"""SEL-237 Part B: a verb that shows and retires the usage-limit record, and one stop file for every dispatcher on
the machine (AD-038 ADDENDUM 28).

Once a served trial retires the record (Part A), the record can no longer pause the machine; on 2026-12-13 it was
used as "the pause switch" (factory FCT-24, lines 112 and 113). So the machine gets a declared stop: `DISPATCH_STOP`
beside the record, read by every pass where it reads the project's own `dispatch.stop_file`.

Every test works on a models home of its own, never the machine's `~/.local/share/seldon/`.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from seldon.core import dispatch as D
from seldon.core.events import read_events
from tests.dispatch_scaffold import add_task, make_project, register, run_cli, write_stub
from tests.test_a_usage_limit_hold_is_tried_and_retired import _iso, _week


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def home(tmp_path, monkeypatch):
    from tests.models_fixture import write_models_home
    h = write_models_home(tmp_path / "mh")
    monkeypatch.setenv("SELDON_MODELS_HOME", str(h))
    return h


def _verb(p, *argv):
    from seldon.commands.dispatch import dispatch_group
    return run_cli(p, dispatch_group, ["usage-limit", *argv])


def _record(seconds_ago: int = 600):
    from seldon.core import usage_limit as UL
    path = UL.record_path()
    now = datetime.now(timezone.utc)
    rec = {**_week(_iso(now + timedelta(days=5))), "recorded_at": _iso(now - timedelta(seconds=seconds_ago)),
           "source": {"project": "/x/factory", "task_id": "d0733a11-0000"}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path


def test_the_machine_stop_file_lives_beside_the_record(home):
    from seldon.core import usage_limit as UL
    assert UL.stop_path() == UL.record_path().parent / "DISPATCH_STOP"
    assert UL.STOP_FILE == "DISPATCH_STOP"


def test_the_verb_says_there_is_no_record(tmp_path, home):
    p = make_project(tmp_path)
    res = _verb(p)
    assert res.exit_code == 0, res.output
    assert "no usage-limit record" in res.output


def test_the_verb_shows_the_record_its_reset_who_read_it_and_its_trials(tmp_path, home):
    p = make_project(tmp_path)
    path = _record()
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec.update({"trials": 3, "last_refused_trial_at": rec["recorded_at"]})
    path.write_text(json.dumps(rec), encoding="utf-8")
    res = _verb(p)
    assert res.exit_code == 0, res.output
    for want in ("seven_day", rec["resets_at"], "factory d0733a11", "trials: 3", "next trial"):
        assert want in res.output, (want, res.output)
    assert path.exists(), "showing it changes nothing"


def test_lift_needs_a_reason(tmp_path, home):
    p = make_project(tmp_path)
    path = _record()
    res = _verb(p, "--lift")
    assert res.exit_code != 0 and "--reason" in res.output, res.output
    assert path.exists()


def test_lift_retires_the_record_by_the_actor_and_writes_the_event_with_the_reason(tmp_path, home, monkeypatch):
    from seldon.core import usage_limit as UL
    monkeypatch.setenv("SELDON_ACTOR", "desktop")
    p = make_project(tmp_path)
    path = _record(seconds_ago=7200)
    res = _verb(p, "--lift", "--reason", "the plan was reset at 12:00 EST")
    assert res.exit_code == 0, res.output
    assert not path.exists()
    moved = list(path.parent.glob(f"{UL.RECORD_FILE}.lifted_*_by_desktop"))
    assert len(moved) == 1, list(path.parent.iterdir())
    assert str(moved[0]) in res.output and "retired" in res.output, res.output
    ev = [e["payload"] for e in read_events(p) if e["event_type"] == UL.EVENT_LIFTED]
    assert len(ev) == 1, ev
    assert ev[0]["by"] == "desktop" and ev[0]["reason"] == "the plan was reset at 12:00 EST"
    assert 7200 <= ev[0]["held_s"] <= 7800 and ev[0]["trials"] == 0 and ev[0]["stale_s"] is None, ev[0]
    again = _verb(p, "--lift", "--reason", "twice")
    assert again.exit_code == 0 and "no usage-limit record" in again.output, again.output


@pytest.mark.usefixtures("neo4j_available")
def test_the_machine_stop_file_stops_a_pass_with_the_stop_line_and_its_path(tmp_path, neo4j_driver, dc):
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import usage_limit as UL
    p = make_project(tmp_path)
    stop = UL.stop_path()
    assert str(stop).startswith(str(tmp_path)), "this test's own models home"
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-12T00:00:00Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    stop.parent.mkdir(parents=True, exist_ok=True)
    stop.write_text("paused by hand\n", encoding="utf-8")
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert f"dispatch is stop_file; nothing evaluated ({stop})" in res.output, res.output
    assert [e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED] == []
    last = D.read_last_pass(p, D.load_dispatch_config(p))
    assert last["outcome"] == "stopped" and last["outcome_detail"] == "stop_file", last
    observed = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_OBSERVED_STOP]
    assert len(observed) == 1 and observed[0]["stop_file"] == str(stop), observed

    status = run_cli(p, dispatch_group, ["status", "--json"])
    body = json.loads(status.output)
    assert body["machine_stop_file"] == str(stop) and body["machine_stop_file_present"] is True, body
    text = run_cli(p, dispatch_group, ["status"]).output
    assert f"machine stop : {stop} PRESENT" in text, text

    stop.unlink()
    res = run_cli(p, dispatch_group, ["once"])
    assert len([e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]) == 1, res.output


def test_the_projects_own_stop_file_still_stops_and_the_machine_s_is_named_absent(tmp_path, home):
    from seldon.core import usage_limit as UL
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    assert D.present_stop(p, cfg) is None
    own = D.config_path(p, cfg["stop_file"])
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text("x", encoding="utf-8")
    assert D.present_stop(p, cfg) == own
    own.unlink()
    UL.stop_path().parent.mkdir(parents=True, exist_ok=True)
    UL.stop_path().write_text("x", encoding="utf-8")
    assert D.present_stop(p, cfg) == UL.stop_path()
