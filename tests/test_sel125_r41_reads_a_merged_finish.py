"""SEL-125: R41 reads a merged finish as the dispatcher's merge (AD-034-R41 as amended by ADDENDUM 27).

`cc_tasks/2026-12-03_SEL-125_r41_reads_a_merged_finish_as_the_dispatchers_merge_and_the_five_return_unfiled_tasks_are_completed.md`.

SEL-106 merged (commit `c7edbecd`) on a passing full merge gate and was then blocked `return_unfiled (merged)`; once
its return was filed, `seldon cc complete` was refused `blocked_ungated`, "the dispatcher did not merge it", because
`blocked_completion` read only a full gate of main's current tree. A held task whose newest finish after its newest
launch records a merge, on a passing, clean, full `gate_run`, whose commit is on the dispatch branch, now passes as the
dispatcher's merge; every other held task is refused as before.

Synthetic event logs in a scaffold project (`tests.dispatch_scaffold.make_project`, a git repository in `tmp_path`).
`r41_completion` reads the event store and git, and, for a merge held `return_unfiled` on evidence narrower than a full
gate, the task's node in the graph: whether its return is filed (`completion_gate.return_owed`, SEL-328). The tests of
those merges ask for `neo4j_driver`, which creates this process's test database; the others read no graph.

SEL-328 (ADDENDUM 59) widened the evidence: such a merge is judged as the dispatcher's own completion judged it at the
finish, so a scoped gate, a scoped pass record and a Stop gate that deferred nothing count too. Four cases here that
asserted the old refusal now assert the completion, or the exclusion that is still ruled.
"""
from __future__ import annotations

import pytest

from seldon.config import load_project_config
from seldon.core import completion_gate as CG
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import git, make_project

TID = "t-sel125"


def _launch(p):
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": TID, "source_file": "cc_tasks/t.md", "child_session_id": "c"}))


def _blocked(p):
    append_event(p, make_event("artifact_state_changed", "dispatcher", "accepted",
                               {"artifact_id": TID, "artifact_type": "ResearchTask", "from_state": "in_progress",
                                "to_state": "blocked"}))


def _gate_run(p, *, outcome=GP.OUTCOME_PASS, tier=GP.TIER_FULL, dirty=False) -> str:
    ev = make_event(GP.EVENT_GATE_RUN, "dispatcher", "accepted",
                    {"task_id": TID, "call_site": "merge_gate", "tier": tier, "outcome": outcome, "dirty": dirty,
                     "tree": "0" * 40, "branch": "worktree-t"})
    append_event(p, ev)
    return ev["event_id"]


def _finish(p, commit, evidence, *, outcome="return_unfiled"):
    merge = {"commit": commit, "attempts": 1, "gate_evidence": evidence} if commit else None
    # A task that answers nothing: its return is not owed (`completion_gate.return_owed`, SEL-328).
    (p / "cc_tasks" / "t.md").write_text("# t\n", encoding="utf-8")
    if (evidence or {}).get("source") == "stop_gate":
        merge_extra = {"stop_gate": {"verdict": "pass", "event_id": evidence["event_id"]}}
    else:
        merge_extra = {}
    append_event(p, make_event(D.EVENT_FINISHED, "dispatcher", "accepted",
                               {"task_id": TID, "branch": "worktree-t", "outcome": outcome, "ok": False,
                                "source_file": "cc_tasks/t.md", **merge_extra,
                                **({"merge": merge} if merge else {})}))


def _merge_gate(run_id, *, ok=True, tier=GP.TIER_FULL):
    return {"source": "merge_gate", "gate": {"ok": ok, "exit_code": 0 if ok else 1, "tier": tier,
                                             "gate_run": run_id}}


