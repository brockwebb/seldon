"""SEL-208 (AD-034-R38 as amended by AD-034 ADDENDUM 35): the scheduled run on main comes due by the reach table's age,
and a due run is not starved by sessions in flight.

`cc_tasks/2026-12-09_SEL-208_the_scheduled_run_on_main_comes_due_by_the_reach_tables_age_and_a_due_run_is_not_starved_by_sessions_in_flight.md`.
DIAG-008 read the fault: the table's age runs from the commit it was recorded on and only a scheduled run resets it,
while the schedule's anchor is reset by any task's passing whole-suite gate, which records nothing; and nothing in the
launch path read the schedule, so a due run never found a pass with the lanes empty.

In process, on the rule where it lives (AD-041): small git repositories whose commit times are set, the planner's
`scheduled_due` / `scheduled_hold`, `dispatch_gate.maybe_run` and `launch_hold` with the run itself replaced, and the
dispatcher's launch gate (`dispatch._launch_gates`, which both passes read). No Neo4j.

(a) task whole-suite gates passing less than `full_every_s` apart, the table older than `full_every_s` against main's
    head, no session in flight: the run is due, whether or not a task is eligible;
(b) the table older than `max_age_s`: no new launch (the reason printed and recorded once per episode), and the run
    starts on the first pass with none in flight;
(c) a scheduled run of any outcome inside `full_every_s` (a `not_recorded` re-record, a red gate): not due again by the
    table's age, and no hold;
(d) a project with no `record` in its map, or no map: exactly as before.
"""
from __future__ import annotations

import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import read_events

TABLE = "reach/table.json.gz"
DAY = 86400
#: R38's two thresholds as seldon declares them (`full_every_s`) and as the loader defaults them (`full_overdue_s`);
#: `max_age_s` as seldon declares it. The tests read the loaded values, these only build the configuration.
MAX_AGE_S = 2 * DAY
RECORD = {"code_roots": ["pkg", "tests"], "copy_roots": [], "test_roots": ["tests"], "unit_glob": "test_*.py",
          "unit_command": "{python} -m pytest {unit} -q -p no:cacheprovider --junitxml={junit}",
          "workers": 1, "pilot": 1, "progress_s": 1, "unit_timeout_s": 60, "wall_ceiling_s": 600, "retries": 1,
          "exclude": [".git", ".seldon"], "scratch": ".seldon/reach_record"}
SLICES = [{"name": "docs", "paths": ["docs/**"], "tests": "none"}]
#: The dispatch block's required keys, as `tests/dispatch_scaffold.py` sets them (disabled: no pass runs here).
DISPATCH = {"enabled": False, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
            "poll_interval_s": 300, "permission_mode": "bypassPermissions", "stop_file": ".seldon/DISPATCH_STOP",
            "log_dir": "logs/dispatch", "lease_file": ".seldon/dispatch.lock"}


def _git(cwd: Path, *args: str, at: int | None = None) -> str:
    env = dict(os.environ)
    if at is not None:
        stamp = f"@{at} +0000"
        env.update(GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True,
                       env=env)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def _gate_block(*, record: bool = True, cmap: bool = True) -> dict:
    block = {"slices": SLICES, "test_command": "true {tests}"}
    if cmap:
        block["coverage_map"] = {"table": TABLE, "copies": {}, "forced": [], "source_readers": {},
                                 "max_age_s": MAX_AGE_S, **({"record": dict(RECORD)} if record else {})}
    return block


def make_repo(tmp_path: Path, *, age_s: int | None, record: bool = True, cmap: bool = True) -> Path:
    """A project on `main` whose reach table was recorded on its first commit and whose head is `age_s` later by
    commit time (`None`: no table is committed at all)."""
    r = tmp_path / "proj"
    (r / "pkg").mkdir(parents=True)
    (r / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (r / ".gitignore").write_text(".seldon/\nlogs/\n", encoding="utf-8")
    (r / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": {**DISPATCH, "gate_command": "true",
                                                                "gate": _gate_block(record=record, cmap=cmap)}}),
                                   encoding="utf-8")
    t0 = int(datetime.now(timezone.utc).timestamp()) - (age_s or 0) - 3600
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "recorded on", at=t0)
    recorded_on = _git(r, "rev-parse", "HEAD")
    if age_s is not None:
        GR.write_table(r / TABLE, commit=recorded_on, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                       test_roots=["tests"], units={}, source="SEL-208 test")
        _git(r, "add", "-A")
        _git(r, "commit", "-q", "-m", "record: the table", at=t0 + 60)
        (r / "pkg" / "later.py").write_text("X = 1\n", encoding="utf-8")
        _git(r, "add", "-A")
        _git(r, "commit", "-q", "-m", "main moves on", at=t0 + age_s)
    return r


