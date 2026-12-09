"""SEL-004 decisions 5 and 6: state that must stay ONE across worktrees.

`cc_tasks/2026-10-07_SEL-004_worktree_per_task_dispatch.md`:

* **Decision 5, one spend ledger.** Every worktree resolves the ledger to the primary
  checkout's path (`seldon.core.worktree.primary_checkout`) and appends under an exclusive
  flock on the file (`seldon.core.worktree.locked`, the discipline ai-readiness-kg's
  `kg/spend.py` uses), so parallel runs share one daily cap. Tested with two processes in two
  worktrees reserving against one cap. The pass then commits the appended lines
  (`dispatch.shared_paths`), and the file is not c7's dirt.
* **Decision 6, Seldon's own graph writes.** Two worktrees run `seldon cc register` and
  `seldon cc complete` at the same time against one scratch database; the graph is consistent
  and, after both branches merge, both sets of events are in `seldon_events.jsonl`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import worktree as WT
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, SELDON_REPO, add_task, git, make_project, register, run_cli,
)

CAP = 300
STEP = 10
TRIES = 40
#: How long the test waits for both reservers to finish importing seldon before it fails (SEL-159). A cold start
#: under the full suite's load takes seconds, not tens of them; the bound stops a reserver that hangs at import.
READY_TIMEOUT_S = 60
#: How long a reserver holding the lock for the first time waits for the other to ask for it before it fails
#: (SEL-207). The other has already seen `go` or is about to; under load that took at most 0.2 s in SEL-159's
#: 600 timed runs. The bound only stops a reserver that died or hung, so it is far above that, and below the
#: 60 s the test gives each reserver to finish.
ASK_TIMEOUT_S = 30

RESERVER = r'''
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, {repo!r})
from seldon.core.worktree import locked, primary_checkout
me, other = sys.argv[1], sys.argv[2]
ledger = primary_checkout(Path.cwd()) / "state" / "spend_ledger.jsonl"
Path({ready!r} + me).write_text("ready")   # SEL-159: imported and resolved; the test waits on this
while not Path({go!r}).exists():
    time.sleep(0.01)
granted = 0
first_ask = last_ask = None
for i in range({tries}):
    last_ask = time.time()   # SEL-207: the asking window, first ask to last, which the test checks overlap
    if first_ask is None:
        first_ask = last_ask
        Path({asking!r} + me).write_text("asking")
    with locked(ledger) as fh:
        if i == 0:
            # SEL-207: the first time in the lock, hold it until the other reserver has asked for it, so the two
            # contend whatever the scheduler does. A condition wait, not a sleep: it ends the moment the other asks.
            deadline = time.monotonic() + {ask_timeout}
            while not Path({asking!r} + other).exists():
                if time.monotonic() > deadline:
                    sys.exit(f"reserver {{me}}: {{other}} did not ask for the lock within {ask_timeout} s")
                time.sleep(0.001)
        fh.seek(0)
        used = sum(json.loads(l)["tokens"] for l in fh if l.strip())
        if used + {step} <= {cap}:
            time.sleep(0.002)   # widen the read-to-append window a race would need
            fh.write(json.dumps({{"who": me, "i": i, "tokens": {step}}}) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
            granted += 1
print(json.dumps({{"granted": granted, "first_ask": first_ask, "last_ask": last_ask}}))
'''


def _ledger_repo(tmp_path):
    p = make_project(tmp_path)
    (p / "state").mkdir()
    (p / "state" / "spend_ledger.jsonl").write_text("")
    git(p, "add", "state/spend_ledger.jsonl")
    git(p, "commit", "-q", "-m", "ledger")
    for name in ("wa", "wb"):
        assert WT.add(p, p / ".worktrees" / name, f"task/{name}", "HEAD")["ok"]
    return p


def _reserve_in_both_worktrees(p: Path, tmp_path: Path) -> list[dict]:
    """Start one reserver per worktree, write `go` only once BOTH are ready, and return each one's record:
    `granted` (its grant count) and `first_ask`/`last_ask` (wall times of its first and last ask for the lock).

    SEL-159: `go` used to follow a fixed `time.sleep(0.5)`. A reserver imports seldon and resolves the primary
    checkout before it polls for `go`, so under load one could still be starting when the other had taken all 30
    grants (`granted == [0, 30]`, SEL-066 and SEL-148). That is the Async Wait class of flaky test (Luo et al.,
    FSE 2014), fixed as they and factory FAC-255 fix it: wait on the condition, not on a time. Each reserver writes
    `ready-<name>` after its imports and `primary_checkout`; a reserver that never gets there fails the test here,
    by name, instead of reading as an unfair lock.

    SEL-207: whichever reserver first holds the lock keeps it until the other has asked for it (`asking-<name>`),
    so the two asking windows overlap by construction and the test's contention check does not rest on timing."""
    go = tmp_path / "go"
    ready = tmp_path / "ready-"
    asking = tmp_path / "asking-"
    script = tmp_path / "reserve.py"
    script.write_text(RESERVER.format(repo=str(SELDON_REPO), go=str(go), ready=str(ready), asking=str(asking),
                                      ask_timeout=ASK_TIMEOUT_S, tries=TRIES, step=STEP, cap=CAP))
    names = ("wa", "wb")
    procs = [subprocess.Popen([sys.executable, str(script), name, other],
                              cwd=p / ".worktrees" / name, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True)
             for name, other in zip(names, reversed(names))]
    try:
        deadline = time.monotonic() + READY_TIMEOUT_S
        while not all(Path(f"{ready}{name}").exists() for name in names):
            dead = [name for name, proc in zip(names, procs) if proc.poll() is not None]
            assert not dead, f"reserver(s) {dead} exited before they were ready"
            assert time.monotonic() < deadline, (
                f"reserver(s) {[n for n in names if not Path(f'{ready}{n}').exists()]} not ready "
                f"after {READY_TIMEOUT_S} s (imports and primary_checkout)")
            time.sleep(0.01)
        go.write_text("go")
        outs = [proc.communicate(timeout=60) for proc in procs]
        for name, proc, (_, err) in zip(names, procs, outs):
            assert proc.returncode == 0, f"reserver {name} exited {proc.returncode}: {err}"
        return [json.loads(out) for out, _ in outs]
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


