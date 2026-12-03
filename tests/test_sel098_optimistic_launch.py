"""SEL-098 Part A: a project may opt in to optimistic dispatch (AD-034-R1 as amended, R45).

`dispatch.concurrency: declared|optimistic`, default `declared`. `optimistic` is refused at load unless an accepted
record anchored at AD-034-R45 names the project, states its baseline as `seldon dispatch status` prints it and states
that its ledgers merge by union. Under it a task with no `Exclusive` header is not exclusive and declares no write set,
`Exclusive: yes` still runs alone, a declared `Touches` still defers an overlapping declared candidate, and two
undeclared tasks are never held apart at launch, except by a `writes` edge, which an author wrote (SEL-097, AD-034-R48;
SEL-098 ADDENDUM 01 section 1).

Planted controls (AD-038-R45) are real `seldon dispatch once` passes on the scaffold of `test_dispatch_parallel.py`
(a scratch repository, the stub `claude`, real detached supervisors, real git, zero model calls), with a real register
record (`tests/sel098_scaffold.py`), since every supervisor loads the config again. `declared` plans exactly as today:
`tests/test_dispatch_serial_transcript.py` holds the serial transcript fixture byte for byte, and this branch does not
change `tests/fixtures/dispatch_serial_transcript.txt`.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import optimistic as OP
from seldon.core import qc
from seldon.core.events import read_events
from seldon.core.precedence import add_chain
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, \
    write_stub
from tests.sel098_scaffold import BASELINE, opt_in, set_dispatch, statement

T0 = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED", "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
RENDEZVOUS_CEILING_S = 60
SETTLE_S = 90


# ════════════════════════════════════════════════════════════════════════ the opt-in, at load

def _rec(rid, scope, text, date="2026-12-01", anchor=OP.ANCHOR, status="accepted"):
    data = {"rationale": {"anchor": anchor}, "scope": scope, "statement": text, "date": date}
    return SimpleNamespace(id=rid, status=status, get=data.get)


def _block(**extra):
    return {"dispatch": {"enabled": True, "branch": "main", "standing_band_ref": "controls.yaml#spend.daily_tokens",
                         "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                         "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                         "lease_file": ".seldon/dispatch.lock", **extra}}


def _proj(tmp_path):
    p = tmp_path / "proj"
    p.mkdir(exist_ok=True)
    return p


def test_concurrency_defaults_to_declared_and_reads_no_register(tmp_path, monkeypatch):
    def no_register(*_a):
        raise AssertionError("a declared project reads no register at load")
    monkeypatch.setattr(qc, "parallel_records", no_register)
    cfg = D.load_dispatch_config(_proj(tmp_path), _block())
    assert cfg["concurrency"] == OP.DECLARED
    assert cfg["kept_hold_s"] == OP.KEPT_HOLD_S_DEFAULT and cfg["kept_hold_poll_s"] == OP.KEPT_HOLD_POLL_S_DEFAULT


def test_optimistic_is_refused_at_load_without_a_record_naming_the_record_it_needs(tmp_path, monkeypatch):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [])
    with pytest.raises(D.DispatchConfigError) as exc:
        D.load_dispatch_config(_proj(tmp_path), _block(concurrency="optimistic"))
    said = str(exc.value)
    assert "AD-034-R45" in said and "'proj'" in said and "merge=union" in said and "concurrency: declared" in said


@pytest.mark.parametrize("text,date,why", [
    ("proj opts in to optimistic dispatch; ledgers merge=union", "2026-12-01", "states no baseline"),
    (statement(union=False), "2026-12-01", "merge by union"),
    (statement({**BASELINE, "days": 14}), "2026-12-01", "not 7"),
    (statement(), "soon", "does not parse"),
    # SEL-119: the reading_words form status never prints for an empty window, a baseline that counted nothing
    ("baseline: last 7 days: 0 finish(es), 0 blocked on overlapping writes (0 rebase_conflict, 0 regate_red on "
     "overlap); merge=union", "2026-12-01", "states no baseline"),
])
def test_a_record_that_does_not_say_what_r45_asks_opts_nothing_in_and_is_named(tmp_path, monkeypatch, text, date, why):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [_rec("proj:OPT-1", ["proj"], text, date)])
    with pytest.raises(D.DispatchConfigError) as exc:
        D.load_dispatch_config(_proj(tmp_path), _block(concurrency="optimistic"))
    assert "proj:OPT-1" in str(exc.value) and why in str(exc.value), str(exc.value)


def test_a_record_for_another_project_or_another_ruling_opts_nothing_in(tmp_path, monkeypatch):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [
        _rec("other:OPT-1", ["other"], statement()),
        _rec("proj:PAR-1", ["proj"], statement(), anchor="AD-037-R9"),
        _rec("proj:OPT-0", ["proj"], statement(), status="proposed")])
    with pytest.raises(D.DispatchConfigError):
        D.load_dispatch_config(_proj(tmp_path), _block(concurrency="optimistic"))


def test_optimistic_loads_with_its_record_and_the_hold_keys_are_validated(tmp_path, monkeypatch):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [_rec("proj:OPT-1", ["proj"], statement())])
    cfg = D.load_dispatch_config(_proj(tmp_path), _block(concurrency="optimistic", kept_hold_s=5))
    assert cfg["concurrency"] == OP.OPTIMISTIC and cfg["kept_hold_s"] == 5
    for bad in ({"concurrency": "eager"}, {"kept_hold_s": 0}, {"kept_hold_poll_s": True}):
        with pytest.raises(D.DispatchConfigError):
            D.load_dispatch_config(_proj(tmp_path), _block(**bad))


# ════════════════════════════════════════════════════════════════════════ R45's reading and status

def _fin(at, outcome, reason=None, files=()):
    merge = {"reason": reason, "files": list(files)} if reason else {"commit": "c"}
    return {"event_type": "dispatch_finished", "timestamp": at.isoformat().replace("+00:00", "Z"),
            "payload": {"task_id": "t", "outcome": outcome, "merge": merge}}


def test_the_reading_counts_rebase_conflicts_and_regate_reds_on_overlap_only():
    ev = [_fin(T0 - timedelta(days=1), "merged"), _fin(T0 - timedelta(days=1), "merged"),
          _fin(T0 - timedelta(days=2), "merge_blocked", "rebase_conflict", ["a"]),
          _fin(T0 - timedelta(days=2), "merge_blocked", "regate_red", ["b"]),
          _fin(T0 - timedelta(days=2), "merge_blocked", "regate_red", []),    # the round's own evidence gate
          _fin(T0 - timedelta(days=3), "merge_blocked", "ungated"),
          _fin(T0 - timedelta(days=9), "merge_blocked", "rebase_conflict", ["a"])]   # outside the window
    b = OP.reading(ev, T0)
    assert (b["finishes"], b["conflicts"], b["rebase_conflict"], b["regate_red_overlap"]) == (6, 2, 1, 1)
    words = OP.reading_words(b)
    assert OP.parse_reading_words(f"baseline: {words}.") == {k: b[k] for k in (
        "days", "finishes", "conflicts", "rebase_conflict", "regate_red_overlap", "share")}
    assert OP.reading_words(OP.reading([], T0)) == "no finish in the last 7 days"
    assert OP.parse_reading_words("no finish in the last 7 days") is None


def test_status_shows_declared_and_under_optimistic_the_reading_against_the_baseline(tmp_path):
    p = _proj(tmp_path)
    assert OP.state(p, {"concurrency": "declared"}, [], [])["line"].startswith("declared")
    rec = _rec("proj:OPT-1", ["proj"], statement(), "2026-11-20")
    ev = [_fin(T0 - timedelta(days=1), "merge_blocked", "rebase_conflict", ["a"]), _fin(T0, "merged")]
    st = OP.state(p, {"concurrency": "optimistic", "kept_hold_s": 1800}, ev, [rec], now=T0)
    assert st["opt_in"] == "proj:OPT-1" and st["return_due"] is True, st
    assert "ABOVE the baseline" in st["line"] and "1 of 10 (10%)" in st["line"], st["line"]
    early = OP.state(p, {"concurrency": "optimistic"}, ev, [_rec("proj:OPT-1", ["proj"], statement(), "2026-12-01")],
                     now=T0)
    assert early["return_due"] is None and "compared after 7 days" in early["line"]


# ════════════════════════════════════════════════════════════════════════ the launch rule, pure

def _cand(tid, exclusive=None, touches=None, optimistic=True, writes_with=()):
    conc = D.parse_concurrency(exclusive, touches, {}, optimistic=optimistic)
    assert conc["error"] is None, conc
    return {"task_id": tid, "concurrency": conc, "writes_with": list(writes_with)}


def test_planner_two_undeclared_tasks_launch_together_under_optimistic_and_one_at_a_time_declared():
    assert D.plan_launches([_cand("a"), _cand("b")], [], 3, {}) == {"launch": ["a", "b"], "deferred": {}}
    declared = D.plan_launches([_cand("a", optimistic=False), _cand("b", optimistic=False)], [], 3, {})
    assert declared["launch"] == ["a"] and declared["deferred"]["b"]["reason"] == "exclusive_waits"


def test_planner_under_optimistic_exclusive_yes_still_runs_alone_and_touches_still_defers():
    plan = D.plan_launches([_cand("x", "yes"), _cand("a")], [], 3, {})
    assert plan["launch"] == ["x"] and plan["deferred"]["a"]["reason"] == "exclusive"
    plan = D.plan_launches([_cand("a", touches="out/"), _cand("b", touches="out/b.txt"), _cand("c")], [], 3, {})
    assert plan["launch"] == ["a", "c"] and plan["deferred"]["b"]["reason"] == "overlap"
    # An undeclared task declares no write set: it overlaps nothing a declared task touches.
    assert D.parse_concurrency(None, None, {}, optimistic=True) == {
        "declared": False, "exclusive": False, "resources": [], "paths": [], "error": None}


def test_planner_a_writes_edge_still_holds_two_undeclared_tasks_apart_under_optimistic():
    """SEL-098 ADDENDUM 01 section 1: the hold comes from the edge an author wrote, not from a declared write set."""
    plan = D.plan_launches([_cand("a", writes_with=["b"]), _cand("b", writes_with=["a"])], [], 3, {})
    assert plan["launch"] == ["a"] and plan["deferred"]["b"]["reason"] == D.DEFERRED_WRITES_EDGE
    # c2 still does not wait on a `writes` predecessor, in either mode (c2 reads no concurrency).
    c2 = D.c2_criterion([{"artifact_id": "a" * 36, "state": "proposed", "kind": "writes"}])
    assert c2["ok"] and c2["writes_not_waited"]


def test_fifo_puts_a_kept_branchs_redrive_first_and_is_unchanged_without_one():
    rows = [{"task_id": "z", "created_at": "2026-12-01"}, {"task_id": "k", "created_at": "2026-12-02"}]
    assert [r["task_id"] for r in D.fifo(rows)] == ["z", "k"]
    assert [r["task_id"] for r in D.fifo(rows, first=())] == ["z", "k"]
    assert [r["task_id"] for r in D.fifo(rows, first={"k"})] == ["k", "z"]


# ════════════════════════════════════════════════════════════════════════ planted controls, real passes

pytestmark_db = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """AD-037-R9's hold on parallel dispatch is not under test here; R45's is, by a real record. This stands in for an
    accepted R9 opt-in naming the scaffold project, as `tests/test_dispatch_parallel.py` does; no project's
    `max_parallel` is changed. Only the pass reads R9; a supervisor does not."""
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _once(p, *argv):
    res = run_cli(p, dispatch_group, ["once", *argv])
    assert res.exit_code == 0, res.output
    return res.output


def _wait_settled(p, driver, names):
    deadline = time.monotonic() + SETTLE_S
    while time.monotonic() < deadline:
        states = task_states(driver)
        leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
        if all(states.get(n) not in ("in_progress", None) for n in names) and not any(x["held"] for x in leases):
            return
        time.sleep(0.25)
    logs = {n: (p / "logs" / "dispatch" / f"{n}.supervisor.log") for n in names}
    raise AssertionError(f"not settled after {SETTLE_S} s: {task_states(driver)}\n"
                         + "\n".join(f"--- {n}\n{f.read_text() if f.exists() else '(none)'}" for n, f in logs.items()))


def _marks(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        stem, what, t = line.split()
        out.setdefault(stem, {})[what] = float(t)
    return out


def _two_undeclared(tmp_path, neo4j_driver, dc, concurrency, rendezvous=True):
    p = make_project(tmp_path, dispatch_extra={**PARALLEL, "concurrency": "declared"})
    if concurrency == "optimistic":
        opt_in(p)
    set_dispatch(p, concurrency=concurrency)
    add_task(p, "a")
    add_task(p, "b")
    marks = tmp_path / "marks.txt"
    meet = {"rendezvous": {"peers": ["a", "b"], "ceiling_s": RENDEZVOUS_CEILING_S}} if rendezvous else {}
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "mark": str(marks), **meet},
                   "b": {"write": {"out/b.txt": "b\n"}, "mark": str(marks), **meet}})
    ta = register(p, neo4j_driver, dc, "a", "2026-12-02T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-12-02T00:00:02Z")
    return p, marks, ta, tb


@pytestmark_db
def test_two_undeclared_tasks_launch_together_under_optimistic_and_both_merge(tmp_path, neo4j_driver,
                                                                                clean_test_db, dc):
    """Planted: neither task carries `Exclusive` or `Touches`. Under `optimistic` one pass launches both, and each
    waits in a rendezvous for the other's start, so they ran at once; both merge (their writes are disjoint)."""
    p, marks, ta, tb = _two_undeclared(tmp_path, neo4j_driver, dc, "optimistic")
    out = _once(p)
    assert f"launching {ta[:8]}" in out and f"launching {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert "rendezvous_met" in m["a"] and "rendezvous_met" in m["b"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    launched = {e["payload"]["task_id"]: e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED}
    assert launched[ta]["criteria"]["c10"]["exclusive"] is False
    assert launched[ta]["criteria"]["c10"]["concurrency"] == "optimistic"
    status = run_cli(p, dispatch_group, ["status"])
    assert "concurrency  : optimistic (AD-034-R45)" in status.output, status.output