def _commit_on(p, branch: str, name: str) -> str:
    """A commit on `branch` (made from main), returning its sha; main is checked out again after."""
    if branch != "main":
        git(p, "checkout", "-q", "-b", branch)
    (p / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
    git(p, "add", f"{name}.txt")
    git(p, "commit", "-q", "-m", name, "--", f"{name}.txt")
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    if branch != "main":
        git(p, "checkout", "-q", "main")
    return sha


def _complete(p):
    return CG.r41_completion(p, load_project_config(p), TID, "blocked", None)


# ======================================================== the case that made it: a merged finish completes

def test_a_merged_finish_on_a_passing_full_gate_completes_without_ungated_or_a_gate_of_main(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)                                   # the round blocks before it records its finish (SEL-106's order)
    _finish(p, sha, _merge_gate(run_id))
    # No gate of main's current tree is on record: before SEL-125 this was refused blocked_ungated.
    assert GP.completion_evidence(p, "main", read_events(p)) is None
    props, refusal = _complete(p)
    assert refusal is None, refusal
    assert props["completion_merge"] == sha
    assert props["completion_gate"] == run_id
    assert props["completion_gate_kind"] == "gate_run"
    assert props["completion_evidence"] == "merge_gate"


def test_the_guard_on_the_transition_records_the_merged_finish(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id))
    props = CG.guard(p, TID, "blocked", None)
    assert props["completion_merge"] == sha and props["completion_gate"] == run_id


def test_a_gate_run_source_counts_when_its_record_is_full_and_passing(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, {"source": "gate_run", "event_id": run_id, "tier": GP.TIER_FULL})
    props, refusal = _complete(p)
    assert refusal is None and props["completion_gate"] == run_id, refusal


def _gate_record(scoped=None):
    return {"source": "gate_record", "scoped": scoped,
            "record": {"coverage": {"covered": True, "recorded": "f" * 40, "recorded_kind": "ledger_commit"}}}


def test_a_declared_pass_record_covering_the_whole_tree_counts_as_r39_reads_it(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _gate_record())
    props, refusal = _complete(p)
    assert refusal is None, refusal
    assert props["completion_gate_kind"] == "ledger_commit" and props["completion_gate"] == "f" * 40


def test_a_pass_record_scoped_by_tree_paths_counts_as_it_did_at_the_finish(tmp_path, neo4j_driver):
    """squiddy SQ-180's shape: R26 admitted the merge on a declared pass record scoped by `tree_paths` (SEL-328)."""
    p = make_project(tmp_path)
    _launch(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _gate_record(scoped=["squiddy", "tests"]))
    props, refusal = _complete(p)
    assert refusal is None and props["completion_evidence"] == "gate_record", refusal


def test_a_merge_gate_that_ran_scoped_counts_as_it_did_at_the_finish(tmp_path, neo4j_driver):
    """squiddy SQ-267's shape (SEL-328): since SEL-293 a merge gate runs a bounded set."""
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p, tier=GP.TIER_SCOPED)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id, tier=GP.TIER_SCOPED))
    props, refusal = _complete(p)
    assert refusal is None and props["completion_gate"] == run_id, refusal


# ======================================================== still refused

def test_a_merge_commit_not_on_main_is_refused_and_named(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "elsewhere", "unmerged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id))
    props, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED), refusal
    assert sha[:12] in refusal and "not on `main`" in refusal
    assert "did not merge it" not in refusal
    assert props == {}


def test_a_finish_with_no_merge_is_refused_as_before(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    _blocked(p)
    _finish(p, None, None, outcome="stop_gate_failed")
    props, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED) and "did not merge it" in refusal, refusal


@pytest.mark.parametrize("ok, tier", [(False, GP.TIER_FULL), (False, GP.TIER_SCOPED)])
def test_a_merge_gate_that_is_not_ok_is_refused(tmp_path, ok, tier):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p, tier=tier)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id, ok=ok, tier=tier))
    props, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED), refusal
    assert sha[:12] in refusal and "did not merge it" not in refusal


