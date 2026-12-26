"""SEL-004: tasks run in parallel, each in its own git worktree, and merge on green.

`cc_tasks/2026-10-07_SEL-004_worktree_per_task_dispatch.md` decisions 1 to 4 and 7, and its
Tests section, against a scratch repository (a bare `origin`, a tracked event store marked
`merge=union`) and the per-process scratch Neo4j database. Every pass is a real `seldon
dispatch once`; every launch starts a real detached supervisor (`python -m seldon dispatch
supervise`) that runs the stub `claude` in a real worktree and merges with real git. Zero
model calls, no network beyond the local bare remote.

Supervisors are detached, so each test waits on what the operator would read: the task's
graph state and the worktree lease's release record.
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    NEO4J_DB, RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states,
    write_stub,
)

pytestmark = pytest.mark.usefixtures("neo4j_available")

PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED",
            "resources": {"neo4j": {"paths": []}}, "merge_lock_timeout_s": 60,
            "gate_timeout_s": 60}

NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"

# SEL-049: how long a stub waits at a rendezvous for its peer's `start` mark before it gives up and goes on (the
# scaffold's `rendezvous`). A ceiling, not a window: a met rendezvous takes as long as the peer's launch does, and only
# a lost peer costs the full ceiling. Under `_wait_settled`'s 90 s so a missed rendezvous fails as such, not as a
# timeout. SEL-047 measured b's launch at up to about 8 s after a's under a 1-minute load of 99.
RENDEZVOUS_CEILING_S = 60
# SEL-049: how long the killed-supervisor test waits for the killed session's process to be gone.
SESSION_GONE_CEILING_S = 20


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path, **extra):
    return make_project(tmp_path, dispatch_extra={**PARALLEL, **extra})


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _wait(pred, what, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return
        time.sleep(0.25)
    raise AssertionError(f"timed out waiting for {what}")


def _leases(p):
    return {Path(x["path"]).stem: x for x in D.worktree_leases(
        p, {"lease_dir": PARALLEL.get("lease_dir", ".seldon/leases")})}


def _settled(p, driver, names):
    """Every named task has left `in_progress`, no worktree lease is held, and no finish is still removing its tree
    (SEL-313: it does so after both leases are back)."""
    states = task_states(driver)
    return (all(states.get(n) not in ("in_progress", None) for n in names)
            and not any(x["held"] for x in _leases(p).values())
            and not list((p / ".seldon" / "leases").glob(f"*{D.REMOVAL_CLAIM_SUFFIX}")))


def _supervisor_log(p, stem):
    path = p / "logs" / "dispatch" / f"{stem}.supervisor.log"
    return path.read_text() if path.exists() else "(no supervisor log)"


def _lease_states(p) -> dict:
    """Each worktree lease as the timeout message prints it: held, its holder alive (the flock, `alive`), and when
    it was taken and released."""
    return {stem: {"held": x["held"], "alive": x["alive"],
                   **{k: x["body"].get(k) for k in ("holder", "pid", "acquired_at", "last_holder", "released_at")}}
            for stem, x in _leases(p).items()}


def _dead_holders(p) -> list:
    """The leases whose holder is gone without releasing them: a probe found the holder dead (`alive` False: the
    flock free, or before `supervising` the PID gone), and a read of the body made AFTER that probe still names the
    same holder. A release writes `holder: null` before it drops the flock (`D.Lease.__exit__`), so a lease released
    between the first read and its probe reads null on the second; only a holder that died holding it does not.
    One read alone cannot tell the two apart: SEL-079's first version of this check failed on ordinary releases."""
    suspect = {stem: x["body"].get("holder") for stem, x in _leases(p).items() if x["held"] and not x["alive"]}
    if not suspect:
        return []
    again = _leases(p)
    return sorted(stem for stem, holder in suspect.items()
                  if stem in again and again[stem]["body"].get("holder") == holder)


