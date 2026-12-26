"""SEL-319 (filing 247702c1; AD-034-R77, R78): a project whose full gate is its scheduled pass record can run two lanes.

`dispatch.gate_record.at: scheduled` is a full tier with no `gate_command` (SEL-266), so the loader accepts two lanes
for it. The loader's cases are read in process. The merge round's are run: two stub sessions side by side in a scratch
project, real passes, real supervisors, real git, no model call. The record command here keeps a hash chain, as
squiddy's kit ledger does: a line chained onto anything but the line before it breaks the ledger.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import gate_record as GRec
from seldon.core import qc
from seldon.core import worktree as WT
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (RENDEZVOUS_CEILING_S, RESEARCH_YAML, add_task, git, make_project, register,
                                     run_cli, task_states, wait_settled, write_stub)

LEDGER = "kit/passes.jsonl"
NONEXCL = "**Exclusive:** no\n**Touches:** {touches}\n"
#: How long a record command waits for the other task's, so that both have a line before either merges.
RECORD_MEETS_S = 60
RECORD = '''import hashlib, json, os, pathlib, subprocess, sys, time
ran = pathlib.Path(sys.argv[1]); peers = int(sys.argv[2])
head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
led = pathlib.Path("kit/passes.jsonl")
prev = None
for ln in led.read_text().splitlines():
    if json.loads(ln)["prev"] != prev:
        sys.exit("the chain is broken")
    prev = hashlib.sha256(ln.encode()).hexdigest()
with open(ran, "a") as fh:
    fh.write(f"record {branch} {head}\\n")
end = time.monotonic() + %d
while len({x.split()[1] for x in ran.read_text().splitlines() if x.startswith("record ")}) < peers \\
        and time.monotonic() < end:
    time.sleep(0.05)
with open(led, "a") as fh:
    fh.write(json.dumps({"commit": head, "passed": True, "prev": prev}) + "\\n")
''' % RECORD_MEETS_S


def record_block(tmp_path: Path, peers: int = 1, **over) -> dict:
    return {"command": f"{sys.executable} tools/record.py {tmp_path / 'ran.log'} {peers}", "ledger": LEDGER,
            "commit_field": "commit", "pass_field": "passed", "timeout_s": 120, "at": "scheduled", **over}


def _config(tmp_path: Path, n: int = 2, **dispatch) -> tuple:
    """A scaffold project's `seldon.yaml` with no gate command, its `dispatch` block changed by `dispatch`."""
    p = make_project(tmp_path)
    doc = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    doc["dispatch"].pop("gate_command")
    doc["dispatch"].update({"max_parallel": n, **dispatch})
    return p, doc


# ============================================================================================================ the loader

def test_two_lanes_load_where_the_scheduled_record_is_the_full_tier(tmp_path):
    p, doc = _config(tmp_path, gate_record=record_block(tmp_path))
    got = D.load_dispatch_config(p, doc)
    assert got["max_parallel"] == 2 and got["gate_command"] is None


@pytest.mark.parametrize("record", [None, "none", "merge"])
def test_two_lanes_are_refused_with_no_full_tier(tmp_path, record):
    # `at: merge` records every tip and runs no full plan, so it is no full tier (`gate_record_rule.full_tier`).
    gr = record_block(tmp_path, at="merge") if record == "merge" else record
    p, doc = _config(tmp_path, gate_record=gr)
    with pytest.raises(D.DispatchConfigError, match="max_parallel > 1 needs a full tier"):
        D.load_dispatch_config(p, doc)


def test_two_lanes_are_refused_with_two_full_tiers(tmp_path):
    p, doc = _config(tmp_path, gate_record=record_block(tmp_path), gate_command="make test")
    with pytest.raises(D.DispatchConfigError, match="two full tiers"):
        D.load_dispatch_config(p, doc)


