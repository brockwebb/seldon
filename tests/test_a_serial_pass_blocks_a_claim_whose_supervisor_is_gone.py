"""SEL-211: a serial project's pass blocks a claim whose supervisor is gone, as the parallel pass does.

squiddy, 2026-12-09 (`docs/evidence/diag004/relaunch/episode_9_squiddy.txt`): SQ-206's serial pass (the in-place
holder, PID 73184) launched it, committed its launch lines, and died in the machine's restart with two store lines
written after that commit (`session_identity`, `dispatch_worktree_named`). From then on every pass took the task's
`in_progress` dispatcher claim as the claim in flight (`_claim_in_flight` asks nothing about the holder), so no pass
reconciled, the tree stayed dirty, and 55 passes over 16,666 s refused every candidate `dirty_tree` until a person
blocked the task.

The fixture is that state, made by a real pass: the serial pass claims the task, commits its launch, the session's
`init` names a worktree (`dispatch_worktree_named` is appended and not committed) and the holder dies there (the fake
`_run` raises, as a killed process would stop). The claim then names a PID that is gone, as SQ-206's did after the
restart. Two more tasks are candidates.

The proof the serial pass uses (step 3): an in-place claim's holder holds the pass lease, an `fcntl.flock`, from its
claim to its finish (`_launch_inplace`). A pass that holds that flock itself, and finds an in-place claim made on this
host by another process, has the kernel's word that the claimant no longer holds it: the claimant is gone. A live
holder still holds the flock, so no pass runs beside it at all (the live control below).
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

PARTS = "**Parts:** A 1.0.\n\n## Part A: the work\n\nAcceptance:\n- `check: test -f out/{stem}.txt`\n"
#: A pid no process has: what a restart leaves the claim naming.
DEAD_PID = 999_999
DEATH = "the holder was killed mid-session (the restart of 2026-12-09)"
STORE = "seldon_events.jsonl"


class HolderDied(Exception):
    """Stands in for the restart that killed the in-place holder mid-session."""


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _payloads(p, kind, task_id=None):
    return [e["payload"] for e in read_events(p)
            if e["event_type"] == kind and (task_id is None or (e.get("payload") or {}).get("task_id") == task_id)]


def _state(driver, task_id):
    with driver.session(database=NEO4J_DB) as s:
        return s.run("MATCH (t:ResearchTask {artifact_id: $i}) RETURN t.state AS s", i=task_id).single()["s"]


def _set_claim(driver, task_id, claimed_by):
    with driver.session(database=NEO4J_DB) as s:
        s.run("MATCH (t:ResearchTask {artifact_id: $i}) SET t.claimed_by = $c", i=task_id, c=claimed_by)


def _green(stem):
    return {"write": {f"out/{stem}.txt": "work\n"}, "part_complete": ["A"], "stop_hook": True, "exit": 0}


def _project(tmp_path, neo4j_driver, dc, stem):
    """The dead task first in FIFO order, then two candidates, every session stubbed green."""
    p = make_project(tmp_path)
    cands = [f"{stem}_cand_a", f"{stem}_cand_b"]
    ids = {}
    for i, s in enumerate([stem, *cands]):
        add_task(p, s, PARTS.format(stem=s))
        ids[s] = register(p, neo4j_driver, dc, s, f"2026-12-09T03:4{i}:00Z")
    write_stub(p, {s: _green(s) for s in [stem, *cands]})
    return p, ids, cands


def _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, stem):
    """SQ-206's state: launched and committed, its worktree named and not committed, its holder gone."""
    p, ids, cands = _project(tmp_path, neo4j_driver, dc, stem)
    tid = ids[stem]
    name = f"dead-{stem}"[:40]

    def died(cmd, project_dir, log_path, child_session_id, **kw):
        # What the real `_run` and the CLI leave before the model's first turn: the launch header, the CLI's worktree
        # and its `init` record. No `EXIT=` line: the process that would append it is gone.
        wt = Path(project_dir) / ".claude" / "worktrees" / name
        git(Path(project_dir), "worktree", "add", "-q", "-b", f"worktree-{name}", str(wt), "HEAD")
        init = {"type": "system", "subtype": "init", "cwd": str(wt.resolve()), "session_id": "stub"}
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"=== 2026-12-09T03:53:07Z | dispatch | {' '.join(cmd[:1])}\n{json.dumps(init)}\n")
        kw["on_init"](init)
        raise HolderDied(DEATH)
    with monkeypatch.context() as m:
        m.setattr(S, "_run", died)
        with pytest.raises(HolderDied):
            run_cli(p, dispatch_group, ["once"])
    assert _state(neo4j_driver, tid) == "in_progress"
    (named,) = _payloads(p, W.EVENT_WORKTREE_NAMED, tid)
    assert (p / named["worktree"]).is_dir()
    assert not _line_committed(p, W.EVENT_WORKTREE_NAMED, tid), "the plant: the named line is not committed"
    # The restart: the claim names a process that is gone (the PID itself is never the proof, see the module doc).
    _set_claim(neo4j_driver, tid, D.holder_id(DEAD_PID))
    return {"p": p, "tid": tid, "stem": stem, "named": named, "cands": [ids[c] for c in cands],
            "cfg": D.load_dispatch_config(p)}