def _wait_settled(p, driver, names, timeout=90):
    """Wait until every named task has left `in_progress` and no worktree lease is held.

    SEL-079: a lease whose holder died holding it (`_dead_holders`) can never be released by it, so the wait fails
    at once and says so, rather than at its ceiling. On the ceiling, the message names each lease's holder, whether
    it is alive, and the seconds waited: a live holder at the ceiling is a slow supervisor (SEL-079 measured its
    post-merge commits), a dead one a killed or crashed supervisor. Before SEL-079 the two read alike, because the
    lease's body keeps its holder after a SIGKILL.
    """
    t0 = time.monotonic()
    deadline = t0 + timeout
    while True:
        if _settled(p, driver, names):
            return
        dead = _dead_holders(p)
        if dead or time.monotonic() >= deadline:
            break
        time.sleep(0.25)
    logs = "\n".join(f"--- {n}\n{_supervisor_log(p, n)}" for n in names)
    why = f"holder dead for {dead}" if dead else f"timed out after {time.monotonic() - t0:.1f} s"
    raise AssertionError(f"{why}; states {task_states(driver)}\nleases "
                         f"{json.dumps(_lease_states(p), indent=1)}\n{logs}")


def _marks(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        stem, what, t = line.split()
        out.setdefault(stem, {})[what] = float(t)
    return out


def _finished(p, stem=None):
    evs = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
    if stem:
        evs = [e for e in evs if e.get("source_file") == f"cc_tasks/{stem}.md"]
    return evs


def _show(p, rev, path):
    r = git(p, "show", f"{rev}:{path}", check=False)
    return r.stdout if r.returncode == 0 else None


# ======================================================== concurrency, from the declaration

def test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge(
        tmp_path, neo4j_driver, clean_test_db, dc):
    p = _project(tmp_path)
    marks = tmp_path / "marks.txt"
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    # SEL-049: each session waits at a rendezvous for the other's start, so they overlap whatever b's launch costs.
    # The `sleep: 3` this replaces had to cover b's launch, and under load did not (SEL-047: 3 of 20 alone, 3 of 3
    # at -n 6). The dispatcher must still launch both in one pass: if it held b until a ended, a would miss the
    # rendezvous and the assertions below fail.
    def rv(peer):
        return {"peers": [peer], "ceiling_s": RENDEZVOUS_CEILING_S}
    write_stub(p, {"a": {"write": {"out/a/x.txt": "a\n"}, "rendezvous": rv("b"), "mark": str(marks)},
                   "b": {"write": {"out/b/x.txt": "b\n"}, "rendezvous": rv("a"), "mark": str(marks)}})
    ta = register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")

    out = _once(p)
    assert out.count("launching") == 2, out
    _wait_settled(p, neo4j_driver, ["a", "b"])

    m = _marks(marks)
    assert "rendezvous_met" in m["a"] and "rendezvous_met" in m["b"], m
    assert m["a"]["start"] < m["b"]["end"] and m["b"]["start"] < m["a"]["end"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    assert _show(p, "main", "out/a/x.txt") == "a\n" and _show(p, "main", "out/b/x.txt") == "b\n"
    assert _show(p, "main", "cc_tasks/a_RESULT.md") and _show(p, "main", "cc_tasks/b_RESULT.md")
    # Worktrees removed, branches deleted, main pushed, primary clean.
    assert not (p / ".claude" / "worktrees" / "a").exists() and not (p / ".claude" / "worktrees" / "b").exists()
    # FRICTION-002 Part B step 3: nothing deletes a branch; the sweep removed only the worktrees.
    assert sorted(git(p, "branch", "--list", "worktree-*", "--format=%(refname:short)").stdout.split()) == \
        ["worktree-a", "worktree-b"]
    # SEL-313: the removals come after the finish's commit and push, so a tracked store's lines about them, and nothing
    # else, may wait on main for the next push or, when the other finish held the lease, for the next pass's commit.
    assert git(p, "diff", "--name-only", "origin/main", "main").stdout in ("", "seldon_events.jsonl\n")
    assert git(p, "status", "--porcelain").stdout in ("", " M seldon_events.jsonl\n")
    fin = {e["task_id"]: e for e in _finished(p)}
    assert fin[ta]["outcome"] == "merged" and fin[tb]["outcome"] == "merged"
    assert fin[ta]["ok"] is True and fin[ta]["merge"]["undeclared_writes"] == []
    launched = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]
    assert {pl["mode"] for pl in launched} == {"worktree"}
    assert all(pl["criteria"]["c10"]["ok"] and pl["criteria"]["c11"]["ok"] for pl in launched)


def test_overlapping_tasks_serialize(tmp_path, neo4j_driver, clean_test_db, dc):
    """Two overlapping tasks serialize: the later one waits, says on what, and starts on a later pass once the first
    has merged.

    SEL-193 (AD-041-R5): the wiring claim, kept whole-pass: a pass reads both Touches headers from the task files on
    disk, launches one, prints `waits (overlap) on <id8>` for the other and leaves it `proposed`, and a later pass
    launches it once the first has merged, so their sessions do not overlap. The rule claim (which pairs overlap, the
    deferral and its `overlap` text, plan by plan, for these paths and for two `neo4j` tasks) is
    `test_dispatch_concurrency.py::test_the_later_of_two_overlapping_tasks_waits_while_the_first_runs_and_launches_after_it`.
    The `two_neo4j_tasks` case was retired as a pass here: its wiring was this one's, word for word."""
    p = _project(tmp_path)
    marks = tmp_path / "marks.txt"
    add_task(p, "a", NONEXCL.format(touches="out/**"))
    add_task(p, "b", NONEXCL.format(touches="out/b.txt"))
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "sleep": 2, "mark": str(marks)},
                   "b": {"write": {"out/b.txt": "b\n"}, "mark": str(marks)}})
    ta = register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")

    out = _once(p)
    assert out.count("launching") == 1 and f"waits (overlap) on {ta[:8]}" in out, out
    _wait_settled(p, neo4j_driver, ["a"])
    assert task_states(neo4j_driver)["b"] == "proposed"
    assert _once(p).count("launching") == 1
    _wait_settled(p, neo4j_driver, ["a", "b"])
    m = _marks(marks)
    assert m["a"]["end"] <= m["b"]["start"], m
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}


