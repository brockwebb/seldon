"""SEL-266 Part B (filing e4bb351d, squiddy SQ-230): a declared pass record can be the full tier and the scheduled run.

`dispatch.gate_record.at`: `merge` (the default) is the behaviour before SEL-266, a record of every tip the merge round
merges. `scheduled`: the merge round takes the scoped gate from `dispatch.gate` as a `gate_command` project does; a
plan selection cannot vouch for runs the full tier, which is the record command in the task's worktree with its line
committed on the branch; and R38's scheduled run on main runs the record command and commits its ledger line on main
as its own record commit, R39's red or green read from that line's pass field.

In process against the rule (AD-041): `gate_record_rule`'s functions, then the merge round's `_gate` and the scheduled
run in a throwaway repository with a record command that appends one line.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec
from seldon.core import gate_record_rule as RR
from seldon.core.events import read_events
from tests.dispatch_scaffold import make_project

LEDGER = "kit/passes.jsonl"
#: The fixture's record command: appends one line judging HEAD, passed unless `SEL266_FAIL` is set, and logs its run.
RECORD = '''import json, os, subprocess, sys
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
passed = not os.environ.get("SEL266_FAIL")
os.makedirs("kit", exist_ok=True)
with open("kit/passes.jsonl", "a") as fh:
    fh.write(json.dumps({"payload": {"commit": head, "passed": passed}}) + "\\n")
with open(os.environ["SEL266_RAN"], "a") as fh:
    fh.write("record " + head + "\\n")
sys.exit(0 if passed else 1)
'''
FILES = {
    "tools/record.py": RECORD,
    "kit/passes.jsonl": "",
    "src/s.txt": "s\n",
    "docs/guide.md": "# guide\n",
    "tests/test_s.py": "def test_s():\n    assert True\n",
    ".gitignore": ".seldon/\nlogs/\n__pycache__/\nseldon_events.jsonl\n",
}


def decl(at: str | None = None, **over) -> dict:
    d = {"command": f"{sys.executable} tools/record.py", "ledger": LEDGER, "commit_field": "payload.commit",
         "pass_field": "payload.passed", "timeout_s": 120, **over}
    if at is not None:
        d["at"] = at
    return GRec.parse(d)


def slices_block(tmp_path: Path) -> dict:
    ran = tmp_path / "ran.log"
    return {"slices": [{"name": "docs", "paths": ["docs/**"], "tests": "none"},
                       {"name": "src", "paths": ["src/**"], "tests": ["tests/test_s.py"]}],
            "test_command": f"echo tests {{tests}} >> {ran}"}


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    monkeypatch.setenv("SEL266_RAN", str(tmp_path / "ran.log"))
    monkeypatch.delenv("SEL266_FAIL", raising=False)


def ran(tmp_path: Path) -> list:
    p = tmp_path / "ran.log"
    return p.read_text().splitlines() if p.exists() else []


def make_repo(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    for rel, text in FILES.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text, encoding="utf-8")
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    return r


def cfg(repo: Path, tmp_path: Path, at: str = "scheduled") -> dict:
    gr = decl(at)
    return {"branch": "main", "gate_command": None, "log_dir": "logs/dispatch", "gate_timeout_s": 120,
            "worktree_links": [], "lease_file": None, "notify_timeout_s": 30, "shared_paths": [],
            "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {tmp_path / 'notes.txt'}",
            GRec.CONFIG_KEY: gr,
            "gate": GP.load_gate_config(slices_block(tmp_path), None,
                                        record_full=RR.full_tier(None, gr) == RR.FULL_BY_RECORD)}


def branch(repo: Path, files: dict, name: str = "task") -> None:
    git(repo, "checkout", "-q", "-b", name)
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "the task's change")


# ===================================================================================== the declaration and the rule

def test_at_defaults_to_merge_and_takes_scheduled():
    assert decl()["at"] == RR.AT_MERGE
    assert decl(RR.AT_SCHEDULED)["at"] == RR.AT_SCHEDULED
    with pytest.raises(GRec.GateRecordError, match=r"at must be one of \['merge', 'scheduled'\]"):
        decl("nightly")


def test_with_at_merge_nothing_changes():
    d = decl()
    assert RR.records_at_merge(d)
    # The full tier is what it was: the gate command when one is declared, none otherwise (`ungated`, R26).
    assert RR.full_tier(None, d) is None and RR.full_tier("make test", d) == RR.FULL_BY_COMMAND
    assert RR.gate_step(GP.TIER_FULL, "make test", d) == RR.FULL_BY_COMMAND
    assert RR.gate_step(GP.TIER_SCOPED, "make test", d) == RR.STEP_SCOPED
    # Slices still need a gate command when the record is every merge's gate.
    with pytest.raises(GP.GateConfigError, match="needs dispatch.gate_command"):
        GP.load_gate_config({"slices": [{"name": "a", "paths": ["a/**"], "tests": "none"}],
                             "test_command": "t {tests}"}, None,
                            record_full=RR.full_tier(None, d) == RR.FULL_BY_RECORD)


def test_with_at_scheduled_the_record_is_the_full_tier_and_not_every_merges_gate():
    d = decl(RR.AT_SCHEDULED)
    assert not RR.records_at_merge(d)
    assert RR.full_tier(None, d) == RR.FULL_BY_RECORD
    assert RR.gate_step(GP.TIER_FULL, None, d) == RR.FULL_BY_RECORD
    assert RR.gate_step(GP.TIER_SCOPED, None, d) == RR.STEP_SCOPED
    out = GP.load_gate_config({"slices": [{"name": "a", "paths": ["a/**"], "tests": "none"}],
                               "test_command": "t {tests}"}, None, record_full=True)
    assert [s["name"] for s in out["slices"]] == ["a"]


def test_the_scheduled_reading_is_the_lines_pass_field():
    head = "a" * 40
    assert RR.scheduled_reading("pass", [(head, True)], head) == {"outcome": "pass", "line": (head, True),
                                                                 "reason": None}
    # A line that says fail is red whatever the exit status said.
    assert RR.scheduled_reading("pass", [(head, False)], head)["outcome"] == "fail"
    assert RR.scheduled_reading("fail", [(head, False)], head)["reason"] == RR.RECORDED_FAIL
    # The newest line for main's head decides; a line for another commit is no reading of it.
    assert RR.scheduled_reading("pass", [(head, False), (head, True)], head)["outcome"] == "pass"
    assert RR.scheduled_reading("pass", [("b" * 40, True)], head) == {"outcome": "fail", "line": None,
                                                                     "reason": RR.NO_LINE}
    assert RR.scheduled_reading("unrunnable", [(head, True)], head)["reason"] == RR.GATE_UNRUNNABLE
    assert RR.scheduled_reading("stalled", [], head)["outcome"] == "timeout"


def _config(tmp_path: Path, **dispatch) -> tuple:
    """A scaffold project's own `seldon.yaml`, its `dispatch` block changed by `dispatch` (None removes a key)."""
    p = make_project(tmp_path)
    doc = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    for k, v in dispatch.items():
        if v is None:
            doc["dispatch"].pop(k, None)
        else:
            doc["dispatch"][k] = v
    return p, doc


