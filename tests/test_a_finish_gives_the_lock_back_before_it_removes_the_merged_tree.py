"""SEL-313: a supervisor's finish gives the dispatch lock back, then removes the merged tree and its scratch folder.

On 2026-12-25 factory's finishes held the lock for a median of 147 s and the two removals were 112 s of it, so the slot a
finish had freed could not be filled until its deletions ended (`docs/evidence/diag014/`). The rule and its reasons:
AD-034 ADDENDUM 57.

The scenarios drive real passes and real supervisors over a scratch project, as `test_dispatch_parallel.py` does. The slow
removal is a `git` first on PATH that stops at `git worktree remove` until the test opens a gate; everything else goes to
the real git. The cases of the sweep's own rule are planted.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import time
from datetime import datetime
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_next_pass as NEXT
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.config import load_project_config
from seldon.core import dispatch as D
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, write_stub,
)

#: Two lanes, and a store outside the tree as in both projects that run two lanes on this machine's busiest queues.
TWO_LANES = {"max_parallel": 2, "merge_lock_timeout_s": 60, "gate_timeout_s": 60}
#: A guard against a hang, not a window: at a load of 200 one real pass takes minutes (SEL-296).
HANG_S = 600
SAME_FILES = "**Exclusive:** no\n**Touches:** out/\n"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _alone(monkeypatch, tmp_path):
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv(D.SCRATCH_HOME_ENV, str(tmp_path / "scratch_home"))


class Gate:
    """`git worktree remove` waits here. `reached` holds one line for each removal that came this far."""

    def __init__(self, tmp_path: Path):
        self.open_file, self.reached_file = tmp_path / "gate_open", tmp_path / "gate_reached"
        bin_dir = tmp_path / "slow_bin"
        bin_dir.mkdir()
        shim = bin_dir / "git"
        shim.write_text(
            "#!/bin/sh\n"
            'case "$1 $2" in "worktree remove")\n'
            f'  echo "$4" >> "{self.reached_file}"\n'
            f"  n=0; while [ ! -e '{self.open_file}' ] && [ $n -lt {HANG_S * 5} ]; do sleep 0.2; n=$((n+1)); done;;\n"
            "esac\n"
            f'exec "{shutil.which("git")}" "$@"\n', encoding="utf-8")
        shim.chmod(0o755)
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"

    def open(self) -> None:
        self.open_file.touch()

    def reached(self) -> list:
        return self.reached_file.read_text().splitlines() if self.reached_file.exists() else []


@pytest.fixture
def gate(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", os.environ["PATH"])      # undone after the test, whatever `Gate` put first on it
    g = Gate(tmp_path)
    yield g
    g.open()                                            # a supervisor a failed test left behind ends


def _wait(pred, what: str, p: Path | None = None) -> None:
    deadline = time.monotonic() + HANG_S
    while not pred():
        if time.monotonic() > deadline:
            logs = "\n".join(f.read_text() for f in (p / "logs/dispatch").glob("*.supervisor.log")) if p else ""
            raise AssertionError(f"timed out waiting for {what}\n{logs}")
        time.sleep(0.2)


def _records(p: Path, kind: str) -> list:
    return [e for e in read_events(p) if e["event_type"] == kind]


def _at(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def _journal(p: Path, lock: str, event: str) -> list:
    path = p / ".seldon" / D.LOCK_JOURNAL_FILE
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return [r for r in rows if r["lock"] == lock and r["event"] == event]


def _once(p: Path) -> str:
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _merged_and_removing(tmp_path, driver, dc, gate) -> tuple:
    """`a` has merged and its finish is stopped inside the removal of its tree; `b`, which shares a file with `a`, waits.
    Returns the project, `a`'s id and its supervisor's pid."""
    p = make_project(tmp_path, dispatch_extra=TWO_LANES, placement="common_dir")
    add_task(p, "a", SAME_FILES)
    add_task(p, "b", SAME_FILES)
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}, "b": {"write": {"out/b.txt": "b\n"}}})
    ta = register(p, driver, dc, "a", "2026-12-25T00:00:01Z")
    register(p, driver, dc, "b", "2026-12-25T00:00:02Z")
    out = _once(p)
    assert out.count("launching") == 1, out
    _wait(gate.reached, "the removal of a's tree", p)
    return p, ta, int(re.search(r"supervisor pid (\d+)", out).group(1))


def test_the_lock_is_back_before_the_removal_and_the_next_task_launches_beside_the_standing_tree(
        tmp_path, neo4j_driver, clean_test_db, dc, gate):
    p, ta, _pid = _merged_and_removing(tmp_path, neo4j_driver, dc, gate)
    tree_a = p / ".claude" / "worktrees" / "a"
    scratch_a = Path(_records(p, D.EVENT_LAUNCHED)[0]["payload"]["scratch"])
    # The finish is on record and its lock is back, the worktree's lease with it, while the tree still stands.
    assert task_states(neo4j_driver)["a"] == "completed"
    assert not D.flock_held(p / ".seldon" / "dispatch.lock"), "the finish removes the tree while it holds the lock"
    released = _journal(p, D.LOCK_MERGE, "released")
    assert len(released) == 1 and tree_a.is_dir() and scratch_a.is_dir()
    assert not any(x["held"] for x in D.worktree_leases(p, D.load_dispatch_config(p)))

    out = _once(p)
    # The pass is not stopped by the standing tree, launches into another one, and leaves this one to its finish.
    assert out.count("launching") == 1 and ".claude/worktrees/a kept (its finish is removing it)" in out, out
    assert gate.reached() == [str(tree_a)] and tree_a.is_dir() and scratch_a.is_dir()
    assert not _records(p, D.EVENT_WORKTREE_REMOVED)
    launched = _records(p, D.EVENT_LAUNCHED)
    assert [e["payload"]["source_file"] for e in launched] == ["cc_tasks/a.md", "cc_tasks/b.md"]

    gate.open()
    _wait(lambda: len(_records(p, D.EVENT_SCRATCH_REMOVED)) == 2, "both launches' removals", p)
    trees = [e for e in _records(p, D.EVENT_WORKTREE_REMOVED)]
    assert sorted(e["payload"]["worktree"] for e in trees) == [".claude/worktrees/a", ".claude/worktrees/b"]
    assert not tree_a.exists() and not scratch_a.exists()
    [mine] = [e for e in trees if e["payload"]["task_id"] == ta]
    assert _at(released[0]["at"]) < _at(mine["timestamp"])
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}
    logs = "".join(f.read_text() for f in (p / "logs/dispatch").glob("*.supervisor.log"))
    assert "NOT" not in logs and "Traceback" not in logs, logs
    _wait(lambda: not list((p / ".seldon/leases").glob(f"*{D.REMOVAL_CLAIM_SUFFIX}")), "the claims to go", p)


def test_a_finish_killed_after_the_release_leaves_a_tree_the_next_pass_removes(
        tmp_path, neo4j_driver, clean_test_db, dc, gate):
    p, ta, pid = _merged_and_removing(tmp_path, neo4j_driver, dc, gate)
    os.killpg(pid, signal.SIGKILL)                      # the supervisor leads its own group; the held `git` is in it
    claim = next((p / ".seldon/leases").glob(f"*{D.REMOVAL_CLAIM_SUFFIX}"))
    _wait(lambda: not D.flock_held(claim), "the kernel to drop the dead finish's claim")
    scratch_a = Path(_records(p, D.EVENT_LAUNCHED)[0]["payload"]["scratch"])
    assert (p / ".claude/worktrees/a").is_dir() and scratch_a.is_dir()
    gate.open()
    _once(p)
    assert not (p / ".claude/worktrees/a").exists() and not scratch_a.exists()
    for kind in (D.EVENT_WORKTREE_REMOVED, D.EVENT_SCRATCH_REMOVED):
        assert [e["payload"]["task_id"] for e in _records(p, kind)].count(ta) == 1, kind
    assert not claim.exists(), "the pass that did the dead finish's work removes its claim file too"


def test_a_serial_pass_still_removes_its_own_tree_before_it_ends(tmp_path, neo4j_driver, clean_test_db, dc):
    """Its order does not change: the lock it would give back is the pass's own, held until the pass ends."""
    p = make_project(tmp_path, placement="common_dir")
    add_task(p, "a")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}}})
    register(p, neo4j_driver, dc, "a", "2026-12-25T00:00:01Z")
    _once(p)
    assert not (p / ".claude/worktrees/a").exists()
    [removed], [released] = _records(p, D.EVENT_WORKTREE_REMOVED), _journal(p, D.LOCK_PASS_LEASE, "released")
    assert _at(removed["timestamp"]) < _at(released["at"])


