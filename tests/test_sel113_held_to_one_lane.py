"""SEL-113 (AD-037-R9 as amended): a pass whose parallel opt-in does not count runs at one lane and says so.

Filing `a16f4a24` (factory, 2026-12-01): `_pass` refused every pass `parallel_not_opted_in` when `max_parallel > 1` and
the opt-in did not count, which cost factory all dispatch, its own check-ins included, for 57 minutes. R9 says parallel
dispatch *stays at 1* until a project opts in; it does not say the dispatcher stops. The held pass is the parallel
pass's code with a launch cap of 1 (ADDENDUM 01 amendment 1): it classifies and reaps the worktree claims earlier
counting passes launched (R30 landing included) and launches at most one task, and it writes one
`parallel_held_to_one` naming why.

Part B's `own_records` test reads seldon's own `seldon.yaml` against its own register, so a reader change that
withdraws seldon's record fails seldon's gate.
"""
from __future__ import annotations

import os
import shutil
import signal
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import decisions, qc
from seldon.core import stations as Q

SELDON = Path(__file__).resolve().parents[1]
#: How long the reaping test waits for a launched supervisor to finish and release its worktree lease.
SETTLE_CEILING_S = 120
#: How long it waits for the launched session to write its pid and its supervisor to mark the lease `supervising`
#: (`tests/test_dispatch_parallel.py`'s `_wait` default, which the killed-supervisor tests there use).
SESSION_START_CEILING_S = 90
ALL_LIVE = {"a": True, "b": True, "c": True, "d": True, "worktree": True, "all": True}


def _line(days=7):
    return qc.baseline_words({"days": days, "launches": 40, "wait_h_median": 3.4, "wait_h_p80": 6.1, "over_24h": 2,
                              "merged": 30, "merge_blocked": 3, "blocks_per_finish": 3 / 33})


def _rec(rid, statement, date):
    data = {"rationale": {"anchor": "AD-037-R9"}, "scope": ["proj"], "statement": statement, "date": date}
    return SimpleNamespace(id=rid, status="accepted", get=data.get)


#: The three ways an R9 record names a project and does not count (`qc.READING_*`).
NOT_COUNTING = {
    "no_baseline": _rec("proj:OPT-NB", "opted in; no baseline stated", "2026-12-01"),
    "window": _rec("proj:OPT-W", _line(days=1), "2026-12-01"),
    "undated": _rec("proj:OPT-U", _line(), "sometime"),
}


def _project(tmp_path, n=2):
    p = tmp_path / "proj"
    p.mkdir(parents=True)
    config = {"dispatch": {"enabled": True, "max_parallel": n}}
    (p / "seldon.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    return p, config


def _harness(monkeypatch, records):
    monkeypatch.setattr(Q, "stations_live", lambda: dict(ALL_LIVE))
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: list(records))
    emitted, passes = [], []
    monkeypatch.setattr(S, "_emit", lambda _p, _s, kind, payload: emitted.append((kind, payload)))
    monkeypatch.setattr(W, "pass_parallel", lambda *a, **k: passes.append(a[6]) or "parallel")
    return emitted, passes


@pytest.mark.parametrize("problem", sorted(NOT_COUNTING))
def test_a_record_that_does_not_count_holds_the_pass_to_one_lane_and_names_the_record(problem, monkeypatch, tmp_path,
                                                                                    capsys):
    rec = NOT_COUNTING[problem]
    emitted, passes = _harness(monkeypatch, [rec])
    p, config = _project(tmp_path)
    S._pass(p, config, None, None, None, "s1", {"max_parallel": 2}, None, False)
    assert [c["max_parallel"] for c in passes] == [1], "the pass runs, at one lane"
    assert [k for k, _ in emitted] == [qc.EVENT_PARALLEL_HELD_TO_ONE], emitted
    (_, ev), = emitted
    assert ev["max_parallel"] == 2 and ev["held_by"] == "opt_in" and ev["stations_not_live"] == []
    assert any(rec.id in f for f in ev["parallel_findings"]), ev["parallel_findings"]
    err = capsys.readouterr().err
    assert "held to one lane" in err and "refused" not in err, err


def test_a_held_pass_writes_no_refusal(monkeypatch, tmp_path):
    from seldon.core import dispatch as D
    emitted, passes = _harness(monkeypatch, [])
    p, config = _project(tmp_path)
    S._pass(p, config, None, None, None, "s1", {"max_parallel": 2}, None, False)
    assert D.EVENT_REFUSED not in [k for k, _ in emitted] and len(passes) == 1


def test_a_station_not_live_holds_to_one_lane_and_names_it(monkeypatch, tmp_path):
    emitted, passes = _harness(monkeypatch, [_rec("proj:OPT-1", _line(), "2026-12-01")])
    monkeypatch.setattr(Q, "stations_live", lambda: {**ALL_LIVE, "worktree": False, "all": False})
    p, config = _project(tmp_path)
    S._pass(p, config, None, None, None, "s1", {"max_parallel": 2}, None, False)
    (_, ev), = emitted
    assert ev["held_by"] == "stations" and ev["stations_not_live"] == ["worktree"], ev
    assert passes[0]["max_parallel"] == 1


def test_above_the_first_max_with_only_an_opt_in_is_held_to_one_lane(monkeypatch, tmp_path):
    emitted, passes = _harness(monkeypatch, [_rec("proj:OPT-1", _line(), "2026-12-01")])
    p, config = _project(tmp_path, n=3)
    S._pass(p, config, None, None, None, "s1", {"max_parallel": 3}, None, False)
    (_, ev), = emitted
    assert ev["held_by"] == "first_max" and ev["max_parallel"] == 3, ev
    assert any("comparison record" in f for f in ev["parallel_findings"]), ev
    assert passes[0]["max_parallel"] == 1


