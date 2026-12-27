"""SEL-065: seven open filings about the dispatcher's launches, merges and stations, answered.

`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`,
AD-038 ADDENDUM 18 (AD-038-R47, R48), AD-037 ADDENDUM 07 (AD-037-R24, R25) and AD-036 ADDENDUM 18 (AD-036-R35).
Each test reproduces what the filing reported, red on main before the fix:

* factory `009d7ff2`: SEL-061's date premise (`| at: launch`) was refused `premise_false` with an Issue that held the
  task forever. A launch premise that does not hold yet now waits: no Issue, run again each pass, launched when true.
* factory `294f6326`: AP-08's session pulled the andon from its worktree and was merged and completed; SEL-060's
  returns were written `After:` the consumer's own task only, and launched before SEL-060 merged.
* factory `b251a249`: CTAI-023's bare `## Part A` was not a Part heading; its four checks ran nowhere and the Stop
  gate passed with `checks: []`.
* factory `bd6d853d`: `.nan` and `.inf` passed the stations' "positive number" check.
* factory `5cf5bdaf` items 2, 3: nothing a consumer reads said parallel dispatch was held by a station not live.
* factory `29aca810` item 2: a session's edit of its own task's spec was refused only at the merge, after it exited.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.commands import dispatch as S
from seldon.commands import dispatch_stations as ST
from seldon.commands import dispatch_worktree as W
from seldon.core import controls as CT
from seldon.core import dispatch as D
from seldon.core import returns as R
from seldon.core import stations as Q
from seldon.core.events import append_event, make_event, read_events
from tests.dispatch_scaffold import NEO4J_DB, SELDON_REPO, add_task, make_project, register, run_cli, write_stub

SEL061 = SELDON_REPO / "cc_tasks" / "2026-11-27_SEL-061_recalls_use_recounted_a_week_after_sel_060s_selection_reached_main.md"
CHILD = "11111111-2222-3333-4444-555555555555"
neo4j_tests = pytest.mark.usefixtures("neo4j_available", "clean_test_db")


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    for var in D.API_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    from tests.dispatch_scaffold import RESEARCH_YAML
    return load_domain_config(RESEARCH_YAML)


# ================================================================== bd6d853d: non-finite station values

# `cpi_huddle_below` left this list with SEL-204 (AD-037-R36): the key is withdrawn and refused by name.
FINITE_KEYS = ("inspection_reserve_share", "judgment_sample_rate", "spend_ceiling_factor",
               "check_timeout_s")


@pytest.mark.parametrize("key", FINITE_KEYS)
@pytest.mark.parametrize("value", [float("nan"), float("inf")], ids=["nan", "inf"])
def test_a_non_finite_station_value_is_refused(key, value):
    with pytest.raises(Q.StationsConfigError, match=key):
        Q.load_stations_config({"stations": {key: value}})


def test_yaml_nan_and_inf_are_refused_as_the_filing_wrote_them():
    import yaml
    for text in ("spend_ceiling_factor: .nan", "check_timeout_s: .inf"):
        block = yaml.safe_load(text)
        assert not math.isfinite(next(iter(block.values())))
        with pytest.raises(Q.StationsConfigError):
            Q.load_stations_config({"stations": block})
    assert Q.load_stations_config({"stations": {"spend_ceiling_factor": 1.5}})["spend_ceiling_factor"] == 1.5


# ================================================================== b251a249: a bare Part heading

CTAI_023 = """# CTAI-023: the harnesses keep their HTTP bodies outside the repository

**Date:** 2026-11-28
**Spend:** est. 100000 tokens. **Network:** none.
**Parts:** A 1.00.

## Part A

Do the work.

Acceptance:
- `check: test -f one.txt`
- `check: test -f two.txt`
- `check: test -f three.txt`
- `check: test -f four.txt`

## Not in this task

