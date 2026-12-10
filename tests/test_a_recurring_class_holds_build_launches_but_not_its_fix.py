"""SEL-213 (AD-034 ADDENDUM 36): when one failure class recurs `count` times inside `window_h` hours in a repository,
the dispatcher holds that repository's ordinary build launches, lets the recurring-fix class (SEL-162), finished work
waiting to land (SEL-142) and the coordination lane (SEL-054) through, and says so once per change in the pass record.

The hold is criterion c19, set after `fifo` in `evaluate_queue`, so both passes and every status view see it. It adds
a stop and lifts none: the stop file, c13/c15 holds and blocks are untouched. Planted register and planted queues
only; no graph. The replay over the after-action window is `docs/evidence/recurring_class_hold/replay.py`.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.core import dispatch as D
from seldon.core import fix_first as FF
from seldon.core import recurring_hold as RH

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
KEY = "kind:regate:fail"
FIX_LINE = f"{KEY} | seen before: 4 (A-1, A-2) | cause: c (record: x.md:1) | change: removes the cause"
LANE = {"name_pattern": r"^OODA-", "_re": re.compile(r"^OODA-")}


def _at(hours_ago: float) -> str:
    return (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _class(cid: str, instances: list[tuple[str, str, float]], *, keys=None, in_place_h=None, candidate=False) -> dict:
    """A failure class whose instances are `(repo, code, hours ago)`."""
    il = [{"repo": r, "code": c, "line": n, "at": _at(h), "key": cid} for n, (r, c, h) in enumerate(instances)]
    return {"id": cid, "keys": keys or [cid], "instance_tasks": len({(r, c) for r, c, _ in instances}),
            "instance_list": il, "candidate": candidate,
            "cause": None if in_place_h is None else {"filed": _at(in_place_h + 1), "in_place": _at(in_place_h)}}


def _register(path: Path, classes: list[dict]) -> Path:
    path.write_text(json.dumps({"generated": _at(0), "classes": classes}))
    return path


def _recurring(repo: str = "proj", n: int = 3, hours_ago: float = 1.0) -> dict:
    return _class(KEY, [(repo, f"T-{i}", hours_ago + i) for i in range(n)])


def _cfg(reg: Path | None, *, count: int = 3, window_h: float = 24, scope: str = RH.SCOPE_REPOSITORY,
         hold: bool = True) -> dict:
    fx = FF.load({"min_seen": 2, **({"register": str(reg)} if reg else {})}, base=Path("/"))
    cfg = {FF.KEY: fx, RH.KEY: None}
    if hold:
        cfg[RH.KEY] = RH.load({"count": count, "window_h": window_h, "scope": scope}, fx)
    return cfg


def _task(tmp: Path, name: str, failure_class: str | None = None) -> str:
    rel = f"cc_tasks/{name}.md"
    (tmp / "cc_tasks").mkdir(exist_ok=True)
    head = f"**Failure class:** {failure_class}\n" if failure_class else ""
    (tmp / rel).write_text(f"# {name}\n\n**Status:** proposed\n**Spend:** 1M tokens\n{head}\n## Part A\n\nwork\n")
    return rel


def _row(tmp: Path, task_id: str, created_at: str, *, name: str | None = None, line: str | None = None,
         eligible: bool = True) -> dict:
    criteria = {"c8": {"enabled": True, "stop_file_present": False, "ok": True}}
    return {"task_id": task_id, "created_at": created_at, "name": name or task_id,
            "source_file": _task(tmp, task_id, line), "candidate": True, "eligible": eligible,
            "criteria": criteria, "failed": [] if eligible else ["c13"]}


def _queue(tmp: Path) -> list[dict]:
    """Two ordinary builds, a fix for the recurring class, a finished branch waiting to land and a lane task."""
    return [_row(tmp, "build1", "2026-12-01T00:00:00Z"), _row(tmp, "build2", "2026-12-01T01:00:00Z"),
            _row(tmp, "fix", "2026-12-02T00:00:00Z", line=FIX_LINE),
            _row(tmp, "kept", "2026-12-03T00:00:00Z"),
            _row(tmp, "lane", "2026-12-04T00:00:00Z", name="OODA-9")]


def _pass(tmp: Path, cfg: dict, rows: list[dict], *, first=("kept",), now=NOW):
    """`evaluate_queue`'s tail: the fix class, the order, then the hold over the ordered rows."""
    from seldon.commands import dispatch as CD
    fixes = FF.annotate(rows, tmp, cfg.get(FF.KEY))
    ordered = D.fifo(rows, LANE, first=set(first), fixes=fixes)
    CD._recurring_hold(tmp, cfg, ordered, exempt=set(first) | fixes, lane=LANE, repo="proj", now=now)
    return ordered