def test_the_dispatch_block_loads_slices_with_a_scheduled_record_and_no_gate_command(tmp_path):
    p, doc = _config(tmp_path, gate_command=None, gate_record={**decl(), "at": "scheduled"},
                     gate=slices_block(tmp_path))
    got = D.load_dispatch_config(p, doc)
    assert got[GRec.CONFIG_KEY]["at"] == RR.AT_SCHEDULED and GP.declared(got["gate"])
    assert got["gate_command"] is None


def test_a_gate_command_beside_a_scheduled_record_is_refused_as_two_full_tiers(tmp_path):
    p, doc = _config(tmp_path, gate_command="make test", gate_record={**decl(), "at": "scheduled"})
    with pytest.raises(D.DispatchConfigError, match="two full tiers"):
        D.load_dispatch_config(p, doc)


# ===================================================================================== the merge round's gate

def test_a_scoped_plan_runs_the_selected_tests_and_no_record_command(tmp_path):
    repo = make_repo(tmp_path)
    c = cfg(repo, tmp_path)
    branch(repo, {"src/s.txt": "s2\n"})
    out = W._gate(repo, c, repo, "task", call_site="merge_gate", base="main", task_id="t1", branch="task")
    assert out["ok"] and out["tier"] == GP.TIER_SCOPED, out
    assert ran(tmp_path) == ["tests tests/test_s.py"]
    assert "record" not in out
    (run,) = [e["payload"] for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]
    assert run["tier"] == "scoped" and run["tests"] == ["tests/test_s.py"]
    assert git(repo, "show", f"HEAD:{LEDGER}") == ""


