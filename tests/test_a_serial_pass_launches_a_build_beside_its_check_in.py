"""SEL-217: a serial pass that launches a check-in in the coordination lane launches the first eligible build in the
same pass.

`cc_tasks/2026-12-10_SEL-217_a_serial_pass_that_launches_a_check_in_in_the_coordination_lane_launch.md`, from DIAG-007's
condition 2. AD-038-R40: a lane task takes no `max_parallel` slot and holds no build back. Before this, the serial pass
with no claim in flight returned after `LANE.launch`, so a build the same evaluation held eligible waited one
`StartInterval` (factory, 2026-12-08T22:56Z to 2026-12-10T03:32Z: 19 such passes, median 386 s to the next fire).

Real `seldon dispatch once` passes against a scratch repository and the per-process Neo4j test database, with the stub
`claude` (no stubbed pass), as `tests/test_sel054_launch_path.py` runs the lane's other launch paths.
"""
from __future__ import annotations

import time

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import stations as QS
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, write_stub,
)

LANE = {"name_pattern": r"^OODA-\d+", "slots": 1, "writes": ["notes/**"], "merge_wait_s": 120}

pytestmark = pytest.mark.usefixtures("neo4j_available")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path):
    p = make_project(tmp_path, dispatch_extra={"coordination_lane": dict(LANE), "poll_interval_s": 1})
    git(p, "add", "-A")
    return p


def _launched(p) -> dict:
    return {e["payload"]["source_file"]: e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED}


def _lane_finish(p, stem, timeout=120):
    """The lane task's supervisor finishes after the pass; the test waits for it so nothing outlives the scenario."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        fin = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
               and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]
        if fin:
            return fin[-1]
        time.sleep(0.25)
    log = p / "logs" / "dispatch" / f"{stem}.supervisor.log"
    raise AssertionError(f"timed out waiting for {stem}'s finish: {log.read_text() if log.exists() else '(no log)'}")


def test_one_pass_launches_the_check_in_under_its_supervisor_and_the_build_in_place(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    add_task(p, "FAC-1-build")
    add_task(p, "OODA-010")
    register(p, neo4j_driver, dc, "FAC-1-build", "2026-12-10T00:00:00Z")
    register(p, neo4j_driver, dc, "OODA-010", "2026-12-10T00:00:01Z")
    write_stub(p, {"FAC-1-build": {"write": {"src/build.txt": "b\n"}, "complete": True},
                   "OODA-010": {"write": {"notes/ooda.md": "o\n"}, "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    launched = _launched(p)
    assert launched["cc_tasks/OODA-010.md"].get("lane") is True, res.output
    assert "cc_tasks/FAC-1-build.md" in launched, ("the build the same evaluation held eligible waited a pass",
                                                   res.output)
    assert launched["cc_tasks/FAC-1-build.md"].get("lane") is None, "the build runs in place, not in the lane"
    # The lane goes first in the order (fifo), so the check-in is launched before the build.
    order = [e["payload"]["source_file"] for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]
    assert order == ["cc_tasks/OODA-010.md", "cc_tasks/FAC-1-build.md"]
    assert task_states(neo4j_driver)["FAC-1-build"] == "completed", res.output
    assert _lane_finish(p, "OODA-010")["outcome"] == "merged"


def test_a_pass_with_a_check_in_and_no_eligible_build_launches_the_check_in_and_ends(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    add_task(p, "OODA-011")
    register(p, neo4j_driver, dc, "OODA-011", "2026-12-10T00:00:00Z")
    write_stub(p, {"OODA-011": {"write": {"notes/ooda.md": "o\n"}, "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert list(_launched(p)) == ["cc_tasks/OODA-011.md"], res.output
    assert "every eligible task has a false premise" not in res.output
    assert _lane_finish(p, "OODA-011")["outcome"] == "merged"


def test_a_build_refused_at_its_premise_review_does_not_hold_back_the_check_in(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    add_task(p, "FAC-2-build", "**Parts:** A 1.0.\n**Premises:**\n- premise: the export exists | "
                               "check: test -f no_such_export.json\n")
    add_task(p, "OODA-012")
    register(p, neo4j_driver, dc, "FAC-2-build", "2026-12-10T00:00:00Z")
    register(p, neo4j_driver, dc, "OODA-012", "2026-12-10T00:00:01Z")
    write_stub(p, {"FAC-2-build": {"write": {"src/build.txt": "b\n"}, "complete": True},
                   "OODA-012": {"write": {"notes/ooda.md": "o\n"}, "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert list(_launched(p)) == ["cc_tasks/OODA-012.md"], res.output
    refused = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_REFUSED
               and e["payload"].get("reason") == QS.REFUSED_PREMISE_FALSE]
    assert [r["task_id"] for r in refused] and refused[-1]["false"][0]["statement"] == "the export exists", res.output
    assert task_states(neo4j_driver)["FAC-2-build"] in ("proposed", "accepted")
    assert _lane_finish(p, "OODA-012")["outcome"] == "merged"
