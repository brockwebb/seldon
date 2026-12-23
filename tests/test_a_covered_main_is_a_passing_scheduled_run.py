"""SEL-275 (filing a857a9dd): a scheduled run whose record command appended nothing, because main's tree is already
covered by a recorded pass, is that pass and not a red main.

Squiddy's record command (its R-352) runs and writes nothing on a commit whose tree an earlier pass covers. The
scheduled run looked only for a new line, found none and recorded `fail`, `no_line` (squiddy gate_runs 6f4adc6c and
4ce479a0). The reading now asks the ledger the question the merge round asks it (`gate_record.coverage`). The answer is
the ledger's: exit 0 alone, or a printed `COVERED`, is still no pass.

In process against the rule (AD-041), then the scheduled run in a throwaway repository with a record command whose
behaviour `SEL275_MODE` names.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import dispatch as D
from seldon.core import gate_budget as GB
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec
from seldon.core import gate_record_rule as RR
from seldon.core.events import append_event, make_event, read_events
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175

LEDGER = "kit/passes.jsonl"
#: SEL-175's autouse fixture: the recorder's units are real pytest processes and must not inherit this run's options.
_clean_env = S175._clean_env
#: The fixture's record command. `covered` (the default) says COVERED and writes nothing, as squiddy's does; it says so
#: whatever the ledger holds, so a test can tell the ledger's answer from the command's word.
RECORD = '''import json, os, subprocess, sys, time
mode = os.environ.get("SEL275_MODE", "covered")
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
def line(commit, passed):
    with open("kit/passes.jsonl", "a") as fh:
        fh.write(json.dumps({"payload": {"commit": commit, "passed": passed}}) + "\\n")
if mode == "stall":
    time.sleep(120)
if mode.startswith("exit"):
    sys.exit(int(mode[4:]))
if mode == "append_pass":
    line(head, True)
elif mode == "append_fail":
    line(head, False)
elif mode == "append_other":
    line("f" * 40, True)
else:
    print("COVERED: " + head[:12])
'''


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def commit(repo: Path, rel: str, text: str, *, append: bool = False) -> str:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text((p.read_text(encoding="utf-8") if append and p.exists() else "") + text, encoding="utf-8")
    git(repo, "add", "-A", "--", rel)
    git(repo, "commit", "-q", "-m", f"change {rel}")
    return git(repo, "rev-parse", "HEAD")


def add_line(repo: Path, judged: str, passed: bool) -> str:
    return commit(repo, LEDGER, json.dumps({"payload": {"commit": judged, "passed": passed}}) + "\n", append=True)


@pytest.fixture
def repo(tmp_path) -> Path:
    """SEL-175's scaffold project (three small test files and a coverage map that declares `record`) with a record
    command and an empty ledger."""
    r = S175.make_repo(tmp_path)
    commit(r, "tools/record.py", RECORD)
    commit(r, LEDGER, "")
    return r


def covered_repo(repo: Path) -> str:
    """The repository as squiddy's was: a pass recorded for a commit, its line committed on top, and a later commit
    outside `tree_paths`. Returns the commit the pass judged."""
    judged = git(repo, "rev-parse", "HEAD")
    add_line(repo, judged, True)
    commit(repo, "cc_tasks/filed.md", "a filed task, outside tree_paths\n")
    return judged


def cfg(repo: Path, *, record: bool = False, **decl) -> dict:
    """The dispatch block, the record under `at: scheduled`. `record` keeps the coverage map's re-record."""
    gr = GRec.parse({"command": f"{sys.executable} tools/record.py", "ledger": LEDGER, "timeout_s": 120,
                     "commit_field": "payload.commit", "pass_field": "payload.passed", "at": "scheduled",
                     "unrunnable_exits": [4], "tree_paths": ["pkg/", "tests/", "tools/", "data/", "kit/"], **decl})
    c = S175._cfg(repo, "true")
    if not record:
        c["gate"] = {**c["gate"], "coverage_map": None}
    return {**c, "gate_command": None, "shared_paths": [], GRec.CONFIG_KEY: gr}