def test_an_exclusive_task_waits_for_running_ones_and_blocks_new_ones(
        tmp_path, neo4j_driver, clean_test_db, dc):
    """A task with neither header is exclusive. It waits for the running worktree task; a
    disjoint task registered after it does not start ahead of it; it then runs ALONE (in its own
    worktree since FRICTION-002); the disjoint task follows.

    SEL-193 (AD-041-R5): kept whole-pass for its wiring claim: an exclusive task the plan launches takes the parallel
    pass's in-place branch (`_launch_inplace`), which runs its session to its end inside the pass, in a worktree, and
    only then does a later pass launch the disjoint task. No other whole-pass test fails when that branch is skipped
    (SEL-193 break WB4, 18 files). The rule claim (who waits on whom, plan by plan) is
    `test_dispatch_concurrency.py::test_an_exclusive_task_runs_between_the_running_task_and_a_later_disjoint_one`."""
    p = _project(tmp_path)
    marks = tmp_path / "marks.txt"
    add_task(p, "r", NONEXCL.format(touches="out/r/"))
    add_task(p, "x")
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    # SEL-049: r runs until this test releases it, by a rendezvous whose peer is the test itself (`checked`), so r is
    # still running at the second pass whatever registering x and b costs. Its `sleep: 3` had to cover that, and
    # under load did not: SEL-047's one failure found r's merge under way (`dirty_tree`), not `exclusive_waits`.
    write_stub(p, {"r": {"write": {"out/r/1.txt": "r\n"}, "mark": str(marks),
                         "rendezvous": {"peers": ["checked"], "ceiling_s": RENDEZVOUS_CEILING_S}},
                   "x": {"write": {"out/x.txt": "x\n"}, "complete": True, "mark": str(marks)},
                   "b": {"write": {"out/b/1.txt": "b\n"}, "mark": str(marks)}})
    tr = register(p, neo4j_driver, dc, "r", "2026-10-07T00:00:01Z")
    assert _once(p).count("launching") == 1
    tx = register(p, neo4j_driver, dc, "x", "2026-10-07T00:00:02Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:03Z")

    try:
        out = _once(p)
    finally:
        with open(marks, "a") as fh:   # release r even when the pass raised, so its supervisor does not linger
            fh.write(f"checked start {time.time()}\n")
    assert "launching" not in out, out
    assert f"waits (exclusive_waits) on {tr[:8]}" in out
    assert f"waits (exclusive) on {tx[:8]}" in out
    _wait_settled(p, neo4j_driver, ["r"])
    assert "rendezvous_met" in _marks(marks)["r"]

    out = _once(p)   # x runs in place, synchronously, and b waits behind it
    # FRICTION-002 Part B: an exclusive task runs alone, as before, but in its own worktree like every task.
    # DISP-001R Part A: the CLI names the worktree; the pass records it from the session's `init`.
    assert f"launching {tx[:8]} cc_tasks/x.md in a worktree the CLI names -> logs/dispatch/x.log" in out, out
    assert "stub cwd: worktree" in (p / "logs" / "dispatch" / "x.log").read_text()
    assert task_states(neo4j_driver)["x"] == "completed"
    assert task_states(neo4j_driver)["b"] == "proposed"
    assert _once(p).count("launching") == 1
    _wait_settled(p, neo4j_driver, ["b"])
    m = _marks(marks)
    assert m["r"]["end"] <= m["x"]["start"] and m["x"]["end"] <= m["b"]["start"], m
    assert task_states(neo4j_driver) == {"r": "completed", "x": "completed", "b": "completed"}


