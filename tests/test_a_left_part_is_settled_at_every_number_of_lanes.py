"""SEL-389 (AD-037-R39; REVIEW-031 F-01, F-02): a pass settles left Parts at one lane and at two, each by its own carrier.

F-01: only the serial pass called `_settle_left`, so at two lanes the block never ended and its carrying task, which came
after the blocked one, was refused. F-02: a task filed for one owed Part was counted for a Part another open task carries.
"""
from __future__ import annotations

import subprocess

import pytest
import yaml

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core.events import read_events
from tests.dispatch_scaffold import NEO4J_DB, add_task, register, run_cli, write_stub
from tests.test_a_part_left_on_purpose_is_told_from_one_forgotten import (  # noqa: F401
    CARRIER, LEFT, WHY, World, _no_api_key, dc, world)

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")
OTHER = "review031_other"
LANES = pytest.mark.parametrize("lanes", [1, 2])


def _lanes(w, n):
    path = w.p / "seldon.yaml"
    conf = yaml.safe_load(path.read_text())
    conf["dispatch"]["max_parallel"] = n
    path.write_text(yaml.safe_dump(conf, sort_keys=False))
    subprocess.run(["git", "commit", "-qam", f"max_parallel {n}"], cwd=w.p, check=True)


def _once(w):
    res = run_cli(w.p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


@LANES
def test_f01_a_pass_ends_the_block_once_the_carrying_task_has_completed(world, lanes):  # noqa: F811
    w = world
    write_stub(w.p, {})
    _lanes(w, lanes)
    w.merged_and_blocked(("B", w.carrier))
    w.move(w.carrier, "accepted", "in_progress", "completed")
    out = _once(w)
    assert w.prop("state") == "superseded", out


@LANES
def test_f01_a_pass_lets_the_carrying_task_start_before_the_task_it_comes_after_has_ended(world, lanes):  # noqa: F811
    w = world
    write_stub(w.p, {})
    _lanes(w, lanes)
    w.merged_and_blocked(("B", w.carrier))
    out = _once(w)
    launched = [e["payload"]["task_id"] for e in read_events(w.p) if e["event_type"] == D.EVENT_LAUNCHED]
    assert w.carrier in launched, out


def _other(w, *states):
    """A second task, linked to the blocked one after the block as its `**Lands:**` header links it."""
    add_task(w.p, OTHER)
    tid = register(w.p, w.driver, w.dc, OTHER, "2026-12-28T02:00:00Z")
    F.write_lands_edges(project_dir=w.p, driver=w.driver, database=NEO4J_DB, domain_config=w.dc, task_id=tid,
                        targets=[{"task_id": w.tid, "via": "header"}], actor="cc", session_id=None)
    w.move(tid, "accepted", "in_progress", *states)
    return tid


def test_f02_a_task_filed_for_an_owed_part_does_not_end_a_part_another_open_task_carries(world):  # noqa: F811
    """Part B has a carrier and Part C none, so the block asks for a task with `**Lands:**`; that task does C only."""
    w = world
    path = w.p / "cc_tasks" / f"{LEFT}.md"
    text = path.read_text()
    assert text.count("A 0.5, B 0.5.") == 1
    path.write_text(text.replace("A 0.5, B 0.5.", "A 0.4, B 0.3, C 0.3.") +
                    "\n## Part C: the third\n\nAcceptance:\n- `check: test -f out/c.txt`\n")
    subprocess.run(["git", "commit", "-qam", "a third Part"], cwd=w.p, check=True)
    parts = w.merged_and_blocked(("B", w.carrier), ("C", None))
    assert parts["missing"] == ["B", "C"] and "is owed" in w.prop("block_reason")
    _other(w, "completed")
    (row,) = w.settle()
    assert row["ended"] is False and w.prop("state") == "blocked", w.prop("terminal_reason")
    assert w.prop("state", w.carrier) == "proposed"


def test_f02_a_linked_task_counts_for_a_part_once_its_named_carrier_has_ended_undone(world):  # noqa: F811
    w = world
    w.merged_and_blocked(("B", w.carrier))
    other = _other(w, "completed")
    assert w.settle()[0]["ended"] is False, "the named carrier is open, so the edge says nothing of Part B"
    w.move(w.carrier, "withdrawn", terminal_reason="no longer wanted")
    assert w.settle() == [{"task_id": w.tid, "ended": True, "by": other}] and w.prop("state") == "superseded"