def gate_runs(repo: Path) -> list:
    return [e for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]


def notes(repo: Path) -> list:
    p = repo.parent / "notes.txt"
    return p.read_text().split() if p.exists() else []


# ===================================================================================================== the rule

HEAD, OTHER = "a" * 40, "b" * 40
COVERED = {"covered": True, "tip": HEAD, "recorded": OTHER, "lines": 1, "reason": None, "recorded_kind": "ledger_commit"}


def never() -> dict:
    raise AssertionError("the ledger was asked")


def test_a_passing_command_that_appended_nothing_takes_the_ledgers_answer():
    got = RR.scheduled_reading("pass", [], HEAD, lambda: COVERED)
    assert got == {"outcome": "pass", "line": None, "reason": RR.COVERED, "coverage": COVERED}
    red = {**COVERED, "covered": False, "reason": RR.RECORDED_FAIL}
    assert RR.scheduled_reading("pass", [], HEAD, lambda: red) == {
        "outcome": "fail", "line": None, "reason": RR.RECORDED_FAIL, "coverage": red}
    none = {"covered": False, "tip": HEAD, "recorded": None, "lines": 0, "reason": RR.NO_LINE}
    assert RR.scheduled_reading("pass", [], HEAD, lambda: none)["reason"] == RR.NO_LINE


@pytest.mark.parametrize("outcome, appended, reading", [
    ("fail", [], ("fail", RR.NO_LINE)),
    ("unrunnable", [], ("fail", RR.GATE_UNRUNNABLE)),
    ("stalled", [], ("timeout", "stalled")),
    ("pass", [(HEAD, True)], ("pass", None)),
    ("pass", [(HEAD, False)], ("fail", RR.RECORDED_FAIL)),
    ("pass", [(OTHER, True)], ("fail", RR.NO_LINE)),
])
def test_every_other_run_is_read_as_before_and_the_ledger_is_not_asked(outcome, appended, reading):
    got = RR.scheduled_reading(outcome, appended, HEAD, never)
    assert (got["outcome"], got["reason"]) == reading and "coverage" not in got


# ============================================================================================ the scheduled run

def test_a_covered_main_passes_and_the_record_names_the_commit_that_covered_it(repo):
    judged = covered_repo(repo)
    main_sha = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, cfg(repo), "due: test")
    assert out["ok"] and out["outcome"] == "pass" and not out["opened"] and out["issue"] is None, out
    (run,) = gate_runs(repo)
    rec = run["payload"]["gate_record"]
    assert run["payload"]["outcome"] == "pass" and run["payload"]["commit"] == main_sha
    assert rec["reading"] == RR.COVERED and rec["line"] is None and not rec["committed"]
    assert rec["coverage"]["recorded"] == judged and rec["coverage"]["covered"] is True
    assert judged[:12] in rec["reason"] and "covered" in rec["reason"]
    assert GP.main_red(read_events(repo)) is None and notes(repo) == []
    assert git(repo, "rev-parse", "main") == main_sha, "a covered run commits nothing"


def test_a_covered_run_with_its_table_due_re_records_the_reach_table(repo):
    covered_repo(repo)
    main_sha = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, cfg(repo, record=True), "table_age: test")
    assert out["ok"] and out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["committed"], out["reach"]
    assert out["reach"]["table_commit"] == git(repo, "rev-parse", "main") != main_sha


def test_a_covered_run_lifts_an_open_closure(repo):
    covered_repo(repo)
    append_event(repo, make_event(GP.EVENT_GATE_RUN, "dispatcher", "accepted", {
        "call_site": GP.CALL_SITE_SCHEDULED, "tier": GP.TIER_FULL, "outcome": "fail", "failed_files": [],
        "commit": "c" * 40}))
    assert GP.main_red(read_events(repo)) is not None
    out = GATE.run_scheduled(repo, cfg(repo), "due: test")
    assert out["ok"] and out["closed"] and GP.main_red(read_events(repo)) is None
    assert notes(repo) == ["main_green"]


