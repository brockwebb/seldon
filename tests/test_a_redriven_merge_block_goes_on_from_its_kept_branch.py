"""SEL-344 (AD-034 ADDENDUM 64; answers factory filing 99f90f8b): a redriven merge block goes on from its kept branch.

Before it, a redrive of a `merge_blocked` task launched a new session in a new tree off main, whatever the block and
whatever was kept: 24 of 24 such relaunches from 2026-12-12 to 2026-12-27, 1.9M tokens, each with its finished tree
still on disk (`docs/evidence/redrive_goes_on_from_the_kept_branch/`).

The dispatcher is driven on a scaffold project whose gate is a real pytest call; the first tests read planted records.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import interruption as INT
from seldon.core import redrive as RD
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, git, make_project, register, run_cli, task_states, wait_settled,
    write_stub,
)

GATE = "python -m pytest -q -p no:cacheprovider tests"
STATE, FLAKY = "tests/test_state.py", "tests/test_flaky.py"
FILES = {
    "state.txt": "ok\n",
    STATE: "from pathlib import Path\n\n\ndef test_state():\n"
           "    assert (Path(__file__).parents[1] / 'state.txt').read_text().split()[-1] == 'ok'\n",
    # Red while the primary's .git holds the flag: a red no branch caused.
    FLAKY: "import os\nfrom pathlib import Path\n\n\ndef test_flaky():\n"
           "    assert not (Path(os.environ['SELDON_PRIMARY_CHECKOUT']) / '.git' / 'flaky_is_red').exists()\n",
}
ADDENDUM = "cc_tasks/a_ADDENDUM_01_one_more_line.md"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


# ============================================================================== which way a redrive goes, from the records

def _kept(tmp_path, reason="regate_red", cls="unshared", **merge) -> tuple:
    """A repository with one kept worktree one commit past main, and the records of the launch that made it."""
    p = tmp_path / "r"
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@example.invalid")
    git(p, "config", "user.name", "t")
    (p / "cc_tasks").mkdir()
    (p / "cc_tasks" / "a.md").write_text("# a\n", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "a")
    base = git(p, "rev-parse", "HEAD").stdout.strip()
    rel = ".claude/worktrees/kept"
    git(p, "worktree", "add", "-q", "-b", "worktree-kept", rel)
    (p / rel / "work.txt").write_text("work\n", encoding="utf-8")
    git(p / rel, "add", "-A")
    git(p / rel, "commit", "-q", "-m", "the finished work")
    block = {"reason": reason, "files": [], **({"red_class": {"class": cls}} if cls else {}), **merge}
    events = [
        _ev("dispatch_launched", 1, child_session_id="c1", criteria={"c3": {"addenda": []}}),
        _ev("dispatch_finished", 2, child_session_id="c1", outcome="merge_blocked", ok=False, mode="worktree",
            worktree=rel, branch="worktree-kept", base=base, source_file="cc_tasks/a.md", result_present=True,
            merge=block)]
    return p, events


def _ev(kind, minute, **payload) -> dict:
    return {"event_type": kind, "event_id": f"e{minute}", "timestamp": f"2026-12-27T01:{minute:02d}:00Z",
            "payload": {"task_id": "t", **payload}}


def _addendum(p: Path) -> None:
    (p / ADDENDUM).write_text("# a ADDENDUM 01\n\nOne more line.\n", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "addendum")


def _route(p, events, *, tier=True, **kw):
    return RD.kept_route(p, events, "t", main="main", full_tier=tier, **kw)


@pytest.mark.parametrize("reason,cls,tier,want", [
    ("regate_red", "unshared", True, "merge"),
    ("regate_red", "main", True, "merge"),
    ("regate_red", "flake", True, "merge"),
    ("regate_red", "unclassed", True, "merge"),
    ("regate_red", "branch", True, "session"),
    ("regate_red", None, True, "session"),
    ("ungated", None, True, "merge"),
    ("ungated", None, False, "session"),
    ("main_kept_moving", None, False, "merge"),
    ("ff_refused", None, False, "merge"),
    ("rebase_conflict", None, True, "session"),
    ("register_invalid", None, True, "session"),
    ("a_reason_nobody_has_named_yet", None, True, "session"),
])
def test_the_blocks_reason_says_whether_a_new_gate_can_answer_it(tmp_path, reason, cls, tier, want):
    p, events = _kept(tmp_path, reason, cls)
    got = _route(p, events, tier=tier)
    assert got["route"] == want and got["reason"] == reason and got["why"], got


def test_the_names_the_rule_reads_are_the_ones_the_merge_round_writes():
    from seldon.commands import dispatch_worktree as W
    from seldon.core import gate_record as GR
    from seldon.core import merge_rule as MR
    assert W.MAIN_RED_BEFORE_FAST_FORWARD in RD.ANSWERED_BY_A_NEW_ROUND
    assert GR.GATE_UNRUNNABLE in RD.ANSWERED_BY_A_NEW_ROUND
    assert set(RD.ANSWERED_BY_A_DECLARED_GATE) == {W.UNGATED, MR.REGATE_UNAVAILABLE}
    assert set(RD.REDS_ANSWERED_BY_A_NEW_GATE) == {GP.RED_MAIN, GP.RED_UNSHARED, GP.RED_FLAKE, GP.RED_UNCLASSED}


def test_an_addendum_the_session_was_not_given_is_work_for_a_session(tmp_path):
    p, events = _kept(tmp_path)
    _addendum(p)
    got = _route(p, events)
    assert got["route"] == "session" and got["addenda"] == [ADDENDUM], got
    given = [_ev("dispatch_launched", 1, child_session_id="c1",
                 criteria={"c3": {"addenda": [Path(ADDENDUM).name]}}), events[1]]
    assert _route(p, given)["route"] == "merge", "an addendum the last session was given asks for nothing new"


def test_a_kept_tree_that_is_gone_or_on_another_branch_means_a_fresh_launch_with_the_reason(tmp_path):
    p, events = _kept(tmp_path)
    git(p / ".claude/worktrees/kept", "checkout", "-q", "--detach")
    got = _route(p, events)
    assert got["route"] == "fresh" and "worktree-kept" in got["why"], got
    git(p, "worktree", "remove", "--force", ".claude/worktrees/kept")
    got = _route(p, events)
    assert got["route"] == "fresh" and "gone" in got["why"], got


def test_any_other_newest_finish_has_no_route(tmp_path):
    p, events = _kept(tmp_path)
    assert _route(p, [*events, _ev("dispatch_finished", 3, outcome="session_failed", ok=False)]) is None
    assert _route(p, []) is None


def test_a_person_may_ask_for_a_new_gate_or_a_fresh_start_by_name(tmp_path):
    p, events = _kept(tmp_path, cls="branch")
    assert _route(p, events, ask="merge")["route"] == "merge"
    assert _route(p, events, ask="fresh")["route"] == "fresh"
    _addendum(p)
    with pytest.raises(RD.RedriveRefused, match="ADDENDUM_01"):
        _route(p, events, ask="merge")


def test_a_relaunch_of_a_merge_block_resumes_whatever_did_no_work_in_between(tmp_path):
    p, events = _kept(tmp_path, cls="branch")
    assert INT.resume_plan(p, events, "t") is None, "not redriven"
    events.append(_ev("dispatch_redrive", 3, route="session"))
    plan = INT.resume_plan(p, events, "t")
    assert plan["name"] == "kept" and plan["after"] == "merge_blocked" and plan["last_subject"] == "the finished work"
    assert plan["prior_tokens"] == 0, "the finished session's tokens are its own"
    for n, outcome in ((4, "usage_limit"), (7, "launch_failed")):
        events += [_ev("dispatch_launched", n, child_session_id=f"c{n}"),
                   _ev("dispatch_finished", n + 1, child_session_id=f"c{n}", outcome=outcome, ok=False)]
        assert (INT.resume_plan(p, events, "t") or {}).get("name") == "kept", outcome
    fresh = [*events, _ev("dispatch_redrive", 10, route="fresh", asked=True)]
    assert INT.resume_plan(p, fresh, "t") is None
    assert "asked" in INT.not_resumed(p, fresh, "t")["why"]
    ran = [*events, _ev("dispatch_launched", 11, child_session_id="c11")]
    assert INT.resume_plan(p, ran, "t") is None, "a session has run since: its own finish decides"


def test_the_resumed_session_is_told_why_the_merge_was_blocked(tmp_path):
    p, events = _kept(tmp_path, cls="branch", gate={"failed_files": [STATE], "log_path": "logs/a.gate.log"})
    events.append(_ev("dispatch_redrive", 3, route="session"))
    said = INT.resume_clause(INT.resume_plan(p, events, "t"))
    for word in ("regate_red", STATE, "logs/a.gate.log", "worktree-kept", "git rebase"):
        assert word in said, (word, said)
    assert "interrupted" not in said


# ================================================================================================= the dispatcher, whole

def _project(tmp_path) -> Path:
    p = make_project(tmp_path, dispatch_extra={"gate_command": GATE})
    for rel, text in FILES.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    with (p / ".gitignore").open("a", encoding="utf-8") as fh:
        fh.write("__pycache__/\n")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "a project with a gate")
    return p


def _flake(p: Path, on: bool) -> None:
    flag = p / ".git" / "flaky_is_red"
    flag.touch() if on else flag.unlink()


def _of(p, kind) -> list:
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


def _once(p) -> str:
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _redrive(p, *flags, ok=True) -> str:
    res = run_cli(p, dispatch_group, ["redrive", "a", *flags])
    assert (res.exit_code == 0) is ok, res.output
    return res.output


def _gates(p) -> list:
    return [g for g in _of(p, GP.EVENT_GATE_RUN) if g.get("call_site") in ("regate", "merge_gate")]


@pytest.fixture
def blocked(tmp_path, neo4j_driver, neo4j_available, dc):
    """`blocked(write, flaky=...)`: a project whose task `a` finished its work and is blocked `regate_red`."""
    def make(write: dict, flaky: bool) -> Path:
        p = _project(tmp_path)
        if flaky:
            _flake(p, True)
        add_task(p, "a")
        register(p, neo4j_driver, dc, "a", "2026-12-27T00:00:01Z")
        write_stub(p, {"a": {"write": write, "worktree_name": "a"}})
        _once(p)
        fin = _of(p, D.EVENT_FINISHED)[-1]
        assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
        return p
    return make


def test_with_nothing_new_to_do_the_next_pass_merges_the_kept_branch_on_a_new_gate_and_no_session_starts(
        blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    said = _redrive(p)
    assert "next pass" in said and "no session" in said, said
    assert task_states(neo4j_driver)["a"] == "blocked", "it never enters the launch queue"
    assert "already" in _redrive(p, ok=False), "asked once"
    before = len(_gates(p))
    _once(p)
    fin = _of(p, D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "merged", fin.get("merge")
    assert fin["merge"]["gate_evidence"]["source"] in ("merge_gate", "regate")
    assert len(_gates(p)) == before + 1, "it lands on a gate this round ran"
    redriven = [e for e in read_events(p) if e["event_type"] == "dispatch_redrive"]
    assert fin[RD.FINISH_KEY]["redrive"] == redriven[-1]["event_id"]
    assert len(_of(p, D.EVENT_LAUNCHED)) == 1
    assert task_states(neo4j_driver)["a"] == "completed"
    assert git(p, "show", "main:docs/a.md").stdout == "a\n"


def test_a_red_again_blocks_as_it_did_and_is_not_taken_a_second_time(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _redrive(p)
    _once(p)
    fins, gates = _of(p, D.EVENT_FINISHED), len(_gates(p))
    assert len(fins) == 2 and fins[-1]["outcome"] == "merge_blocked", fins[-1]
    assert fins[-1]["merge"]["reason"] == "regate_red"
    assert task_states(neo4j_driver)["a"] == "blocked"
    _once(p)
    assert len(_of(p, D.EVENT_FINISHED)) == 2 and len(_gates(p)) == gates
    assert len(_of(p, D.EVENT_LAUNCHED)) == 1


def test_a_red_of_the_branchs_own_goes_back_to_a_session_in_the_kept_tree(blocked, neo4j_driver):
    p = blocked({"state.txt": "bad\n", STATE: "# touched\n"}, False)
    assert _of(p, D.EVENT_FINISHED)[-1]["merge"]["red_class"]["class"] == "branch"
    sha = git(p, "rev-parse", "worktree-a").stdout.strip()
    _redrive(p)
    assert task_states(neo4j_driver)["a"] == "accepted"
    write_stub(p, {"a": {"write": {"state.txt": "ok\n"}, "result_text": "# RESULT\n\nLanded.\n"}})
    _once(p)
    launch = _of(p, D.EVENT_LAUNCHED)[-1]
    assert launch["resume"]["worktree"] == ".claude/worktrees/a" and launch["resume"]["last_commit"] == sha
    assert "--worktree a" in launch["command"] and STATE in launch["command"]
    fin = _of(p, D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == "merged" and fin["worktree"] == ".claude/worktrees/a", fin.get("merge")


def test_an_addendum_filed_since_is_read_by_a_session_in_the_kept_tree(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _addendum(p)
    _redrive(p)
    write_stub(p, {"a": {"write": {"docs/b.md": "b\n"}, "result_text": "# RESULT\n\nLanded.\n"}})
    _once(p)
    launch = _of(p, D.EVENT_LAUNCHED)[-1]
    assert launch["resume"]["name"] == "a" and f"git show main:{ADDENDUM}" in launch["command"]
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged"
    assert git(p, "show", "main:docs/a.md").stdout == "a\n" and git(p, "show", "main:docs/b.md").stdout == "b\n"


def test_an_addendum_filed_after_the_redrive_and_before_the_pass_is_not_merged_over(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p)
    _addendum(p)
    gates = len(_gates(p))
    _once(p)
    assert len(_gates(p)) == gates and len(_of(p, D.EVENT_LAUNCHED)) == 1
    assert task_states(neo4j_driver)["a"] == "accepted"
    write_stub(p, {"a": {"write": {"docs/b.md": "b\n"}, "result_text": "# RESULT\n\nLanded.\n"}})
    _once(p)
    assert _of(p, D.EVENT_LAUNCHED)[-1]["resume"]["name"] == "a"
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged"


def test_a_tree_that_is_gone_is_launched_fresh_and_the_launch_says_why(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    git(p, "worktree", "remove", "--force", ".claude/worktrees/a")
    said = _redrive(p)
    assert "gone" in said, said
    write_stub(p, {"a": {"write": {"docs/a.md": "a\n"}, "worktree_name": "a2"}})
    _once(p)
    launch = _of(p, D.EVENT_LAUNCHED)[-1]
    assert "resume" not in launch and "gone" in launch["not_resumed"]["why"], launch.get("not_resumed")
    assert launch["not_resumed"]["branch"] == "worktree-a"


def test_a_person_asks_for_a_fresh_start_by_name(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p, "--fresh")
    assert task_states(neo4j_driver)["a"] == "accepted"
    write_stub(p, {"a": {"write": {"docs/other.md": "o\n"}, "worktree_name": "a2"}})
    _once(p)
    launch = _of(p, D.EVENT_LAUNCHED)[-1]
    assert "resume" not in launch and "asked" in launch["not_resumed"]["why"]
    assert _of(p, D.EVENT_FINISHED)[-1]["worktree"] == ".claude/worktrees/a2"


def test_a_block_r42_regates_by_itself_is_gated_once_though_it_was_redriven_too(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _flake(p, False)
    _redrive(p)
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    append_event(p, make_event(GP.EVENT_GATE_RUN, "t", "accepted", {
        "task_id": None, "call_site": "scheduled", "tier": "full", "outcome": "pass", "failed_files": [],
        "commit": head, "seconds": 1.0}))
    gates = len(_gates(p))
    _once(p)
    assert len(_of(p, GP.EVENT_MAIN_RED_REGATED)) == 1
    assert len(_gates(p)) == gates + 1 and len(_of(p, D.EVENT_FINISHED)) == 2
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged"


def test_a_cause_fixed_elsewhere_is_answered_by_a_new_gate_a_person_asks_for(blocked, neo4j_driver):
    """The branch changed the failed test file, so its red is classed the branch's; what was wrong was on main."""
    p = blocked({FLAKY: "# touched\n"}, True)
    assert _of(p, D.EVENT_FINISHED)[-1]["merge"]["red_class"]["class"] == "branch"
    _flake(p, False)
    _redrive(p, "--regate")
    _once(p)
    assert _of(p, D.EVENT_FINISHED)[-1]["outcome"] == "merged" and len(_of(p, D.EVENT_LAUNCHED)) == 1


