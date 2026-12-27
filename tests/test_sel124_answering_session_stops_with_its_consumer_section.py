"""SEL-124 Part B (AD-036 ADDENDUM 25): an answering session cannot stop without its `## For <consumer>` section.

Five answering tasks in two days (seldon SEL-106, SEL-112, SEL-113, SEL-115 and SEL-116; squiddy SQ-180 the same
way) ended with a RESULT that had no `## For factory` section with a body. Each was merged, and the merged finish,
the first reader of that section, could not write the return and blocked the task `return_unfiled (merged)`. The
Stop gate now reads the section with the reader the finish uses (`returns.consumer_section`), while the session that
can still write it is alive.

Driven as `tests/test_sel052_stop_gate_dirt.py` drives the hook: the command line from the launch settings, the hook's
JSON on stdin, the session's worktree in a temporary git repository. The Answers ref resolves in the test graph, as
the finish resolves it (`returns.resolve_all`), so the hook is given the test database's credentials.
"""
from __future__ import annotations

import json
import subprocess
import uuid

import pytest
import yaml

from seldon.core import returns as RT
from seldon.core import stations as Q
from tests.conftest import _neo4j_creds
from tests.dispatch_scaffold import SELDON_REPO, git, make_project, register
from tests.test_friction002_stop_hook_gate import CHILD, RESEARCH_YAML, _hook_command, _part_complete, _records

PROTOCOL = "docs/conventions/dispatched_session_protocol.md"

TASK = """# T

**Date:** 2026-12-03
**Spend:** est. 1000 tokens. **Network:** none.
{answers}**Parts:** A 1.0.

## Part A: the work

Acceptance:
- `check: test -f cc_tasks/t_RESULT.md`
"""

STEPS = "## For consumer\n\n**Title:** apply it\n\n1. Do the consumer's step.\n"
NOTHING = "## For consumer\n\n**Nothing to build:** the change is the producer's own; nothing in the consumer moves.\n\nWhat landed.\n"


@pytest.fixture
def answering(tmp_path, neo4j_driver):
    """A launched task in `proj` answering a filing registered as `consumer`'s, with the session's worktree."""
    from seldon.domain.loader import load_domain_config
    from seldon.core import dispatch as D
    from seldon.core.events import append_event, make_event

    p = make_project(tmp_path)
    consumer = tmp_path / "consumer"
    (consumer / "cc_tasks").mkdir(parents=True)
    (consumer / "seldon.yaml").write_text(yaml.safe_dump({
        "neo4j": yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))["neo4j"],
        "project": {"domain": "research", "name": "consumer", "slug": "consumer"}}), encoding="utf-8")
    # SEL-335: the gate renders the return as the finish would, so the consumer is a repository (its number is read
    # from its worktrees) and the filing carries a number (its prefix is the return's).
    git(consumer, "init", "-q", "-b", "main")
    stem = f"2026-12-03_CN-7_filing_sel124_{uuid.uuid4().hex[:8]}"
    register(p, neo4j_driver, load_domain_config(RESEARCH_YAML), stem, "2026-12-03T00:00:00Z")
    _write_task(p, f"**Answers:** consumer:{stem}\n")
    (p / "logs" / "dispatch").mkdir(parents=True, exist_ok=True)
    (p / "logs" / "dispatch" / "t.log").write_text("", encoding="utf-8")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "task-0001-t", "source_file": "cc_tasks/t.md", "child_session_id": CHILD,
                                "log_path": "logs/dispatch/t.log", "launched_at": "2026-12-03T00:00:00Z",
                                "permission_mode": "auto"}))
    wt = p / ".claude" / "worktrees" / "w"
    git(p, "worktree", "add", "-q", "-b", "worktree-w", str(wt))
    return p, wt


def _write_task(p, answers: str) -> None:
    (p / "cc_tasks" / "t.md").write_text(TASK.format(answers=answers), encoding="utf-8")
    git(p, "add", "cc_tasks/t.md")
    git(p, "commit", "-q", "-m", "the task")


def _result(wt, text: str) -> None:
    """The session commits its RESULT, so the tree is clean and only the section is judged."""
    (wt / "cc_tasks" / "t_RESULT.md").write_text("# RESULT: T\n\nWhat was done.\n\n" + text, encoding="utf-8")
    git(wt, "add", "cc_tasks/t_RESULT.md")
    git(wt, "commit", "-q", "-m", "RESULT")