def test_a_malformed_record_is_refused_with_its_own_error_and_not_the_lanes(tmp_path):
    p, doc = _config(tmp_path, gate_record=record_block(tmp_path, at="nightly"))
    with pytest.raises(D.DispatchConfigError, match="at must be one of"):
        D.load_dispatch_config(p, doc)


# ======================================================================================================= the status line

@pytest.fixture
def _live(monkeypatch):
    from seldon.core import stations
    monkeypatch.setattr(stations, "stations_live", lambda: {"worktree": True, "all": True})


@pytest.mark.parametrize("opted", [False, True])
def test_status_names_the_loaders_refusal_of_two_lanes(tmp_path, monkeypatch, _live, opted):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [])
    monkeypatch.setattr(qc, "parallel_opted_in", lambda *_a: opted)
    p, doc = _config(tmp_path, n=1)
    hold = S.parallel_hold(p, doc)
    assert "needs a full tier" in hold["two_lanes_refused"] and hold["two_lanes_refused"] in hold["line"]
    assert "held only by" not in hold["line"] and "takes effect" not in hold["line"]
    assert doc["dispatch"]["max_parallel"] == 1, "the question changes nothing in the config it was asked about"


def test_status_says_nothing_more_where_two_lanes_would_load(tmp_path, monkeypatch, _live):
    monkeypatch.setattr(qc, "parallel_records", lambda *_a: [])
    p, doc = _config(tmp_path, n=1, gate_record=record_block(tmp_path))
    hold = S.parallel_hold(p, doc)
    assert hold["two_lanes_refused"] is None and "held only by the absence of an accepted record" in hold["line"]


# ================================================================================================ two lanes, for real

@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture
def two_lanes(tmp_path, monkeypatch, neo4j_available, neo4j_driver, clean_test_db, dc):
    """`run(stub, peers)`: tasks a and b launched by one pass and finished side by side; returns the project."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(qc, "parallel_opted_in", lambda project_dir, config: True)

    def run(stub: dict, peers: int = 1, union: bool = False, header: str = "") -> Path:
        gate = {"slices": [{"name": "src", "paths": ["src/**"], "tests": ["tests/test_s.py"]},
                           {"name": "tasks", "paths": ["cc_tasks/**", LEDGER], "tests": "none"}],
                "test_command": f"echo tests {{tests}} >> {tmp_path / 'ran.log'}"}
        p = make_project(tmp_path, dispatch_extra={
            "max_parallel": 2, "gate_command": None, "gate_timeout_s": 120, "gate": gate,
            "gate_record": record_block(tmp_path, peers)})
        for rel, text in {"tools/record.py": RECORD, LEDGER: "", "tests/test_s.py": "def test_s():\n    pass\n",
                          "src/s.txt": "one\ntwo\nthree\nfour\nfive\nsix\n"}.items():
            (p / rel).parent.mkdir(parents=True, exist_ok=True)
            (p / rel).write_text(text, encoding="utf-8")
        if union:
            with open(p / ".gitattributes", "a") as fh:
                fh.write(f"{LEDGER} merge=union\n")
        git(p, "add", "-A")
        git(p, "commit", "-q", "-m", "files")
        marks = str(tmp_path / "marks.txt")
        for me, peer in (("a", "b"), ("b", "a")):
            add_task(p, me, NONEXCL.format(touches=f"out/{me}/") + header)
            stub[me] = {"mark": marks, "rendezvous": {"peers": [peer], "ceiling_s": RENDEZVOUS_CEILING_S},
                        **stub[me]}
        write_stub(p, stub)
        register(p, neo4j_driver, dc, "a", "2026-10-07T00:00:01Z")
        register(p, neo4j_driver, dc, "b", "2026-10-07T00:00:02Z")
        res = run_cli(p, dispatch_group, ["once"])
        assert res.exit_code == 0 and res.output.count("launching") == 2, res.output
        wait_settled(p, neo4j_driver, ["a", "b"])
        run.states = task_states(neo4j_driver)
        run.finished = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED]
        run.gates = [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_GATE_RUN]
        run.ran = (tmp_path / "ran.log").read_text().splitlines() if (tmp_path / "ran.log").exists() else []
        return p
    return run


def _facts(run) -> str:
    return json.dumps({"states": run.states, "ran": run.ran, "finished": [
        {k: f.get(k) for k in ("source_file", "outcome", "merge")} for f in run.finished]}, indent=1, default=str)


def _ledger(p: Path) -> list:
    """Main's ledger, its chain verified."""
    prev, out = None, []
    for ln in git(p, "show", f"main:{LEDGER}").stdout.splitlines():
        line = json.loads(ln)
        assert line["prev"] == prev, "main's ledger holds a line chained onto something else"
        prev = hashlib.sha256(ln.encode()).hexdigest()
        out.append(line)
    return out