def test_a_full_plan_runs_the_record_command_and_commits_its_line_on_the_branch(tmp_path):
    repo = make_repo(tmp_path)
    c = cfg(repo, tmp_path)
    branch(repo, {"newtop/x.txt": "asked for in full\n"})
    judged = git(repo, "rev-parse", "HEAD")
    out = W._gate(repo, c, repo, "task", call_site="merge_gate", base="main", task_id="t1", branch="task",
                  full=True)
    assert out["tier"] == GP.TIER_FULL and out["ok"], out
    assert ran(tmp_path) == [f"record {judged}"]
    got = out["record"]
    assert got["ok"] and got["record"]["ran"] and got["tip"] == git(repo, "rev-parse", "HEAD") != judged
    assert git(repo, "show", "--name-only", "--format=", "HEAD").splitlines() == [LEDGER]
    line = json.loads(git(repo, "show", f"HEAD:{LEDGER}").splitlines()[-1])
    assert line["payload"] == {"commit": judged, "passed": True}
    # The run is one `gate_run` (R33), full, and a full pass is merge evidence R39 and R41 read as one.
    (run,) = [e for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]
    assert run["payload"]["tier"] == "full" and run["payload"]["outcome"] == "pass"
    assert run["payload"]["steps"][0]["kind"] == RR.FULL_BY_RECORD
    assert GP.full_pass_evidence({"source": "merge_gate", "gate": out})


def test_a_full_plan_whose_record_fails_is_refused_with_the_records_reason(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    c = cfg(repo, tmp_path)
    branch(repo, {"newtop/x.txt": "x\n"})
    monkeypatch.setenv("SEL266_FAIL", "1")
    out = W._gate(repo, c, repo, "task", call_site="merge_gate", base="main", task_id="t1", branch="task",
                  full=True)
    assert not out["ok"] and out["record_block"]["reason"] == RR.PASS_UNRECORDED, out
    (run,) = [e["payload"] for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]
    assert run["tier"] == "full" and run["outcome"] == "fail"


def test_a_full_plan_under_the_filing_lock_defers_the_record_to_the_pass(tmp_path):
    repo = make_repo(tmp_path)
    c = cfg(repo, tmp_path)
    branch(repo, {"newtop/x.txt": "x\n"})
    out = W._gate(repo, c, repo, "task", call_site="merge_gate", base="main", task_id="t1", branch="task",
                  run_record=False, full=True)
    assert not out["ok"] and out["record_block"]["detail"]["deferred"] == RR.FILING_LOCK
    assert ran(tmp_path) == []
    assert [e["payload"]["task_id"] for e in read_events(repo) if e["event_type"] == GRec.EVENT_PENDING] == ["t1"]


def test_under_at_scheduled_a_locked_caller_hands_the_worktree_to_the_round(tmp_path):
    # AD-034-R18's pending record is for a record every merge needs; under `scheduled` the round's plan decides.
    repo = make_repo(tmp_path)
    c = cfg(repo, tmp_path)
    branch(repo, {"src/s.txt": "s2\n"})
    assert W.record_ready_under_lock(repo, c, repo, "t1", None, by="test")
    assert [e for e in read_events(repo) if e["event_type"] == GRec.EVENT_PENDING] == []


# ===================================================================================== the scheduled run on main

def test_the_scheduled_run_runs_the_record_and_commits_its_line_on_main_as_its_own_commit(tmp_path):
    repo = make_repo(tmp_path)
    main_sha = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, cfg(repo, tmp_path), "due: test")
    assert out["ok"] and out["outcome"] == "pass", out
    assert ran(tmp_path) == [f"record {main_sha}"]
    head = git(repo, "rev-parse", "main")
    assert git(repo, "rev-parse", "main^") == main_sha and out["gate_record"]["ledger_commit"] == head
    assert git(repo, "show", "--name-only", "--format=", "main").splitlines() == [LEDGER]
    line = json.loads(git(repo, "show", f"main:{LEDGER}").splitlines()[-1])
    assert line["payload"] == {"commit": main_sha, "passed": True}
    (run,) = [e["payload"] for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]
    assert run["call_site"] == "scheduled" and run["tier"] == "full" and run["outcome"] == "pass"
    assert run["gate_record"]["line"] == [main_sha, True]
    assert git(repo, "status", "--porcelain") == ""
    assert not (repo / ".seldon" / "gate_main").exists()