def test_primary_checkout_resolves_the_same_path_from_every_worktree(tmp_path):
    p = _ledger_repo(tmp_path)
    assert WT.primary_checkout(p) == p.resolve()
    assert WT.primary_checkout(p / ".worktrees" / "wa") == p.resolve()
    assert WT.primary_checkout(p / ".worktrees" / "wb" / "state") == p.resolve()
    with pytest.raises(WT.WorktreeError):
        WT.primary_checkout(tmp_path)


def test_the_ledger_lock_holds_under_two_processes_in_two_worktrees(tmp_path):
    """Two processes, one per worktree, each try 40 reservations of 10 against a cap of 300.
    Exactly 30 are granted in total, every one in the primary's ledger, none in either
    worktree's own copy: one cap, not one per worktree (DD-019 at worktree grain)."""
    p = _ledger_repo(tmp_path)
    _assert_one_cap_under_contention(p, _reserve_in_both_worktrees(p, tmp_path))


def _assert_one_cap_under_contention(p: Path, records: list[dict]) -> None:
    """The ledger-lock test's checks, apart so `docs/evidence/sel207/reproduce.py` applies the same ones.

    SEL-207: the test used to assert `all(g > 0 for g in granted)` to show both processes contended. That is a
    fairness `flock(2)` does not promise (no order among waiters): under load one reserver re-took the lock while
    the other waited up to 0.495 s, and the test read `[30, 0]` with exclusion intact (SEL-159 evidence). It now
    asserts the contention itself: the two asking windows overlap. Any wake order satisfies it."""
    granted = [r["granted"] for r in records]
    lines = [json.loads(ln) for ln in
             (p / "state" / "spend_ledger.jsonl").read_text().splitlines() if ln.strip()]
    assert sum(granted) == CAP // STEP == len(lines)
    assert sum(ln["tokens"] for ln in lines) == CAP
    assert max(r["first_ask"] for r in records) < min(r["last_ask"] for r in records), records
    for name in ("wa", "wb"):
        assert (p / ".worktrees" / name / "state" / "spend_ledger.jsonl").read_text() == ""


