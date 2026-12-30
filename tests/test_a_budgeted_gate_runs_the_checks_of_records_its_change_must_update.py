"""SEL-260: filing 17c131ea's three items, answered (AD-034-R56, R58, R59 and R39 as amended; decision record
`docs/evidence/first_red_scheduled_run_under_the_budget/decision.md`).

1. A selected test file that checks a record its change must update always runs under the budget (`must_run`): the
   serial transcript and the source-reader check were selected for SEL-246's and SEL-236's changes and left to the
   shuffle, because neither had failed within Wf (`cause.md`).
2. An escape record says how many changes one red run charged for the same file (`candidates`), and is `attributed`
   only when that number is one: Memon et al. 2017 (p. 6) know "for sure the culprit CL" only when no other change lies
   between the pass and the fail.
3. The red run's notification and its `main_red` Issue name those candidates, so whoever files the repair names the
   change it repairs; the reading counts escapes by red run and file, not by record.

The filing's own measure for item 1 (`gate_plan.plan` on the two recorded change sets) is a replay over real trees:
`docs/evidence/first_red_scheduled_run_under_the_budget/replay.py`. These tests need no Neo4j.
"""
from __future__ import annotations

import pytest
import yaml

from seldon.core import gate_budget as GB
from tests.test_sel174_the_merge_gate_runs_a_budgeted_share import (
    ROOT, _budgeted, _landed, budget, change, commit, full_recent, gcfg, plan, repo, run_event, write)

_ = repo   # the fixture, imported for pytest to find

TRANSCRIPT = "tests/test_dispatch_serial_transcript.py"
SOURCE_READERS = "tests/test_sel171_a_code_change_plans_the_tests_that_reach_it.py"
PACKAGE_CHECK = "tests/test_no_unused_import_or_undefined_name_in_the_package.py"


def _own_budget() -> dict:
    """seldon's own `dispatch.gate.budget`, loaded."""
    doc = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    return GB.load_config(doc["dispatch"]["gate"]["budget"])


def must(**entries) -> dict:
    return {f"tests/test_{k}.py": v for k, v in entries.items()}


# ======================================================================================== item 1: must_run

def test_a_selected_must_run_file_runs_under_a_binding_budget_outside_wf_and_recently_run(repo):
    """The two files had last failed 84.6 h and 200 h before their gates and had run green 2.3 h before (`cause.md`):
    Elbaum's windows had no signal. A declared record check is taken before any
    other candidate (SEL-293: inside the budget, which test_f alone fills here)."""
    change(repo)
    # test_f is the dearest file (60 s): only a place before the shuffle makes sure of it.
    cfg = gcfg(budget(seconds=60, must_run=must(f={"record": "the fixture test_f compares"})))
    p = plan(repo, cfg, events=full_recent())
    b = p["budget"]
    assert b["binding"] is True
    assert "tests/test_f.py" in p["tests"] and "tests/test_f.py" not in b["left_out"]
    assert b["always"]["tests/test_f.py"] == ["must_run"]
    assert b["always_s"] >= 60.0


def test_without_must_run_the_same_file_is_left_to_the_shuffle(repo):
    change(repo)
    p = plan(repo, gcfg(budget(seconds=10)), events=full_recent())
    assert "tests/test_f.py" in p["budget"]["left_out"]


def test_must_run_does_not_widen_the_selection(repo):
    """Only a file the reach table selected for the change is kept: `must_run` is a priority, not a slice."""
    change(repo)   # changes `shared`; test_lone reaches only `lone`
    p = plan(repo, gcfg(budget(seconds=10, must_run=must(lone={"record": "r"}))), events=full_recent())
    assert "tests/test_lone.py" not in p["tests"]
    assert "tests/test_lone.py" not in p["budget"]["always"]


def test_when_changed_keeps_the_file_only_when_a_changed_path_matches(repo):
    """The source-reader check needs to run when a change adds or changes a test file, not on every change that reaches
    it: `when_changed` holds the paths whose change makes the record stale."""
    entry = {"record": "the declared readers", "when_changed": ["tests/test_new_*.py"]}
    cfg = gcfg(budget(seconds=10, must_run=must(f=entry)))
    change(repo)
    p = plan(repo, cfg, events=full_recent())
    assert "tests/test_f.py" in p["budget"]["left_out"]          # no changed path matches
    write(repo, {"tests/test_new_reader.py": "def test_x():\n    assert True\n"})
    commit(repo, "a new test")
    p = plan(repo, cfg, events=full_recent())
    assert p["budget"]["always"]["tests/test_f.py"] == ["must_run"]


@pytest.mark.parametrize("bad", [
    ["tests/test_a.py"],                                            # a list, not a mapping
    {"tests/test_a.py": "a record"},                                # an entry must be a mapping
    {"tests/test_a.py": {}},                                        # record is required
    {"tests/test_a.py": {"record": ""}},                            # and not empty
    {"tests/test_a.py": {"record": "r", "when": ["x"]}},            # unknown key
    {"tests/test_a.py": {"record": "r", "when_changed": "tests/"}},  # a list of globs
    {"tests/test_a.py": {"record": "r", "when_changed": []}},       # absent, or at least one glob
    {"": {"record": "r"}},                                          # a path
])
def test_must_run_is_checked_at_load(bad):
    with pytest.raises(GB.BudgetConfigError, match="must_run"):
        GB.load_config(budget(must_run=bad))


def test_must_run_is_optional():
    assert GB.load_config(budget())["must_run"] == {}