# ================================================================ merge on green, by union

def test_union_merge_of_two_event_appends_is_valid(tmp_path, neo4j_driver, clean_test_db, dc):
    """Decision 4: both sessions append to the tracked event store in their own worktrees;
    `merge=union` merges them, and the merged store is valid JSONL with unique event ids and
    both appends in it."""
    p = _project(tmp_path)
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    write_stub(p, {"a": {"append_event": True, "sleep": 1},
                   "b": {"append_event": True, "sleep": 2}})
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    assert _once(p).count("launching") == 2
    _wait_settled(p, neo4j_driver, ["a", "b"])

    # SEL-047 saw this fail 2 of 20 alone with task a `blocked` and nothing else to read (SEL-048): the supervisors'
    # logs and the finished outcomes go in the message, as `_wait_settled` gives on a timeout, so a failure says why.
    states = task_states(neo4j_driver)
    assert states == {"a": "completed", "b": "completed"}, (
        f"states {states}\nfinished {_finished(p)}\n"
        + "\n".join(f"--- {n}\n{_supervisor_log(p, n)}" for n in ("a", "b")))
    store = _show(p, "main", "seldon_events.jsonl")
    lines = [json.loads(ln) for ln in store.splitlines() if ln.strip()]
    ids = [e["event_id"] for e in lines]
    assert len(ids) == len(set(ids))
    notes = sorted(e["payload"]["stem"] for e in lines if e["event_type"] == "note_recorded")
    assert notes == ["a", "b"]
    assert {e["outcome"] for e in _finished(p)} == {"merged"}


def test_a_duplicate_event_id_in_a_union_file_is_merge_blocked(tmp_path, neo4j_driver,
                                                               clean_test_db, dc):
    """The union driver keeps both sides' lines and cannot see a duplicated record; the
    post-merge check does, and the merge fails as merge_blocked.

    SEL-195 (AD-041-R5):
    - Rule claim: `tests/test_merge_decision.py::test_a_duplicate_event_id_in_a_union_file_blocks_and_names_the_file_and_the_id`.
    - Wiring claim, kept here: `_merge` reads each union file at the tip and on main and blocks on the verdict.
    - Only this test catches the break of that call, WB3b in `docs/evidence/sel195/`. Breaking the first call site
      alone (WB3) is caught by no test: the check inside the lease catches it."""
    p = _project(tmp_path)
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    first = (p / "seldon_events.jsonl").read_text().splitlines()[0]
    write_stub(p, {"a": {"write": {"seldon_events.jsonl": first + "\n"}}})
    assert _once(p).count("launching") == 1
    _wait_settled(p, neo4j_driver, ["a"])
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "union_invalid"
    assert fin["merge"]["files"] == ["seldon_events.jsonl"]
    assert task_states(neo4j_driver)["a"] == "blocked"


def _issues(driver):
    with driver.session(database=NEO4J_DB) as s:
        return [dict(r) for r in s.run(
            "MATCH (i:Issue)-[:remediated_by|REMEDIATED_BY]->(t:ResearchTask) "
            "RETURN i.issue_type AS type, i.files AS files, i.merge_reason AS reason, "
            "t.name AS task, i.state AS state")]