def test_the_ledger_lock_checks_refuse_reservers_that_never_contended_and_admit_any_split(tmp_path):
    """SEL-207: the contention check fails when one reserver's asking began after the other's ended (a start race,
    no contention), and passes a `[30, 0]` split whose windows overlap (barging, which `flock` allows)."""
    (tmp_path / "state").mkdir()
    (tmp_path / "state" / "spend_ledger.jsonl").write_text(
        "".join(json.dumps({"who": "wa", "i": i, "tokens": STEP}) + "\n" for i in range(CAP // STEP)))
    for name in ("wa", "wb"):
        (tmp_path / ".worktrees" / name / "state").mkdir(parents=True)
        (tmp_path / ".worktrees" / name / "state" / "spend_ledger.jsonl").write_text("")
    barged = [{"granted": 30, "first_ask": 100.0, "last_ask": 100.5},
              {"granted": 0, "first_ask": 100.1, "last_ask": 100.6}]
    _assert_one_cap_under_contention(tmp_path, barged)
    apart = [{"granted": 30, "first_ask": 100.0, "last_ask": 100.5},
             {"granted": 0, "first_ask": 100.7, "last_ask": 100.9}]
    with pytest.raises(AssertionError):
        _assert_one_cap_under_contention(tmp_path, apart)


@pytest.mark.usefixtures("neo4j_available")
def test_the_pass_commits_shared_ledger_appends_and_does_not_wait_on_them(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    """`dispatch.shared_paths`: lines a worktree session appended in the primary are committed
    by the next pass under the file's flock, and are not the dirt c7 waits on."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    p = make_project(tmp_path, dispatch_extra={
        "max_parallel": 2, "gate_command": "true",
        "shared_paths": ["state/spend_ledger.jsonl"]})
    (p / "state").mkdir()
    (p / "state" / "spend_ledger.jsonl").write_text('{"tokens": 1}\n')
    git(p, "add", "state/spend_ledger.jsonl")
    git(p, "commit", "-q", "-m", "ledger")
    with WT.locked(p / "state" / "spend_ledger.jsonl") as fh:
        fh.write('{"tokens": 2}\n')
    out = run_cli(p, dispatch_group, ["once"]).output
    assert "shared: state/spend_ledger.jsonl 1 line(s) ->" in out, out
    assert git(p, "status", "--porcelain").stdout == ""
    assert git(p, "show", "HEAD:state/spend_ledger.jsonl").stdout == (
        '{"tokens": 1}\n{"tokens": 2}\n')

    # An in-place edit is reported and left, never committed under the dispatcher's name.
    (p / "state" / "spend_ledger.jsonl").write_text('{"tokens": 9}\n')
    out = run_cli(p, dispatch_group, ["once"]).output
    assert "NOT committed: not append-only against HEAD" in out


# ====================================================================== decision 6

def _seldon(cwd: Path, *argv) -> subprocess.Popen:
    env = {**os.environ, "PYTHONPATH": str(SELDON_REPO)}
    return subprocess.Popen([sys.executable, "-m", "seldon", *argv], cwd=cwd, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def _run_all(procs):
    outs = [proc.communicate(timeout=120)[0] for proc in procs]
    for proc, out in zip(procs, outs):
        assert proc.returncode == 0, out
    return outs


@pytest.mark.usefixtures("neo4j_available")
def test_two_worktrees_register_and_complete_concurrently(tmp_path, neo4j_driver,
                                                          clean_test_db):
    """Worktree A registers three new task files while worktree B completes three registered
    tasks, at the same time, against one database. The graph holds each new task once and each
    completed task completed; after both branches rebase and fast-forward, main's event store
    is valid JSONL with unique ids and carries every one of those events."""
    dc = load_domain_config(RESEARCH_YAML)
    p = make_project(tmp_path)
    done = []
    for i in range(3):
        add_task(p, f"done{i}", "Implements AD-001.\n")
        done.append(register(p, neo4j_driver, dc, f"done{i}", f"2026-10-07T00:00:0{i}Z"))
    git(p, "commit", "-q", "-m", "registrations", "--", "seldon_events.jsonl")
    wa, wb = p / ".worktrees" / "wa", p / ".worktrees" / "wb"
    assert WT.add(p, wa, "task/wa", "HEAD")["ok"] and WT.add(p, wb, "task/wb", "HEAD")["ok"]
    for i in range(3):
        add_task(wa, f"new{i}", "Implements AD-001.\n", commit=False)
        git(wa, "add", f"cc_tasks/new{i}.md")   # `cc register` refuses a file git cannot recover

    script_a = " && ".join(f"{sys.executable} -m seldon cc register cc_tasks/new{i}.md"
                           for i in range(3))
    script_b = " && ".join(f"{sys.executable} -m seldon cc complete cc_tasks/done{i}.md"
                           for i in range(3))
    env = {**os.environ, "PYTHONPATH": str(SELDON_REPO)}
    procs = [subprocess.Popen(["/bin/sh", "-c", script], cwd=cwd, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
             for script, cwd in ((script_a, wa), (script_b, wb))]
    _run_all(procs)

    with neo4j_driver.session(database=NEO4J_DB) as s:
        rows = {r["src"]: (r["n"], r["states"]) for r in s.run(
            "MATCH (t:ResearchTask) RETURN t.source_file AS src, count(*) AS n, "
            "collect(t.state) AS states")}
    for i in range(3):
        assert rows[f"cc_tasks/done{i}.md"] == (1, ["completed"])
        assert rows[f"cc_tasks/new{i}.md"] == (1, ["proposed"])

    # Each session commits its own store, as a session does at the end of its task.
    for wt in (wa, wb):
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", f"{wt.name}: session end")
    for wt, branch in ((wa, "task/wa"), (wb, "task/wb")):
        assert WT.rebase(wt, WT.rev(p, "main"))["ok"]
        git(p, "merge", "--ff-only", "-q", branch)
    store = git(p, "show", "main:seldon_events.jsonl").stdout.encode()
    assert WT.check_union_text(store, "event_id")["ok"]
    events = [json.loads(ln) for ln in store.decode().splitlines() if ln.strip()]
    created = {e["payload"]["properties"]["source_file"] for e in events
               if e["event_type"] == "artifact_created"
               and e["payload"].get("artifact_type") == "ResearchTask"}
    completed = {e["payload"]["artifact_id"] for e in events
                 if e["event_type"] == "artifact_state_changed"
                 and e["payload"]["to_state"] == "completed"}
    assert {f"cc_tasks/new{i}.md" for i in range(3)} <= created
    assert set(done) <= completed


def test_check_union_text_names_malformed_lines_and_duplicate_ids():
    data = b'{"event_id": "a"}\n{"event_id": "b"}{"event_id": "c"}\n\n{"event_id": "a"}\n[1]\n'
    assert WT.check_union_text(data, "event_id") == {"ok": False, "malformed": [2, 5],
                                                     "duplicates": ["a"]}
    assert WT.check_union_text(b'{"x": 1}\n{"x": 1}\n', "event_id")["ok"] is True


def test_check_union_text_against_a_base_reports_only_what_the_branch_added():
    """Review finding: a duplicate or malformed line already on main must not block every
    task that appends to the store; only lines the merge added are the task's."""
    base = b'{"event_id": "a"}\n{"event_id": "a"}\nnot json\n'
    merged = base + b'{"event_id": "b"}\n'
    assert WT.check_union_text(merged, "event_id", base=base)["ok"] is True
    bad = base + b'{"event_id": "b"}\n{"event_id": "b"}\n{"event_id": "a"}\nbroken{\n'
    assert WT.check_union_text(bad, "event_id", base=base) == {
        "ok": False, "malformed": [7], "duplicates": ["b", "a"]}


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """SEL-004's worktree mechanics are under test here, not AD-037-R9's hold: this stands in for an accepted opt-in
    record naming the scaffold project (the hold itself is `tests/test_dispatch_parallel_held.py`)."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