Nothing.
"""


def test_a_bare_part_heading_is_a_part_section_and_its_checks_are_read():
    crit = Q.part_criteria(CTAI_023, "A")
    assert crit["section_found"] is True, crit
    assert crit["checks"] == ["test -f one.txt", "test -f two.txt", "test -f three.txt", "test -f four.txt"]
    assert "Not in this task" not in Q.part_section(CTAI_023, "A")


def test_the_separated_forms_still_read_and_a_longer_name_is_not_taken_for_a():
    for head in ("## Part A: x", "## Part A. x", "## Part A — x", "## Part A - x", "### Part A"):
        assert Q.part_section(f"{head}\n\n- `check: true`\n", "A") is not None, head
    assert Q.part_section("## Part Apply the fix\n", "A") is None
    assert Q.part_section("## Part A and B together\n", "A") is None


TASK_UNOWNED = CTAI_023.replace("## Part A\n", "## The work\n")


def test_registration_refuses_a_declared_part_whose_checks_no_station_would_run():
    refusal = Q.parts_section_refusal(TASK_UNOWNED)
    assert refusal and refusal.startswith(Q.PARTS_SECTION_MISSING), refusal
    assert "test -f one.txt" in refusal and "Part(s) A" in refusal
    assert Q.parts_section_refusal(CTAI_023) is None, "the bare heading is found now"
    prose = TASK_UNOWNED.replace("Acceptance:\n- `check: test -f one.txt`\n- `check: test -f two.txt`\n"
                                 "- `check: test -f three.txt`\n- `check: test -f four.txt`\n", "")
    assert Q.parts_section_refusal(prose) is None, "Parts named in prose with no check lose nothing"


def test_the_registration_gate_applies_it(tmp_path, monkeypatch):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(TASK_UNOWNED, encoding="utf-8")
    monkeypatch.setattr(Q, "parts_baseline", lambda *_a, **_k: set())
    refusal = Q.parts_registration_refusal(task, tmp_path, {"qc": {"parts_baseline": "x"}})
    assert refusal and refusal.startswith(Q.PARTS_SECTION_MISSING), refusal


def _launch(p: Path, text: str) -> dict:
    (p / "cc_tasks").mkdir(exist_ok=True)
    (p / "cc_tasks" / "t.md").write_text(text, encoding="utf-8")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "task-0001-t", "source_file": "cc_tasks/t.md", "child_session_id": CHILD,
                                "launched_at": "2026-11-28T00:00:00Z"}))
    append_event(p, make_event(Q.EVENT_PART_COMPLETE, "cc", "accepted",
                               {"task_id": "task-0001-t", "part": "A", "planned_share": 1.0, "tokens": 10}))
    events = read_events(p)
    return next(e for e in events if e["event_type"] == D.EVENT_LAUNCHED), events


def test_the_stop_gate_does_not_pass_a_part_whose_checks_ran_nowhere(tmp_path):
    """CTAI-023's `stop_gate` recorded `section_found: false`, `checks: []`, `verdict: pass`. A Part whose section is
    not found while the file carries checks no section owns is now a failure the gate names."""
    launch, events = _launch(tmp_path, TASK_UNOWNED)
    out = Q.stop_gate(tmp_path, launch, events, dict(Q.STATIONS_DEFAULTS), tmp_path, None)
    rec = out["record"]
    assert rec["verdict"] != "pass", rec
    assert any("part_section" in f for f in rec["failed"]), rec["failed"]


def test_the_stop_gate_runs_a_bare_headings_checks(tmp_path):
    for name in ("one", "two", "three", "four"):
        (tmp_path / f"{name}.txt").write_text("x")
    launch, events = _launch(tmp_path, CTAI_023)
    rec = Q.stop_gate(tmp_path, launch, events, dict(Q.STATIONS_DEFAULTS), tmp_path, None)["record"]
    assert rec["verdict"] == "pass" and len(rec["parts"][0]["checks"]) == 4, rec


# ================================================================== 009d7ff2: a premise that waits for its date

def test_sel061s_premise_is_a_wait_until_its_date_not_a_false_premise(tmp_path):
    """SEL-061 as filed: `test $(date +%Y%m%d) -ge 20261205` is false before 2026-12-05. Station (a) reads it as
    waiting until 2026-12-05, with nothing in `false` (so no Issue)."""
    text = SEL061.read_text(encoding="utf-8")
    review = Q.review_premises(tmp_path, text, dict(Q.STATIONS_DEFAULTS), run=lambda cmd, *_a, **_k: (
        {"outcome": "fail", "exit": 1, "tail": ""} if "date" in cmd else {"outcome": "pass", "exit": 0, "tail": ""}))
    assert review["ok"] is False and review["false"] == [], review["false"]
    (wait,) = review["waiting"]
    assert wait["until"] == "2026-12-05" and wait["at"] == "launch"
    passed = Q.review_premises(tmp_path, text, dict(Q.STATIONS_DEFAULTS),
                               run=lambda *_a, **_k: {"outcome": "pass", "exit": 0, "tail": ""})
    assert passed["ok"] is True and not passed.get("waiting")


def test_a_premise_with_no_at_is_still_false_and_an_unrunnable_wait_is_a_defect(tmp_path):
    fail = lambda *_a, **_k: {"outcome": "fail", "exit": 1, "tail": ""}  # noqa: E731
    plain = Q.review_premises(tmp_path, "**Premises:**\n- premise: x | check: false\n", dict(Q.STATIONS_DEFAULTS),
                              run=fail)
    assert plain["false"] and not plain.get("waiting")
    broken = Q.review_premises(tmp_path, "**Premises:**\n- premise: x | check: false | at: launch\n",
                               dict(Q.STATIONS_DEFAULTS),
                               run=lambda *_a, **_k: {"outcome": "error", "exit": None, "tail": "timeout"})
    assert broken["false"] and broken["false"][0]["outcome"] == "unrunnable" and not broken.get("waiting")


def test_the_date_a_wait_names_is_read_from_its_statement_or_command():
    assert Q.premise_until({"statement": "a week has passed (2026-12-05 or later)"}) == "2026-12-05"
    assert Q.premise_until({"statement": "later", "command": "test $(date +%Y%m%d) -ge 20261205"}) == "2026-12-05"
    assert Q.premise_until({"statement": "the export exists", "command": "test -f out.json"}) is None
    assert Q.premise_until({"statement": "on 2026-13-45"}) is None


def test_sel061s_issue_no_longer_holds_it_once_its_premise_reads_as_a_wait():
    """Issue 0e13405d was filed by station (a) before R47; c13 held SEL-061 on it without running the premise again.
    A refusal whose every false premise is now a wait no longer holds its task, so it is reviewed each pass."""
    premise = Q.parse_premises(SEL061.read_text(encoding="utf-8"))["premises"]
    (dated,) = [p for p in premise if p.get("at") == "launch"]
    ev = make_event(D.EVENT_REFUSED, "dispatcher", "accepted",
                    {"task_id": "2098b773", "reason": Q.REFUSED_PREMISE_FALSE, "issue_id": "0e13405d",
                     "false": [{"line": dated["line"], "statement": dated["statement"], "kind": "check",
                                "command": dated["command"], "outcome": "false"}],
                     "source_file": "cc_tasks/" + SEL061.name})
    held = ST.premise_holds([ev], lambda _i: "open")
    assert "2098b773" in held, "without the task file's premises it is read as before"
    assert ST.premise_holds([ev], lambda _i: "open", lambda _rel: premise) == {}
    other = {**ev, "payload": {**ev["payload"], "false": [{"line": 1, "statement": "something else"}]}}
    assert "2098b773" in ST.premise_holds([other], lambda _i: "open", lambda _rel: premise)


@neo4j_tests
def test_a_waiting_task_is_refused_once_with_no_issue_then_launches_when_its_premise_holds(tmp_path, neo4j_driver,
                                                                                          dc):
    """End to end: the premise is false on two passes (one `premise_waiting`, no Issue, no launch), then true, and the
    third pass launches it with nobody in between."""
    p = make_project(tmp_path)
    add_task(p, "w", "**Parts:** A 1.0.\n**Premises:**\n- premise: the day has come (2026-12-05 or later) | "
                     "check: test -f .seldon/day_has_come | at: launch\n")
    register(p, neo4j_driver, dc, "w", "2026-11-28T00:00:00Z")
    write_stub(p, {"w": {"write": {"out/w.txt": "w\n"}}})
    for _ in range(2):
        res = run_cli(p, S.dispatch_group, ["once"])
        assert res.exit_code == 0, res.output
    events = read_events(p)
    waits = [e["payload"] for e in events if e["event_type"] == D.EVENT_REFUSED
             and (e.get("payload") or {}).get("reason") == Q.REFUSED_PREMISE_WAITING]
    assert len(waits) == 1 and waits[0]["waiting"][0]["until"] == "2026-12-05", waits
    assert not [e for e in events if (e.get("payload") or {}).get("reason") == Q.REFUSED_PREMISE_FALSE]
    assert not [e for e in events if e["event_type"] == D.EVENT_LAUNCHED]
    with neo4j_driver.session(database=NEO4J_DB) as s:
        assert s.run("MATCH (i:Issue) RETURN count(i) AS n").single()["n"] == 0
    status = run_cli(p, S.dispatch_group, ["status"])
    assert "until 2026-12-05" in status.output and "premise_waiting" in status.output, status.output
    (p / ".seldon" / "day_has_come").write_text("")
    res = run_cli(p, S.dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    assert [e for e in read_events(p) if e["event_type"] == D.EVENT_LAUNCHED]


# ================================================================== 294f6326: the andon, and a return's After

def _andon_line(task_id: str, ts: str) -> str:
    ev = make_event(Q.EVENT_SESSION_STOP, "cc", "accepted",
                    {"task_id": task_id, "station": "operator", "kind": "andon",
                     "reason": "SEL-060 not merged; step 0 says stop. Redrive after the merge.", "by": "cc"})
    ev["timestamp"] = ts
    return json.dumps(ev) + "\n"


@pytest.mark.usefixtures("neo4j_available")
def test_a_session_that_pulled_the_andon_is_not_merged_or_completed(tmp_path, neo4j_driver, dc):
    """AP-08 reproduced: the session writes an andon stop and still exits 0 with its RESULT committed; the Stop gate
    (no check) lets it go. It was merged and completed; now it is blocked `session_stopped` with the stop's reason."""
    from datetime import datetime, timedelta, timezone
    p = make_project(tmp_path)
    add_task(p, "a")
    tid = register(p, neo4j_driver, dc, "a", "2026-11-28T00:00:01Z")
    later = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
    write_stub(p, {"a": {"write": {"out/a.txt": "a\n"}, "worktree_name": "a",
                         "primary_append": {"seldon_events.jsonl": _andon_line(tid, later)}}})
    assert run_cli(p, S.dispatch_group, ["once"]).exit_code == 0
    fin = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]
    assert fin["outcome"] == W.SESSION_STOPPED and fin["ok"] is False, fin
    with neo4j_driver.session(database=NEO4J_DB) as s:
        row = s.run("MATCH (t:ResearchTask {artifact_id: $id}) RETURN t.state AS st, t.block_reason AS r",
                    id=tid).single()
    assert row["st"] == "blocked" and "session_stopped" in row["r"], dict(row)