BOTH = {"a": "completed", "b": "completed"}


def test_two_tasks_that_share_no_file_both_merge_on_a_scoped_gate(two_lanes):
    two_lanes({"a": {"write": {"src/a.txt": "a\n"}}, "b": {"write": {"src/b.txt": "b\n"}}})
    assert two_lanes.states == BOTH, _facts(two_lanes)
    assert two_lanes.ran == ["tests tests/test_s.py"] * 2, "each tip was gated once and the record never ran"
    assert {(g["call_site"], g["tier"]) for g in two_lanes.gates} == {("merge_gate", GP.TIER_SCOPED)}


def test_a_tip_rebased_over_a_file_both_changed_is_gated_again(two_lanes):
    p = two_lanes({"a": {"replace": {"src/s.txt": ["one\n", "ONE\n"]}},
                   "b": {"replace": {"src/s.txt": ["six\n", "SIX\n"]}, "sleep": 3}})
    assert two_lanes.states == BOTH, _facts(two_lanes)
    assert [f["merge"]["regated"] for f in two_lanes.finished].count(True) == 1, _facts(two_lanes)
    assert [g["call_site"] for g in two_lanes.gates].count("regate") == 1
    assert git(p, "show", "main:src/s.txt").stdout == "ONE\ntwo\nthree\nfour\nfive\nSIX\n"


FULL = "**Gate:** full\n"


def test_two_full_gates_side_by_side_leave_both_merged_and_one_unbroken_ledger(two_lanes):
    """Both gates are full, and both lines are made before either task merges: the second is chained onto a line that is
    no longer main's last."""
    p = two_lanes({"a": {"write": {"src/a.txt": "a\n"}}, "b": {"write": {"src/b.txt": "b\n"}}}, peers=2, header=FULL)
    assert two_lanes.states == BOTH, _facts(two_lanes)
    lines = _ledger(p)
    assert len(lines) == 2 and all(x["passed"] for x in lines), _facts(two_lanes)
    assert len([x for x in two_lanes.ran if x.startswith("record ")]) == 3, "the later tip was recorded again"
    (gone,) = [e["payload"] for e in read_events(p) if e["event_type"] == GRec.EVENT_LINES_SUPERSEDED]
    assert gone["ledger"] == LEDGER and len(gone["lines"]) == 1 and json.loads(gone["lines"][0])["passed"], gone
    assert gone["lines"][0] not in git(p, "show", f"main:{LEDGER}").stdout, "kept whole in the event, not on main"


def _own(commit: str) -> str:
    return json.dumps({"commit": commit, "passed": True, "prev": None}) + "\n"


def test_two_sessions_that_each_committed_a_line_both_merge(two_lanes):
    """As squiddy's sessions do (its DN-062 R-267): the pass is run in the session and its line committed there."""
    p = two_lanes({"a": {"write": {"src/a.txt": "a\n", LEDGER: _own("a's own commit")}},
                   "b": {"write": {"src/b.txt": "b\n", LEDGER: _own("b's own commit")}, "sleep": 3}})
    assert two_lanes.states == BOTH, _facts(two_lanes)
    lines = _ledger(p)
    assert len(lines) == 2 and lines[0]["commit"].endswith("own commit"), _facts(two_lanes)


