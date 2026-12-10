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

import os
import re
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


def _gone(pid: int) -> bool:
    """Whether the supervisor has exited. It is this process's child (`Popen`, never waited by the pass), so an exited
    one is a zombie that `os.kill(pid, 0)` still finds: it is reaped here, and read by signal once it is not ours."""
    try:
        done, _ = os.waitpid(pid, os.WNOHANG)
        return done == pid
    except ChildProcessError:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        return False


def _lane_finish(p, stem, output, timeout=120):
    """The lane task's supervisor finishes after the pass. The test waits for its finish record and then for the
    process itself, which goes on writing under the test's directory after the record (its worktree's removal, its
    log): a supervisor alive at the session's end makes SEL-166's removal of the private basetemp fail."""
    pid = int(re.search(r"\(supervisor pid (\d+)\)", output).group(1))
    deadline = time.monotonic() + timeout
    fin = None
    while time.monotonic() < deadline:
        if fin is None:
            got = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
                   and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]
            fin = got[-1] if got else None
        if fin is not None and _gone(pid):
            return fin
        time.sleep(0.25)
    log = p / "logs" / "dispatch" / f"{stem}.supervisor.log"
    raise AssertionError(f"timed out waiting for {stem}'s finish (record {fin is not None}, supervisor {pid}): "
                         f"{log.read_text() if log.exists() else '(no log)'}")


@pytest.mark.usefixtures("neo4j_available")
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
    assert _lane_finish(p, "OODA-010", res.output)["outcome"] == "merged"


@pytest.mark.usefixtures("neo4j_available")
def test_a_pass_with_a_check_in_and_no_eligible_build_launches_the_check_in_and_ends(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    add_task(p, "OODA-011")
    register(p, neo4j_driver, dc, "OODA-011", "2026-12-10T00:00:00Z")
    write_stub(p, {"OODA-011": {"write": {"notes/ooda.md": "o\n"}, "complete": True}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert list(_launched(p)) == ["cc_tasks/OODA-011.md"], res.output
    assert "every eligible task has a false premise" not in res.output
    assert _lane_finish(p, "OODA-011", res.output)["outcome"] == "merged"


@pytest.mark.usefixtures("neo4j_available")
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
    assert _lane_finish(p, "OODA-012", res.output)["outcome"] == "merged"


def test_a_project_copied_in_the_second_its_template_was_built_is_made(tmp_path, monkeypatch):
    """Found running this file's acceptance check (1 in 4 runs failed in `make_project`, before any pass): the copy
    re-times the template's `init` commit to the copy's second, and when that is the second the template was built
    the re-timed commit is the template's own, already copied read-only, so writing it raised `PermissionError`.
    `tests/dispatch_scaffold.py` `_copy_template` (SEL-187). The second is pinned here, so the case is not left to
    the clock."""
    import re as _re
    from tests import dispatch_scaffold as SC
    extra = {"poll_interval_s": 217}
    SC.make_project(tmp_path / "first", dispatch_extra=extra)
    template = SC._template_for(tmp_path / "first", dispatch_extra=extra)
    built = int(_re.search(rb"^committer .* (\d+) [+-]\d{4}$", (template / "init_commit").read_bytes(),
                           _re.M).group(1))
    monkeypatch.setattr(time, "time", lambda: float(built))
    p = SC._copy_template(template, tmp_path / "second")
    assert git(p, "rev-parse", "HEAD").stdout.strip() == git(template / "proj", "rev-parse", "HEAD").stdout.strip()
    assert git(p, "fsck", "--no-progress", check=False).returncode == 0
