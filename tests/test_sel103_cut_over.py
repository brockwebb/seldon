"""SEL-103 Part A (AD-040-R5, section 8): `seldon events cut-over` moves a repository's tracked event store to git's
common directory in one commit that names the ref, and `--back` puts it back.

`cc_tasks/2026-12-02_SEL-103_seldons_event_store_cuts_over_to_the_common_directory_and_its_ref.md` Part A step 2, the
test that fails first: on the dispatch scaffold (`tests/dispatch_scaffold.py`: a real repository with a bare origin,
real detached supervisors, a stub `claude` in real worktrees, real git merges) a project with the tracked store cuts
over, then runs two parallel tasks. The store holds every line once, no `record:` commit is made after the cut-over
commit, and the ref holds the lines; then `--back` restores the tracked file with every line. Its red run on main is
`docs/evidence/sel103/red_cut_over_on_main.txt`. The refusals the task file names (a held lease, a session in flight,
a dirty tree, a store that is not an append to the existing ref) and `--dry-run` are tested after it.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.commands.dispatch import dispatch_group
from seldon.commands.events import events_group
from seldon.core import dispatch as D
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, \
    write_stub

STORE = "seldon_events.jsonl"
#: As `tests/test_sel096_store_placement.py` runs two disjoint tasks at once.
PARALLEL = {"max_parallel": 3, "gate_command": "test ! -e RED",
            "resources": {"neo4j": {"paths": []}}, "merge_lock_timeout_s": 60,
            "gate_timeout_s": 60}
NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"
SETTLE_S = 90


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


def _lines(text: str) -> list:
    return [json.loads(ln) for ln in text.splitlines() if ln.strip()]


def _common_store(p: Path) -> Path:
    common = Path(git(p, "rev-parse", "--git-common-dir").stdout.strip())
    return ((p / common) if not common.is_absolute() else common).resolve() / "seldon" / "events.jsonl"


def _placement(p: Path) -> str:
    return (yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8")).get("event_store") or {}).get(
        "placement", "working_tree")


def _union_line(p: Path) -> bool:
    attrs = p / ".gitattributes"
    return attrs.is_file() and any(ln.split() == [STORE, "merge=union"]
                                   for ln in attrs.read_text(encoding="utf-8").splitlines())


def _origin_rev(tmp_path: Path, ref: str) -> str | None:
    done = subprocess.run(["git", "--git-dir", str(tmp_path / "origin.git"), "rev-parse", "--verify", "--quiet", ref],
                          capture_output=True, text=True)
    return done.stdout.strip() or None if done.returncode == 0 else None


def _seed(p: Path, n: int = 3) -> None:
    """A tracked store with `n` committed lines, as a repository that has run for a while has."""
    from seldon.core.events import append_event, make_event
    for i in range(n):
        append_event(p, make_event("note_recorded", "cc", "accepted", {"stem": f"seed{i}"}))
    git(p, "commit", "-q", "-m", "test: seed the store", "--", STORE)


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _wait_settled(p, driver, names):
    import time
    deadline = time.monotonic() + SETTLE_S
    while time.monotonic() < deadline:
        states = task_states(driver)
        leases = D.worktree_leases(p, {"lease_dir": ".seldon/leases"})
        if all(states.get(n) not in ("in_progress", None) for n in names) and not any(x["held"] for x in leases):
            return
        time.sleep(0.25)
    logs = "\n".join(f"--- {n}\n" + ((p / "logs" / "dispatch" / f"{n}.supervisor.log").read_text()
                                     if (p / "logs" / "dispatch" / f"{n}.supervisor.log").exists() else "(none)")
                     for n in names)
    raise AssertionError(f"timed out after {SETTLE_S} s; states {task_states(driver)}\n{logs}")


@pytest.mark.usefixtures("neo4j_available")
def test_cut_over_then_two_parallel_tasks_then_back(tmp_path, neo4j_driver, clean_test_db, dc):
    p = make_project(tmp_path, dispatch_extra=PARALLEL)
    add_task(p, "a", NONEXCL.format(touches="out/a/"))
    add_task(p, "b", NONEXCL.format(touches="out/b/"))
    register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
    register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
    _seed(p)   # commits the registrations' lines too: a clean tree, as the cut-over requires
    before = (p / STORE).read_bytes()
    assert git(p, "status", "--porcelain").stdout == ""

    res = run_cli(p, events_group, ["cut-over"])
    assert res.exit_code == 0, res.output

    # (a) the tracked bytes are sealed to the ref; (b) the store is the same bytes in the common directory.
    from seldon.core import event_ref as ER   # imported here, so main (which has the module) fails on the command
    cut_ref = ER.rev(p)
    assert cut_ref is not None
    assert ER.blob_bytes(p, cut_ref) == before
    store = _common_store(p)
    assert store.read_bytes() == before
    # (c) one commit: placement set, the tracked file gone, its union line dropped; its message names the ref.
    cut = git(p, "rev-parse", "HEAD").stdout.strip()
    message = git(p, "log", "-1", "--format=%B", cut).stdout
    assert ER.REF in message and cut_ref in message, message
    changed = sorted(git(p, "diff-tree", "--no-commit-id", "--name-only", "-r", cut).stdout.split())
    assert changed == sorted([".gitattributes", STORE, "seldon.yaml"]), changed
    assert STORE not in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()
    assert not (p / STORE).exists()
    assert _placement(p) == "common_dir"
    assert not _union_line(p)
    assert git(p, "status", "--porcelain").stdout == ""
    # (d) the fetch refspec is declared, and main and the ref are on origin.
    assert ER.FETCH_REFSPEC.format(remote="origin") in git(p, "config", "--get-all", "remote.origin.fetch").stdout
    assert _origin_rev(tmp_path, "refs/heads/main") == cut
    assert _origin_rev(tmp_path, ER.REF) == cut_ref

    # Two parallel tasks after the cut-over.
    write_stub(p, {"a": {"append_event": True, "sleep": 1}, "b": {"append_event": True, "sleep": 2}})
    assert _once(p).count("launching") == 2
    _wait_settled(p, neo4j_driver, ["a", "b"])
    _once(p)   # the next pass seals what the finishes wrote after their own seal
    from seldon.core.events import read_events
    finished = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
    assert task_states(neo4j_driver) == {"a": "completed", "b": "completed"}, finished
    assert sorted(f["outcome"] for f in finished) == ["merged", "merged"], finished

    data = store.read_bytes()
    assert data.startswith(before), "the cut-over's lines were not kept at the head of the store"
    events = _lines(data.decode("utf-8"))
    ids = [e["event_id"] for e in events]
    assert len(ids) == len(set(ids)), "a line is in the store twice"
    stems = sorted(e["payload"]["stem"] for e in events if e["event_type"] == "note_recorded")
    assert stems == ["a", "b", "seed0", "seed1", "seed2"], stems
    after_cut = git(p, "log", f"{cut}..main", "--format=%s").stdout.splitlines()
    assert not [s for s in after_cut if s.startswith("record:")], after_cut
    assert STORE not in git(p, "ls-tree", "-r", "--name-only", "main").stdout.split()
    # The ref holds the lines: the pass sealed (a seal now has nothing left to add, or only the last pass's own lines).
    ER.seal(p)
    assert ER.blob_bytes(p, ER.rev(p)) == store.read_bytes()
    assert ER.is_ancestor(p, cut_ref, ER.rev(p))

    # --back: the ref's blob committed as the tracked file, the union line restored, placement working_tree, ref kept.
    assert git(p, "status", "--porcelain").stdout == ""
    whole = store.read_bytes()
    res = run_cli(p, events_group, ["cut-over", "--back"])
    assert res.exit_code == 0, res.output
    back = git(p, "rev-parse", "HEAD").stdout.strip()
    assert ER.REF in git(p, "log", "-1", "--format=%B", back).stdout
    assert (p / STORE).read_bytes() == whole
    assert git(p, "show", f"{back}:{STORE}", check=True).stdout.encode("utf-8") == whole
    assert _placement(p) == "working_tree"
    assert _union_line(p)
    assert ER.rev(p) is not None and ER.blob_bytes(p, ER.rev(p)) == whole
    assert git(p, "status", "--porcelain").stdout == ""
    from seldon.core.events import store_path
    assert store_path(p) == p / STORE
    assert _origin_rev(tmp_path, "refs/heads/main") == back


# ------------------------------------------------------------------------------------------------- the refusals

def _tracked_project(tmp_path: Path) -> Path:
    p = make_project(tmp_path)
    _seed(p, 2)
    return p


def _cut(p, *args):
    return run_cli(p, events_group, ["cut-over", *args])


def _unchanged(p: Path, head: str) -> None:
    assert git(p, "rev-parse", "HEAD").stdout.strip() == head
    assert (p / STORE).is_file()
    assert _placement(p) == "working_tree"
    from seldon.core import event_ref as ER
    assert not _common_store(p).exists() or not _common_store(p).stat().st_size
    del ER


def test_dry_run_prints_the_steps_and_writes_nothing(tmp_path):
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    res = _cut(p, "--dry-run")
    assert res.exit_code == 0, res.output
    for word in ("seal", "copy", "commit", "push"):
        assert word in res.output, res.output
    _unchanged(p, head)
    from seldon.core import event_ref as ER
    assert ER.rev(p) is None


def test_refuses_a_dirty_tree(tmp_path):
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    (p / "stray.txt").write_text("x\n", encoding="utf-8")
    res = _cut(p)
    assert res.exit_code != 0
    assert "stray.txt" in res.output and "clean" in res.output, res.output
    _unchanged(p, head)


def test_refuses_a_held_pass_lease(tmp_path):
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    with D.Lease(p / ".seldon" / "dispatch.lock"):
        res = _cut(p)
    assert res.exit_code != 0
    assert "lease" in res.output, res.output
    _unchanged(p, head)


def test_refuses_a_session_in_flight(tmp_path):
    p = _tracked_project(tmp_path)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    leases = p / ".seldon" / "leases"
    leases.mkdir(parents=True)
    (leases / "busy.lock").write_text(json.dumps({"holder": "h", "pid": os.getpid(), "worktree_task": "t"}),
                                      encoding="utf-8")
    res = _cut(p)
    assert res.exit_code != 0
    assert "busy" in res.output and "flight" in res.output, res.output
    _unchanged(p, head)


def test_refuses_a_store_that_is_not_an_append_to_the_ref(tmp_path):
    p = _tracked_project(tmp_path)
    from seldon.core import event_ref as ER
    other = tmp_path / "other.jsonl"
    other.write_text('{"event_id": "x", "event_type": "t", "payload": {}}\n', encoding="utf-8")
    ER.seal(p, store_path=other)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    ref = ER.rev(p)
    res = _cut(p)
    assert res.exit_code != 0
    assert "append" in res.output, res.output
    _unchanged(p, head)
    assert ER.rev(p) == ref


def test_refuses_the_wrong_branch_and_a_second_cut_over(tmp_path):
    p = _tracked_project(tmp_path)
    git(p, "checkout", "-q", "-b", "side")
    res = _cut(p)
    assert res.exit_code != 0 and "main" in res.output, res.output
    git(p, "checkout", "-q", "main")
    assert _cut(p).exit_code == 0
    again = _cut(p)
    assert again.exit_code != 0 and "common_dir" in again.output, again.output
    # And --back refuses a repository that is not cut over.
    assert _cut(p, "--back").exit_code == 0
    twice = _cut(p, "--back")
    assert twice.exit_code != 0 and "working_tree" in twice.output, twice.output


def test_a_straggler_append_to_the_tracked_path_is_carried_into_the_common_store(tmp_path):
    """A process that resolved the tracked path before the placement changed and appends after the file is removed
    re-creates it (`events._open_locked` opens with O_CREAT). The cut-over carries such lines into the common store and
    removes the file, so no line is lost and the tree is left clean."""
    from seldon.core import event_ref as CE
    from seldon.core import events as EV
    p = _tracked_project(tmp_path)
    tracked = p / STORE
    real = CE._commit_cut

    def late_append(*a, **k):
        out = real(*a, **k)
        EV.append_text(tracked, json.dumps({"event_id": "late", "event_type": "note_recorded", "payload":
                                            {"stem": "late"}}) + "\n")
        return out

    import unittest.mock as mock
    with mock.patch.object(CE, "_commit_cut", late_append):
        res = _cut(p)
    assert res.exit_code == 0, res.output
    assert "straggler" in res.output, res.output
    assert not tracked.exists()
    stems = [e["payload"].get("stem") for e in _lines(_common_store(p).read_text(encoding="utf-8"))]
    assert stems[-1] == "late" and stems.count("late") == 1, stems
    from seldon.core import event_ref as ER
    assert ER.blob_bytes(p, ER.rev(p)) == _common_store(p).read_bytes()
    assert git(p, "status", "--porcelain").stdout == ""


def test_refuses_a_kept_worktree_whose_lines_main_lacks_and_reports_branches_that_change_the_store(tmp_path):
    """A tree kept before the cut-over carries nothing afterwards (under common_dir the kept-events reconcile withdraws
    in place and reads no branch file), so its unreconciled lines would never reach the store: refused, naming
    `reconcile-kept`. Once main holds them, the cut-over goes on and names the branch that changed the store."""
    from seldon.core.events import append_event, make_event
    p = _tracked_project(tmp_path)
    wt = tmp_path / "kept"
    git(p, "worktree", "add", "-q", "-b", "worktree-kept", str(wt), "HEAD")
    ev = make_event("note_recorded", "cc", "accepted", {"stem": "kept"})
    append_event(wt, ev)
    git(wt, "commit", "-q", "-m", "kept: a line", "--", STORE)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    res = _cut(p)
    assert res.exit_code != 0
    assert "kept (1)" in res.output and "reconcile-kept" in res.output, res.output
    _unchanged(p, head)
    # Main takes the line (what reconcile-kept's union branch does), and the cut-over proceeds.
    append_event(p, ev)
    git(p, "commit", "-q", "-m", "test: reconciled", "--", STORE)
    res = _cut(p)
    assert res.exit_code == 0, res.output
    assert "worktree-kept" in res.output and "modify/delete" in res.output, res.output