def _cfg(repo: Path) -> dict:
    return D.load_dispatch_config(repo)


def _gcfg(repo: Path) -> dict:
    return _cfg(repo)[GP.CONFIG_KEY]


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _gate(at: datetime, eid: str, *, site: str = "merge_gate", outcome: str = "pass", **extra) -> dict:
    return {"event_type": GP.EVENT_GATE_RUN, "timestamp": _iso(at), "event_id": eid,
            "payload": {"call_site": site, "tier": GP.TIER_FULL, "outcome": outcome, "failed_files": [],
                        "commit": "c" * 40, **extra}}


def _shape_of_2026_12_09(now: datetime) -> list:
    """The record DIAG-008 read: the only scheduled runs are days old, and tasks' whole-suite merge gates passed less
    than `full_every_s` apart, so today's anchor never stood a day."""
    return [_gate(now - timedelta(days=4), "s1", site=GP.CALL_SITE_SCHEDULED),
            _gate(now - timedelta(hours=20), "m1"),
            _gate(now - timedelta(hours=2), "m2")]


def _due(events: list, gcfg: dict, *, idle: bool, now: datetime, reach: dict | None) -> str | None:
    """The question `dispatch_gate.maybe_run` asks on a pass with no session in flight: R38's anchor, then the table's
    age."""
    return GP.scheduled_due(events, gcfg, idle=idle, now=now) or GP.table_age_due(events, gcfg, reach, now=now)


@pytest.fixture
def captured(monkeypatch):
    """`run_scheduled` replaced: the reasons `maybe_run` would have run it for."""
    calls = []

    def fake(project_dir, cfg, why, **kw):
        calls.append(why)
        return {"ok": True}

    monkeypatch.setattr(GATE, "run_scheduled", fake)
    monkeypatch.setattr(S, "_standing_cleared", lambda *a, **k: None)
    return calls


def _events(monkeypatch, events: list) -> None:
    monkeypatch.setattr(GATE, "read_events", lambda project_dir: list(events))


# ================================================================================= (a) due by the table's age

def test_a_the_table_past_full_every_s_makes_the_run_due_on_a_pass_with_none_in_flight(tmp_path, monkeypatch,
                                                                                         captured):
    repo = make_repo(tmp_path, age_s=DAY + 3600)
    gcfg = _gcfg(repo)
    now = datetime.now(timezone.utc)
    events = _shape_of_2026_12_09(now)
    # Today's anchor (the newest passing full gate, 2 h old) says not due, idle or not: the defect DIAG-008 read.
    assert GP.scheduled_due(events, gcfg, idle=True, now=now) is None
    reach = GP.reach_age(repo, gcfg, "main")
    assert reach["age_s"] == DAY + 3600 and reach["untrusted"] is None
    for idle in (True, False):
        why = _due(events, gcfg, idle=idle, now=now, reach=reach)
        assert why is not None and why.startswith(GP.DUE_TABLE_AGE), (idle, why)
    # And through the pass's own call, with a task eligible (not idle).
    _events(monkeypatch, events)
    assert GATE.maybe_run(repo, _cfg(repo), idle=False) is not None
    assert len(captured) == 1 and captured[0].startswith(GP.DUE_TABLE_AGE) and "full_every_s" in captured[0]


def test_a_a_table_younger_than_full_every_s_is_not_due_by_its_age(tmp_path, monkeypatch, captured):
    repo = make_repo(tmp_path, age_s=DAY - 3600)
    now = datetime.now(timezone.utc)
    _events(monkeypatch, _shape_of_2026_12_09(now))
    assert GATE.maybe_run(repo, _cfg(repo), idle=True) is None
    assert captured == []
    assert GATE.launch_hold(repo, _cfg(repo)) is None