def _eligible(rows) -> list[str]:
    return [r["task_id"] for r in rows if r["eligible"]]


# ======================================================================================== the hold

def test_a_class_recurring_count_times_in_the_window_holds_every_ordinary_build(tmp_path):
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    assert set(_eligible(rows)) == {"lane", "kept", "fix"}
    held = {r["task_id"]: r for r in rows if not r["eligible"]}
    assert set(held) == {"build1", "build2"}
    c19 = held["build1"]["criteria"][RH.CRITERION]
    assert c19["ok"] is False and [c["id"] for c in c19["classes"]] == [KEY] and c19["classes"][0]["count"] == 3
    assert "c19" in held["build1"]["failed"] and D.first_refusal_reason(held["build1"]) == RH.REASON


def test_the_fix_finished_work_and_the_lane_launch_in_the_same_pass(tmp_path):
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    assert [r["task_id"] for r in rows][:3] == ["lane", "kept", "fix"]
    running = []
    res = {"neo4j": {"paths": []}}
    plan = D.plan_launches([{"task_id": t, "concurrency": D.parse_concurrency("no", f"a/{t}/**", res)}
                            for t in _eligible(rows)], running, 4, res)
    assert set(plan["launch"]) == {"lane", "kept", "fix"}


def test_below_count_or_outside_the_window_nothing_is_held(tmp_path):
    reg = _register(tmp_path / "r.json", [_recurring(n=2), _class("old", [("proj", f"O-{i}", 30 + i)
                                                                              for i in range(5)])])
    rows = _pass(tmp_path, _cfg(reg), _queue(tmp_path))
    assert set(_eligible(rows)) == {"build1", "build2", "fix", "kept", "lane"}
    assert all(RH.CRITERION not in r["criteria"] for r in rows)


def test_one_task_failing_many_times_is_one_recurrence(tmp_path):
    """The count is the class's distinct tasks inside the window, the register's own `instance_tasks` measure."""
    reg = _register(tmp_path / "r.json", [_class(KEY, [("proj", "T-1", h) for h in (1, 2, 3, 4)])])
    assert set(_eligible(_pass(tmp_path, _cfg(reg), _queue(tmp_path)))) >= {"build1", "build2"}


def test_a_candidate_group_never_holds(tmp_path):
    """FAC-272: a candidate group is not a failure class (SEL-162's replay: 10 of 15 refused claims were one)."""
    reg = _register(tmp_path / "r.json", [{**_recurring(), "candidate": True}])
    assert set(_eligible(_pass(tmp_path, _cfg(reg), _queue(tmp_path)))) >= {"build1", "build2"}


def test_scope_repository_counts_only_this_repositorys_instances(tmp_path):
    reg = _register(tmp_path / "r.json", [_recurring(repo="factory")])
    rows = _pass(tmp_path, _cfg(reg, scope=RH.SCOPE_REPOSITORY), _queue(tmp_path))
    assert "build1" in _eligible(rows)
    rows = _pass(tmp_path, _cfg(reg, scope=RH.SCOPE_ALL), _queue(tmp_path))
    assert "build1" not in _eligible(rows)


def test_the_hold_ends_by_code_when_the_count_falls_below(tmp_path):
    reg = _register(tmp_path / "r.json", [_recurring(hours_ago=20)])     # instances at 20, 21, 22 h ago
    st = RH.evaluate(FF.read_register(reg), _cfg(reg)[RH.KEY], "proj", NOW)
    assert [c["id"] for c in st["held"]] == [KEY]
    later = RH.evaluate(FF.read_register(reg), _cfg(reg)[RH.KEY], "proj", NOW + timedelta(hours=2.5))
    assert later["held"] == [] and later["classes"][KEY]["count"] == 2     # the one 22 h before NOW has left


