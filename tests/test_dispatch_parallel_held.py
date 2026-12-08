"""QC-001 Part G (AD-037-R9): parallel dispatch stays at `max_parallel: 1` in every project until R6's stations and
the dispatcher's disk preflight are live; a project opts in only by an accepted register record anchored at
AD-037-R9 that names it in its scope.

The portfolio test reads every `seldon.yaml` with a `dispatch:` block beside this repository (the operator's GitHub
root): it is the check that fails when one is raised above 1 without the record.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from seldon.core import decisions, qc

SELDON = Path(__file__).resolve().parents[1]


#: SEL-083 (REVIEW-006 F-06): an opt-in record's statement carries the baseline line `seldon dispatch status` prints.
BASELINE_LINE = ("last 7 days: 40 launch(es), wait median 3.4 h, p80 6.1 h, 2 over 24 h; 30 merged, "
                 "3 merge-blocked (9% of finishes)")


def _rec(rid, anchor, scope, status="accepted", statement=BASELINE_LINE, date="2026-12-01"):
    data = {"rationale": {"anchor": anchor}, "scope": scope, "statement": statement, "date": date}
    return SimpleNamespace(id=rid, status=status, get=data.get)


def _yaml(tmp_path, repo, block):
    p = tmp_path / repo / "seldon.yaml"
    p.parent.mkdir(parents=True)
    p.write_text(yaml.safe_dump({"dispatch": block}), encoding="utf-8")
    return p


def test_above_one_without_an_opt_in_record_is_a_finding_and_with_one_is_not(tmp_path):
    p = _yaml(tmp_path, "proj", {"enabled": True, "max_parallel": 2})
    assert qc.parallel_findings(p, {}), "max_parallel 2 with no opt-in must be a finding"
    recs = [_rec("seldon:OPT-1", "AD-037-R9", ["proj"]),
            _rec("seldon:AD-037-R9", "AD-037-R9", ["other"]),
            _rec("seldon:OPT-2", "AD-037-R9", ["late"], status="proposed")]
    opted = qc.parallel_opt_ins(recs)
    assert opted == {"proj"}, "only an accepted record other than the ruling itself opts a project in"
    assert qc.parallel_findings(p, qc.parallel_readings(recs)) == []
    assert qc.parallel_findings(_yaml(tmp_path, "one", {"enabled": True}), {}) == [], "absent means 1"


def _portfolio_files():
    """Every `seldon.yaml` with a `dispatch:` block beside the primary checkout (the operator's GitHub root), with
    this tree's own file in place of the primary's (SEL-181).

    From a worktree `SELDON.parent` is `.claude/worktrees/`, so globbing it read every sibling worktree, not the
    portfolio; and the branch's own value is the one a gate must check, not main's."""
    from seldon.core.worktree import WorktreeError, primary_checkout
    try:
        primary = primary_checkout(SELDON)
    except WorktreeError:
        primary = SELDON
    files = [p for p in sorted(primary.parent.glob("*/seldon.yaml")) if p != primary / "seldon.yaml"]
    files = [SELDON / "seldon.yaml", *files]
    return [p for p in files
            if isinstance((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("dispatch"), dict)]


def test_every_dispatch_block_in_the_portfolio_is_held_at_one(tmp_path):
    config = yaml.safe_load((SELDON / "seldon.yaml").read_text(encoding="utf-8"))
    u = decisions.universe(SELDON, config)
    readings = qc.parallel_readings([r for repo in u.scope_repos() for r in u.records(repo).values()])
    files = _portfolio_files()
    assert files[0] == SELDON / "seldon.yaml"
    assert not any(".claude" in p.parts for p in files[1:]), "sibling worktrees are not the portfolio"
    findings = [f for p in files for f in qc.parallel_findings(p, readings)]
    assert findings == [], findings
    # The check still finds what it exists for: a `max_parallel: 2` with no record naming its repository.
    planted = _yaml(tmp_path, "no-record-names-this", {"enabled": True, "max_parallel": 2})
    assert qc.parallel_findings(planted, readings), "a planted max_parallel 2 with no record must be a finding"


# --------------------------------------------------------------------------------- SEL-181: the name from a worktree


def _git(cwd, *args):
    import subprocess
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stderr
    return r


def _scratch_worktree(tmp_path, block):
    """A scratch repository named `proj` holding a `seldon.yaml` with `block`, and a linked worktree of it whose
    directory is not `proj`, under `.claude/worktrees/` as every seldon task and merge gate runs (SEL-179)."""
    repo = tmp_path / "proj"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    (repo / "seldon.yaml").write_text(yaml.safe_dump({"dispatch": block}), encoding="utf-8")
    _git(repo, "add", "seldon.yaml")
    _git(repo, "commit", "-q", "-m", "seed")
    wt = repo / ".claude" / "worktrees" / "gentle-splashing-knuth"
    _git(repo, "worktree", "add", "-q", "-b", "worktree-gentle-splashing-knuth", str(wt))
    return repo, wt


def test_a_worktree_is_named_by_its_primary_checkout(tmp_path, monkeypatch):
    """SEL-181 (SEL-179's probe): `parallel_findings` and `parallel_opted_in` named the repository by the directory
    they were given, so from `.claude/worktrees/<name>/` no record naming the repository opted it in. A worktree is
    named by its primary checkout; a path in no git work tree keeps its own directory name."""
    from seldon.core import stations as S
    block = {"enabled": True, "max_parallel": 2}
    repo, wt = _scratch_worktree(tmp_path, block)
    assert qc.repository_name(wt) == "proj" == qc.repository_name(repo)
    assert qc.repository_name(wt / "seldon.yaml") == "proj"
    loose = tmp_path / "loose"
    loose.mkdir()
    assert qc.repository_name(loose) == "loose", "outside a git work tree the directory names itself"

    recs = [_rec("seldon:OPT-PROJ", "AD-037-R9", ["proj"])]
    readings = qc.parallel_readings(recs)
    assert qc.parallel_findings(wt / "seldon.yaml", readings) == []
    assert qc.parallel_findings(wt / "seldon.yaml", {}), "with no record the worktree's max_parallel 2 is still found"

    monkeypatch.setattr(S, "stations_live", lambda: {"all": True})
    monkeypatch.setattr(qc, "parallel_records", lambda project_dir, config: recs)
    assert qc.parallel_opted_in(wt, {"dispatch": block}) is True
    monkeypatch.setattr(qc, "parallel_records", lambda project_dir, config: [])
    assert qc.parallel_opted_in(wt, {"dispatch": block}) is False


# --------------------------------------------------------------------------------- SQ-012 Part F: at the dispatcher


def _project(tmp_path):
    p = tmp_path / "proj"
    p.mkdir()
    (p / "seldon_events.jsonl").write_text("", encoding="utf-8")
    return p


def _refusals(p):
    import json
    rows = [json.loads(x) for x in (p / "seldon_events.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if r.get("event_type") == "dispatch_refused"]


def test_the_dispatcher_holds_a_parallel_pass_with_no_opt_in_record_to_one_lane(tmp_path, monkeypatch):
    """QC-001 premise 7: the hold was enforced by a test only; the pass then refused. SEL-113 (AD-037-R9 as amended,
    filing a16f4a24): R9 says parallel dispatch stays at 1, not that the dispatcher stops, so the pass runs at one
    lane, writes no refusal, and records `parallel_held_to_one` (`tests/test_sel113_held_to_one_lane.py`)."""
    import json
    from seldon.commands import dispatch as cmd
    from seldon.commands import dispatch_worktree as W

    lanes = []
    monkeypatch.setattr(W, "pass_parallel", lambda *a, **k: lanes.append(a[6]["max_parallel"]))
    p = _project(tmp_path)
    cmd._pass(p, {}, None, None, None, "s1", {"max_parallel": 2}, None, False)
    assert lanes == [1] and _refusals(p) == []
    rows = [json.loads(x) for x in (p / "seldon_events.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    (ev,) = [r for r in rows if r.get("event_type") == qc.EVENT_PARALLEL_HELD_TO_ONE]
    assert ev["payload"]["max_parallel"] == 2


def test_an_opted_in_project_passes_to_the_parallel_pass(tmp_path, monkeypatch):
    from seldon.commands import dispatch as cmd
    from seldon.commands import dispatch_worktree as W
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    monkeypatch.setattr(W, "pass_parallel", lambda *a, **k: "parallel")
    p = _project(tmp_path)
    assert cmd._pass(p, {}, None, None, None, "s1", {"max_parallel": 2}, None, False) == "parallel"
    assert _refusals(p) == []


def test_opt_ins_are_read_from_seldons_register_for_a_project_with_none(tmp_path):
    """A project with no register of its own is not opted in by seldon's register as it stands (no AD-037-R9 opt-in
    record exists yet), and the reader does not fail on it."""
    assert qc.parallel_opted_in(_project(tmp_path), {}) is False


# --------------------------------------------------------------------------------- QC-002 Part D: R9's first condition


def test_r6_stations_are_live_in_the_code_path_before_any_project_may_opt_in(tmp_path, monkeypatch):
    """AD-037-R9: R6 (a) to (d) live, and the disk preflight, before a parallel opt-in counts. Each station's records
    are written by code that exists (`stations.STATION_RECORDS`, `stations_live`), and the worktree path, where a
    parallel session runs, is read from the supervisor's inspector (SEL-068, the tests below)."""
    from seldon.core import dispatch as D
    from seldon.core import stations as S
    live = S.stations_live()
    assert all(live[k] for k in "abcd"), live
    assert set(S.STATION_RECORDS) == set("abcd")
    assert {"premise_false", "environment_in_flight"} <= set(D.REFUSAL_REASONS)
    assert callable(D.disk_state), "the disk preflight (SQ-010 ADDENDUM 02 D3.4) stays the second condition"

    # With a station not live, an opt-in record does not opt a project in ...
    monkeypatch.setattr(qc, "parallel_opt_ins", lambda recs: {_project(tmp_path).resolve().name})
    monkeypatch.setattr(S, "stations_live", lambda: {**live, "worktree": False, "all": False})
    assert qc.parallel_opted_in(tmp_path / "proj", {}) is False
    # ... and once they are, the record decides.
    monkeypatch.setattr(S, "stations_live", lambda: {"all": True})
    assert qc.parallel_opted_in(tmp_path / "proj", {}) is True


# --------------------------------------------------------------------------------- SEL-068: the worktree station

PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/a.txt`\n"
#: How long the stub session stays alive waiting for the supervisor's `milestone` (the scaffold's `await_event`).
#: A ceiling, not a window: with `poll_interval_s: 1` a met wait costs about one inspection interval.
MILESTONE_CEILING_S = 45
#: How long the test waits for the detached supervisor to finish and release its worktree lease.
SETTLE_CEILING_S = 120


def _scratch_opt_in(monkeypatch):
    """A scratch accepted record anchored at AD-037-R9 naming the scaffold project, read by the real reader."""
    real = qc.parallel_opt_ins
    monkeypatch.setattr(qc, "parallel_opt_ins",
                        lambda recs: real([_rec("seldon:OPT-SCRATCH", "AD-037-R9", ["proj"])]))


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_a_parallel_pass_launched_is_inspected_by_its_supervisor(tmp_path, neo4j_driver, clean_test_db,
                                                                          monkeypatch):
    """SEL-068 (AD-037-R9): a parallel pass's supervisor inspects its session as the serial pass's holder does. The
    stub session declares Part A, appends `part_complete` and runs its Stop hook (both reach the primary's store,
    AD-038-R4), then stays alive until a `milestone` answers it. Only the supervisor can write that milestone: no
    pass runs while the test waits. Before SEL-068 the pass refused (the worktree station not live); with only the
    literal flipped, the session's wait ran out with no milestone."""
    import time
    from seldon.commands.dispatch import dispatch_group
    from seldon.core import dispatch as D
    from seldon.core import stations as S
    from seldon.core.events import read_events
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import (RESEARCH_YAML, add_task, make_project, register, run_cli, task_states,
                                         write_stub)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    _scratch_opt_in(monkeypatch)
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "poll_interval_s": 1,
                                               "resources": {"neo4j": {"paths": []}},
                                               "merge_lock_timeout_s": 60, "gate_timeout_s": 60})
    marks = tmp_path / "marks.txt"
    add_task(p, "a", "**Exclusive:** no\n**Touches:** out/\n" + PARTS)
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "part_complete": ["A"], "stop_hook": True,
                         "await_event": {"type": S.EVENT_MILESTONE, "ceiling_s": MILESTONE_CEILING_S},
                         "mark": str(marks), "worktree_name": "a"}})
    tid = register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), "a", "2026-11-29T00:00:01Z")
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0 and res.output.count("launching") == 1, res.output

    def busy():
        return (task_states(neo4j_driver).get("a") == "in_progress"
                or any(x["held"] for x in D.worktree_leases(p, {"lease_dir": ".seldon/leases"})))
    deadline = time.monotonic() + SETTLE_CEILING_S
    while busy() and time.monotonic() < deadline:
        time.sleep(0.25)
    sup = p / "logs" / "dispatch" / "a.supervisor.log"
    diag = sup.read_text() if sup.exists() else "(no supervisor log)"
    events = read_events(p)
    kinds = [e["event_type"] for e in events if (e.get("payload") or {}).get("task_id") == tid]
    assert marks.exists() and "await_met" in marks.read_text(), f"no milestone while the session ran; {kinds}\n{diag}"
    (pc,) = [e for e in events if e["event_type"] == S.EVENT_PART_COMPLETE]
    (ms,) = [e for e in events if e["event_type"] == S.EVENT_MILESTONE]
    assert ms["payload"]["task_id"] == tid and ms["payload"]["answers"] == pc["event_id"], ms
    assert ms["payload"]["part"] == "A" and ms["payload"]["defect"] is False, ms
    fin = [e for e in events if e["event_type"] == D.EVENT_FINISHED][-1]
    assert events.index(ms) < events.index(fin), "the milestone is written while the session runs, not after"
    assert fin["payload"]["outcome"] == "merged", fin


def test_the_worktree_station_is_read_from_the_supervisors_inspector(monkeypatch):
    """SEL-068: `stations_live()['worktree']` reads whether the parallel supervisor builds its session's inspector
    from the serial holder's (`dispatch_stations.holder_inspector`), so `all` is true only while it does."""
    from seldon.commands import dispatch_worktree as W
    from seldon.core import stations as S
    live = S.stations_live()
    assert live["worktree"] is True and live["all"] is True, live
    monkeypatch.setattr(W, "SUPERVISOR_INSPECTOR", lambda *a: (lambda: {"reap": None}), raising=False)
    live = S.stations_live()
    assert live["worktree"] is False and live["all"] is False, live