def test_a_union_ledger_keeps_both_lines_as_they_were_written(two_lanes):
    """A project whose ledger keeps no chain declares it `merge=union`: git keeps both lines and nothing is recorded again."""
    p = two_lanes({"a": {"write": {"src/a.txt": "a\n", LEDGER: '{"event_id": "a", "commit": "a", "passed": true}\n'}},
                   "b": {"write": {"src/b.txt": "b\n", LEDGER: '{"event_id": "b", "commit": "b", "passed": true}\n'}}},
                  union=True)
    assert two_lanes.states == BOTH, _facts(two_lanes)
    held = {json.loads(x)["event_id"] for x in git(p, "show", f"main:{LEDGER}").stdout.splitlines()}
    assert held == {"a", "b"} and not [x for x in two_lanes.ran if x.startswith("record ")]


# ==================================================================================== which ledger conflicts are taken

def _forked(tmp_path: Path, branch: dict, main: dict) -> tuple:
    """A repository whose `task` branch and main each changed the files given; checked out on `task`: `(repo, fork)`."""
    r = tmp_path / "r"
    (r / "kit").mkdir(parents=True)
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    (r / LEDGER).write_text("old\n")
    (r / "s.txt").write_text("s\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "init")
    fork = git(r, "rev-parse", "HEAD").stdout.strip()
    git(r, "branch", "task")
    for ref, files in (("main", main), ("task", branch)):
        git(r, "checkout", "-q", ref)
        for rel, text in files.items():
            (r / rel).write_text(text)
            git(r, "commit", "-q", "-am", f"{ref}: {rel}")
    return r, fork


def _cfg(tmp_path: Path, at: str = "scheduled") -> dict:
    return {"gate_command": None, "gate_record": GRec.parse(record_block(tmp_path, at=at))}


def test_a_ledger_both_appended_to_takes_mains_and_every_other_file_of_the_branch(tmp_path):
    r, fork = _forked(tmp_path, {LEDGER: "old\nmine\n", "s.txt": "mine\n"}, {LEDGER: "old\ntheirs\n"})
    rb = WT.rebase(r, "main")
    assert not rb["ok"] and rb["conflicts"] == [LEDGER]
    got = W._superseded_lines(_cfg(tmp_path), r, fork, rb["conflicts"])
    assert got == {"ledger": LEDGER, "tip": WT.rev(r, "HEAD"), "lines": ["mine"]}
    assert WT.rebase(r, "main", keep_onto=(LEDGER,))["ok"]
    assert (r / LEDGER).read_text() == "old\ntheirs\n" and (r / "s.txt").read_text() == "mine\n"


def test_a_conflict_in_any_other_file_still_blocks_and_leaves_the_branch_as_it_was(tmp_path):
    r, fork = _forked(tmp_path, {LEDGER: "old\nmine\n", "s.txt": "mine\n"},
                      {LEDGER: "old\ntheirs\n", "s.txt": "theirs\n"})
    tip = WT.rev(r, "HEAD")
    rb = WT.rebase(r, "main", keep_onto=(LEDGER,))
    assert not rb["ok"] and rb["conflicts"] == ["s.txt"] and WT.rev(r, "HEAD") == tip
    assert W._superseded_lines(_cfg(tmp_path), r, fork, [LEDGER, "s.txt"]) is None


def test_a_branch_that_rewrote_the_ledger_and_a_record_that_is_no_full_tier_still_block(tmp_path):
    r, fork = _forked(tmp_path, {LEDGER: "edited\nmine\n"}, {LEDGER: "old\ntheirs\n"})
    assert W._superseded_lines(_cfg(tmp_path), r, fork, [LEDGER]) is None
    r2, fork2 = _forked(tmp_path / "two", {LEDGER: "old\nmine\n"}, {LEDGER: "old\ntheirs\n"})
    assert W._superseded_lines(_cfg(tmp_path, at="merge"), r2, fork2, [LEDGER]) is None
