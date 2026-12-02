"""SEL-096 Part B (AD-040-R1): under `event_store.placement: common_dir` the store is one file in git's common directory,
and the merge round never touches it.

`cc_tasks/2026-12-01_SEL-096_the_event_store_can_live_in_the_common_directory_and_be_sealed_to_its_own_ref_behind_a_switch.md`
Part B step 3, the test that fails first: the dispatch scaffold (`tests/dispatch_scaffold.py`: a real repository with a
bare origin, real detached supervisors, a stub `claude` in real worktrees, real git merges) with `placement:
common_dir`. Two parallel non-exclusive tasks each append to the store from their own worktree and merge. No merge
names the store, no `record:` commit is made, both tasks' lines are in the one store file once each, and a seal puts
them on `refs/seldon/events`. Its red run on main is `docs/evidence/sel096/red_store_placement_on_main.txt`.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, \
    write_stub

pytestmark = pytest.mark.usefixtures("neo4j_available")

#: As `tests/test_dispatch_parallel.py` runs two disjoint tasks at once.
PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED",
            "resources": {"neo4j": {"paths": []}}, "merge_lock_timeout_s": 60,
            "gate_timeout_s": 60}
NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"
#: How long the two sessions may take to settle: `test_dispatch_parallel._wait_settled`'s ceiling.
SETTLE_S = 90
STORE = "seldon_events.jsonl"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


@pytest.fixture(autouse=True)
def _parallel_opted_in(monkeypatch):
    """The worktree mechanics are under test, not AD-037-R9's hold (as in `tests/test_dispatch_parallel.py`)."""
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _settled(p, driver, names):
    states = task_states(driver)
    leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
    return all(states.get(n) not in ("in_progress", None) for n in names) and not any(x["held"] for x in leases)


def _wait_settled(p, driver, names):
    import time
    deadline = time.monotonic() + SETTLE_S
    while time.monotonic() < deadline:
        if _settled(p, driver, names):
            return
        time.sleep(0.25)
    logs = "\n".join(f"--- {n}\n" + ((p / "logs" / "dispatch" / f"{n}.supervisor.log").read_text()
                                     if (p / "logs" / "dispatch" / f"{n}.supervisor.log").exists() else "(none)")
                     for n in names)
    raise AssertionError(f"timed out after {SETTLE_S} s; states {task_states(driver)}\n{logs}")


def test_two_parallel_tasks_append_to_the_common_dir_store_and_merge_without_the_round_naming_it(
        tmp_path, neo4j_driver, clean_test_db, dc):
    p = make_project(tmp_path, dispatch_extra=PARALLEL, placement="common_dir")
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    write_stub(p, {"a": {"append_event": True, "sleep": 1},
                   "b": {"append_event": True, "sleep": 2}})
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    assert _once(p).count("launching") == 2
    _wait_settled(p, neo4j_driver, ["a", "b"])
    _once(p)   # the next pass: its reconcile seals what the finishes wrote after their own seal

    finished = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}, finished
    assert sorted(f["outcome"] for f in finished) == ["merged", "merged"], finished

    # The one store: git's common directory, the same file the worktrees wrote; nothing in the tree.
    common = Path(git(p, "rev-parse", "--git-common-dir").stdout.strip())
    store = ((p / common) if not common.is_absolute() else common).resolve() / "seldon" / "events.jsonl"
    from seldon.core import events as EV
    assert EV.store_path(p) == store
    assert not (p / STORE).exists()
    assert STORE not in git(p, "ls-tree", "-r", "--name-only", "main").stdout.split()
    events = [json.loads(ln) for ln in store.read_text(encoding="utf-8").splitlines() if ln.strip()]
    ids = [e["event_id"] for e in events]
    assert len(ids) == len(set(ids))
    assert sorted(e["payload"]["stem"] for e in events if e["event_type"] == "note_recorded") == ["a", "b"]

    # No merge attempt names the store: not in what either branch wrote, not in any block's files.
    for f in finished:
        merge = f.get("merge") or {}
        assert STORE not in (merge.get("writes") or []), merge
        assert STORE not in (merge.get("files") or []), merge
    # No `record:` commit: nothing of the store's was committed to main by anyone.
    subjects = git(p, "log", "main", "--format=%s").stdout.splitlines()
    assert not [s for s in subjects if s.startswith("record:")], subjects

    # A seal puts both lines on the ref, and the pass pushed the ref to origin. Imported here, not at the top, so the
    # run on main (which has no such module) fails on behaviour, not on collection.
    from seldon.core import event_ref as ER
    ER.seal(p)
    sealed = ER.blob_bytes(p, ER.rev(p)).decode("utf-8")
    assert sealed == store.read_text(encoding="utf-8")
    assert sorted(json.loads(ln)["payload"]["stem"] for ln in sealed.splitlines()
                  if '"note_recorded"' in ln) == ["a", "b"]
    origin = tmp_path / "origin.git"
    there = subprocess.run(["git", "--git-dir", str(origin), "rev-parse", "--verify", "--quiet", ER.REF],
                           capture_output=True, text=True)
    assert there.returncode == 0, "the pass did not push refs/seldon/events"