def test_the_newest_line_for_the_tree_is_a_fail(repo):
    judged = covered_repo(repo)
    add_line(repo, judged, False)
    out = GATE.run_scheduled(repo, cfg(repo), "due: test")
    rec = out["gate_record"]
    assert not out["ok"] and out["outcome"] == "fail" and out["opened"]
    assert rec["reading"] == RR.RECORDED_FAIL and rec["coverage"]["recorded"] == judged
    assert "recorded_fail" in rec["reason"]


def test_no_line_covers_the_heads_tree_even_at_exit_0_and_a_printed_covered(repo):
    covered_repo(repo)
    commit(repo, "pkg/core.py", "\n\ndef newer():\n    return 9\n", append=True)
    out = GATE.run_scheduled(repo, cfg(repo), "due: test")
    assert not out["ok"] and out["outcome"] == "fail" and out["opened"]
    assert out["gate_record"]["reading"] == RR.NO_LINE and out["gate_record"]["gate"]["outcome"] == "pass"


@pytest.mark.parametrize("mode, outcome, reading", [
    ("exit1", "fail", RR.NO_LINE),
    ("exit4", "fail", RR.GATE_UNRUNNABLE),
    ("stall", "timeout", "stalled"),
])
def test_a_command_that_did_not_pass_is_read_as_before_whatever_the_ledger_holds(repo, monkeypatch, mode, outcome,
                                                                                 reading):
    covered_repo(repo)
    monkeypatch.setenv("SEL275_MODE", mode)
    out = GATE.run_scheduled(repo, cfg(repo, **({"stall_s": 2} if mode == "stall" else {})), "due: test")
    assert not out["ok"] and out["outcome"] == outcome, out
    assert out["gate_record"]["reading"] == reading and out["gate_record"].get("coverage") is None


@pytest.mark.parametrize("mode, outcome, reading, committed", [
    ("append_pass", "pass", None, True),
    ("append_fail", "fail", RR.RECORDED_FAIL, True),
    ("append_other", "fail", RR.NO_LINE, True),
])
def test_a_command_that_appended_a_line_is_read_from_that_line(repo, monkeypatch, mode, outcome, reading, committed):
    covered_repo(repo)
    monkeypatch.setenv("SEL275_MODE", mode)
    out = GATE.run_scheduled(repo, cfg(repo), "due: test")
    rec = out["gate_record"]
    assert (out["outcome"], rec["reading"], rec["committed"]) == (outcome, reading, committed), out
    assert rec.get("coverage") is None


# ========================================================================================= the clock and its bound

def test_a_covered_run_resets_the_schedules_clock_but_is_not_a_run_of_the_test_files(repo):
    """AD-034 ADDENDUM 45 section 4: the schedule asked its question and was answered, so it is not asked again on every
    idle pass; but no test file ran, so the budget's execution window (R57) still counts from the pass that ran."""
    covered_repo(repo)
    c = cfg(repo)
    GATE.run_scheduled(repo, c, "due: test")
    events = read_events(repo)
    now = datetime.now(timezone.utc)
    every, overdue = c["gate"]["full_every_s"], c["gate"]["full_overdue_s"]
    assert GP.scheduled_due(events, c["gate"], idle=True, now=now) is None
    assert GP.scheduled_due(events, c["gate"], idle=True, now=now + timedelta(seconds=every + 60)).startswith("due")
    assert GP.scheduled_due(events, c["gate"], idle=False, now=now + timedelta(seconds=overdue + 60))
    (run,) = gate_runs(repo)
    assert run["payload"]["steps"][0]["kind"] == RR.COVERED_BY_RECORD
    assert not GB.ran_tests(run["payload"]) and GB.history(events)["full"] is None


def test_a_covered_run_clears_the_pass_through_maybe_run(repo, monkeypatch, tmp_path):
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    covered_repo(repo)
    out = GATE.maybe_run(repo, cfg(repo), idle=True)
    assert out is not None and out["ok"], out
    assert GATE.maybe_run(repo, cfg(repo), idle=True) is None