def _stop(p, cwd):
    """Run the Stop hook as the CLI runs it, with the test graph's credentials so the Answers ref resolves."""
    uri, user, password = _neo4j_creds()
    env = {"PATH": "/usr/bin:/bin", "SELDON_SESSION_ID": CHILD, "PYTHONPATH": str(SELDON_REPO), "HOME": str(p),
           "NEO4J_URI": uri, "NEO4J_USERNAME": user, "NEO4J_PASSWORD": password}
    r = subprocess.run(_hook_command(p), input=json.dumps({"hook_event_name": "Stop", "cwd": str(cwd),
                                                           "stop_hook_active": False, "session_id": "x"}),
                       capture_output=True, text=True, env=env, cwd=cwd)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout) if r.stdout.strip() else None


def _gate(p) -> dict:
    return _records(p, Q.EVENT_STOP_GATE)[-1]["payload"]


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("text", ["", "## For consumer\n\n**Title:** a title and nothing else\n"],
                         ids=["no_section", "no_body"])
def test_an_answering_session_with_no_consumer_section_is_held_to_write_it(answering, text):
    p, wt = answering
    _result(wt, text)
    decision = _stop(p, wt)
    assert decision is not None and decision["decision"] == "block", decision
    reason = decision["reason"]
    # The message names the section, the consumer and the protocol line, so the session writes it before it ends.
    assert "## For consumer" in reason and "consumer" in reason and PROTOCOL in reason, reason
    assert "The RESULT's section" in reason, reason
    gate = _gate(p)
    assert gate["verdict"] == "block"
    assert gate["answers_section"]["outcome"] == "fail" and gate["answers_section"]["consumer"] == "consumer"


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("text", [STEPS, NOTHING], ids=["steps", "nothing_to_build"])
def test_an_answering_session_with_its_section_passes_this_check(answering, text):
    p, wt = answering
    _result(wt, text)
    _part_complete(p)          # SEL-298: a RESULT with a Part unrecorded is asked about; this one is recorded
    assert _stop(p, wt) is None
    gate = _gate(p)
    assert gate["verdict"] == "pass" and gate["answers_section"]["outcome"] == "pass", gate


@pytest.mark.usefixtures("neo4j_available")
def test_a_nothing_to_build_header_with_no_reason_is_held_as_the_finish_would_refuse_it(answering):
    p, wt = answering
    _result(wt, "## For consumer\n\n**Nothing to build:**\n\nWhat landed.\n")
    decision = _stop(p, wt)
    assert decision is not None and decision["decision"] == "block"
    assert "has no reason" in decision["reason"], decision["reason"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_task_with_no_answers_header_is_not_judged_by_this_check(answering):
    p, wt = answering
    _write_task(p, "")
    _result(wt, "")
    _part_complete(p)          # SEL-298: a RESULT with a Part unrecorded is asked about; this one is recorded
    assert _stop(p, wt) is None
    gate = _gate(p)
    assert gate["verdict"] == "pass" and "answers_section" not in gate, gate


@pytest.mark.usefixtures("neo4j_available")
def test_a_result_not_yet_written_fails_the_result_check_not_this_one(answering):
    p, wt = answering
    _part_complete(p)
    decision = _stop(p, wt)
    assert decision is not None and decision["decision"] == "block"
    assert "test -f cc_tasks/t_RESULT.md" in decision["reason"], decision["reason"]
    assert "## For consumer" not in decision["reason"], decision["reason"]
    gate = _gate(p)
    assert gate["failed"] == ["test -f cc_tasks/t_RESULT.md"]
    assert "answers_section" not in gate, gate


@pytest.mark.usefixtures("neo4j_available")
def test_an_answers_ref_that_does_not_resolve_is_unrunnable_and_never_holds_the_session(answering):
    """A check that could not run never blocks (the Stop gate's rule): the merged finish still judges the section."""
    p, wt = answering
    _write_task(p, "**Answers:** no-such-repository:2026-12-03_nothing\n")
    _result(wt, "")
    _part_complete(p)          # SEL-298: a RESULT with a Part unrecorded is asked about; this one is recorded
    assert _stop(p, wt) is None
    section = _gate(p)["answers_section"]
    assert section["outcome"] == "unrunnable" and "answers_unresolved" in section["error"], section


def test_the_gate_and_the_finish_refuse_with_one_reader():
    """The Stop gate and `write_return` judge a section with the same function, so the two cannot disagree."""
    assert RT.section_refusal(RT.consumer_section(STEPS, {"consumer"}), "consumer") is None
    assert RT.section_refusal(RT.consumer_section(NOTHING, {"consumer"}), "consumer") is None
    assert "## For consumer" in RT.section_refusal(None, "consumer")
    assert "has no reason" in RT.section_refusal(
        RT.consumer_section("## For consumer\n\n**Nothing to build:**\n\nx\n", {"consumer"}), "consumer")
    assert "writer owns" in RT.section_refusal(
        RT.consumer_section("## For consumer\n\n**Status:** done\n\nx\n", {"consumer"}), "consumer")