def test_a_conflicting_rebase_ends_merge_blocked_with_an_issue(tmp_path, neo4j_driver,
                                                              clean_test_db, dc):
    """Decision 3: both declare disjoint Touches but both append to `shared.txt`. The first
    merges; the second's rebase conflicts, is aborted, and nothing is resolved: the task is
    blocked and `dispatch_merge: merge_blocked`, an Issue names the file, the worktree and
    branch stay as the session left them, and main does not move."""
    p = _project(tmp_path)
    (p / "shared.txt").write_text("base\n")
    git(p, "add", "shared.txt")
    git(p, "commit", "-q", "-m", "shared")
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    write_stub(p, {"a": {"write": {"shared.txt": "from a\n"}, "sleep": 1},
                   "b": {"write": {"shared.txt": "from b\n"}, "sleep": 3}})
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    tb = register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    assert _once(p).count("launching") == 2
    _wait_settled(p, neo4j_driver, ["a", "b"])

    assert task_states(neo4j_driver) == {"a": "completed", "b": "blocked"}
    fin = _finished(p, "b")[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "rebase_conflict"
    assert fin["merge"]["files"] == ["shared.txt"]
    assert _issues(neo4j_driver) == [{"type": "merge_blocked", "files": ["shared.txt"],
                                      "reason": "rebase_conflict", "task": "b",
                                      "state": "open"}]
    with neo4j_driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH (t:ResearchTask {artifact_id:$i}) RETURN t.dispatch_merge AS m",
                     i=tb).single()["m"] == "merge_blocked"
    # Left exactly as the session left it: the worktree, the branch with b's commit, no
    # rebase in progress, and main carrying only a's line.
    wt = p / ".claude" / "worktrees" / "b"
    assert wt.is_dir() and (wt / "shared.txt").read_text() == "base\nfrom b\n"
    assert git(wt, "status", "--porcelain").stdout == ""
    assert _show(p, "main", "shared.txt") == "base\nfrom a\n"
    assert _finished(p, "a")[-1]["merge"]["undeclared_writes"] == ["shared.txt"]


@pytest.mark.parametrize("red", [False, True], ids=["green", "red"])
def test_main_moving_under_the_write_set_reruns_the_gate(tmp_path, neo4j_driver,
                                                         clean_test_db, dc, red):
    """Decision 3: when main moved and the rebase changed a file in the task's write set, the
    gate is rerun in the worktree. Green merges with `regated: true`; red is merge_blocked
    with the overlapping files named and main untouched by the task.

    SEL-195 (AD-041-R5):
    - Rule claim (which files a re-gate is due on):
      `tests/test_merge_decision.py::test_main_moving_under_the_write_set_regates_on_the_files_both_changed_and_not_on_the_union_store`.
    - Each case keeps its pass for a wiring claim no other test makes. The breaks are in `docs/evidence/sel195/`.
    - `[green]`: a green re-gate lets the merge through. Only this case catches WB5.
    - `[red]`: a red re-gate blocks the merge `regate_red`. Only this case catches WB2.
    - Both cases catch WB1, the re-gate skipped."""
    # SEL-042 (AD-034-R26): a's own merge now runs the gate too (its session ran no check), so the gate must pass on
    # a's tree and fail only on b's tree rebased over a: red when a's RED and b's mark are both present.
    gate = "! { test -e RED && test -e out/b/mark; }"
    p = _project(tmp_path, gate_command=gate)
    (p / "shared.txt").write_text("one\ntwo\nthree\nfour\nfive\nsix\n")
    git(p, "add", "shared.txt")
    git(p, "commit", "-q", "-m", "shared")
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    a_spec = {"replace": {"shared.txt": ["one\n", "ONE\n"]}, "sleep": 1}
    if red:
        a_spec["write"] = {"RED": "the gate fails while this file exists beside b's mark\n"}
    write_stub(p, {"a": a_spec, "b": {"replace": {"shared.txt": ["six\n", "SIX\n"]},
                                      "write": {"out/b/mark": "b\n"}, "sleep": 3}})
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    assert _once(p).count("launching") == 2
    _wait_settled(p, neo4j_driver, ["a", "b"])

    fa, fb = _finished(p, "a")[-1], _finished(p, "b")[-1]
    assert fa["outcome"] == "merged" and fa["merge"]["regated"] is False
    gate_log = p / "logs" / "dispatch" / "b.gate.log"
    assert gate_log.is_file() and gate in gate_log.read_text()
    assert fa["merge"]["gate_evidence"]["source"] == "merge_gate"
    if red:
        assert fb["outcome"] == "merge_blocked" and fb["merge"]["reason"] == "regate_red"
        assert fb["merge"]["files"] == ["shared.txt"]
        assert task_states(neo4j_driver)["b"] == "blocked"
        assert _show(p, "main", "shared.txt").endswith("six\n")
    else:
        assert fb["outcome"] == "merged" and fb["merge"]["regated"] is True
        assert _show(p, "main", "shared.txt") == "ONE\ntwo\nthree\nfour\nfive\nSIX\n"