@pytestmark_db
def test_the_same_two_tasks_under_declared_run_one_at_a_time(tmp_path, neo4j_driver, clean_test_db, dc):
    """The control's control: what lets the pair run together is `optimistic`, not the slots or the stub."""
    p, marks, ta, tb = _two_undeclared(tmp_path, neo4j_driver, dc, "declared", rendezvous=False)
    out = _once(p)
    assert out.count("launching") == 1 and f"launching {ta[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a"])
    out = _once(p)
    assert f"launching {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["a"]["end"] <= m["b"]["start"], m
    launched = {e["payload"]["task_id"]: e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED}
    assert "concurrency" not in launched[ta]["criteria"]["c10"], "a declared project's c10 is the one it was"
    status = run_cli(p, dispatch_group, ["status"])
    assert "concurrency  : declared" in status.output, status.output


@pytestmark_db
def test_under_optimistic_a_writes_edge_still_holds_two_undeclared_tasks_apart(tmp_path, neo4j_driver,
                                                                               clean_test_db, dc):
    """SEL-098 ADDENDUM 01 section 1, planted: the same two undeclared tasks with `a -writes-> b`. One waits
    `writes_edge`; the edge is an author's, and `optimistic` does not lift it."""
    p, marks, ta, tb = _two_undeclared(tmp_path, neo4j_driver, dc, "optimistic", rendezvous=False)
    add_chain(project_dir=p, driver=neo4j_driver, database=NEO4J_DB, domain_config=dc, task_ids=[ta, tb],
              kind="writes")
    out = _once(p)
    assert out.count("launching") == 1 and f"launching {ta[:8]}" in out, out
    assert f"{tb[:8]} waits ({D.DEFERRED_WRITES_EDGE}) on {ta[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a"])
    out = _once(p)
    assert f"launching {tb[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["a"]["end"] <= m["b"]["start"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}