def test_a_fresh_start_replaces_a_merge_the_next_pass_has_not_made(blocked, neo4j_driver):
    p = blocked({"docs/a.md": "a\n"}, True)
    _redrive(p)
    _redrive(p, "--fresh")
    assert task_states(neo4j_driver)["a"] == "accepted"
    assert RD.awaiting_merge(read_events(p), _of(p, D.EVENT_FINISHED)[-1]["task_id"]) is None


def test_the_flags_are_refused_for_a_task_whose_merge_was_not_blocked(tmp_path, neo4j_driver, neo4j_available, dc):
    p = make_project(tmp_path)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-27T00:00:01Z")
    write_stub(p, {"a": {"result": False, "exit": 1}})
    _once(p)
    assert task_states(neo4j_driver)["a"] == "blocked"
    assert "--fresh is for a task whose merge was blocked" in _redrive(p, "--fresh", ok=False)
    assert "blocked -> accepted" in _redrive(p)


def test_above_one_lane_a_conflict_is_settled_by_a_session_in_the_kept_tree(tmp_path, neo4j_driver, neo4j_available, dc):
    p = make_project(tmp_path, dispatch_extra={"max_parallel": 2, "gate_command": "true"})
    add_task(p, "a", "**Exclusive:** no\n**Touches:** docs/\n")
    register(p, neo4j_driver, dc, "a", "2026-12-27T00:00:01Z")
    # The session's branch and main each add docs/a.md, with other words.
    write_stub(p, {"a": {"write": {"docs/a.md": "branch\n"}, "worktree_name": "a", "sleep": 3}})
    _once(p)
    (p / "docs").mkdir(exist_ok=True)
    (p / "docs" / "a.md").write_text("main\n", encoding="utf-8")
    git(p, "add", "docs/a.md")
    git(p, "commit", "-q", "-m", "main has its own", "--", "docs/a.md")
    wait_settled(p, neo4j_driver, ["a"])
    fin = _of(p, D.EVENT_FINISHED)[-1]
    assert fin["merge"]["reason"] == "rebase_conflict", fin
    assert "goes on in .claude/worktrees/a" in _redrive(p)
    write_stub(p, {"a": {"result": False, "exit": 1}})
    _once(p)
    wait_settled(p, neo4j_driver, ["a"])
    launch = _of(p, D.EVENT_LAUNCHED)[-1]
    assert launch["resume"]["merge"]["files"] == ["docs/a.md"] and "--worktree a" in launch["command"]
    assert "`git rebase main`" in launch["command"]
