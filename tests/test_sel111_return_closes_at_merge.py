"""SEL-111 Part B (AD-036-R17 as amended by AD-036 ADDENDUM 24): a return closes its filings when its task merges.

`cc_tasks/2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_
filings_at_the_merge.md` Part B, and its ADDENDUM 01 item 3 (the pass's R30 landing closes them the same way).

hazbrief-mcp HB-246 round one ran `seldon cc return` from its worktree; `returns._close_each` walked three factory
filings to `completed` while the work sat on a branch that was kept and never merged. A filing is answered when its
answer is on main: the return is a vote, the merge is the commit (Gray and Reuter 1993, ch. 7). The return is still
written and registered at once (the consumer's half, which waits on the producer task, AD-036-R35); only the closing
of the filings in the producer's own graph waits for the merge.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import returns as RT
from seldon.core.artifacts import walk_to_completed
from tests.test_dispatch_stuck_and_journal import domain_config  # noqa: F401  (fixture)
from tests.test_sel008_cross_project_waits_and_block_reason import other_db  # noqa: F401  (fixture)
from tests.test_sel013r_answers_files_its_return import _config, _git
from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import _numbered_consumer_task, _prop
from tests.test_sel074_four_filings import _answering, _filing, _returns_in, pair  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

FILING_STEM = "2026-11-29_consumer_filing_kept_branch"


def _to(driver, dc, producer, tid, *states):
    from seldon.commands.dispatch import transition_task
    current = _prop(driver, tid, "state", TEST_DATABASE)
    for new in states:
        transition_task(project_dir=producer, driver=driver, database=TEST_DATABASE, domain_config=dc,
                        artifact_id=tid, current_state=current, new_state=new, actor="dispatcher",
                        authority="accepted", session_id=None)
        current = new


def _worktree(producer: Path, name: str) -> Path:
    _git(producer, "add", "-A")
    _git(producer, "commit", "-q", "-m", "the task and its RESULT", check=False)
    wt = producer / ".claude" / "worktrees" / name
    _git(producer, "worktree", "add", "-q", "-b", f"worktree-{name}", str(wt), "main")
    return wt


def _setup(pair, driver, dc):
    producer, consumer = pair
    _numbered_consumer_task(consumer, driver, dc)
    filing = _filing(producer, driver, dc, FILING_STEM)
    rel, tid = _answering(producer, driver, dc, f"producer:{FILING_STEM}")
    return producer, consumer, filing, rel, tid


@neo4j_tests
def test_a_return_written_from_an_unmerged_worktree_leaves_its_filings_open_until_the_merge(pair, neo4j_driver,
                                                                                           domain_config):
    producer, consumer, filing, rel, tid = _setup(pair, neo4j_driver, domain_config)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    wt = _worktree(producer, "unmerged")
    said = []
    out = RT.write_return(wt, _config(producer), wt / rel, tid, emit=said.append)
    assert out["status"] == "written" and not out["problems"], out
    assert out.get(RT.FILINGS_CLOSE_AT_MERGE) is True, out
    assert out["filings_closed"] == []
    assert any(RT.FILINGS_CLOSE_AT_MERGE in m for m in said), said
    assert _prop(neo4j_driver, filing, "state", TEST_DATABASE) != "completed", "HB-246: closed on a kept branch"
    assert _prop(neo4j_driver, filing, RT.CLOSED_BY_RETURN, TEST_DATABASE) is None
    (ret,) = _returns_in(consumer)
    # The task still names what it answers, so the merge can close it.
    assert _prop(neo4j_driver, tid, RT.PROPERTY, TEST_DATABASE) == f"producer:{filing}"

    # Its merge: the dispatcher's finish reads the return the session filed and closes its filings now.
    finish = {"task_id": tid, "source_file": rel, "result_path": rel.replace(".md", "_RESULT.md")}
    got = W.file_return_at_merge(producer, _config(producer), finish)
    assert got.get("status") == "filed_by_session" and got.get("filings_closed") == [filing], got
    assert _prop(neo4j_driver, filing, "state", TEST_DATABASE) == "completed"
    assert _prop(neo4j_driver, filing, RT.CLOSED_BY_RETURN, TEST_DATABASE) == f"consumer:cc_tasks/{ret}"
    assert _prop(neo4j_driver, filing, RT.CLOSED_BY_TASK, TEST_DATABASE) == f"producer:{tid}"
    # Idempotent: a second reading reports it closed and walks nothing.
    again = W.file_return_at_merge(producer, _config(producer), finish)
    assert again["filings_closed"] == [], again


@neo4j_tests
def test_a_return_written_when_its_task_is_completed_closes_at_once(pair, neo4j_driver, domain_config):
    producer, consumer, filing, rel, tid = _setup(pair, neo4j_driver, domain_config)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    walk_to_completed(project_dir=producer, driver=neo4j_driver, database=TEST_DATABASE, domain_config=domain_config,
                      artifact_id=tid, current_state="in_progress", actor="dispatcher", session_id=None)
    wt = _worktree(producer, "completed")
    out = RT.write_return(wt, _config(producer), wt / rel, tid)
    assert out["status"] == "written" and RT.FILINGS_CLOSE_AT_MERGE not in out, out
    assert out["filings_closed"] == [filing]
    assert _prop(neo4j_driver, filing, "state", TEST_DATABASE) == "completed"


@neo4j_tests
def test_a_return_written_on_main_closes_at_once(pair, neo4j_driver, domain_config):
    """An in-place task (no worktree, as `seldon cc return` by hand in the primary): its work is committed on main."""
    producer, consumer, filing, rel, tid = _setup(pair, neo4j_driver, domain_config)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    out = RT.write_return(producer, _config(producer), producer / rel, tid)
    assert out["filings_closed"] == [filing] and RT.FILINGS_CLOSE_AT_MERGE not in out, out
    assert _prop(neo4j_driver, filing, "state", TEST_DATABASE) == "completed"


@neo4j_tests
def test_an_in_progress_task_whose_finish_merged_closes_at_once(pair, neo4j_driver, domain_config):
    """`in_progress` with a `dispatch_finished` outcome `merged`: its work is on main though the walk has not run."""
    from seldon.core import dispatch as D
    from seldon.core.events import append_event, make_event
    producer, consumer, filing, rel, tid = _setup(pair, neo4j_driver, domain_config)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    wt = _worktree(producer, "merged")
    append_event(wt, make_event(D.EVENT_FINISHED, "dispatcher", "accepted", {"task_id": tid, "outcome": "merged"}))
    out = RT.write_return(wt, _config(producer), wt / rel, tid)
    assert out["filings_closed"] == [filing] and RT.FILINGS_CLOSE_AT_MERGE not in out, out


@pytest.mark.usefixtures("neo4j_available")
def test_addendum_01_the_pass_landing_a_dead_supervisors_task_closes_the_filings_its_session_left_open(
        tmp_path, neo4j_driver, domain_config, other_db, monkeypatch):
    """ADDENDUM 01 item 3: the dead launch's session filed its return while the task was `in_progress` and unmerged,
    so its filing stayed open; the pass lands the branch (AD-037-R30, `land_lost`) and the finish's
    `file_return_at_merge` closes it on the `filed_by_session` path."""
    import tests.test_sel114_supervisor_lost as L
    from seldon.commands.cc import register_task_file
    from seldon.config import load_project_config
    from tests.dispatch_scaffold import NEO4J_DB
    from tests.test_sel013r_answers_files_its_return import _repo
    from tests.test_sel023_filing_kind_hand_dispatch_file_and_push import FILING, _write
    from tests.test_sel114_supervisor_lost import _died_at_its_merge, _reap

    consumer = _repo(tmp_path / "consumer", "consumer", other_db, origin=True)
    _numbered_consumer_task(consumer, neo4j_driver, domain_config)
    stem = "sel111_lost_return"
    monkeypatch.setattr(L, "PARTS", f"**Answers:** proj:{FILING_STEM}\n" + L.PARTS)
    orig = L.write_stub
    result = "# RESULT\n\nLanded.\n\n## For consumer\n\n**Title:** apply what proj landed\n\n1. Apply it.\n"

    def stub(p, spec):
        # The filing goes into the producer before the pass runs, as a consumer's filing is registered there.
        filing_path = _write(p, f"cc_tasks/{FILING_STEM}.md", FILING)
        stub.filing = register_task_file(project_dir=p, config=load_project_config(p), driver=neo4j_driver,
                                         database=NEO4J_DB, domain_config=domain_config, session_id=None,
                                         task_path=filing_path, actor="desktop", allow_untracked=True)["artifact_id"]
        orig(p, {k: {**v, "result_text": result} for k, v in spec.items()})
    monkeypatch.setattr(L, "write_stub", stub)
    w = _died_at_its_merge(tmp_path, neo4j_driver, domain_config, monkeypatch, stem)
    monkeypatch.setattr(L, "write_stub", orig)
    p, tid, filing = w["p"], w["tid"], stub.filing

    # The session's own `seldon cc return`, from its worktree, while the task is in_progress and unmerged.
    wt = p / w["named"]["worktree"]
    out = RT.write_return(wt, load_project_config(p), wt / f"cc_tasks/{stem}.md", tid)
    assert out["status"] == "written" and out.get(RT.FILINGS_CLOSE_AT_MERGE) is True, out
    assert _prop(neo4j_driver, filing, "state", NEO4J_DB) != "completed"
    # The session commits what its return appended to the branch's tracked store, as it commits all its work.
    _git(wt, "commit", "-q", "-m", "the return's records", "--", "seldon_events.jsonl")

    assert _reap(w, neo4j_driver, domain_config) == []
    fin = [f for f in L._payloads(p, "dispatch_finished") if f.get("task_id") == tid][-1]
    assert fin["outcome"] == "merged" and fin["finished_by"] == W.FINISHED_BY_PASS, fin
    assert fin["merge"]["return"]["status"] == "filed_by_session", fin["merge"]
    assert fin["merge"]["return"]["filings_closed"] == [filing], fin["merge"]
    assert _prop(neo4j_driver, filing, "state", NEO4J_DB) == "completed"
    assert _prop(neo4j_driver, filing, RT.CLOSED_BY_TASK, NEO4J_DB) == f"proj:{tid}"


@neo4j_tests
def test_an_existing_return_re_run_from_the_worktree_still_waits(pair, neo4j_driver, domain_config):
    """The `existing` path closes nothing either while the work is unmerged (HB-246's three filings)."""
    producer, consumer, filing, rel, tid = _setup(pair, neo4j_driver, domain_config)
    _to(neo4j_driver, domain_config, producer, tid, "accepted", "in_progress")
    wt = _worktree(producer, "rerun")
    RT.write_return(wt, _config(producer), wt / rel, tid)
    again = RT.write_return(wt, _config(producer), wt / rel, tid)
    assert again["status"] == "existing" and again.get(RT.FILINGS_CLOSE_AT_MERGE) is True, again
    assert _prop(neo4j_driver, filing, "state", TEST_DATABASE) != "completed"
