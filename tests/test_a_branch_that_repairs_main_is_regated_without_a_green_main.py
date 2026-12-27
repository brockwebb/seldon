"""SEL-339 (AD-034 ADDENDUM 63, Amendment 63.1 of AD-034-R42): a kept branch that repairs main's red is re-gated without
waiting for main to be green, and a re-gate that can never come is recorded.

Seldon filing 573449b0: on 2026-12-24 main was red on one test file, SEL-292's own gate ran that file green and was
blocked by another file's flake, and R42 waited for a green main that could not come before SEL-292 landed.

The first half reads planted records (no Neo4j); the second drives the dispatcher on a scaffold project whose gate is a
real pytest call, so the proof that the gate ran the file is the recorder's own.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core.events import make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

NOW = datetime(2026, 12, 24, 17, 37, tzinfo=timezone.utc)
BROKEN, OTHER, FLAKY = "tests/test_broken.py", "tests/test_other.py", "tests/test_flaky.py"
#: The planted history, oldest first: main was found red at R, moved to BASE (the block's base), then to MAIN.
R, BASE, LANDED, MAIN = "a" * 40, "b" * 40, "c" * 40, "d" * 40
HISTORY = [R, BASE, LANDED, MAIN]


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def _ev(kind: str, payload: dict, at: datetime, eid: str) -> dict:
    return {"event_type": kind, "timestamp": _iso(at), "event_id": eid, "payload": payload}


def _anc(a: str, b: str) -> bool:
    return a in HISTORY and b in HISTORY and HISTORY.index(a) <= HISTORY.index(b)


def _base_red(files=(BROKEN,), *, commit=R, at=NOW - timedelta(hours=2), eid="r1") -> dict:
    """The base run of another block's `red_alone` pair: the file failed alone on main."""
    return _ev(GP.EVENT_GATE_RUN, {"task_id": "review", "call_site": GP.CALL_SITE_RED_ALONE, "tier": "scoped",
                                   "outcome": "fail", "failed_files": list(files), "tests": list(files),
                                   "commit": commit, "base": commit}, at, eid)


def _scheduled_red(files=(BROKEN,), *, commit=R, at=NOW - timedelta(hours=2), eid="s1") -> dict:
    return _ev(GP.EVENT_GATE_RUN, {"task_id": None, "call_site": "scheduled", "tier": "full", "outcome": "fail",
                                   "failed_files": list(files), "commit": commit}, at, eid)


def _blocked(*, cls=GP.RED_FLAKE, failed=(FLAKY,), task="me", at=NOW, base=BASE) -> list:
    """The branch's red gate, which began an hour before the block, and the block."""
    return [_ev(GP.EVENT_GATE_RUN, {"task_id": task, "call_site": "merge_gate", "tier": "scoped", "outcome": "fail",
                                    "failed_files": list(failed), "commit": "t" * 40, "base": base, "fork": base,
                                    "started_at": _iso(at - timedelta(hours=1))}, at, f"g-{task}"),
            _ev("dispatch_finished", {"task_id": task, "outcome": "merge_blocked", "ok": False,
                                      "merge": {"reason": "regate_red", "base": base, "red_class": {"class": cls},
                                                "gate": {"ok": False, "gate_run": f"g-{task}"}}}, at, f"f-{task}")]


def _passed(files=(BROKEN,)):
    """What the per-test record of each gate says passed: `files`, whichever gate is asked."""
    return lambda run: set(files)


def _due(events, *, task="me", passed=None, main=MAIN):
    return GP.r42_due(events, task, is_ancestor=_anc, main=main, passed=passed or _passed())


# ============================================================================================ the repair does not wait

def test_sel292s_shape_a_flake_blocked_branch_whose_gate_ran_mains_red_file_green_is_due_with_no_green_main():
    got = _due([_base_red(), *_blocked()])
    assert got["due"] and got["green"] is None, got
    assert got["repairs"] == {BROKEN: "r1"}
    assert BROKEN in got["why"] and "AD-034-R42" in got["why"]