def test_a_counting_record_goes_to_the_parallel_pass_unheld(monkeypatch, tmp_path):
    emitted, passes = _harness(monkeypatch, [_rec("proj:OPT-1", _line(), "2026-12-01")])
    p, config = _project(tmp_path)
    assert S._pass(p, config, None, None, None, "s1", {"max_parallel": 2}, None, False) == "parallel"
    assert emitted == [] and [c["max_parallel"] for c in passes] == [2]


def test_status_prints_the_held_state(monkeypatch, tmp_path):
    monkeypatch.setattr(Q, "stations_live", lambda: dict(ALL_LIVE))
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [NOT_COUNTING["no_baseline"]])
    p, config = _project(tmp_path)
    hold = S.parallel_hold(p, config)
    assert hold["held_to_one"] is True and hold["line"].startswith("held to one lane"), hold
    assert "launches nothing" not in hold["line"]
    _p1, c1 = _project(tmp_path / "one", n=1)
    assert S.parallel_hold(_p1, c1)["held_to_one"] is False


# ------------------------------------------------------------- ADDENDUM 01 amendment 2: the held pass still reaps


@pytest.mark.usefixtures("neo4j_available")
def test_a_held_pass_reaps_a_worktree_task_whose_supervisor_died(tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    """A held project (no R9 record names the scaffold's `proj`) with a worktree task in flight whose supervisor is
    killed: the next held pass writes `parallel_held_to_one` and blocks the task `holder_gone`, rather than taking
    its claim for an in-place claim in flight and leaving it. The first held pass also launches one task of two."""
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    from seldon.core.events import read_events
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import (RESEARCH_YAML, add_task, make_project, register, run_cli, task_states,
                                         write_stub)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    dc = load_domain_config(RESEARCH_YAML)
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "resources": {"neo4j": {"paths": []}},
                                               "merge_lock_timeout_s": 60, "gate_timeout_s": 60})
    assert not qc.parallel_opted_in(p, yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8")))
    pidfile = tmp_path / "session.pid"
    nonexcl = "**Exclusive:** no\n**Touches:** out/{}/\n"
    add_task(p, "a", nonexcl.format("a"))
    add_task(p, "b", nonexcl.format("b"))
    write_stub(p, {"a": {"pidfile": str(pidfile), "sleep": 60}, "b": {"write": {"out/b/1.txt": "b\n"}}})
    register(p, neo4j_driver, dc, "a", "2026-12-02T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-12-02T00:00:02Z")

    first = run_cli(p, dispatch_group, ["once"])
    assert first.exit_code == 0 and first.output.count("launching") == 1, first.output
    def lease_a() -> dict:
        found = {Path(x["path"]).stem: x["body"] for x in D.worktree_leases(p, {"lease_dir": ".seldon/leases"})}
        assert set(found) == {"a"}, "the held pass launched a in its worktree, and b waits on the one lane"
        return found["a"]

    deadline = time.monotonic() + SESSION_START_CEILING_S
    while not (pidfile.exists() and lease_a().get("supervising")):
        assert time.monotonic() < deadline, f"session start: {lease_a()}"
        time.sleep(0.25)
    session = int(pidfile.read_text())
    sup = lease_a()["pid"]
    os.kill(sup, signal.SIGKILL)
    os.waitpid(sup, 0)

    second = run_cli(p, dispatch_group, ["once"])
    assert second.exit_code == 0, second.output
    events = read_events(p)
    held = [e["payload"] for e in events if e["event_type"] == qc.EVENT_PARALLEL_HELD_TO_ONE]
    assert len(held) == 2 and held[-1]["held_by"] == "opt_in", held
    fins = [e["payload"] for e in events if e["event_type"] == D.EVENT_FINISHED]
    assert fins and fins[-1]["outcome"] == "holder_gone", fins
    assert task_states(neo4j_driver)["a"] == "blocked"
    assert second.output.count("launching") <= 1, second.output
    if D.pid_alive(session):
        os.kill(session, signal.SIGKILL)
    # a's lease is kept, naming its dead holder, for the operator's PID-gated reap (`_reap_stale`); b's must release.
    deadline = time.monotonic() + SETTLE_CEILING_S
    while any(x["held"] and Path(x["path"]).stem != "a"
              for x in D.worktree_leases(p, {"lease_dir": ".seldon/leases"})):
        assert time.monotonic() < deadline, "b's supervisor to settle"
        time.sleep(0.25)


# ------------------------------------------------------------- Part B: seldon's own records


def test_own_records_seldon_yaml_has_no_r9_finding(tmp_path):
    """Part B step 2: `parallel_findings` over this repository's own `seldon.yaml` and register is empty, so a change
    to the reader that withdraws seldon's own record (or leaves it a record that does not count) fails here."""
    config = yaml.safe_load((SELDON / "seldon.yaml").read_text(encoding="utf-8"))
    u = decisions.universe(SELDON, config)
    readings = qc.parallel_readings([r for repo in u.scope_repos() for r in u.records(repo).values()])
    # `parallel_findings` names the repository by the file's directory; a dispatched worktree's is not `seldon`.
    own = tmp_path / "seldon" / "seldon.yaml"
    own.parent.mkdir()
    shutil.copyfile(SELDON / "seldon.yaml", own)
    assert qc.parallel_findings(own, readings) == []
