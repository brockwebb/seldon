"""SEL-315 (REVIEW-020 F-04 and F-05): two places that still assumed main's run is alone.

`cc_tasks/2026-12-25_SEL-315_a_red_main_stops_the_merge_already_under_way_and_a_dead_runs_cleanup_leaves_a_live_one_alone.md`.

Since SEL-294 (AD-034-R72) main's whole run goes on beside merges and runs by hand. The merge round still read the
closure a red run opens (AD-034-R39) once, before its gate, so a red recorded while the round gated did not stop its
merge; and the cleanup after a dead run ended every process in the scratch checkout, whoever worked there.
"""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core.events import append_event, make_event, read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import (NEO4J_DB, RESEARCH_YAML, SELDON_REPO, add_task, git, make_project, register,
                                     run_cli, write_stub)
from tests.test_mains_whole_run_does_not_hold_the_queue import main_module, small


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


# ============================================================================ F-04: a red recorded while a round gates

#: The project's `test_command`: each run counts itself, records what main's run beside it would record then (the next
#: line of `records`, when there is one), and fails, as pytest names it, for each selected file that says RED.
GATE_COMMAND = '''import json, pathlib, sys
sys.path.insert(0, {seldon!r})
from seldon.core.events import append_event, make_event
home, project = pathlib.Path({home!r}), pathlib.Path({project!r})
with (home / "gates").open("a") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")
n = len((home / "gates").read_text().splitlines())
records = (home / "records").read_text().splitlines()
if n <= len(records):
    append_event(project, make_event("gate_run", "main", "accepted", json.loads(records[n - 1])))
bad = [f for f in sys.argv[1:] if "RED" in pathlib.Path(f).read_text()]
for f in bad:
    print(f"FAILED {{f}} - RED")
sys.exit(bool(bad))
'''
BROKEN, OWN = "tests/test_broken.py", "tests/test_s.py"


def whole(outcome: str, *failed) -> dict:
    """The record main's whole run leaves (`gate_run`, call site `scheduled`)."""
    return {"call_site": "scheduled", "tier": "full", "outcome": outcome, "seconds": 1.0, "failed_files": list(failed),
            "commit": "c" * 40, "tree": "seed", "change_set": "seed"}


def project(tmp_path, *records, own: str = "ok\n"):
    """A sliced project whose main fails `BROKEN`, not known yet. `records[n]` is what main's run records during the
    round's gate number n + 1."""
    (tmp_path / "records").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    script = tmp_path / "gate_command.py"
    script.write_text(GATE_COMMAND.format(seldon=str(SELDON_REPO), home=str(tmp_path), project=str(tmp_path / "proj")),
                      encoding="utf-8")
    p = make_project(tmp_path, dispatch_extra={"gate_command": "true", "gate": {
        "slices": [{"name": "records", "paths": ["cc_tasks/**", "seldon_events.jsonl", "docs/**"], "tests": "none"},
                   {"name": "src", "paths": ["src/**"], "tests": [OWN]}],
        "test_command": f"{sys.executable} {script} {{tests}}"}})
    for rel, text in {OWN: own, BROKEN: "RED\n", "src/s.txt": "s\n", "docs/guide.md": "# guide\n"}.items():
        (p / rel).parent.mkdir(parents=True, exist_ok=True)
        (p / rel).write_text(text, encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "sources and tests")
    return p