@pytest.mark.parametrize("tier", [GP.TIER_FULL, GP.TIER_SCOPED])
@pytest.mark.parametrize("bad", [{"dirty": True}, {"outcome": "fail"}])
def test_a_gate_run_record_that_failed_or_ran_dirty_is_refused_whatever_the_summary_says(tmp_path, tier, bad):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p, tier=tier, **bad)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id, tier=tier))
    _, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED), refusal


def test_a_merge_gate_naming_no_recorded_gate_run_is_refused(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate("no-such-run"))
    _, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED) and "no-such-run" in refusal, refusal


def test_a_merge_blocked_parts_not_in_merge_is_still_refused(tmp_path):
    """AD-034 ADDENDUM 25: that merge lacks a declared Part, so its remedy is a redrive, not a completion."""
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id), outcome="parts_not_in_merge")
    _, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED) and "parts_not_in_merge" in refusal, refusal


@pytest.mark.parametrize("record, admitted", [
    ({"verdict": "pass"}, True),                                    # nothing was deferred: R26 evidence still
    ({"verdict": "pass", "gate": {"tier": "full", "reason": "no_slices", "deferred": "merge_round"}}, False),
    ({"verdict": "block"}, False),
    (None, False),                                                  # the finish names an event the store lacks
])
def test_a_merge_on_stop_gate_evidence_counts_unless_its_gate_was_deferred(tmp_path, neo4j_driver, record, admitted):
    """SEL-112, SEL-113, SEL-115 and SEL-116 merged on a Stop gate that had deferred its full tier: SEL-132 ruled that
    short of the gate that was due, so they still need a full gate of main (or the operator's override)."""
    p = make_project(tmp_path)
    _launch(p)
    eid = "sg-none"
    if record is not None:
        ev = make_event("stop_gate", "dispatcher", "accepted", {"task_id": TID, **record})
        append_event(p, ev)
        eid = ev["event_id"]
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, {"source": "stop_gate", "checks_run": 2, "checks_evidential": 1, "event_id": eid})
    props, refusal = _complete(p)
    if admitted:
        assert refusal is None and props["completion_gate"] == eid, refusal
    else:
        assert refusal and refusal.startswith(CG.REFUSED_UNGATED) and "stop_gate" in refusal, refusal


def test_a_task_blocked_again_after_that_finish_is_refused(tmp_path):
    """The dispatcher's block is written before its finish; a later one has another reason (SEL-328)."""
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id))
    _blocked(p)
    _, refusal = _complete(p)
    assert refusal and "blocked again after that finish" in refusal, refusal


# ======================================================== a redrive is read by its own launch's finish

def test_a_redrive_after_a_merged_finish_reads_only_the_newest_launchs_finish(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _blocked(p)
    _finish(p, sha, _merge_gate(run_id))
    _launch(p)                                    # the redrive
    _blocked(p)
    _finish(p, None, None, outcome="stop_gate_failed")
    _, refusal = _complete(p)
    assert refusal and "did not merge it" in refusal, refusal


def test_a_redrive_with_no_finish_yet_does_not_read_the_earlier_merge(tmp_path):
    p = make_project(tmp_path)
    _launch(p)
    run_id = _gate_run(p)
    sha = _commit_on(p, "main", "merged")
    _finish(p, sha, _merge_gate(run_id))
    _launch(p)
    _blocked(p)
    _, refusal = _complete(p)
    assert refusal and refusal.startswith(CG.REFUSED_UNGATED), refusal


def test_merged_finish_reads_the_newest_finish_after_the_newest_launch():
    def ev(t, **q):
        return {"event_type": t, "payload": {"task_id": TID, **q}}
    events = [ev(D.EVENT_LAUNCHED), ev(D.EVENT_FINISHED, merge={"commit": "a"}), ev(D.EVENT_LAUNCHED),
              ev(D.EVENT_FINISHED, merge={"commit": "b"})]
    assert CG.newest_finish(events, TID)["payload"]["merge"]["commit"] == "b"
    assert CG.newest_finish(events[:3], TID) is None
    assert CG.newest_finish([], TID) is None