def test_a_the_age_is_main_heads_commit_time_less_the_recorded_commits_not_the_wall_clock(tmp_path):
    # The table's commit is far in the past by the wall clock, but main has not moved past it: no fork can meet a
    # stale table, so its age is small (gate_reach.load's clock, with main's head for the fork).
    repo = make_repo(tmp_path, age_s=600)
    reach = GP.reach_age(repo, _gcfg(repo), "main")
    assert reach["age_s"] == 600
    assert reach["head"] == _git(repo, "rev-parse", "HEAD")


# ================================================================ (b) past max_age_s: launches held, the run starts

def test_b_past_max_age_s_no_new_launch_is_made_and_the_hold_is_said_once_per_episode(tmp_path, monkeypatch,
                                                                                     capsys):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    cfg = _cfg(repo)
    now = datetime.now(timezone.utc)
    _events(monkeypatch, _shape_of_2026_12_09(now))
    hold = GATE.launch_hold(repo, cfg)
    assert hold is not None and hold["why"].startswith(GP.HOLD_TABLE_AGE) and "max_age_s" in hold["why"]
    monkeypatch.setattr(S, "_record_and_push", lambda *a, **k: None)
    # The launch gate both passes read refuses, with the other two conditions on a launch holding.
    monkeypatch.setattr(S, "_project_premise_gate", lambda *a, **k: True)
    monkeypatch.setattr(S, "_controls_gate", lambda *a, **k: True)
    assert S._launch_gates(repo, {}, "sess", cfg, False) is False
    err = capsys.readouterr().err
    assert f"refused: {S.REFUSED_SCHEDULED_RUN_HELD}" in err and "max_age_s" in err
    held = [e for e in read_events(repo) if e.get("event_type") == D.EVENT_REFUSED]
    assert len(held) == 1
    assert held[0]["payload"]["reason"] == S.REFUSED_SCHEDULED_RUN_HELD
    assert held[0]["payload"]["recorded_on"] == GR.read_table(repo / TABLE).commit
    # A second held pass of the same episode prints again and records nothing new.
    assert S._launch_gates(repo, {}, "sess", cfg, False) is False
    assert len([e for e in read_events(repo) if e.get("event_type") == D.EVENT_REFUSED]) == 1
    # A dry run observes: it says the hold and records nothing.
    assert S._launch_gates(repo, {}, "sess", cfg, True) is False
    assert len([e for e in read_events(repo) if e.get("event_type") == D.EVENT_REFUSED]) == 1


def test_b_the_run_starts_on_the_first_pass_with_none_in_flight(tmp_path, monkeypatch, captured):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    now = datetime.now(timezone.utc)
    _events(monkeypatch, _shape_of_2026_12_09(now))
    # A task is eligible: the run still starts (past max_age_s, as past full_overdue_s).
    assert GATE.maybe_run(repo, _cfg(repo), idle=False) is not None
    assert len(captured) == 1 and captured[0].startswith(GP.DUE_TABLE_AGE) and "max_age_s" in captured[0]


def test_b_launches_resume_once_the_scheduled_run_is_on_record(tmp_path, monkeypatch):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    now = datetime.now(timezone.utc)
    _events(monkeypatch, _shape_of_2026_12_09(now) + [_gate(now - timedelta(minutes=5), "s2",
                                                            site=GP.CALL_SITE_SCHEDULED)])
    assert GATE.launch_hold(repo, _cfg(repo)) is None
    monkeypatch.setattr(S, "_project_premise_gate", lambda *a, **k: True)
    monkeypatch.setattr(S, "_controls_gate", lambda *a, **k: True)
    assert S._launch_gates(repo, {}, "sess", _cfg(repo), False) is True


def test_b_a_table_the_planner_cannot_read_holds_as_a_stale_one(tmp_path, monkeypatch):
    # coverage_map_missing makes every plan full, as coverage_map_stale does; the run records a missing table.
    repo = make_repo(tmp_path, age_s=None)
    gcfg = _gcfg(repo)
    reach = GP.reach_age(repo, gcfg, "main")
    assert reach["age_s"] is None and reach["untrusted"]
    now = datetime.now(timezone.utc)
    events = _shape_of_2026_12_09(now)
    assert GP.scheduled_hold(events, gcfg, reach, now=now).startswith(GP.HOLD_TABLE_AGE)
    assert _due(events, gcfg, idle=False, now=now, reach=reach).startswith(GP.DUE_TABLE_AGE)


