"""SEL-142 Part A (factory filing 4584424b item 1; AD-034 ADDENDUM 30): under `declared` as well as `optimistic`,
finished work waiting to land goes first among build launches: the redrive of a task whose kept branch exists, and a
task carrying a `lands` edge (Part B) to a blocked task. FIFO among themselves, behind the coordination lane. A project
with neither orders exactly as before (DN-006 decision 9), and `optimistic` keeps SEL-098's order (AD-034-R46).

Prior art: shortest remaining processing time (Schrage 1968), a finished, kept branch being the queued work with the
least remaining; the measurement is factory DIAG-003's (block to landing 521.6 h against 284.2 h to first act over 33
landings) and FAC-155 ADDENDUM 01 section 3 (conflicts 0, 2, 8 with each wait). See
`docs/evidence/finished_work_first/decision.md`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.commands import cc
from seldon.commands import dispatch as CD
from seldon.core import dispatch as D
from seldon.core import optimistic as OP
from seldon.core.artifacts import update_artifact
from seldon.core.events import append_event, make_event
from tests.test_num001r_task_numbers_allocated import DOMAIN, repo  # noqa: F401  (fixture)
from tests.testdb import TEST_DATABASE

BRANCH = "worktree-velvety-wondering-sunrise"


def _finish(task_id: str, outcome: str, branch: str | None = BRANCH) -> dict:
    return make_event("dispatch_finished", "dispatcher", "accepted",
                      {"task_id": task_id, "outcome": outcome, **({"branch": branch} if branch else {})})


def _row(task_id: str, created_at: str, name: str | None = None) -> dict:
    return {"task_id": task_id, "created_at": created_at, "name": name or task_id}


# ================================================================================================ the set (no graph)

def test_a_redrive_whose_kept_branch_exists_goes_first():
    events = [_finish("kept", "merge_blocked")]
    assert D.finished_first(events, (), lambda b: b == BRANCH) == {"kept"}


def test_a_kept_branch_that_is_gone_is_not_finished_work():
    events = [_finish("kept", "merge_blocked")]
    assert D.finished_first(events, (), lambda b: False) == set()


def test_a_landed_finish_or_a_finish_with_no_branch_is_not_waiting_to_land():
    events = [_finish("landed", "merged"), _finish("inplace", "merge_blocked", branch=None)]
    assert D.finished_first(events, (), lambda b: True) == set()


def test_a_newer_landing_clears_an_older_block():
    events = [_finish("t", "merge_blocked"), _finish("t", "merged")]
    assert D.finished_first(events, (), lambda b: True) == set()


def test_a_task_carrying_a_lands_edge_goes_first():
    assert D.finished_first([], {"replay"}, lambda b: True) == {"replay"}


# ================================================================================================ the order

def test_finished_work_goes_ahead_of_older_work_fifo_among_itself_behind_the_lane():
    import re
    lane = {"name_pattern": r"^OODA-", "_re": re.compile(r"^OODA-")}
    rows = [_row("old", "2026-12-01T00:00:00Z"), _row("older", "2026-11-30T00:00:00Z"),
            _row("replay", "2026-12-02T09:00:00Z"), _row("redrive", "2026-12-02T08:00:00Z"),
            _row("ooda", "2026-12-03T00:00:00Z", name="OODA-1")]
    order = [r["task_id"] for r in D.fifo(rows, lane, first={"replay", "redrive"})]
    assert order == ["ooda", "redrive", "replay", "older", "old"]


def test_a_project_with_neither_orders_exactly_as_before():
    rows = [_row("b", "2026-12-02T00:00:00Z"), _row("a", "2026-12-01T00:00:00Z")]
    assert [r["task_id"] for r in D.fifo(rows, None, first=set())] == ["a", "b"]


# ================================================================================================ the pass's reading

def test_optimistic_keeps_sel098s_reading(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(OP, "redrive_first", lambda *a, **k: seen.setdefault("op", {"held"}))
    monkeypatch.setattr(D, "finished_first", lambda *a, **k: pytest.fail("declared reading under optimistic"))
    cfg = {OP.CONFIG_KEY: OP.OPTIMISTIC, "branch": "main"}
    assert CD._redrive_first(tmp_path, cfg, None, None) == {"held"}


neo4j = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


def _register(repo: Path, driver, name: str, text: str) -> dict:
    p = repo / "cc_tasks" / name
    p.write_text(text, encoding="utf-8")
    config = yaml.safe_load((repo / "seldon.yaml").read_text(encoding="utf-8"))
    return cc.register_task_file(project_dir=repo, config=config, driver=driver, database=TEST_DATABASE,
                                 domain_config=DOMAIN, session_id=None, task_path=p, allow_untracked=True)


def _text(token: str, header: str = "") -> str:
    return f"# {token}: a piece of work\n\n**Date:** 2026-12-04\n{header}\n\n## Steps\n\nDo the thing.\n"


def _block(repo: Path, driver, task_id: str) -> None:
    update_artifact(project_dir=repo, driver=driver, database=TEST_DATABASE, artifact_id=task_id,
                    properties={"state": "blocked"}, actor="dispatcher", authority="accepted")


@neo4j
def test_under_declared_the_pass_reads_kept_redrives_and_lands_edges(repo, neo4j_driver):
    blocked = _register(repo, neo4j_driver, "2026-12-01_SEL-076_merge_evidence.md", _text("SEL-076"))
    redriven = _register(repo, neo4j_driver, "2026-12-01_SEL-077_other.md", _text("SEL-077"))
    _register(repo, neo4j_driver, "2026-12-01_SEL-078_untouched.md", _text("SEL-078"))
    subprocess.run(["git", "branch", BRANCH], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "branch", "worktree-generic-tickling-matsumoto"], cwd=repo, check=True,
                   capture_output=True)
    append_event(repo, _finish(blocked["artifact_id"], "merge_blocked", "worktree-generic-tickling-matsumoto"))
    append_event(repo, make_event("worktree_kept", "dispatcher", "accepted",
                                  {"task_id": blocked["artifact_id"], "branch": "worktree-generic-tickling-matsumoto",
                                   "outcome": "kept"}))
    append_event(repo, _finish(redriven["artifact_id"], "merge_blocked", BRANCH))
    _block(repo, neo4j_driver, blocked["artifact_id"])
    replay = _register(repo, neo4j_driver, "2026-12-02_SEL-090_replay.md",
                       _text("SEL-090", f"**Lands:** {blocked['artifact_id'][:8]}"))
    cfg = {"branch": "main"}
    first = CD._redrive_first(repo, cfg, neo4j_driver, TEST_DATABASE)
    # The blocked task's own id is in the set too (its kept branch exists); it is not a candidate until redriven.
    assert first == {redriven["artifact_id"], replay["artifact_id"], blocked["artifact_id"]}
