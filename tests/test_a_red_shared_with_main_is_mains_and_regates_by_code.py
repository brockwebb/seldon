"""SEL-163 (AD-034 ADDENDUM 38, Amendment 38.1 of AD-034-R42): a red at the merge gate whose failed file is red on
main's base or in another task's gate inside a window is recorded as main's red, and the kept branch is re-gated by
code once main is green.

`cc_tasks/2026-12-06_SEL-163_a_red_at_the_merge_gate_whose_failing_file_is_red_on_main_s_base_or_in.md`, answering
filings `a3998de4` (ask 1) and `3d50239c` (CTAI-078: a red on a red main in a project with no slices, green again within
hours, redriven 16.9 h later by hand). The first half needs no Neo4j: planted event records and the readings in
`gate_plan`. The second half drives the dispatcher on a scaffold project with no slices, CTAI-078's shape.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core.events import make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D

NOW = datetime(2026, 12, 5, 1, 3, tzinfo=timezone.utc)
DAY = 86400
BROKEN = "tests/test_broken.py"


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _ev(kind: str, payload: dict, at: datetime, eid: str) -> dict:
    return {"event_type": kind, "timestamp": _iso(at), "event_id": eid, "payload": payload}


def _run(eid: str, at: datetime, *, task=None, outcome="fail", failed=(BROKEN,), commit="t" * 40, site="merge_gate",
         tier="full") -> dict:
    return _ev(GP.EVENT_GATE_RUN, {"task_id": task, "call_site": site, "tier": tier, "outcome": outcome,
                                   "failed_files": list(failed), "commit": commit}, at, eid)


def _cls(events, *, failed=(BROKEN,), writes=("docs/a.md",), base="b" * 40, window_s=DAY, closure=None):
    return GP.red_class(events, task_id="me", failed_files=list(failed), writes=list(writes), base=base, at=NOW,
                        window_s=window_s, closure=closure)


# ================================================================================ the class of a red at the merge gate

def test_a_red_whose_file_failed_in_another_tasks_gate_inside_the_window_is_mains_and_names_that_task():
    other = _run("o1", NOW - timedelta(hours=5), task="other-task")
    got = _cls([other])
    assert got["class"] == GP.RED_MAIN, got
    assert got["main_red"] == "o1"
    assert got["evidence"][BROKEN] == {"by": GP.RED_BY_OTHER_TASK, "event_id": "o1", "task_id": "other-task",
                                       "at": _iso(NOW - timedelta(hours=5))}
    assert "other-task" in got["why"] and BROKEN in got["why"]


def test_another_tasks_red_outside_the_window_or_on_another_file_or_its_own_earlier_red_does_not_class_it():
    old = _run("o1", NOW - timedelta(seconds=DAY + 60), task="other-task")
    other_file = _run("o2", NOW - timedelta(hours=1), task="other-task", failed=("tests/test_else.py",))
    own = _run("o3", NOW - timedelta(hours=1), task="me")
    passed = _run("o4", NOW - timedelta(hours=1), task="other-task", outcome="pass")
    got = _cls([old, other_file, own, passed])
    assert got["class"] == GP.RED_UNSHARED and "main_red" not in got, got
    assert _cls([old], window_s=DAY + 120)["class"] == GP.RED_MAIN, "the window is the configured one"


def test_a_red_whose_file_is_red_in_a_recorded_run_on_mains_base_is_mains():
    base = "b" * 40
    on_base = _run("s1", NOW - timedelta(hours=2), site="scheduled", commit=base)
    got = _cls([on_base], base=base)
    assert got["class"] == GP.RED_MAIN and got["main_red"] == "s1", got
    assert got["evidence"][BROKEN]["by"] == GP.RED_BY_BASE_RUN
    assert _cls([_run("s1", NOW - timedelta(hours=2), site="scheduled", commit="c" * 40)],
                base=base)["class"] == GP.RED_UNSHARED, "a run on another commit is not a run on the base"


def test_the_red_scheduled_run_the_closure_holds_classes_its_failed_files_as_mains():
    red = _run("s1", NOW - timedelta(days=3), site="scheduled", commit="c" * 40)
    got = _cls([red], closure=red)
    assert got["class"] == GP.RED_MAIN and got["evidence"][BROKEN]["by"] == GP.RED_BY_CLOSURE, got


def test_a_red_on_a_file_the_branch_changed_is_the_branchs_whatever_else_failed_it():
    other = _run("o1", NOW - timedelta(hours=1), task="other-task")
    got = _cls([other], writes=("docs/a.md", BROKEN))
    assert got["class"] == GP.RED_BRANCH and got["files"] == [BROKEN] and "main_red" not in got, got


def test_a_red_with_a_file_nothing_else_failed_is_unshared_and_a_gate_that_named_none_is_unclassed():
    other = _run("o1", NOW - timedelta(hours=1), task="other-task")
    got = _cls([other], failed=(BROKEN, "tests/test_new.py"))
    assert got["class"] == GP.RED_UNSHARED and got["unexplained"] == ["tests/test_new.py"], got
    assert "main_red" not in got, "only a red every failed file of which is named elsewhere records main_red"
    assert _cls([other], failed=())["class"] == GP.RED_UNCLASSED


# =================================================================== R42: main is green again, read without a schedule

BASE = "b" * 40
MAIN = "m" * 40


def _ancestry(pairs):
    """`is_ancestor(a, b)` over a planted history: each commit is its own ancestor, and `pairs` lists (older, newer)."""
    known = set(pairs)
    return lambda a, b: a == b or (a, b) in known


def _block(at: datetime, *, cls=GP.RED_MAIN, task="me", eid="f1") -> dict:
    return _ev("dispatch_finished", {"task_id": task, "outcome": "merge_blocked", "ok": False,
                                     "merge": {"reason": "regate_red", "base": BASE,
                                               "red_class": {"class": cls}, "main_red": "o1"}}, at, eid)


def test_in_a_project_with_no_slices_a_later_full_pass_on_a_main_that_holds_the_base_is_main_green():
    block = _block(NOW)
    green = _run("g1", NOW + timedelta(hours=2), task="ctai-079", outcome="pass", failed=(), commit="g" * 40)
    anc = _ancestry([(BASE, "g" * 40), ("g" * 40, MAIN), (BASE, MAIN)])
    got = GP.r42_due([block, green], "me", is_ancestor=anc, main=MAIN)
    assert got["due"] and got["green"]["event_id"] == "g1", got
    assert "g1"[:8] in got["why"] and "AD-034-R42" in got["why"]


def test_ctai078s_shape_an_unshared_red_is_redriven_once_main_is_green():
    """Filing 3d50239c: CTAI-078's red was on a file the branch did not change and no other gate had failed; main was
    green again by 03:13Z and nothing redrove it for 16.9 h."""
    block = _block(NOW, cls=GP.RED_UNSHARED)
    green = _run("g1", NOW + timedelta(hours=2), task="ctai-079", outcome="pass", failed=(), commit=MAIN)
    got = GP.r42_due([block, green], "me", is_ancestor=_ancestry([(BASE, MAIN)]), main=MAIN)
    assert got["due"] and "unshared" in got["why"], got


def test_a_full_pass_before_the_block_or_off_main_or_not_holding_the_base_or_scoped_is_not_main_green():
    block = _block(NOW)
    before = _run("g0", NOW - timedelta(hours=1), task="x", outcome="pass", failed=(), commit="g" * 40)
    off_main = _run("g1", NOW + timedelta(hours=1), task="x", outcome="pass", failed=(), commit="h" * 40)
    no_base = _run("g2", NOW + timedelta(hours=1), task="x", outcome="pass", failed=(), commit="k" * 40)
    scoped = _run("g3", NOW + timedelta(hours=1), task="x", outcome="pass", failed=(), commit="g" * 40,
                  tier="scoped")
    anc = _ancestry([(BASE, "g" * 40), ("g" * 40, MAIN), (BASE, "h" * 40), ("k" * 40, MAIN), (BASE, MAIN)])
    got = GP.r42_due([before, block, off_main, no_base, scoped], "me", is_ancestor=anc, main=MAIN)
    assert not got["due"] and got["green"] is None, got


def test_a_landed_finish_on_a_full_pass_after_the_block_is_main_green():
    block = _block(NOW)
    landed = _ev("dispatch_finished", {"task_id": "x", "outcome": "merged", "ok": True,
                                       "merge": {"commit": "g" * 40, "gate_evidence": {"source": "gate_run",
                                                                                       "tier": "full"}}},
                 NOW + timedelta(hours=1), "l1")
    anc = _ancestry([(BASE, "g" * 40), ("g" * 40, MAIN), (BASE, MAIN)])
    assert GP.r42_due([block, landed], "me", is_ancestor=anc, main=MAIN)["green"]["event_id"] == "l1"


def test_a_red_main_closure_that_still_holds_is_not_main_green():
    block = _block(NOW)
    green = _run("g1", NOW + timedelta(hours=1), task="x", outcome="pass", failed=(), commit="g" * 40)
    red = _run("s1", NOW + timedelta(hours=2), site="scheduled", commit=MAIN)
    anc = _ancestry([(BASE, "g" * 40), ("g" * 40, MAIN), (BASE, MAIN)])
    got = GP.r42_due([block, green, red], "me", is_ancestor=anc, main=MAIN)
    assert not got["due"] and "red" in got["why"], got


def test_a_red_that_is_the_branchs_or_unclassed_is_not_redriven():
    green = _run("g1", NOW + timedelta(hours=1), task="x", outcome="pass", failed=(), commit=MAIN)
    anc = _ancestry([(BASE, MAIN)])
    for cls in (GP.RED_BRANCH, GP.RED_UNCLASSED):
        got = GP.r42_due([_block(NOW, cls=cls), green], "me", is_ancestor=anc, main=MAIN)
        assert not got["due"] and got["block"] is None, (cls, got)


def test_a_branch_this_rule_redrove_once_is_never_redriven_by_it_again():
    first = _block(NOW, eid="f1")
    regated = _ev(GP.EVENT_MAIN_RED_REGATED, {"task_id": "me", "answers": "f1"}, NOW + timedelta(hours=1), "r1")
    second = _block(NOW + timedelta(hours=2), eid="f2")
    green = _run("g1", NOW + timedelta(hours=3), task="x", outcome="pass", failed=(), commit=MAIN)
    got = GP.r42_due([first, regated, second, green], "me", is_ancestor=_ancestry([(BASE, MAIN)]), main=MAIN)
    assert not got["due"] and "once" in got["why"], got


# ============================================================================== the dispatcher, a project with no slices

#: CTAI-078's shape: no slices, the whole suite is `gate_command`. It prints pytest's short summary, failing
#: `tests/test_broken.py` while that file says RED, so the gate record names the failed file as pytest's would.
GATE = ("if grep -q RED tests/test_broken.py; then echo 'FAILED tests/test_broken.py::test_x - RED'; "
        "echo '1 failed in 0.01s'; exit 1; fi; echo '2 passed in 0.01s'")


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path) -> Path:
    p = make_project(tmp_path, dispatch_extra={"gate_command": GATE})
    for rel, text in {BROKEN: "RED\n", "tests/test_ok.py": "ok\n"}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "a red test on main")
    return p


def _seed(p: Path, payload: dict) -> dict:
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", payload)
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")
    git(p, "add", "seldon_events.jsonl")
    git(p, "commit", "-q", "-m", "seed a gate record")
    return ev


def _seed_other_red(p: Path) -> dict:
    return _seed(p, {"task_id": "other-task", "call_site": "merge_gate", "tier": "full", "outcome": "fail",
                     "failed_files": [BROKEN], "commit": "c" * 40, "seconds": 1.0})


def _seed_green(p: Path) -> dict:
    """A passing whole-suite gate of a later task whose tip is main as it now stands (it landed)."""
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    return _seed(p, {"task_id": "later-task", "call_site": "merge_gate", "tier": "full", "outcome": "pass",
                     "failed_files": [], "commit": head, "seconds": 1.0})


def _finished(p, stem):
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]


def _regated(p):
    return [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_MAIN_RED_REGATED]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _blocked_on_mains_red(p, neo4j_driver, dc, stem: str, write: dict, shared: bool = True) -> dict:
    other = _seed_other_red(p) if shared else None
    add_task(p, stem)
    register(p, neo4j_driver, dc, stem, "2026-12-05T00:00:01Z")
    write_stub(p, {stem: {"write": write, "worktree_name": stem}})
    _once(p)
    fin = _finished(p, stem)[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    return {"fin": fin, "other": other}


@pytest.mark.usefixtures("neo4j_available")
def test_the_merge_records_a_red_shared_with_another_tasks_gate_as_mains_and_names_that_task(tmp_path, neo4j_driver,
                                                                                            dc):
    p = _project(tmp_path)
    got = _blocked_on_mains_red(p, neo4j_driver, dc, "a", {"docs/a.md": "a\n"})
    merge = got["fin"]["merge"]
    assert merge["gate"]["failed_files"] == [BROKEN], merge["gate"]
    assert merge["red_class"]["class"] == GP.RED_MAIN, merge
    assert merge["main_red"] == got["other"]["event_id"]
    assert merge["red_class"]["evidence"][BROKEN]["task_id"] == "other-task"
    assert len(merge["base"]) == 40 and git(p, "merge-base", "--is-ancestor", merge["base"], "HEAD",
                                            check=False).returncode == 0, "the base the round rebased onto"


@pytest.mark.usefixtures("neo4j_available")
def test_with_no_slices_a_later_green_main_redrives_the_kept_branch_by_code_once_and_it_merges(tmp_path,
                                                                                               neo4j_driver, dc):
    p = _project(tmp_path)
    got = _blocked_on_mains_red(p, neo4j_driver, dc, "a", {"docs/a.md": "a\n"})
    (p / BROKEN).write_text("fixed\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "main is fixed")
    _once(p)
    assert _regated(p) == [], "no green full gate is recorded yet: main's colour is not read from the tree"
    green = _seed_green(p)
    _once(p)
    (rec,) = _regated(p)
    (block,) = [e for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
                and e["payload"].get("outcome") == "merge_blocked"]
    assert rec["answers"] == block["event_id"] and rec["task_id"] == block["payload"]["task_id"], rec
    assert rec["green"] == green["event_id"] and rec["main_red"] == got["other"]["event_id"], rec
    assert "AD-034-R42" in rec["why"]
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merged", fin.get("merge")
    assert fin["merge"]["gate_evidence"]["source"] == "merge_gate", "the redrive is a re-gate, never old evidence"
    _once(p)
    assert len(_regated(p)) == 1


@pytest.mark.usefixtures("neo4j_available")
def test_ctai078s_record_no_other_red_a_later_green_main_redrives_it_once_and_it_merges(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    got = _blocked_on_mains_red(p, neo4j_driver, dc, "a", {"docs/a.md": "a\n"}, shared=False)
    merge = got["fin"]["merge"]
    assert merge["red_class"]["class"] == GP.RED_UNSHARED and "main_red" not in merge, merge
    (p / BROKEN).write_text("fixed\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "main is fixed (CTAI-074's regeneration)")
    green = _seed_green(p)
    _once(p)
    (rec,) = _regated(p)
    assert rec["green"] == green["event_id"] and rec["red_class"] == GP.RED_UNSHARED, rec
    assert _finished(p, "a")[-1]["outcome"] == "merged"


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_on_a_file_the_branch_changed_is_the_branchs_and_is_not_redriven(tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    got = _blocked_on_mains_red(p, neo4j_driver, dc, "a", {BROKEN: "RED still\n"})
    assert got["fin"]["merge"]["red_class"]["class"] == GP.RED_BRANCH
    assert "main_red" not in got["fin"]["merge"]
    _seed_green(p)
    _once(p)
    assert _regated(p) == [] and _finished(p, "a")[-1]["outcome"] == "merge_blocked"


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_this_rule_redrove_and_red_again_on_the_same_file_is_not_redriven_a_second_time(tmp_path,
                                                                                                neo4j_driver, dc):
    p = _project(tmp_path)
    _blocked_on_mains_red(p, neo4j_driver, dc, "a", {"docs/a.md": "a\n"})
    _seed_green(p)            # a green reading, though main's test_broken.py still says RED
    _once(p)
    assert len(_regated(p)) == 1
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["gate"]["failed_files"] == [BROKEN], fin
    _seed_green(p)
    _once(p)
    assert len(_regated(p)) == 1, "red twice stays a park (factory F-027 item 2)"
    assert _finished(p, "a")[-1]["outcome"] == "merge_blocked"