# ============================================================================== recovery

def test_a_killed_supervisor_is_marked_by_the_next_pass_and_its_worktree_kept(
        tmp_path, neo4j_driver, clean_test_db, dc):
    """Decision 7: SIGKILL the supervisor and its session mid-run. The next pass finds the
    worktree lease naming a dead PID, blocks the task with `outcome: holder_gone`, keeps the
    worktree, and keeps the lease for the operator's PID-gated reap."""
    p = _project(tmp_path)
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    marks = tmp_path / "marks.txt"
    pidfile = tmp_path / "session.pid"
    write_stub(p, {"a": {"write": {"out/a/1.txt": "partial\n"}, "sleep": 60, "mark": str(marks),
                         "pidfile": str(pidfile)}})
    ta = register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    assert _once(p).count("launching") == 1
    log = p / "logs" / "dispatch" / "a.log"
    _wait(lambda: log.exists() and "stub cwd: worktree" in log.read_text()
          and _leases(p)["a"]["body"].get("supervising"), "session start", timeout=20)
    _wait(pidfile.exists, "session pid", timeout=20)
    session = int(pidfile.read_text())
    body = _leases(p)["a"]["body"]
    pid = body["pid"]
    os.killpg(pid, signal.SIGKILL)
    # SEL-068: the supervisor inspects its session, which therefore runs in a process group of its own (so a reap ends
    # its children), recorded in the lease at spawn. Killing "the supervisor and its session" is both groups.
    from seldon.commands.dispatch_worktree import SESSION_PGID_FIELD
    os.killpg(body[SESSION_PGID_FIELD], signal.SIGKILL)
    os.waitpid(pid, 0)   # this test process is its parent; in production launchd reaps it
    # SEL-049: wait for the session to be gone, under a ceiling.
    _wait(lambda: not D.pid_alive(session), "killed session to exit", timeout=SESSION_GONE_CEILING_S)

    out = run_cli(p, dispatch_group, ["once"]).output
    assert f"STALE: {ta[:8]} a" in out, out
    assert task_states(neo4j_driver)["a"] == "blocked"
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "holder_gone" and fin["ok"] is False
    assert (p / ".claude" / "worktrees" / "a" / "out" / "a" / "1.txt").read_text() == "partial\n"
    lease = _leases(p)["a"]
    assert lease["held"] and not lease["alive"]
    assert "STALE" not in run_cli(p, dispatch_group, ["once"]).output  # marked once
    # Killed mid-session, not after it: the 60-second session started, is gone, and never ran to its end. SEL-049:
    # read from the session's own marks, not from a `< 30` s budget on the test's clock (SEL-047: 31.0 s under load).
    m = _marks(marks)
    assert "start" in m["a"] and "end" not in m["a"], m
    assert "EXIT=" not in log.read_text()
    reap = run_cli(p, dispatch_group, ["lease", "reap", "--task", "a"])
    assert json.loads(reap.output)["reaped"] is True


# ========================================================== the declaration, at the pass

def test_an_unparseable_declaration_refuses_with_the_grammar_and_status_shows_waits(
        tmp_path, neo4j_driver, clean_test_db, dc):
    p = _project(tmp_path)
    add_task(p, "bad", "**Exclusive:** no\n**Touches:** neo4J\n")
    register(p, neo4j_driver, dc, "bad", "2026-10-07T00:00:01Z")
    out = _once(p)
    assert "concurrency_undeclared: c10" in out and D.CONCURRENCY_GRAMMAR in out, out
    assert "unknown resource 'neo4J'" in out
    assert task_states(neo4j_driver)["bad"] == "proposed"
    status = json.loads(run_cli(p, dispatch_group, ["status", "--json"]).output)
    assert status["max_parallel"] == PARALLEL["max_parallel"]
    row = status["tasks"][0]
    assert row["criteria"]["c10"]["ok"] is False