def _git(p: Path, *a):
    return subprocess.run(["git", *a], cwd=p, check=True, capture_output=True, text=True)


def _repo_with_launch(tmp_path: Path) -> Path:
    p = tmp_path / "primary"
    p.mkdir()
    _git(p, "init", "-q", "-b", "main")
    _git(p, "config", "user.email", "t@t")
    _git(p, "config", "user.name", "t")
    (p / "cc_tasks").mkdir()
    (p / "cc_tasks" / "t.md").write_text("# T\n\n**Parts:** A 1.0.\n\n## Part A: x\n", encoding="utf-8")
    append_event(p, make_event(D.EVENT_LAUNCHED, "dispatcher", "accepted",
                               {"task_id": "task-0001-t", "source_file": "cc_tasks/t.md",
                                "child_session_id": CHILD, "launched_at": "2026-11-28T00:00:00Z"}))
    _git(p, "add", "-A")
    _git(p, "commit", "-q", "-m", "init")
    return p


def test_an_andon_in_the_primarys_store_is_read_by_the_finish(tmp_path):
    """AP-08's stop was in its worktree's store, which reached main only through the merge it should have refused.
    Since this task `seldon dispatch stop` writes the primary's store (next test); SEL-072 (REVIEW-003 F-11) removed
    the branch-store read SEL-065 kept for a pre-SEL-065 `seldon`, so the finish reads the primary's store alone."""
    from datetime import datetime, timezone
    p = _repo_with_launch(tmp_path)
    assert W.launch_andon_stops(p, "task-0001-t", CHILD) == []
    with (p / "seldon_events.jsonl").open("a") as fh:
        fh.write(_andon_line("task-0001-t", datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")))
    (stop,) = W.launch_andon_stops(p, "task-0001-t", CHILD)
    assert stop["kind"] == "andon" and "Redrive" in stop["reason"]


def test_the_andon_pulled_from_a_worktree_is_written_to_the_primarys_store(tmp_path, monkeypatch):
    p = _repo_with_launch(tmp_path)
    wt = tmp_path / "wt"
    _git(p, "worktree", "add", "-q", str(wt), "-b", "wt")
    monkeypatch.chdir(wt)
    res = CliRunner().invoke(S.dispatch_group, ["stop", "t", "--reason", "step 0 says stop"])
    assert res.exit_code == 0, res.output
    stops = [e for e in read_events(p) if e["event_type"] == Q.EVENT_SESSION_STOP]
    assert len(stops) == 1 and stops[0]["payload"]["kind"] == "andon", stops


def test_a_return_filed_before_its_answer_finishes_also_waits_on_it():
    assert R._with_producer_wait("2026-11-28_AP-07_x", "seldon", "4bf74fa6-aaaa", "in_progress") == \
        "2026-11-28_AP-07_x, seldon:4bf74fa6"
    assert R._with_producer_wait(None, "seldon", "4bf74fa6-aaaa", "blocked") == "seldon:4bf74fa6"
    assert R._with_producer_wait("x", "seldon", "4bf74fa6-aaaa", "completed") == "x"
    assert R._with_producer_wait("x", "seldon", "4bf74fa6-aaaa", None) == "x"
    parsed = D.parse_after("2026-11-28_AP-07_x, seldon:4bf74fa6")
    assert parsed["error"] is None and parsed["refs"] == ["2026-11-28_AP-07_x", "seldon:4bf74fa6"]


def test_file_return_applies_the_producer_wait():
    import inspect
    src = inspect.getsource(R.judge_return)     # SEL-335: the one rendering the gate, the dry run and the writer share
    assert "_with_producer_wait(" in src and "producer_state(" in src


# ================================================================== 5cf5bdaf: what holds parallel dispatch

def test_status_names_the_station_that_holds_parallel_dispatch(tmp_path, monkeypatch):
    # SEL-068 made the worktree station live; the plant takes it down again by rebinding the supervisor's inspector.
    from seldon.commands import dispatch_worktree as W
    monkeypatch.setattr(W, "SUPERVISOR_INSPECTOR", lambda *a: (lambda: {"reap": None}))
    hold = S.parallel_hold(tmp_path, {})
    assert hold["held_by"] == "stations" and hold["stations_not_live"] == ["worktree"], hold
    assert "worktree" in hold["line"] and "AD-037-R9" in hold["line"]


def test_with_every_station_live_the_hold_is_the_opt_in_record(tmp_path, monkeypatch):
    live = {"a": True, "b": True, "c": True, "d": True, "worktree": True, "all": True}
    monkeypatch.setattr(Q, "stations_live", lambda: live)
    from seldon.core import qc
    monkeypatch.setattr(qc, "parallel_opted_in", lambda *_a: False)
    assert S.parallel_hold(tmp_path, {})["held_by"] == "opt_in"
    monkeypatch.setattr(qc, "parallel_opted_in", lambda *_a: True)
    assert S.parallel_hold(tmp_path, {})["held_by"] is None


# ================================================================== 29aca810 item 2: the task's own spec, at the tool

SPEC = "# T\n\n**Parts:** A 1.0.\n\n## Part A: x\n\nDo it.\n\n## Findings\n\nnone yet\n"


def _hook(tool, path, **inp):
    return {"tool_name": tool, "cwd": str(path.parent.parent), "tool_input": {"file_path": str(path), **inp}}


def test_an_edit_of_the_tasks_own_spec_is_refused_at_the_tool(tmp_path):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(SPEC, encoding="utf-8")
    edit = _hook("Edit", task, old_string="Do it.", new_string="Do less.")
    why = CT.own_task_refusal(edit, "cc_tasks/t.md")
    assert why and "spec_modified" in why, why
    assert CT.own_task_refusal(_hook("Write", task, content="# T\n"), "cc_tasks/t.md")
    multi = {"tool_name": "MultiEdit", "cwd": str(tmp_path),
             "tool_input": {"file_path": str(task), "edits": [{"old_string": "Do it.", "new_string": "No."}]}}
    assert CT.own_task_refusal(multi, "cc_tasks/t.md")


def test_a_findings_append_the_result_and_other_files_go_through(tmp_path):
    task = tmp_path / "cc_tasks" / "t.md"
    task.parent.mkdir()
    task.write_text(SPEC, encoding="utf-8")
    append = _hook("Edit", task, old_string="none yet\n", new_string="none yet\n\n- a finding\n")
    assert CT.own_task_refusal(append, "cc_tasks/t.md") is None
    result = tmp_path / "cc_tasks" / "t_RESULT.md"
    assert CT.own_task_refusal(_hook("Write", result, content="# R\n"), "cc_tasks/t.md") is None
    other = tmp_path / "cc_tasks" / "u.md"
    assert CT.own_task_refusal(_hook("Write", other, content="# U\n"), "cc_tasks/t.md") is None
    assert CT.own_task_refusal(_hook("Read", task), "cc_tasks/t.md") is None
    assert CT.own_task_refusal(_hook("Edit", task, old_string="Do it.", new_string="x"), None) is None


def test_the_tool_gate_refuses_the_dispatched_sessions_own_spec_edit(tmp_path, monkeypatch):
    p = _repo_with_launch(tmp_path)
    task = p / "cc_tasks" / "t.md"
    monkeypatch.setenv("SELDON_SESSION_ID", CHILD)
    hook = _hook("Edit", task, old_string="## Part A: x", new_string="## Part A: y")
    res = CliRunner().invoke(S.dispatch_group, ["tool-gate", "--project", str(p)], input=json.dumps(hook))
    assert res.exit_code == 0, res.output
    body = json.loads(res.output.strip().splitlines()[-1])
    assert body["hookSpecificOutput"]["permissionDecision"] == "deny", body
    ok = _hook("Edit", p / "cc_tasks" / "t_RESULT.md", old_string="a", new_string="b")
    res = CliRunner().invoke(S.dispatch_group, ["tool-gate", "--project", str(p)], input=json.dumps(ok))
    assert res.exit_code == 0 and "deny" not in res.output, res.output