def test_the_hold_ends_by_code_when_a_fix_has_merged(tmp_path):
    """`cause.in_place`, when the cause's fix took effect: instances before it no longer count."""
    cls = _class(KEY, [("proj", f"T-{i}", 2 + i) for i in range(3)], in_place_h=1)
    st = RH.evaluate(FF.read_register(_register(tmp_path / "r.json", [cls])), _cfg(tmp_path / "r.json")[RH.KEY],
                     "proj", NOW)
    assert st["held"] == []
    assert st["classes"][KEY]["count"] == 0 and st["classes"][KEY]["count_before_fix"] == 3


def test_a_fix_that_did_not_hold_is_held_again_on_the_recurrences_after_it(tmp_path):
    cls = _class(KEY, [("proj", f"T-{i}", 1 + i * 0.1) for i in range(3)] + [("proj", "T-9", 10)], in_place_h=5)
    st = RH.evaluate(FF.read_register(_register(tmp_path / "r.json", [cls])), _cfg(tmp_path / "r.json")[RH.KEY],
                     "proj", NOW)
    assert [c["id"] for c in st["held"]] == [KEY] and st["held"][0]["count"] == 3


# ======================================================================================== the pass record

def _records(tmp):
    from seldon.core.events import read_events
    return [e["payload"] for e in read_events(tmp) if e["event_type"] == RH.EVENT]


def _project(tmp: Path) -> None:
    (tmp / "seldon.yaml").write_text("project: t\n")


def test_the_record_is_written_once_when_the_hold_starts_and_never_while_nothing_changes(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    for _ in range(3):
        rows = _pass(tmp_path, cfg, _queue(tmp_path))
        CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    recs = _records(tmp_path)
    assert len(recs) == 1
    r = recs[0]
    assert r["state"] == RH.STATE_STARTED and r["count"] == 3 and r["window_h"] == 24
    assert [c["id"] for c in r["classes"]] == [KEY] and r["classes"][0]["count"] == 3
    assert sorted(t["task_id"] for t in r["tasks_held"]) == ["build1", "build2"]


def test_a_change_in_the_tasks_held_is_one_record(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    rows = _pass(tmp_path, cfg, _queue(tmp_path) + [_row(tmp_path, "build3", "2026-12-05T00:00:00Z")])
    CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    recs = _records(tmp_path)
    assert [r["state"] for r in recs] == [RH.STATE_STARTED, RH.STATE_CHANGED]
    assert "build3" in [t["task_id"] for t in recs[1]["tasks_held"]]


@pytest.mark.parametrize("ended_by", ["count", "fix"])
def test_the_record_says_which_ended_the_hold(tmp_path, ended_by):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    reg = _register(tmp_path / "r.json", [_recurring(hours_ago=20)])
    cfg = _cfg(reg)
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    later = NOW
    if ended_by == "count":
        later = NOW + timedelta(hours=3)
    else:
        cls = _recurring(hours_ago=20)
        cls["cause"] = {"filed": _at(2), "in_place": _at(1)}
        _register(reg, [cls])
    rows = _pass(tmp_path, cfg, _queue(tmp_path), now=later)
    assert set(_eligible(rows)) >= {"build1", "build2"}
    CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=later)
    recs = _records(tmp_path)
    assert [r["state"] for r in recs] == [RH.STATE_STARTED, RH.STATE_ENDED]
    end = recs[1]["ended"][0]
    assert end["id"] == KEY
    assert end["reason"] == (RH.END_COUNT_BELOW if ended_by == "count" else RH.END_FIX_MERGED)
    if ended_by == "fix":
        assert end["in_place"] == _at(1)


def test_no_record_on_a_dry_run(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    assert CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=True, repo="proj", now=NOW) is None
    assert _records(tmp_path) == []


# ======================================================================================== without the key, unreadable

def test_a_project_without_the_key_launches_exactly_as_before(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]), hold=False)
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    assert set(_eligible(rows)) == {"build1", "build2", "fix", "kept", "lane"}
    assert all(RH.CRITERION not in r["criteria"] for r in rows)
    assert CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW) is None
    assert _records(tmp_path) == []


