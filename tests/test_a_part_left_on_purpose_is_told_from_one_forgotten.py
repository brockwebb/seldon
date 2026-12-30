"""SEL-386 (AD-037-R39; factory filing 436c8ed4): a Part a session leaves undone on purpose is told from one it forgot.

`cc_tasks/2026-12-30_SEL-386_filing_436c8ed4_is_answered_a_part_a_session_leaves_undone_on_purpose.md`.

The incidents: squiddy SQ-298 left Part B because a gate refused it, and had registered SQ-304 to do it. The merged task was
blocked with a redrive as its remedy, which would have met the same gate, and SQ-304 waited on SQ-298 (its `**After:**`)
while SQ-298 could end only by SQ-304. Factory FAC-747 left a Part no dispatched session could do, with no task to do it.

The first scenario is real end to end: the stub session runs the real `part-left` and Stop hook, and the pass merges.
The others plant the records a finish writes, in its order (the block, then `dispatch_finished`).
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core import stations as Q
from seldon.core.artifacts import transition_task
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests import test_a_session_is_told_of_a_part_it_did_not_record as told
from tests.dispatch_scaffold import NEO4J_DB, RESEARCH_YAML, add_task, make_project, register, run_cli, write_stub

neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")
TWO_PARTS = ("**Parts:** A 0.5, B 0.5.\n\n## Part A: the first\n\nAcceptance:\n- `check: test -f out/a.txt`\n\n"
             "## Part B: the second\n\nAcceptance:\n- `check: test -f out/b.txt`\n")
LEFT, CARRIER = "sel386_left", "sel386_carrier"
WHY = "the gate refuses the admission"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


class World:
    """A task with Parts A and B, and a task registered to do its Part B that comes after it."""

    def __init__(self, tmp_path, driver, dc):
        self.driver, self.dc = driver, dc
        self.p = make_project(tmp_path)
        add_task(self.p, LEFT, TWO_PARTS)
        add_task(self.p, CARRIER)
        self.tid = register(self.p, driver, dc, LEFT, "2026-12-28T00:00:00Z")
        self.carrier = register(self.p, driver, dc, CARRIER, "2026-12-28T01:00:00Z")
        with driver.session(database=NEO4J_DB) as s:
            s.run("MATCH (a {artifact_id: $a}), (b {artifact_id: $b}) MERGE (a)-[:PRECEDES]->(b)",
                  a=self.tid, b=self.carrier)

    def prop(self, key, tid=None):
        with self.driver.session(database=NEO4J_DB) as s:
            return s.run("MATCH (t {artifact_id: $i}) RETURN t[$k] AS v", i=tid or self.tid, k=key).single()["v"]

    def move(self, tid, *states, actor="dispatcher", **k):
        for new in states:
            transition_task(project_dir=self.p, driver=self.driver, database=NEO4J_DB, domain_config=self.dc,
                            artifact_id=tid, current_state=self.prop("state", tid), new_state=new, actor=actor,
                            **(k if new == states[-1] else {}))

    def event(self, kind, payload, actor="dispatcher"):
        append_event(self.p, make_event(kind, actor, "accepted", {"task_id": self.tid, **payload}))

    def merged_and_blocked(self, *left, child="c1"):
        """What a merge whose session recorded A, and `left` (`(part, carrier id or None)`), leaves behind."""
        self.move(self.tid, "accepted", "in_progress")
        self.event(D.EVENT_LAUNCHED, {"source_file": f"cc_tasks/{LEFT}.md", "child_session_id": child})
        self.event(Q.EVENT_PART_COMPLETE, {"part": "A"}, "cc")
        for part, carrier in left:
            self.event("part_left", {"part": part, "reason": WHY, "carried_by": carrier and {
                "task_id": carrier, "name": CARRIER}}, "cc")
        finish = {"task_id": self.tid, "source_file": f"cc_tasks/{LEFT}.md", "child_session_id": child,
                  "log_path": "logs/x.log", "result_path": f"cc_tasks/{LEFT}_RESULT.md"}
        cfg = D.load_dispatch_config(self.p)
        parts = W.parts_reading(self.p, cfg, finish)
        with pytest.MonkeyPatch.context() as m:
            for name in ("_notify", "_record_and_push"):
                m.setattr(S, name, lambda *a, **k: None)
            m.setattr(W, "sweep_at_finish", lambda *a, **k: None)
            W._finish_merged_parts_missing(self.p, None, self.driver, NEO4J_DB, self.dc, "s1", cfg, finish, LEFT,
                                           {"commit": "0" * 40}, "in_progress", parts)
        assert self.prop("state") == "blocked"
        return parts

    def settle(self):
        return W.settle_left_parts(self.p, self.driver, NEO4J_DB, self.dc, "s1")

    def carrier_row(self):
        return next(r for r in S._tasks(self.driver, NEO4J_DB) if r["artifact_id"] == self.carrier)

    def remedy(self):
        return D.held_remedy(self.tid, self.prop("block_reason"))


@pytest.fixture
def world(tmp_path, neo4j_driver, dc):
    return World(tmp_path, neo4j_driver, dc)


# ======================================================================== the whole path, for real

@neo4j_tests
def test_a_left_part_is_merged_blocked_carried_and_ended_by_the_pass(world):
    w = world
    write_stub(w.p, {LEFT: {"write": {"out/a.txt": "a\n"}, "part_complete": ["A"], "stop_hook": True},
                     CARRIER: {"write": {"out/b.txt": "b\n"}}})
    stub = w.p / "bin" / "claude"
    line = 'if spec.get("stop_hook"):\n'
    text = stub.read_text()
    assert text.count(line) == 1
    stub.write_text(text.replace(line, f"""if stem == {LEFT!r}:
    subprocess.run([sys.executable, "-m", "seldon", "dispatch", "part-left", "--part", "B", "--reason", {WHY!r},
                    "--carried-by", {w.carrier[:8]!r}], check=True)
{line}"""))
    res = run_cli(w.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    fin = [e["payload"] for e in read_events(w.p) if e["event_type"] == D.EVENT_FINISHED][-1]
    assert fin["outcome"] == W.PARTS_NOT_IN_MERGE and fin["parts"]["missing"] == ["B"], fin
    assert fin["parts"]["left"]["B"]["carried_by"]["task_id"] == w.carrier
    assert w.prop("state") == "blocked" and CARRIER in w.prop("block_reason") and WHY in w.prop("block_reason")
    (gate,) = [e["payload"] for e in read_events(w.p) if e["event_type"] == Q.EVENT_STOP_GATE]
    assert gate["parts_unrecorded"] == {"missing": [], "asked": False}, "the Part was accounted for"

    res = run_cli(w.p, dispatch_group, ["once"])        # the carrying task runs while the block stands
    assert res.exit_code == 0, res.output
    assert w.prop("state", w.carrier) == "completed", res.output
    res = run_cli(w.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert w.prop("state") == "superseded", res.output
    with w.driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH ({artifact_id: $a})-[:SUPERSEDED_BY]->(b) RETURN b.artifact_id AS i",
                     a=w.tid).single()["i"] == w.carrier


# ======================================================================== what a session is told, and may record

def test_the_stop_gate_names_the_command_and_does_not_ask_for_a_left_part(tmp_path):
    p = told._project(tmp_path)
    reason = told._stop(p)["reason"]
    assert "seldon dispatch part-left --part <name>" in reason and "--carried-by" in reason
    append_event(p, make_event("part_left", "cc", "accepted",
                               {"task_id": told.TASK_ID, "part": "B", "reason": WHY, "carried_by": None}))
    told._record_part(p, "A")
    assert told._stop(p) is None
    assert told._gates(p)[-1]["parts_unrecorded"] == {"missing": [], "asked": False}


def _left(w, *args):
    return run_cli(w.p, dispatch_group, ["part-left", "--task", w.tid, "--reason", WHY, *args])


@neo4j_tests
def test_a_carrier_that_cannot_carry_is_refused_and_nothing_is_recorded(world):
    w = world
    w.event(D.EVENT_LAUNCHED, {"source_file": f"cc_tasks/{LEFT}.md", "child_session_id": "c1"})
    for ref, word in ((w.tid[:8], "itself"), ("seldon:247702c1", "another repository"), ("SEL-999", "no one")):
        res = _left(w, "--part", "B", "--carried-by", ref)
        assert res.exit_code != 0 and word in res.output, res.output
    w.move(w.carrier, "withdrawn", terminal_reason="not needed")
    res = _left(w, "--part", "B", "--carried-by", w.carrier[:8])
    assert res.exit_code != 0 and "withdrawn" in res.output, res.output
    assert _left(w, "--part", "C").exit_code != 0
    w.event(Q.EVENT_PART_COMPLETE, {"part": "A"}, "cc")
    assert "recorded complete" in _left(w, "--part", "A").output
    assert not [e for e in read_events(w.p) if e["event_type"] == "part_left"]
    assert _left(w, "--part", "B").exit_code == 0


# ======================================================================== never counted as complete

@neo4j_tests
def test_a_left_part_is_still_missing_and_an_earlier_launchs_leaving_says_nothing_of_a_redrive(world):
    w = world
    parts = w.merged_and_blocked(("B", None))
    assert parts["missing"] == ["B"] and parts["in_launch"] == ["A"]
    w.event(D.EVENT_LAUNCHED, {"source_file": f"cc_tasks/{LEFT}.md", "child_session_id": "c2"})
    again = W.parts_reading(w.p, D.load_dispatch_config(w.p), {
        "task_id": w.tid, "source_file": f"cc_tasks/{LEFT}.md", "child_session_id": "c2"})
    assert again["missing"] == ["B"] and "left" not in again, again


@neo4j_tests
def test_a_forgotten_part_keeps_the_block_and_its_redrive_whatever_else_was_left(world):
    w = world
    w.move(w.tid, "accepted", "in_progress")
    w.move(w.tid, "blocked", block_reason="x")
    w.move(w.tid, "accepted")
    parts = {"missing": ["A", "B"], "left": {"B": {"reason": WHY, "carried_by": None}}}
    assert not W._left_on_purpose(parts) and not W._left_on_purpose({"missing": ["B"]})
    w.move(w.tid, "in_progress")
    w.event(D.EVENT_LAUNCHED, {"source_file": f"cc_tasks/{LEFT}.md", "child_session_id": "c1"})
    w.move(w.tid, "blocked", block_reason="dispatcher: parts_not_in_merge (merged): Part(s) B of the **Parts:** header")
    assert f"seldon dispatch redrive {w.tid[:8]}" in w.remedy()
    assert w.settle() == [] and w.prop("state") == "blocked"


# ======================================================================== the carrying task

@neo4j_tests
def test_the_carrying_task_may_start_while_the_block_stands(world):
    w = world
    w.merged_and_blocked(("B", w.carrier))
    assert not D.c2_criterion(w.carrier_row()["predecessors"])["ok"], "before its edge is written"
    w.settle()
    c2 = D.c2_criterion(w.carrier_row()["predecessors"])
    assert c2["ok"] and c2["carried_not_waited"] == [{"id": w.tid, "state": "blocked"}], c2
    assert w.carrier in F.landing_tasks(w.driver, NEO4J_DB)
    assert "nothing to do" in w.remedy() and "redrive" not in w.remedy()
    before = len(read_events(w.p))
    w.settle()
    assert len(read_events(w.p)) == before, "a standing block is written once"


@neo4j_tests
def test_a_block_with_no_carrier_says_one_is_owed_and_a_task_filed_for_it_ends_it(world):
    w = world
    w.merged_and_blocked(("B", None))
    assert "is owed" in w.prop("block_reason") and f"**Lands:** {w.tid[:8]}" in w.remedy()
    assert "seldon dispatch redrive" not in w.remedy()
    (row,) = w.settle()
    assert row["ended"] is False and w.prop("state") == "blocked"
    F.write_lands_edges(project_dir=w.p, driver=w.driver, database=NEO4J_DB, domain_config=w.dc, task_id=w.carrier,
                        targets=[{"task_id": w.tid, "via": "header"}], actor="cc", session_id=None)
    w.settle()
    assert CARRIER in w.prop("block_reason") and "owed" not in w.prop("block_reason")
    w.move(w.carrier, "accepted", "in_progress", "completed")
    (row,) = w.settle()
    assert row == {"task_id": w.tid, "ended": True, "by": w.carrier} and w.prop("state") == "superseded"


@neo4j_tests
@pytest.mark.parametrize("state", ["withdrawn", "superseded"])
def test_a_carrier_that_ends_undone_leaves_the_block_and_the_reason_says_so(world, state):
    w = world
    w.merged_and_blocked(("B", w.carrier))
    w.settle()
    w.move(w.carrier, state, terminal_reason="no longer wanted")
    (row,) = w.settle()
    reason = w.prop("block_reason")
    assert row["ended"] is False and w.prop("state") == "blocked"
    assert f"which carried it, is {state}" in reason and "is owed" in reason, reason


@neo4j_tests
def test_a_replay_of_an_earlier_block_does_not_end_this_one(world):
    """The edge is older than the block, so its task's completion says nothing of the Part left since."""
    w = world
    w.move(w.carrier, "accepted", "in_progress")
    F.write_lands_edges(project_dir=w.p, driver=w.driver, database=NEO4J_DB, domain_config=w.dc, task_id=w.carrier,
                        targets=[{"task_id": w.tid, "via": "header"}], actor="cc", session_id=None)
    w.move(w.carrier, "completed")
    w.merged_and_blocked(("B", None))
    assert w.settle()[0]["ended"] is False and "no task carries it" in w.prop("block_reason")


@neo4j_tests
def test_a_block_a_person_wrote_over_it_is_never_touched(world):
    from seldon.core.artifacts import set_block_reason
    w = world
    w.merged_and_blocked(("B", w.carrier))
    w.settle()
    w.move(w.carrier, "accepted", "in_progress", "completed")
    held = w.prop("block_reason") + " held for the operator's word"
    set_block_reason(project_dir=w.p, driver=w.driver, database=NEO4J_DB, artifact_id=w.tid, current_state="blocked",
                     block_reason=held, actor="human")
    assert w.settle() == [] and w.prop("state") == "blocked" and w.prop("block_reason") == held