def test_the_scheduled_red_that_holds_the_closure_is_a_red_main_too():
    got = _due([_scheduled_red(), *_blocked(cls=GP.RED_UNSHARED)])
    assert got["due"] and got["repairs"] == {BROKEN: "s1"}, got


def test_a_branch_whose_gate_did_not_run_the_file_still_waits():
    for ran in ((), (OTHER,)):
        got = _due([_base_red(), *_blocked()], passed=_passed(ran))
        assert not got["due"] and got["waiting"], (ran, got)


def test_a_branch_that_repairs_one_of_mains_two_red_files_still_waits():
    """The closure makes its next gate run both, so the one re-gate would be spent on a red already on record."""
    got = _due([_scheduled_red((BROKEN, OTHER)), *_blocked()])
    assert not got["due"] and got["waiting"], got


def test_a_red_run_that_named_no_file_shows_no_repair():
    assert not _due([_scheduled_red(()), *_blocked()])["due"]


def test_a_block_classed_mains_on_a_file_still_red_there_waits_and_the_branchs_own_red_is_never_due():
    own = _base_red((OTHER,), commit=BASE, at=NOW - timedelta(minutes=1), eid="r2")
    got = _due([_base_red(), own, *_blocked(cls=GP.RED_MAIN, failed=(OTHER,))])
    assert not got["due"] and got["waiting"], got
    got = _due([_base_red(), *_blocked(cls=GP.RED_BRANCH)])
    assert not got["due"] and got["block"] is None, got


def test_a_red_the_branch_does_not_hold_or_found_after_its_gate_began_shows_no_repair():
    newer = _base_red(commit=LANDED)
    assert not _due([newer, *_blocked()])["due"], "the branch was gated on a base older than the red commit"
    late = _base_red(at=NOW - timedelta(minutes=30))
    assert not _due([late, *_blocked()])["due"], "what turned main red may have come after the branch's file ran"


def test_a_second_red_is_still_a_park():
    done = _ev(GP.EVENT_MAIN_RED_REGATED, {"task_id": "me", "answers": "f-me"}, NOW + timedelta(minutes=5), "x1")
    got = _due([_base_red(), *_blocked(), done, *_blocked(at=NOW + timedelta(hours=2))])
    assert not got["due"] and not got.get("waiting") and "once" in got["why"], got


def _landing(at=NOW + timedelta(hours=1), task="first") -> list:
    """`task`'s branch lands on a bounded gate that began after main's red."""
    return [_ev(GP.EVENT_GATE_RUN, {"task_id": task, "call_site": "merge_gate", "tier": "scoped", "outcome": "pass",
                                    "failed_files": [], "commit": LANDED, "started_at": _iso(at)}, at, "g-land"),
            _ev("dispatch_finished", {"task_id": task, "outcome": "merged", "ok": True,
                                      "merge": {"commit": LANDED, "gate_evidence": {
                                          "source": "merge_gate", "gate": {"ok": True, "tier": "scoped",
                                                                           "gate_run": "g-land"}}}}, at, "f-land")]


def test_a_second_repair_waits_once_the_first_one_landed():
    both = [_base_red(), *_blocked(task="first"), *_blocked()]
    assert _due(both, task="first")["due"] and _due(both)["due"], "either may be first"
    got = _due([*both, *_landing()])
    assert not got["due"] and got["waiting"], got


def test_a_landing_whose_gate_did_not_run_the_file_answers_nothing():
    ran = lambda run: set() if run["event_id"] == "g-land" else {BROKEN}          # noqa: E731
    assert _due([_base_red(), *_blocked(), *_landing()], passed=ran)["due"]


def test_a_later_full_pass_on_main_answers_the_red():
    green = _ev(GP.EVENT_GATE_RUN, {"call_site": "scheduled", "tier": "full", "outcome": "pass", "failed_files": [],
                                    "commit": BASE}, NOW - timedelta(minutes=90), "s2")
    got = _due([_base_red(), green, *_blocked()])
    assert not got["due"] and got["waiting"], "main was green again before the block: the branch repairs nothing"