def _line_committed(p, kind, task_id) -> bool:
    shown = git(p, "show", f"HEAD:{STORE}", check=False).stdout
    rows = [json.loads(x) for x in shown.splitlines() if x.strip()]
    return any(e.get("event_type") == kind and (e.get("payload") or {}).get("task_id") == task_id for e in rows)


def observe(w) -> dict:
    """What a pass left: the reading step 1 predicts on the base code and step 2 refutes after the change."""
    p, cfg = w["p"], w["cfg"]
    last = D.read_last_pass(p, cfg) or {}
    return {"outcome": last.get("outcome"), "claim_in_flight": last.get("claim_in_flight"),
            "refused": sorted({(r["task_id"][:8], r["criterion"]) for r in last.get("refused") or []}),
            "dirty_paths": last.get("dirty_paths"),
            "finished": [(f.get("outcome"), f.get("finished_by")) for f in _payloads(p, D.EVENT_FINISHED, w["tid"])],
            "launched": [x["task_id"][:8] for x in _payloads(p, D.EVENT_LAUNCHED)],
            "stuck": D.read_stuck_state(p, cfg),
            "named_line_committed": _line_committed(p, W.EVENT_WORKTREE_NAMED, w["tid"])}


@pytest.mark.usefixtures("neo4j_available")
def test_one_pass_blocks_the_dead_claim_commits_its_lines_and_moves_the_queue(tmp_path, neo4j_driver, dc,
                                                                                monkeypatch):
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, "sel211_dead")
    res = run_cli(w["p"], dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    seen = observe(w)
    fins = _payloads(w["p"], D.EVENT_FINISHED, w["tid"])
    assert [f["outcome"] for f in fins] == ["holder_gone"], seen
    assert _state(neo4j_driver, w["tid"]) == "blocked", seen
    (fin,) = fins
    assert fin["holder"] == D.holder_id(DEAD_PID) and fin["worktree"] == w["named"]["worktree"], fin
    assert fin["branch"] == w["named"]["branch"] and fin["child_session_id"] == w["named"]["child_session_id"], fin
    # The worktree and its branch are kept for inspection (decision 7).
    assert (w["p"] / w["named"]["worktree"]).is_dir()
    assert git(w["p"], "rev-parse", "--verify", w["named"]["branch"], check=False).returncode == 0
    # The reconcile ran in the same pass: the dead launch's line is committed.
    assert seen["named_line_committed"], seen
    # And the queue moved: a candidate launched, and no candidate was refused for the dead claim's dirt.
    assert w["cands"][0][:8] in seen["launched"], seen
    assert not [r for r in seen["refused"] if r[1] == "dirty_tree"], seen


@pytest.mark.usefixtures("neo4j_available")
def test_a_second_pass_finds_nothing_left_of_the_dead_claim(tmp_path, neo4j_driver, dc, monkeypatch):
    """The block is once: one `dispatch_finished`, however many passes follow."""
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, "sel211_twice")
    for _ in range(2):
        assert run_cli(w["p"], dispatch_group, ["once"]).exit_code == 0
    assert [f["outcome"] for f in _payloads(w["p"], D.EVENT_FINISHED, w["tid"])] == ["holder_gone"], observe(w)
    assert _state(neo4j_driver, w["tid"]) == "blocked"


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_that_finished_green_before_its_holder_died_is_landed(tmp_path, neo4j_driver, dc, monkeypatch):
    """AD-037-R30 on the serial path: the session exited 0, its RESULT committed, its Stop gate passed, and the holder
    died at its merge. The pass lands it (`supervisor_lost`, `finished_by: pass`) rather than blocking it."""
    stem = "sel211_green"
    p, ids, _cands = _project(tmp_path, neo4j_driver, dc, stem)
    tid = ids[stem]

    def die(*a, **k):
        raise HolderDied(DEATH)
    with monkeypatch.context() as m:
        m.setattr(W, "_merge", die)
        with pytest.raises(HolderDied):
            run_cli(p, dispatch_group, ["once"])
    assert _state(neo4j_driver, tid) == "in_progress"
    (named,) = _payloads(p, W.EVENT_WORKTREE_NAMED, tid)
    gates = [g for g in _payloads(p, QS.EVENT_STOP_GATE) if g["child_session_id"] == named["child_session_id"]]
    assert gates and gates[-1]["verdict"] == "pass", gates
    _set_claim(neo4j_driver, tid, D.holder_id(DEAD_PID))
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    (lost,) = _payloads(p, W.EVENT_SUPERVISOR_LOST, tid)
    assert lost["branch"] == named["branch"] and lost["holder"] == D.holder_id(DEAD_PID), lost
    fin = _payloads(p, D.EVENT_FINISHED, tid)[-1]
    assert fin["outcome"] == "merged" and fin["finished_by"] == W.FINISHED_BY_PASS, fin
    assert _state(neo4j_driver, tid) == "completed"
    assert git(p, "show", f"main:out/{stem}.txt").stdout == "work\n"


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_live_holder_is_left_exactly_as_before(tmp_path, neo4j_driver, dc, monkeypatch):
    """The case the change must never break: a live in-place holder holds the pass lease, so the next pass is refused
    the lease and changes nothing (no finish, no block, no commit of the session's lines)."""
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, "sel211_alive")
    lease_path = D.config_path(w["p"], w["cfg"]["lease_file"])
    holder = subprocess.Popen(
        [sys.executable, "-c", "import fcntl,sys,time\nf=open(sys.argv[1],'a+')\nfcntl.flock(f,fcntl.LOCK_EX)\n"
                               "print('held',flush=True)\ntime.sleep(120)", str(lease_path)],
        stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        _set_claim(neo4j_driver, w["tid"], D.holder_id(holder.pid))
        head = git(w["p"], "rev-parse", "HEAD").stdout
        before = (w["p"] / STORE).read_bytes()
        res = run_cli(w["p"], dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
    finally:
        holder.kill()
        holder.wait()
    assert _state(neo4j_driver, w["tid"]) == "in_progress"
    assert _payloads(w["p"], D.EVENT_FINISHED, w["tid"]) == []
    assert git(w["p"], "rev-parse", "HEAD").stdout == head
    assert not _line_committed(w["p"], W.EVENT_WORKTREE_NAMED, w["tid"])
    assert (w["p"] / STORE).read_bytes().startswith(before)


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("who", ["this_process", "another_host", "not_a_dispatcher"])
def test_planted_control_a_claim_the_lease_cannot_prove_dead_is_left_alone(tmp_path, neo4j_driver, dc, monkeypatch,
                                                                            who):
    """The flock proves only that no process on this host holds the pass lease beside this pass: a claim made by this
    very process (it holds the lease), one made on another host (a lock on this file says nothing of it) and one whose
    holder is not a dispatcher id are each left as the base code leaves them, the claim in flight."""
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, f"sel211_{who}")
    claimed_by = {"this_process": D.holder_id(),
                  "another_host": f"dispatcher:not-{socket.gethostname()}:{DEAD_PID}",
                  "not_a_dispatcher": "dispatcher:garbled"}[who]
    _set_claim(neo4j_driver, w["tid"], claimed_by)
    cfg = w["cfg"]
    claims = S._claims_in_flight(neo4j_driver, NEO4J_DB)
    assert [c["artifact_id"] for c in claims] == [w["tid"]]
    prev = Path.cwd()
    os.chdir(w["p"])
    try:
        with D.Lease(D.config_path(w["p"], cfg["lease_file"])) as lease:
            live = W.reap_dead_inplace(w["p"], neo4j_driver, NEO4J_DB, dc, None, cfg, lease, claims)
    finally:
        os.chdir(prev)
    assert [c["artifact_id"] for c in live] == [w["tid"]]
    assert _state(neo4j_driver, w["tid"]) == "in_progress"
    assert _payloads(w["p"], D.EVENT_FINISHED, w["tid"]) == []


@pytest.mark.usefixtures("neo4j_available")
def test_planted_control_a_pass_that_does_not_hold_the_lease_proves_nothing(tmp_path, neo4j_driver, dc,
                                                                             monkeypatch):
    """Without the pass lease in hand (no lease, or one this process does not hold) there is no proof, and the claim
    is left alone."""
    w = _died_mid_session(tmp_path, neo4j_driver, dc, monkeypatch, "sel211_nolease")
    claims = S._claims_in_flight(neo4j_driver, NEO4J_DB)
    lease = D.Lease(D.config_path(w["p"], w["cfg"]["lease_file"]))   # never entered: not held
    for held in (None, lease):
        live = W.reap_dead_inplace(w["p"], neo4j_driver, NEO4J_DB, dc, None, w["cfg"], held, claims)
        assert [c["artifact_id"] for c in live] == [w["tid"]]
    assert _state(neo4j_driver, w["tid"]) == "in_progress"