# ================================================== (c) a scheduled run of any outcome inside full_every_s

@pytest.mark.parametrize("outcome, extra", [
    ("pass", {}),                                   # the gate passed and the re-record was `not_recorded`
    ("fail", {}),                                   # the gate was red: no table is written
    ("timeout", {}),
])
def test_c_a_scheduled_run_of_any_outcome_inside_full_every_s_is_not_due_again_by_the_tables_age(
        tmp_path, monkeypatch, captured, outcome, extra):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    now = datetime.now(timezone.utc)
    events = _shape_of_2026_12_09(now) + [_gate(now - timedelta(hours=1), "s2", site=GP.CALL_SITE_SCHEDULED,
                                                 outcome=outcome, **extra)]
    gcfg = _gcfg(repo)
    reach = GP.reach_age(repo, gcfg, "main")
    for idle in (True, False):
        assert _due(events, gcfg, idle=idle, now=now, reach=reach) is None, (outcome, idle)
    assert GP.scheduled_hold(events, gcfg, reach, now=now) is None
    _events(monkeypatch, events)
    assert GATE.maybe_run(repo, _cfg(repo), idle=True) is None
    assert GATE.launch_hold(repo, _cfg(repo)) is None
    assert captured == []


def test_c_past_full_every_s_since_that_run_the_tables_age_makes_it_due_again(tmp_path):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    now = datetime.now(timezone.utc)
    gcfg = _gcfg(repo)
    events = [_gate(now - timedelta(seconds=gcfg["full_every_s"] + 60), "s2", site=GP.CALL_SITE_SCHEDULED,
                    outcome="pass"), _gate(now - timedelta(hours=1), "m3")]
    reach = GP.reach_age(repo, gcfg, "main")
    assert _due(events, gcfg, idle=False, now=now, reach=reach).startswith(GP.DUE_TABLE_AGE)
    assert GP.scheduled_hold(events, gcfg, reach, now=now).startswith(GP.HOLD_TABLE_AGE)


# ======================================================================== (d) no record, or no map: as before

@pytest.mark.parametrize("record, cmap", [(False, True), (False, False)])
def test_d_a_project_with_no_record_or_no_map_is_scheduled_exactly_as_before(tmp_path, monkeypatch, captured,
                                                                             record, cmap):
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600 if cmap else None, record=record, cmap=cmap)
    gcfg = _gcfg(repo)
    assert GP.reach_age(repo, gcfg, "main") is None
    now = datetime.now(timezone.utc)
    shapes = [[], _shape_of_2026_12_09(now),
              [_gate(now - timedelta(seconds=gcfg["full_every_s"] + 60), "s1", site=GP.CALL_SITE_SCHEDULED)],
              [_gate(now - timedelta(seconds=gcfg["full_overdue_s"] + 60), "s1", site=GP.CALL_SITE_SCHEDULED)]]
    for events in shapes:
        for idle in (True, False):
            assert (_due(events, gcfg, idle=idle, now=now, reach=None)
                    == GP.scheduled_due(events, gcfg, idle=idle, now=now))
        assert GP.scheduled_hold(events, gcfg, None, now=now) is None
    _events(monkeypatch, _shape_of_2026_12_09(now))
    assert GATE.maybe_run(repo, _cfg(repo), idle=False) is None
    assert GATE.launch_hold(repo, _cfg(repo)) is None
    assert captured == []


# ===================================================================================== status shows the table's age

def test_status_shows_the_tables_recorded_commit_and_age_beside_the_full_gate(tmp_path):
    repo = make_repo(tmp_path, age_s=DAY + 3600)
    got = S._reach_table_age(repo, _cfg(repo))
    assert got["recorded_on"] == GR.read_table(repo / TABLE).commit
    assert got["age_s"] == DAY + 3600
    assert got["full_every_s"] == _gcfg(repo)["full_every_s"] and got["max_age_s"] == MAX_AGE_S
    line = S._reach_table_line(got)
    assert got["recorded_on"][:10] in line and "max_age_s" in line
    no_record = make_repo(tmp_path / "b", age_s=DAY, record=False)
    assert S._reach_table_age(no_record, _cfg(no_record)) is None
