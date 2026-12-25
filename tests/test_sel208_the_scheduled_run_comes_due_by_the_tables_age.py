"""SEL-208 (AD-034-R38), as AD-034 ADDENDUM 54 (SEL-297) left it: the reach table's age is read and shown, and makes no
run on main due.

SEL-208 had made it due, since DIAG-008 found a table no run ever re-recorded: a task's whole-suite gate moved the
schedule's anchor and recorded nothing. Merge gates are bounded now (ADDENDUM 51), so nothing but main's own run moves it.

In process, on the rule where it lives (AD-041): small git repositories whose commit times are set, and
`dispatch_gate.due` and `maybe_run` with the run itself replaced. No Neo4j.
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


# ======================================================================= the table's age makes no run due (SEL-297)

@pytest.mark.parametrize("age_s", [DAY + 3600, MAX_AGE_S + 3600, 30 * DAY, None])
def test_the_tables_age_makes_no_run_due(tmp_path, monkeypatch, captured, age_s):
    """Amendment 54.1 of AD-034-R38: "The reach table's age makes no run due." Nor does a table that is not there: a
    gate that needed it says so in `owed`, and that landing does."""
    repo = make_repo(tmp_path, age_s=age_s)
    now = datetime.now(timezone.utc)
    _events(monkeypatch, _shape_of_2026_12_09(now))
    for idle in (True, False):
        assert GATE.due(repo, _cfg(repo), idle=idle) is None
        assert GATE.maybe_run(repo, _cfg(repo), idle=idle) is None
    assert captured == []


def test_what_still_makes_it_due_is_the_newest_full_gates_age(tmp_path, monkeypatch, captured):
    repo = make_repo(tmp_path, age_s=60)
    gcfg = _gcfg(repo)
    now = datetime.now(timezone.utc)
    for past, idle, why in (("full_every_s", True, "due: "), ("full_overdue_s", False, "overdue: ")):
        _events(monkeypatch, [_gate(now - timedelta(seconds=gcfg[past] + 60), "s1", site=GP.CALL_SITE_SCHEDULED)])
        assert GATE.maybe_run(repo, _cfg(repo), idle=idle) is not None
        assert captured[-1].startswith(why)


def test_a_the_age_is_main_heads_commit_time_less_the_recorded_commits_not_the_wall_clock(tmp_path):
    # The table's commit is far in the past by the wall clock, but main has not moved past it: no fork can meet a
    # stale table, so its age is small (gate_reach.load's clock, with main's head for the fork).
    repo = make_repo(tmp_path, age_s=600)
    reach = GP.reach_age(repo, _gcfg(repo), "main")
    assert reach["age_s"] == 600
    assert reach["head"] == _git(repo, "rev-parse", "HEAD")


# ==================================================================================== an old table holds no launch

def test_b_past_max_age_s_launches_go_on(tmp_path, monkeypatch):
    """SEL-293 (AD-034 ADDENDUM 51, Amendment 51.3) ended the hold: a stale table still chooses a bounded set."""
    repo = make_repo(tmp_path, age_s=MAX_AGE_S + 3600)
    _events(monkeypatch, _shape_of_2026_12_09(datetime.now(timezone.utc)))
    monkeypatch.setattr(S, "_project_premise_gate", lambda *a, **k: True)
    monkeypatch.setattr(S, "_controls_gate", lambda *a, **k: True)
    assert S._launch_gates(repo, {}, "sess", _cfg(repo), False) is True
    assert [e for e in read_events(repo) if e.get("event_type") == D.EVENT_REFUSED] == []


# ===================================================================================== status shows the table's age

def test_status_shows_the_tables_recorded_commit_and_age_beside_the_full_gate(tmp_path):
    repo = make_repo(tmp_path, age_s=DAY + 3600)
    got = S._reach_table_age(repo, _cfg(repo))
    assert got["recorded_on"] == GR.read_table(repo / TABLE).commit
    assert got["age_s"] == DAY + 3600
    assert got["redraw_s"] == _gcfg(repo)["reach_redraw_s"]
    line = S._reach_table_line(got)
    assert got["recorded_on"][:10] in line and "draws it whole again after" in line
    no_record = make_repo(tmp_path / "b", age_s=DAY, record=False)
    assert S._reach_table_age(no_record, _cfg(no_record)) is None