def test_the_next_pass_is_asked_for_before_the_removals_and_after_both_leases(
        tmp_path, neo4j_driver, clean_test_db, monkeypatch):
    p = make_project(tmp_path, dispatch_extra=TWO_LANES, placement="common_dir")
    cfg, order = D.load_dispatch_config(p), []

    def supervise(*_a, removals, **_k):
        removals.append("c-1")

    def leases_held():
        return D.flock_held(p / ".seldon/dispatch.lock") or any(x["held"] for x in D.worktree_leases(p, cfg))
    monkeypatch.setattr(W, "_supervise", supervise)
    monkeypatch.setattr(NEXT, "request", lambda *_a: order.append(("next pass", leases_held())))
    monkeypatch.setattr(W, "remove_after_release", lambda _p, _c, _s, removals: order.append((list(removals), leases_held())))
    res = run_cli(p, dispatch_group, ["supervise", "t-1", "--extra", json.dumps({"worktree_task": "t-1", "stem": "a"})])
    assert res.exit_code == 0, res.output
    assert order == [("next pass", False), (["c-1"], False)]


# ------------------------------------------------------------------------------------------- the sweep's own rule

def _landed(p: Path, name: str) -> dict:
    """A landed launch with its tree and its scratch folder still on disk."""
    rel, branch, child = f".claude/worktrees/{name}", f"worktree-{name}", f"c-{name}"
    git(p, "worktree", "add", "-q", rel, "-b", branch, "main")
    scratch = D.make_scratch(name, child)
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": f"t-{name}", "child_session_id": child, **scratch}))
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted",
                               {"task_id": f"t-{name}", "child_session_id": child, "outcome": "merged", "ok": True,
                                "worktree": rel, "branch": branch}))
    return {"child_session_id": child, "tree": p / rel, "scratch": Path(scratch["scratch"])}