def test_seldons_own_configuration_declares_the_two_record_checks_and_the_check_over_all_source():
    """The filing's two files: the transcript whenever selected (its record is what the serial pass writes, which the
    reach table's selection already stands for); the source-reader check when a test file changed. SEL-381 (AD-034
    ADDENDUM 70) adds a third that compares with no record: the pyflakes check reads every module, so any changed module
    can break it. SEL-363's unused import passed its gate because this file was left out."""
    must_run = _own_budget()["must_run"]
    assert set(must_run) == {TRANSCRIPT, SOURCE_READERS, PACKAGE_CHECK}
    assert "when_changed" not in must_run[TRANSCRIPT]
    assert must_run[SOURCE_READERS]["when_changed"] == ["tests/**/test_*.py"]
    assert must_run[PACKAGE_CHECK]["when_changed"] == ["seldon/**/*.py"]
    for f in must_run:
        assert (ROOT / f).is_file(), f


@pytest.mark.parametrize("changed, kept", [
    ("seldon/cli.py", True), ("seldon/core/gate_budget.py", True), ("seldon/core/gate_reach_hook/sitecustomize.py", True),
    ("seldon/core/gate_defaults.yaml", False), ("tests/test_x.py", False), ("scripts/hive.py", False)])
def test_under_seldons_own_configuration_a_changed_module_keeps_the_package_check(changed, kept):
    """A selected check under a budget too small for the selection, as SEL-363's gate had: `other` costs all of it."""
    other = "tests/test_other.py"
    seconds = {PACKAGE_CHECK: 4.4, other: 1000.0}
    p = {"tests": sorted(seconds), "changed": [changed], "change_set": "a", "always": {}}
    b = GB.apply(p, None, [], {**_own_budget(), "seconds": 1000}, costs=GB.Costs(None, seconds, 0.0))
    assert b["binding"] is True
    assert ("must_run" in b["always"][PACKAGE_CHECK]) is kept
    if kept:
        assert p["tests"] == [PACKAGE_CHECK] and b["left_out"] == [other]


# ======================================================================================== item 2: the escape record

def test_two_changes_charged_for_the_same_file_are_candidates_and_neither_is_attributed():
    """The 12-14 shape: two landed changes whose gates both left out both files. Four records, each naming two
    candidates; none attributed, because another change lies between the pass and the fail (Memon 2017 p. 6)."""
    green = run_event(hours_before=30, call_site="scheduled")
    x = _budgeted(20, "x", ["tests/test_c.py", "tests/test_d.py"])
    y = _budgeted(10, "y", ["tests/test_c.py", "tests/test_d.py"])
    red = run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py", "tests/test_d.py"])
    got = GB.escapes([green, x, _landed(19, "x"), y, _landed(9, "y"), red], red)
    assert len(got) == 4
    assert {g["candidates"] for g in got} == {2}
    assert not any(g["attributed"] for g in got)


def test_a_file_one_change_left_out_is_attributed_to_it():
    green = run_event(hours_before=30, call_site="scheduled")
    x = _budgeted(20, "x", ["tests/test_c.py", "tests/test_d.py"])
    y = _budgeted(10, "y", ["tests/test_d.py"])
    red = run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py", "tests/test_d.py"])
    got = GB.escapes([green, x, _landed(19, "x"), y, _landed(9, "y"), red], red)
    by = {(g["test"], g["branch"]): g for g in got}
    assert by[("tests/test_c.py", "x")]["candidates"] == 1 and by[("tests/test_c.py", "x")]["attributed"] is True
    assert by[("tests/test_d.py", "x")]["attributed"] is False and by[("tests/test_d.py", "y")]["candidates"] == 2


# ======================================================================================== R59: the escape series

def _escape_event(run: str, test: str, branch: str, candidates: int) -> dict:
    from seldon.core.events import make_event
    return make_event(GB.EVENT_ESCAPE, "test", "accepted",
                      {"test": test, "branch": branch, "scheduled_run": run, "candidates": candidates,
                       "attributed": candidates == 1})


def test_the_reading_counts_escapes_by_red_run_and_file_not_by_record():
    """R59's escape series: one escape per (red run, file). 12-14 wrote 14 records for two escaped files."""
    events = [_escape_event("r1", "tests/test_c.py", b, 3) for b in ("x", "y", "z")]
    events += [_escape_event("r1", "tests/test_d.py", "x", 1), _escape_event("r2", "tests/test_c.py", "w", 1)]
    r = GB.reading(events, GB.load_config(budget()))
    assert r["escapes"] == {"red_runs": 2, "files": 3, "records": 5, "attributed": 2}


# ======================================================================================== item 3: the red run names them

def test_the_red_runs_message_names_each_failed_files_candidates():
    from seldon.commands import dispatch_gate as DG
    rows = [{"test": "tests/test_c.py", "task_id": "task-x", "branch": "x", "candidates": 2, "attributed": False},
            {"test": "tests/test_c.py", "task_id": "task-y", "branch": "y", "candidates": 2, "attributed": False},
            {"test": "tests/test_d.py", "task_id": "task-y", "branch": "y", "candidates": 1, "attributed": True}]
    text = DG.candidates_text(rows)
    assert "tests/test_c.py: 2 candidates (task-x, task-y)" in text
    assert "tests/test_d.py: attributed to task-y" in text
    assert DG.candidates_text([]) == ""


def test_budget_records_returns_the_escape_rows_for_the_issue(tmp_path, monkeypatch):
    from seldon.commands import dispatch_gate as DG
    monkeypatch.setattr(DG, "_append", lambda project_dir, ev: None)
    x = _budgeted(10, "x", ["tests/test_c.py"])
    red = run_event(hours_before=1, call_site="scheduled", failed=["tests/test_c.py"])
    out = DG.budget_records(tmp_path, {"budget": None}, [x, _landed(9, "x"), red], red, session_id=None)
    assert out["escapes"] == 1 and out["rows"][0]["attributed"] is True