def test_a_red_line_on_main_opens_the_closure_and_a_green_one_lifts_it(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setenv("SEL266_FAIL", "1")
    red = GATE.run_scheduled(repo, cfg(repo, tmp_path), "due: red")
    assert not red["ok"] and red["outcome"] == "fail" and red["opened"], red
    assert red["gate_record"]["committed"], "a fail line is a reading and is committed on main too"
    assert GP.main_red(read_events(repo))["event_id"] == red["gate_run"]
    monkeypatch.delenv("SEL266_FAIL")
    green = GATE.run_scheduled(repo, cfg(repo, tmp_path), "due: green")
    assert green["ok"] and green["closed"], green
    assert GP.main_red(read_events(repo)) is None
    assert (tmp_path / "notes.txt").read_text().split() == ["main_red", "main_green"]


def test_the_scheduled_run_is_due_for_a_scheduled_record_project_and_not_for_one_at_merge(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    # The pass's streak file, kept beside the lease, which this fixture's config names none of.
    monkeypatch.setenv(D.STUCK_STATE_ENV, str(tmp_path / "stuck.json"))
    # The loader refuses slices beside an `at: merge` record with no gate command; built by hand, it has no full tier.
    assert GATE.maybe_run(repo, {**cfg(repo, tmp_path), GRec.CONFIG_KEY: decl(RR.AT_MERGE)}, idle=True) is None
    out = GATE.maybe_run(repo, cfg(repo, tmp_path), idle=True)
    assert out is not None and out["ok"], out


def test_a_ledger_main_moved_during_the_run_is_not_overwritten(tmp_path, monkeypatch):
    # SEL-294 (AD-034 ADDENDUM 53, Amendment 53.1): where "main's ledger has grown meanwhile, they are appended after what
    # is there; if it changed in any other way" nothing is committed. So the ledger here holds a line that main replaces.
    repo = make_repo(tmp_path)
    (repo / LEDGER).write_text('{"payload": {"commit": "old", "passed": true}}\n', encoding="utf-8")
    git(repo, "commit", "-qam", "an old line")
    real = GRec.run

    def run_and_move_main(wt, d, **kw):
        row = real(wt, d, **kw)
        (repo / LEDGER).write_text('{"payload": {"commit": "x", "passed": true}}\n', encoding="utf-8")
        git(repo, "commit", "-qam", "main's ledger moved")
        return row
    monkeypatch.setattr(GRec, "run", run_and_move_main)
    out = GATE.run_scheduled(repo, cfg(repo, tmp_path), "due: test")
    assert out["outcome"] == "pass" and not out["gate_record"]["committed"]
    assert "ledger_moved" in out["gate_record"]["reason"]
    assert git(repo, "show", f"main:{LEDGER}") == '{"payload": {"commit": "x", "passed": true}}'