def finish(p, driver, dc, **stub) -> dict:
    """One task's session and its merge round; the finish record."""
    add_task(p, "a")
    register(p, driver, dc, "a", "2026-12-26T00:00:01Z")
    write_stub(p, {"a": {"worktree_name": "a", **stub}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    return [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED
            and e["payload"].get("source_file") == "cc_tasks/a.md"][-1]


def reds(p) -> list:
    return [e["event_id"] for e in read_events(p) if e["event_type"] == GP.EVENT_GATE_RUN
            and e["payload"]["call_site"] == "scheduled" and e["payload"]["outcome"] != "pass"]


def gates(tmp_path) -> list:
    path = tmp_path / "gates"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def on_main(p, rel: str = "src/s.txt") -> str:
    return git(p, "show", f"main:{rel}").stdout


def during_the_gate(monkeypatch, p, record: dict) -> None:
    """`record` is written while the round's gate runs, also where the plan selects no test and no command runs."""
    real = W._gate

    def gate(*a, **kw):
        out = real(*a, **kw)
        append_event(p, make_event(GP.EVENT_GATE_RUN, "main", "accepted", record))
        return out
    monkeypatch.setattr(W, "_gate", gate)


CHANGE = {"write": {"src/s.txt": "s2\n"}}
FIX = {**CHANGE, "replace": {BROKEN: ["RED", "fixed"]}}


@pytest.mark.usefixtures("neo4j_available")
def test_a_red_main_recorded_while_the_round_gates_stops_its_merge(tmp_path, neo4j_driver, dc):
    p = project(tmp_path, whole("fail", BROKEN))
    fin = finish(p, neo4j_driver, dc, **CHANGE)
    (red,) = reds(p)
    assert fin["outcome"] == "merge_blocked", fin["merge"]
    assert on_main(p) == "s\n", "the branch reached main on a gate that never ran what main fails"
    assert gates(tmp_path) == [OWN, f"{BROKEN} {OWN}"], "the second gate runs under the closure"
    assert fin["merge"]["reason"] == "regate_red" and fin["merge"]["attempt"] == 2, fin["merge"]
    assert fin["merge"]["red_class"]["class"] == GP.RED_MAIN and fin["merge"]["main_red"] == red, fin["merge"]


@pytest.mark.usefixtures("neo4j_available")
def test_a_branch_that_mends_main_lands_on_the_gate_made_under_the_closure(tmp_path, neo4j_driver, dc):
    p = project(tmp_path, whole("fail", BROKEN))
    fin = finish(p, neo4j_driver, dc, **FIX)
    (red,) = reds(p)
    assert fin["outcome"] == "merged", fin["merge"]
    assert fin["merge"]["attempts"] == 2 and len(gates(tmp_path)) == 2
    assert fin["merge"]["main_red"] == red
    assert fin["merge"]["gate_evidence"]["gate"]["main_red"]["event_id"] == red, "the evidence is the second gate's"


@pytest.mark.usefixtures("neo4j_available")
def test_a_new_red_in_every_attempt_blocks_the_task_and_names_the_last_one(tmp_path, neo4j_driver, dc):
    p = project(tmp_path, *[whole("fail", OWN)] * 3)
    fin = finish(p, neo4j_driver, dc, **CHANGE)
    merge, last = fin["merge"], reds(p)[-1]
    assert fin["outcome"] == "merge_blocked" and merge["reason"] == W.MAIN_RED_BEFORE_FAST_FORWARD, merge
    assert merge["attempts"] == 3 == len(gates(tmp_path)) and merge["main_red"] == last, merge
    assert merge["files"] == [OWN] and last in merge["why"], merge
    assert on_main(p) == "s\n"
    with neo4j_driver.session(database=NEO4J_DB) as s:
        said = s.run("MATCH (i:Issue {issue_type: 'merge_blocked', merge_reason: $r}) RETURN i.description AS d",
                     r=W.MAIN_RED_BEFORE_FAST_FORWARD).value()
    assert [d for d in said if last in d], "the Issue names the red run"


@pytest.mark.usefixtures("neo4j_available")
def test_a_change_no_test_can_see_lands_at_once_under_the_new_red(tmp_path, neo4j_driver, dc, monkeypatch):
    """R39 does not close a branch whose every path is declared `tests: none`, whenever the red came."""
    p = project(tmp_path)
    during_the_gate(monkeypatch, p, whole("fail", BROKEN))
    fin = finish(p, neo4j_driver, dc, write={"docs/a.md": "a\n"})
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 1, fin["merge"]
    assert fin["merge"]["main_red"] == reds(p)[0], "it landed under that closure"


@pytest.mark.usefixtures("neo4j_available")
def test_a_closure_lifted_while_the_round_gates_needs_no_new_attempt(tmp_path, neo4j_driver, dc):
    p = project(tmp_path, whole("pass"))
    append_event(p, make_event(GP.EVENT_GATE_RUN, "main", "accepted", whole("fail", BROKEN)))
    git(p, "commit", "-q", "-am", "main is red")
    fin = finish(p, neo4j_driver, dc, **FIX)
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 1 == len(gates(tmp_path)), fin["merge"]
    assert "main_red" not in fin["merge"], "main was green when it landed"


@pytest.mark.usefixtures("neo4j_available")
def test_a_gate_that_fails_as_main_is_found_red_is_classed_with_that_red(tmp_path, neo4j_driver, dc):
    p = project(tmp_path, whole("fail", OWN), own="RED\n")
    fin = finish(p, neo4j_driver, dc, **CHANGE)
    merge = fin["merge"]
    assert merge["reason"] == "regate_red" and merge["attempt"] == 1, merge
    assert merge["red_class"]["class"] == GP.RED_MAIN and merge["main_red"] == reds(p)[0], merge


@pytest.mark.parametrize("source", ["regate", "merge_gate"])
@pytest.mark.parametrize("gate, stands", [
    ({"tier": "scoped", "reason": "scoped: src"}, False),
    ({"tier": "scoped", "reason": "scoped: src", "main_red": {"event_id": "r0"}}, False),
    ({"tier": "scoped", "reason": "scoped: src", "main_red": {"event_id": "r1"}}, True),
    ({"tier": "scoped", "reason": "declared_none: docs"}, True),
    ({"tier": "full", "reason": "requested: --full"}, True),
])
def test_a_gate_of_the_rounds_own_stands_only_under_the_closure_it_was_planned_for(source, gate, stands):
    ev = {"source": source, "gate": {"ok": True, **gate}}
    assert W.evidence_stands(ev, {"event_id": "r1"}) is stands
    assert W.evidence_stands(ev, None), "with no closure every gate stands"


# ==================================================================== F-05: a dead run's cleanup, and a live run by hand

def dead_child(repo, cfg, phase: str) -> None:
    path = GATE.main_run_path(repo, cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"holder": "x:1", "pid": 2 ** 22, "acquired_at": "2026-12-25T00:00:00Z",
                                "run": {"phase": phase, "since": "2026-12-25T00:00:00Z"}}), encoding="utf-8")