def test_an_unreadable_register_launches_as_before_and_is_named_once(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    cfg = _cfg(tmp_path / "absent.json")
    for _ in range(2):
        rows = _pass(tmp_path, cfg, _queue(tmp_path))
        assert set(_eligible(rows)) == {"build1", "build2", "fix", "kept", "lane"}
        assert all(RH.CRITERION not in r["criteria"] for r in rows)
        CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    recs = _records(tmp_path)
    assert len(recs) == 1 and recs[0]["state"] == RH.STATE_UNREADABLE and "absent.json" in recs[0]["error"]


# ======================================================================================== it lifts nothing

def test_the_hold_never_writes_or_removes_the_stop_file_and_leaves_other_holds(tmp_path):
    from seldon.commands import dispatch as CD
    _project(tmp_path)
    stop = tmp_path / "STOP"
    stop.write_text("his\n")
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    queue = _queue(tmp_path)
    queue[2] = _row(tmp_path, "fix", "2026-12-02T00:00:00Z", line=FIX_LINE, eligible=False)   # a c13 hold on the fix
    queue[2]["criteria"]["c13"] = {"ok": False}
    rows = _pass(tmp_path, cfg, queue)
    CD._recurring_hold_records(tmp_path, "s1", cfg, rows, dry_run=False, repo="proj", now=NOW)
    assert stop.read_text() == "his\n"
    fix = next(r for r in rows if r["task_id"] == "fix")
    assert fix["eligible"] is False and fix["failed"] == ["c13"] and RH.CRITERION not in fix["criteria"]
    # A pass with no hold does not create one either.
    stop.unlink()
    rows = _pass(tmp_path, _cfg(_register(tmp_path / "r2.json", [])), _queue(tmp_path))
    assert not stop.exists()


def test_a_held_task_is_not_counted_as_stuck(tmp_path):
    """The hold has its own record, one per change; a stuck streak per held task would be the per-pass line again."""
    from seldon.commands import dispatch as CD
    cfg = _cfg(_register(tmp_path / "r.json", [_recurring()]))
    rows = _pass(tmp_path, cfg, _queue(tmp_path))
    assert set(CD._stuck_refusals(rows)) == set()


# ======================================================================================== configuration

def test_the_key_is_validated_at_load(tmp_path):
    fx = FF.load({"min_seen": 2, "register": "r.json"}, base=tmp_path)
    assert RH.load(None, fx) is None
    ok = RH.load({"count": 4, "window_h": 12}, fx)
    assert ok["count"] == 4 and ok["window_h"] == 12 and ok["scope"] == RH.SCOPE_DEFAULT
    assert RH.load(ok, fx) == ok                     # a second load of its own output (SEL-074's trap)
    for bad, word in [({"count": 1, "window_h": 1}, "count"), ({"count": True, "window_h": 1}, "count"),
                      ({"count": 3, "window_h": 0}, "window_h"), ({"count": 3}, "window_h"),
                      ({"count": 3, "window_h": 1, "scope": "x"}, "scope"),
                      ({"count": 3, "window_h": 1, "extra": 1}, "unknown"), ([], "mapping")]:
        with pytest.raises(RH.RecurringHoldConfigError, match=word):
            RH.load(bad, fx)
    with pytest.raises(RH.RecurringHoldConfigError, match="recurring_fix_first"):
        RH.load({"count": 3, "window_h": 1}, None)
    with pytest.raises(RH.RecurringHoldConfigError, match="register"):
        RH.load({"count": 3, "window_h": 1}, FF.load({"min_seen": 2}, base=tmp_path))


def test_seldon_sets_the_hold_in_its_own_configuration():
    root = Path(__file__).resolve().parents[1]
    block = yaml.safe_load((root / "seldon.yaml").read_text())["dispatch"][RH.KEY]
    cfg = D.load_dispatch_config(root)
    assert cfg[RH.KEY]["count"] == block["count"] and cfg[RH.KEY]["window_h"] == block["window_h"]
    assert cfg[RH.KEY]["scope"] == block.get("scope", RH.SCOPE_DEFAULT)


def test_the_reader_keeps_what_a_window_needs_and_judges_as_before(tmp_path):
    reg = FF.read_register(_register(tmp_path / "r.json", [_recurring(), {**_recurring(), "id": "cand",
                                                                             "keys": ["cand"], "candidate": True}]))
    assert [c["id"] for c in reg["classes"]] == [KEY]
    assert reg["classes"][0]["instances"][0] == {"repo": "proj", "code": "T-0", "at": _at(1)}
    assert reg["keys"][KEY] == {"id": KEY, "tasks": 3}