def test_a_block_whose_base_is_no_longer_on_main_is_refused_since_no_green_can_ever_hold_it():
    got = _due([*_blocked(base="e" * 40)])
    assert not got["due"] and not got.get("waiting") and got["refused"] == GP.REFUSED_BASE_NOT_ON_MAIN, got


# ============================================================================= what shows that a gate ran a file: its rows

def _gate_with_rows(tmp_path, rows, *, status="recorded", exitstatus=1, outcome="fail", sha=None) -> dict:
    text = "".join(json.dumps({"nodeid": n, "outcome": o, "duration": 0.1}) + "\n" for n, o in rows)
    (tmp_path / "x.order.jsonl").write_text(text, encoding="utf-8")
    sha = sha or hashlib.sha256(text.encode()).hexdigest()
    return {"event_id": "g", "payload": {"outcome": outcome, "per_test": {"status": status, "processes": [
        {"exitstatus": exitstatus, "order": {"path": "x.order.jsonl", "sha256": sha, "rows": len(rows)}}]}}}


ROWS = [(f"{BROKEN}::test_a", "passed"), (f"{BROKEN}::test_b", "skipped"), (f"{FLAKY}::test_c", "passed"),
        (f"{FLAKY}::test_d", "failed"), (f"{OTHER}::test_e", "skipped")]


def test_a_file_passed_when_its_rows_say_so_not_because_it_was_not_named_as_failed(tmp_path):
    assert GP.files_passed(_gate_with_rows(tmp_path, ROWS), tmp_path) == {BROKEN}


@pytest.mark.parametrize("bad", [{"status": "partial"}, {"exitstatus": 2}, {"exitstatus": None},
                                 {"outcome": "timeout"}, {"sha": "0" * 64}])
def test_a_gate_whose_per_test_record_is_not_whole_shows_nothing(tmp_path, bad):
    assert GP.files_passed(_gate_with_rows(tmp_path, ROWS, **bad), tmp_path) == set()


def test_a_gate_whose_rows_are_gone_shows_nothing(tmp_path):
    run = _gate_with_rows(tmp_path, ROWS)
    (tmp_path / "x.order.jsonl").unlink()
    assert GP.files_passed(run, tmp_path) == set()
    assert GP.files_passed({"payload": {"outcome": "pass"}}, tmp_path) == set()


# ===================================================================== main's next whole run after a repair has landed

GCFG = {"full_every_s": 86400, "full_overdue_s": 172800, "owed_every_s": 43200}


def test_a_landed_repair_makes_mains_next_whole_run_due_at_once_and_one_run_answers_it(monkeypatch):
    monkeypatch.setattr(GP, "declared", lambda g: True)
    green = _ev(GP.EVENT_GATE_RUN, {"call_site": "scheduled", "tier": "full", "outcome": "pass", "commit": R},
                NOW - timedelta(hours=3), "s0")
    gate, landed = _landing()
    now = NOW + timedelta(hours=1, minutes=1)
    assert GP.scheduled_due([green, gate, landed], GCFG, idle=False, now=now) is None
    landed["payload"][GP.R42_FINISH_KEY] = {"answers": "f", "green": None, "repairs": {BROKEN: "r1"}}
    why = GP.scheduled_due([green, gate, landed], GCFG, idle=False, now=now)
    assert why and why.startswith("main_repaired"), why
    after = _ev(GP.EVENT_GATE_RUN, {"call_site": "scheduled", "tier": "full", "outcome": "pass", "commit": LANDED,
                                    GP.LANDED_DURING: []}, now, "s3")
    assert GP.scheduled_due([green, gate, landed, after], GCFG, idle=False, now=now) is None


# ========================================================================================= the dispatcher, end to end