def ended(proc: subprocess.Popen, within_s: float = 5):
    try:
        return proc.wait(timeout=within_s)
    except subprocess.TimeoutExpired:
        return None


def working_in(checkout) -> subprocess.Popen:
    checkout.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], cwd=checkout, start_new_session=True)


def died(repo) -> dict:
    (err,) = [e["payload"] for e in read_events(repo) if e["event_type"] == GATE.EVENT_SCHEDULED_ERROR]
    assert err["why"] == "main_run_died", err
    return err


@pytest.mark.parametrize("phase", ["waiting", GP.CALL_SITE_SCHEDULED])
def test_a_dead_childs_cleanup_leaves_a_run_by_hand_alone(tmp_path, phase):
    repo, cfg = small(tmp_path)
    dead_child(repo, cfg, phase)
    with GATE._main_lock(repo, cfg["gate"]) as wt:              # what `seldon gate main` holds while its gate runs
        gate = working_in(wt)
        try:
            main_module().take_in(repo, cfg, None)
            code = ended(gate)
            assert code is None, f"the live run's gate was ended with {code}"
        finally:
            gate.kill()
            gate.wait()
    assert died(repo)["stopped_groups"] == []
    assert main_module().state(repo, cfg) is None, "the death is recorded and the child's lock is free"


def test_a_child_that_died_waiting_for_the_slot_started_nothing_to_stop(tmp_path):
    repo, cfg = small(tmp_path)
    dead_child(repo, cfg, "waiting")
    shell = working_in(D.config_path(repo, cfg["gate"]["scheduled_worktree"]))
    try:
        main_module().take_in(repo, cfg, None)
        assert ended(shell, 2) is None and died(repo)["stopped_groups"] == []
    finally:
        shell.kill()
        shell.wait()


def test_no_run_by_hand_starts_while_a_dead_childs_gate_is_being_stopped(tmp_path, monkeypatch):
    """Whoever takes the checkout between the look and the signal would be the one signalled."""
    repo, cfg = small(tmp_path)
    dead_child(repo, cfg, GP.CALL_SITE_SCHEDULED)
    real, busy = main_module()._stop_leftovers, []

    def stop(checkout):
        with pytest.raises(GATE.ScheduledBusy):
            with GATE._main_lock(repo, cfg["gate"]):
                pass
        busy.append(True)
        return real(checkout)
    monkeypatch.setattr(main_module(), "_stop_leftovers", stop)
    main_module().take_in(repo, cfg, None)
    assert busy == [True]
