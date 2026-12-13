"""SEL-241 (DN-006 ADDENDUM 09, filing 47ed7cac): a candidate held only by an unfinished predecessor is named.

`first_refusal_reason` had no branch for c2, so a candidate whose only unmet criterion was a `precedes` predecessor
returned no reason, `_refusal_lines` printed nothing for it, and the pass still counted it: "nothing launched (30 open,
1 candidate(s), 0 running)" with no line, 113 passes from 2026-12-11T23:52Z to 2026-12-12T23:40Z
(docs/evidence/c2_refusal_line/before.md). The candidate stays counted; it gets `predecessor_unfinished` and a line that
names each predecessor it waits on, by short id, code and state. A `writes` edge is not waited on (AD-034-R48), so it
is never named.
"""
from __future__ import annotations

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from tests.test_dispatch import _commit, _controls, _evaluate, _task_file, project  # noqa: F401  (fixture)

#: A predecessor as `_tasks` reads it from the graph: id, state, name, source_file and the edge's kind.
BLOCKED = {"artifact_id": "5e1630aa-0000-0000-0000-000000000163", "state": "blocked", "name": "SEL-163 x",
           "source_file": "cc_tasks/2026-12-06_SEL-163_a_red_class_and_r42.md", "kind": None}
RUNNING = {"artifact_id": "b74b357b-446d-4b09-ad14-162d8bce3bd5", "state": "in_progress", "name": "SEL-223R x",
           "source_file": "cc_tasks/2026-12-12_SEL-223R_sel_223s_register_half.md", "kind": "reads"}
DONE = {"artifact_id": "d0d0d0d0-0000-0000-0000-000000000001", "state": "completed", "name": "done",
        "source_file": "cc_tasks/2026-12-01_SEL-100_done.md", "kind": None}
NO_CODE = {"artifact_id": "c0c0c0c0-0000-0000-0000-000000000002", "state": "proposed", "name": "untitled",
           "source_file": "cc_tasks/an_old_task_with_no_code.md", "kind": "order"}
WRITES = {"artifact_id": "eeeeeeee-0000-0000-0000-000000000003", "state": "in_progress", "name": "partner",
          "source_file": "cc_tasks/2026-12-10_SEL-999_partner.md", "kind": "writes"}


def test_a_candidate_held_only_by_c2_is_named_with_its_predecessors_and_their_states(project):
    """(a) The only unmet criterion is c2: the new reason, and one line per predecessor waited on."""
    f = _task_file(project, "successor")
    _commit(project)
    row = _evaluate(project, f, preds=[BLOCKED, DONE, RUNNING, NO_CODE])
    assert row["candidate"] and row["failed"] == ["c2"]
    assert D.first_refusal_reason(row) == "predecessor_unfinished"
    assert "predecessor_unfinished" in D.REFUSAL_REASONS
    assert row["predecessors_unfinished"] == [
        {"id": BLOCKED["artifact_id"], "code": "SEL-163", "state": "blocked"},
        {"id": RUNNING["artifact_id"], "code": "SEL-223R", "state": "in_progress"},
        {"id": NO_CODE["artifact_id"], "code": None, "state": "proposed"}]
    lines = S._refusal_lines([row], D.tree_state(project))
    assert lines == ["  aaaaaaaa predecessor_unfinished: c2  cc_tasks/successor.md",
                     "      waits on 5e1630aa SEL-163 (blocked)",
                     "      waits on b74b357b SEL-223R (in_progress)",
                     "      waits on c0c0c0c0 (proposed)"]


def test_the_criteria_vector_is_unchanged(project):
    """c2's recorded value is the one `test_dispatch` and the serial transcript hold; the names ride on the row."""
    f = _task_file(project, "successor")
    _commit(project)
    row = _evaluate(project, f, preds=[BLOCKED])
    assert row["criteria"]["c2"] == {"predecessors": 1, "ok": False,
                                     "unsatisfied": [{"id": BLOCKED["artifact_id"], "state": "blocked"}]}
    assert "predecessors_unfinished" not in _evaluate(project, f, preds=[DONE])


def test_an_earlier_criterion_keeps_its_reason(project):
    """(b) A task's own defect (c4 above the band) is reported ahead of the wait, so it is fixed while it waits."""
    _controls(project, 1_000_000)
    f = _task_file(project, "expensive", spend="up to 12M tokens.")
    _commit(project)
    row = _evaluate(project, f, preds=[BLOCKED])
    assert row["failed"] == ["c2", "c4"]
    assert D.first_refusal_reason(row) == "above_band"
    lines = S._refusal_lines([row], D.tree_state(project))
    assert lines[0] == "  aaaaaaaa above_band: c2,c4  cc_tasks/expensive.md"
    assert not any("waits on" in ln for ln in lines)


def test_a_writes_edge_alone_prints_no_c2_line(project):
    """(c) AD-034-R48: a `writes` predecessor is held apart by the planner, never waited on, so never named here."""
    f = _task_file(project, "beside")
    _commit(project)
    row = _evaluate(project, f, preds=[WRITES])
    assert row["criteria"]["c2"]["ok"] and "predecessors_unfinished" not in row
    assert D.first_refusal_reason(row) is None
    assert not any("predecessor_unfinished" in ln or "waits on" in ln
                   for ln in S._refusal_lines([row], D.tree_state(project)))


def test_a_writes_edge_beside_a_waited_one_is_not_named(project):
    f = _task_file(project, "both")
    _commit(project)
    row = _evaluate(project, f, preds=[WRITES, BLOCKED])
    assert [p["id"] for p in row["predecessors_unfinished"]] == [BLOCKED["artifact_id"]]
    assert not any("eeeeeeee" in ln for ln in S._refusal_lines([row], D.tree_state(project)))


def test_a_cross_project_wait_and_an_ooda_gate_come_after_the_in_graph_wait(project):
    """The order: the in-graph predecessor (c2) finishes first, then its OODA (c18) runs on it; a task's own waits on
    another graph (c17) are reported after c2, the wait the dispatcher's own graph can name."""
    f = _task_file(project, "chained")
    _commit(project)
    row = _evaluate(project, f, preds=[BLOCKED])
    row["criteria"]["c17"] = {"waits_on": [{"ref": "factory:92929b65", "state": "proposed"}], "ok": False}
    row["criteria"]["c18"] = {"predecessors": [], "ok": False}
    assert D.first_refusal_reason(row) == "predecessor_unfinished"


def test_the_wait_is_not_a_stuck_refusal_and_reaches_the_last_pass(project, tmp_path, monkeypatch):
    """A successor waiting on its predecessor is waiting by design: the predecessor's own state is the signal, so no
    `dispatch_stuck` streak counts it (as SEL-213's hold). The last-pass record names it, for `seldon go` and factory."""
    f = _task_file(project, "successor")
    _commit(project)
    row = _evaluate(project, f, preds=[BLOCKED])
    assert S._stuck_refusals([row]) == {}
    monkeypatch.setenv(D.LAST_PASS_ENV, str(tmp_path / "last_pass.json"))
    cfg = D.load_dispatch_config(project)
    tree = D.tree_state(project)
    S._record_last_pass(project, cfg, [row], tree, None, False)
    body = D.read_last_pass(project, cfg)
    assert body["candidates"] == 1
    assert body["refused"] == [{"task_id": row["task_id"], "criterion": "predecessor_unfinished",
                                "failed": ["c2"], "source_file": "cc_tasks/successor.md"}]
    assert "      waits on 5e1630aa SEL-163 (blocked)" in body["lines"]