def test_status_shows_a_running_worktree_and_why_the_next_task_waits(
        tmp_path, neo4j_driver, clean_test_db, dc):
    p = _project(tmp_path)
    add_task(p, "a", NONEXCL.format(touches="neo4j"))
    add_task(p, "b", NONEXCL.format(touches="neo4j"))
    # DISP-001R: the pass now returns only once the CLI has cut a's worktree, so a must outlast two status calls.
    write_stub(p, {"a": {"sleep": 12}})
    ta = register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    assert _once(p).count("launching") == 1
    text = run_cli(p, dispatch_group, ["status"]).output
    assert "worktree     : a  .claude/worktrees/a on worktree-a  lease dispatcher:" in text, text
    assert "(alive)" in text
    status = json.loads(run_cli(p, dispatch_group, ["status", "--json"]).output)
    b = next(r for r in status["tasks"] if r["name"] == "b")
    assert b["criteria"]["c6"]["deferred"] == {"reason": "overlap", "with": [ta],
                                               "overlap": ["neo4j"]}
    _wait_settled(p, neo4j_driver, ["a"])


# SEL-195 (AD-041-R5) retired `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt`.
# - Its rule claim is that a move of main made only of `shared_paths` and union files is housekeeping, so the round
#   rebases over it inside the lease. That claim is now
#   `tests/test_merge_decision.py::test_a_busy_shared_ledger_is_housekeeping_so_the_round_rebases_inside_the_lease`.
# - Its wiring claim is that `_merge` acts on that decision inside the lease. A break of it (WB4,
#   `docs/evidence/sel195/`) fails five other whole-pass tests: `test_sel038_journals_and_held_releases.py` (3),
#   `test_sel042_stopped_session_never_merges.py` (1) and `test_sel078_store_lock.py` (1).
# - The ledger lines' commit is carried by
#   `test_worktree_shared_state.py::test_the_pass_commits_shared_ledger_appends_and_does_not_wait_on_them`.


def test_a_supervisor_killed_alone_has_its_orphaned_session_terminated(
        tmp_path, neo4j_driver, clean_test_db, dc):
    """Review finding: SIGKILL of the supervisor alone left `claude` running, writing into the
    kept worktree and spending, with nothing to merge it. The next pass marks the task by the
    flock (not the PID) and terminates the recorded process group."""
    p = _project(tmp_path)
    pidfile = tmp_path / "session.pid"
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    write_stub(p, {"a": {"pidfile": str(pidfile), "sleep": 60}})
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    assert _once(p).count("launching") == 1
    _wait(lambda: pidfile.exists() and _leases(p)["a"]["body"].get("supervising"),
          "session start")
    session = int(pidfile.read_text())
    sup = _leases(p)["a"]["body"]["pid"]
    os.kill(sup, signal.SIGKILL)
    os.waitpid(sup, 0)
    assert D.pid_alive(session)

    out = run_cli(p, dispatch_group, ["once"]).output
    assert "STALE" in out, out
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "holder_gone" and fin["orphaned_session_terminated"] is True
    _wait(lambda: not D.pid_alive(session), "orphaned session to exit", timeout=20)
    assert task_states(neo4j_driver)["a"] == "blocked"


def test_the_wait_reads_a_holder_that_died_holding_its_lease_as_dead_and_a_release_as_not(tmp_path, monkeypatch):
    """SEL-079: `_wait_settled` fails at once on a dead holder. A lease body naming a supervising holder with its
    flock free is dead; the same reading followed by the release record (written before the flock drops, as
    `D.Lease.__exit__` does) is a release, not a death. The first version of the check read one body and failed on
    ordinary releases under load."""
    path = D.worktree_lease_path(tmp_path, {"lease_dir": PARALLEL.get("lease_dir", ".seldon/leases")}, "a")
    path.parent.mkdir(parents=True)
    held = {"holder": "dispatcher:host:1", "pid": 1, "supervising": True, "task": "t"}
    path.write_text(json.dumps(held))   # nobody holds the flock: the holder died holding the lease
    assert _dead_holders(tmp_path) == ["a"]

    real = _leases
    calls = {"n": 0}

    def releasing_between_reads(p):
        out = real(p)
        calls["n"] += 1
        if calls["n"] == 1:   # the holder releases after the first read and its probe
            path.write_text(json.dumps({"holder": None, "pid": None, "last_holder": held["holder"]}))
        return out
    monkeypatch.setattr(sys.modules[__name__], "_leases", releasing_between_reads)
    assert _dead_holders(tmp_path) == []
    assert calls["n"] == 2


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """SEL-004's worktree mechanics are under test here, not AD-037-R9's hold: this stands in for an accepted opt-in
    record naming the scaffold project (the hold itself is `tests/test_dispatch_parallel_held.py`)."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