def test_a_finish_removes_its_own_and_a_pass_leaves_what_a_live_finish_claims(tmp_path):
    p = make_project(tmp_path)
    cfg = D.load_dispatch_config(p)
    mine, other = _landed(p, "mine"), _landed(p, "other")
    removals: list = []
    assert W.sweep_after_merge(p, None, {"writes": []}, finish=mine, removals=removals) == []
    assert mine["tree"].is_dir() and D.removal_claimed(p, cfg, mine["child_session_id"])
    # A pass that comes meanwhile takes the other, whose finish is dead, and leaves this one.
    W.sweep(p)
    W.sweep_scratch(p)
    assert not other["tree"].exists() and not other["scratch"].exists()
    assert mine["tree"].is_dir() and mine["scratch"].is_dir()
    third = _landed(p, "third")
    W.remove_after_release(p, load_project_config(p), None, removals)
    assert not mine["tree"].exists() and not mine["scratch"].exists()
    assert third["tree"].is_dir() and third["scratch"].is_dir(), "outside the lock a finish touches only its own"
    assert not D.removal_claimed(p, cfg, mine["child_session_id"])
    assert len(_records(p, D.EVENT_WORKTREE_REMOVED)) == len(_records(p, D.EVENT_SCRATCH_REMOVED)) == 2


def test_a_scratch_folder_still_going_is_left_when_its_tree_is_gone(tmp_path):
    """The tree goes first, so a pass can come between the two."""
    p = make_project(tmp_path)
    mine, removals = _landed(p, "mine"), []
    W.sweep_after_merge(p, None, {"writes": []}, finish=mine, removals=removals)
    subprocess.run(["git", "worktree", "remove", "--force", str(mine["tree"])], cwd=p, check=True)
    assert W.sweep_scratch(p) == [] and mine["scratch"].is_dir()
    W.remove_after_release(p, load_project_config(p), None, removals)
    assert not mine["scratch"].exists()


@pytest.mark.parametrize("held", [False, True], ids=["lease free", "a pass holds the lease"])
def test_the_removal_records_leave_a_tracked_store_clean_unless_a_pass_is_on(tmp_path, held):
    """A store in the tree left modified reads as a dirty tree, and nothing is eligible until a pass commits it. With a
    pass on, its own commits are not raced: the lines wait for it or the next one."""
    p = make_project(tmp_path)
    mine, removals = _landed(p, "mine"), []
    git(p, "commit", "-qam", "the finish's own commit")
    W.sweep_after_merge(p, None, {"writes": []}, finish=mine, removals=removals)
    lease = D.Lease(p / ".seldon/dispatch.lock")
    if held:
        lease.__enter__()
    try:
        W.remove_after_release(p, load_project_config(p), None, removals)
    finally:
        lease.__exit__(None, None, None)
    assert not mine["tree"].exists() and not mine["scratch"].exists()
    assert git(p, "status", "--porcelain").stdout == (" M seldon_events.jsonl\n" if held else "")


def test_a_merge_that_changed_the_running_code_still_leaves_its_tree_to_the_next_pass(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    monkeypatch.setattr(W, "own_code_moved", lambda *_a: ["seldon/x.py"])
    mine, removals = _landed(p, "mine"), []
    W.sweep_after_merge(p, None, {"writes": ["seldon/x.py"]}, finish=mine, removals=removals)
    assert removals == [] and not D.removal_claimed(p, D.load_dispatch_config(p), mine["child_session_id"])
    assert mine["tree"].is_dir()


def test_a_removal_that_fails_is_said_and_its_claim_is_given_back(tmp_path, monkeypatch, capsys):
    """The finish is recorded and pushed by then: a housekeeping step may not make it look failed."""
    p = make_project(tmp_path)
    mine, removals = _landed(p, "mine"), []
    W.sweep_after_merge(p, None, {"writes": []}, finish=mine, removals=removals)

    def broken(*_a, **_k):
        raise OSError("disk")
    monkeypatch.setattr(W, "sweep", broken)
    W.remove_after_release(p, load_project_config(p), None, removals)
    assert "OSError: disk" in capsys.readouterr().err
    assert not D.removal_claimed(p, S.D.load_dispatch_config(p), mine["child_session_id"])