#: One pytest call on one directory: the gate is planned and seldon's recorder writes each test's row.
GATE = "python -m pytest -q -p no:cacheprovider tests"
FILES = {
    "state.txt": "bad\n",
    BROKEN: "from pathlib import Path\n\n\ndef test_state():\n"
            "    assert (Path(__file__).parents[1] / 'state.txt').read_text().split()[-1] == 'ok'\n",
    # A flake a test can switch: red while the primary's .git holds the flag.
    FLAKY: "import os\nfrom pathlib import Path\n\n\ndef test_flaky():\n"
           "    assert not (Path(os.environ['SELDON_PRIMARY_CHECKOUT']) / '.git' / 'flaky_is_red').exists()\n",
}


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _project(tmp_path) -> Path:
    p = make_project(tmp_path, dispatch_extra={"gate_command": GATE})
    for rel, text in FILES.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    with (p / ".gitignore").open("a", encoding="utf-8") as fh:
        fh.write("__pycache__/\n")          # the gate is a real pytest, and what it caches is not the branch's work
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "main is red on test_broken.py")
    head = git(p, "rev-parse", "HEAD").stdout.strip()
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {
        "task_id": None, "call_site": "scheduled", "tier": "full", "outcome": "fail", "failed_files": [BROKEN],
        "commit": head, "seconds": 1.0})
    with (p / "seldon_events.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev) + "\n")
    git(p, "add", "seldon_events.jsonl")
    git(p, "commit", "-q", "-m", "main's scheduled run is red")
    return p


def _flake(p: Path, on: bool) -> None:
    flag = p / ".git" / "flaky_is_red"
    flag.touch() if on else flag.unlink()


def _finished(p, stem):
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == f"cc_tasks/{stem}.md"]


def _regated(p):
    return [e["payload"] for e in read_events(p) if e["event_type"] == GP.EVENT_MAIN_RED_REGATED]


def _once(p):
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return res.output


def _block(p, driver, dc, stem: str, write: dict) -> dict:
    """Launch `stem` and see it blocked, on a pass that re-gates nothing. The stub appends what it writes."""
    add_task(p, stem)
    register(p, driver, dc, stem, "2026-12-24T00:00:01Z")
    write_stub(p, {stem: {"write": write, "worktree_name": stem}})
    with pytest.MonkeyPatch.context() as m:
        m.setattr(W, "regate_main_red", lambda *a, **k: [])
        _once(p)
    fin = _finished(p, stem)[-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    return fin


@pytest.mark.usefixtures("neo4j_available")
def test_of_two_kept_repairs_the_first_lands_under_a_red_main_and_the_second_spends_no_gate_in_that_pass(
        tmp_path, neo4j_driver, dc):
    p = _project(tmp_path)
    _flake(p, True)
    for stem, write in (("a", {"state.txt": "ok\n"}), ("b", {"state.txt": "ok\n", "docs/b.md": "b\n"})):
        fin = _block(p, neo4j_driver, dc, stem, write)
        assert fin["merge"]["gate"]["failed_files"] == [FLAKY], fin["merge"]
    _flake(p, False)
    _once(p)
    first = _regated(p)[0]
    assert first["green"] is None and list(first["repairs"]) == [BROKEN], first
    fin = _finished(p, "a")[-1]
    assert fin["outcome"] == "merged", fin.get("merge")
    assert fin["merge"]["gate_evidence"]["source"] == "merge_gate", "it lands on a gate this round ran"
    of_b = [r for r in _regated(p) if r["task_id"] != first["task_id"]]
    assert not [r for r in of_b if r.get("repairs")], "b is not re-gated as a repair of what a has landed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_that_repairs_nothing_waits_and_once_its_worktree_is_gone_that_is_recorded_once(tmp_path,
                                                                                                neo4j_driver, dc):
    p = _project(tmp_path)
    _flake(p, True)
    fin = _block(p, neo4j_driver, dc, "a", {"docs/a.md": "a\n"})
    _flake(p, False)
    _once(p)
    assert _regated(p) == [], "main is red and this branch does not repair it"
    git(p, "worktree", "remove", "--force", fin["worktree"])
    _once(p)
    (rec,) = _regated(p)
    assert rec["refused"] == GP.REFUSED_WORKTREE_GONE and rec["task_id"] == fin["task_id"], rec
    assert fin["worktree"] in rec["why"] and "person" in rec["why"], rec
    assert _finished(p, "a")[-1]["outcome"] == "merge_blocked", "nothing was merged or launched"
    _once(p)
    assert len(_regated(p)) == 1
