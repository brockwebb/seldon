"""SEL-289 (AD-034 ADDENDUM 50, amending AD-034-R38): a test file whose recording is refused is left out of the reach
table and named, and the table is written from the others.

`cc_tasks/2026-12-23_SEL-289_one_test_file_whose_recording_is_refused_no_longer_throws_away_the_oth.md`. Before, one
refused row among about 400 refused the whole table, and seldon lost four recordings in a row that way. A short row that
is KEPT would say its test file reaches nothing; a row that is LEFT OUT says nothing, and the planner runs every test
file the table does not hold. These tests hold both halves, on SEL-175's scaffold project:

- each kind of refusal leaves its own row out, with its reason, and keeps the rest;
- the planner always runs a left-out file and selects the others by reach as before;
- a recording that did not finish (no row, the wall ceiling) or has no good row still makes no table;
- a later good recording puts the row back, with the pairs AD-034 ADDENDUM 43 carries, which one refusal must not lose.
"""
from __future__ import annotations

import gzip
import json
import shutil
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests.test_sel175_the_scheduled_run_re_records_the_reach_table import _clean_env  # noqa: F401  (autouse fixture)

A, B, C = "tests/test_a.py", "tests/test_b.py", "tests/test_c.py"
UNITS = [A, B, C]

#: Every kind of refusal `table_from_checkpoint` names, as what it changes in a good row, and a word of its reason.
REFUSALS = {
    "error": ({"error": "timeout after 60 s", "exit": None}, "timeout after 60 s"),
    "hook_error": ({"hook_errors": 2}, "2 hook error(s)"),
    "no_coverage": ({"no_coverage": ["/x/python"], "no_coverage_ran": ["pkg/core.py"]}, GR.NO_COVERAGE),
    "no_reads_log": ({"reads_log": False}, "no reads log"),
    "no_process": ({"n_proc": 0, "reach": {}}, "no process"),
    "unreadable_data": ({"reach": {"<unreadable>": ["DataError"], "pkg/core.py": ["used"]}}, "unreadable"),
}


def good_row(unit: str, commit: str, reach: dict) -> dict:
    return {"unit": unit, "exit": 0, "error": None, "hook_errors": 0, "no_coverage": [], "seconds": 1.0, "reach": reach,
            "reads": [], "lists": [], "reads_log": True, "n_proc": 1, "commit": commit,
            "recorder": GR.recorder_version(), "key": GR.unit_key(unit, commit, GR.recorder_version())}


#: What the scaffold's test files reach (`S175.FILES`): `used` from test_a, `child_only` from test_b, nothing from test_c.
REACH = {A: {"pkg/core.py": ["<module>", "used"]}, B: {"pkg/core.py": ["<module>", "child_only"]}, C: {}}


def table(tmp_path: Path, commit: str, spoil: dict | None = None, *, name: str = "t", reach: dict | None = None,
          units: list | None = None, **kw) -> GR.Table:
    """The table made from a checkpoint of the scaffold's three test files, with `spoil` (`{unit: fields}`) over the
    good rows."""
    rows = [{**good_row(u, commit, (reach or REACH)[u]), **(spoil or {}).get(u, {})} for u in UNITS]
    ckpt = tmp_path / f"{name}.jsonl"
    ckpt.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return GR.table_from_checkpoint(ckpt, tmp_path / f"{name}.json.gz", units=units or UNITS, commit=commit,
                                    rcfg=S175.rcfg(), copies={}, source="test", **kw)


# ============================================================================================ the table

@pytest.mark.parametrize("kind", sorted(REFUSALS))
def test_a_refused_row_is_left_out_and_named_and_the_others_are_kept(tmp_path, kind):
    fields, word = REFUSALS[kind]
    t = table(tmp_path, "c1", {A: fields})
    assert sorted(t.units) == [B, C]
    assert list(t.refused_rows) == [A] and word in t.refused_rows[A]
    # Nothing of the short row is in what the planner reads.
    assert not any(A in tests for index in (t.by_func, t.reads, t.lists) for tests in index.values())
    assert t.by_func[("pkg/core.py", "child_only")] == {B}


def test_a_table_with_no_refused_row_has_the_bytes_it_had_before(tmp_path):
    t = table(tmp_path, "c1")
    with gzip.open(t.path, "rt", encoding="utf-8") as fh:
        doc = json.load(fh)
    assert t.refused_rows == {} and not {"refused_rows", "held_reach"} & set(doc)


def test_a_unit_with_no_row_still_makes_no_table(tmp_path):
    # The recording did not finish: that is not one bad row.
    with pytest.raises(GR.RecordError, match="no row"):
        table(tmp_path, "c1", {A: REFUSALS["error"][0]}, units=[*UNITS, "tests/test_d.py"])
    assert not (tmp_path / "t.json.gz").exists()


def test_no_good_row_makes_no_table_and_the_reasons_are_named(tmp_path):
    with pytest.raises(GR.RecordError, match="timeout after 60 s"):
        table(tmp_path, "c1", {u: REFUSALS["error"][0] for u in UNITS})
    assert not (tmp_path / "t.json.gz").exists()


# ============================================================================================ the planner

def _branch(tmp_path: Path, spoil: dict, changes: dict, **gate) -> dict:
    """The plan of a branch making `changes` in the scaffold project, whose committed table has `spoil`'s rows
    refused."""
    repo = S175.make_repo(tmp_path)
    t = table(tmp_path, S175.git(repo, "rev-parse", "HEAD"), spoil)
    (repo / S175.TABLE).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(t.path, repo / S175.TABLE)
    S175.git(repo, "add", "-A")
    S175.git(repo, "commit", "-qm", "table")
    S175.git(repo, "checkout", "-qb", "task")
    for rel, (old, new) in changes.items():
        text = (repo / rel).read_text(encoding="utf-8")
        assert old in text
        (repo / rel).write_text(text.replace(old, new), encoding="utf-8")
    S175.git(repo, "commit", "-qam", "change")
    gcfg = {**S175._cfg(repo, "true")["gate"], **gate}
    return GP.plan(repo, gcfg, base="main", gate_command="true", events=[], branch="task")


@pytest.mark.parametrize("change, by_reach", [
    ("return CONST - 4", []),         # `used`: only the left-out file reaches it
    ("return 2", [B]),                # `child_only`: another file reaches it, and is still selected by reach
    ("return 3", []),                 # `unused`: no file reaches it
], ids=["its_own_reach", "anothers_reach", "nobodys_reach"])
def test_the_planner_always_runs_a_left_out_file_and_selects_the_rest_by_reach(tmp_path, change, by_reach):
    p = _branch(tmp_path, {A: REFUSALS["hook_error"][0]}, {"pkg/core.py": (change, change + "  + 0")})
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == sorted([A, *by_reach])
    assert p["always"]["not_in_table"] == [A]


def test_the_planner_runs_a_left_out_file_the_projects_test_globs_do_not_name(tmp_path):
    # `record.unit_glob` says what is recorded and `test_globs` what the planner calls a test. A recorded file outside
    # the globs is selected by its row, so without one only its name in the table can select it.
    p = _branch(tmp_path, {A: REFUSALS["hook_error"][0]}, {"pkg/core.py": ("return CONST - 4", "return CONST - 4 + 0")},
                test_globs=["**/test_b.py", "**/test_c.py"])
    assert p["tier"] == GP.TIER_SCOPED and p["tests"] == [A], p["reasons"]


# ============================================================================================ the next recording

def _next(repo: Path) -> str:
    (repo / "data" / "more.txt").write_text((repo / "data" / "info.txt").read_text() + S175.git(
        repo, "rev-parse", "HEAD"), encoding="utf-8")
    S175.git(repo, "add", "-A")
    S175.git(repo, "commit", "-qm", "unrelated")
    return S175.git(repo, "rev-parse", "HEAD")


FASTER = {**REACH, A: {"pkg/core.py": ["<module>"]}}   # a faster run of test_a that did not reach `used`


def test_a_later_good_recording_puts_the_row_back_with_the_pairs_it_would_have_carried(tmp_path):
    repo = S175.make_repo(tmp_path)
    t = table(tmp_path, S175.git(repo, "rev-parse", "HEAD"), name="t0")
    # Refused twice in a row: the pairs last recorded for it are held, and select nothing.
    for name in ("t1", "t2"):
        t = table(tmp_path, _next(repo), {A: REFUSALS["error"][0]}, name=name, previous=t, tree=repo)
        assert A not in t.units and ("pkg/core.py", "used") not in t.by_func
        assert t.carry["pairs"] == 0, "nothing was carried into a row"
    t = table(tmp_path, _next(repo), name="t3", reach=FASTER, previous=t, tree=repo)
    assert t.refused_rows == {} and t.held_reach == {}
    assert t.by_func[("pkg/core.py", "used")] == {A}, "a refusal in between narrowed the table"
    assert t.units[A]["carried"] == {"pkg/core.py": ["used"]} and t.carried_pairs == 1


@pytest.mark.parametrize("rel", ["pkg/core.py", A])
def test_a_held_pair_is_dropped_when_its_file_or_the_test_file_changes(tmp_path, rel):
    repo = S175.make_repo(tmp_path)
    t = table(tmp_path, S175.git(repo, "rev-parse", "HEAD"), name="t0")
    t = table(tmp_path, _next(repo), {A: REFUSALS["error"][0]}, name="t1", previous=t, tree=repo)
    assert t.held_reach == {A: {"pkg/core.py": ["<module>", "used"]}}
    (repo / rel).write_text((repo / rel).read_text() + "\n# changed\n", encoding="utf-8")
    t = table(tmp_path, _next(repo), name="t2", reach=FASTER, previous=t, tree=repo)
    assert ("pkg/core.py", "used") not in t.by_func and t.carried_pairs == 0


# ============================================================================================ the scheduled run

def _spoil_units(monkeypatch, units) -> None:
    """The recorder for real, but for `units`, whose rows come back with a hook error."""
    real = GR._run_unit

    def run_unit(unit, *a, **k):
        row = real(unit, *a, **k)
        return {**row, "hook_errors": 1} if unit in units else row

    monkeypatch.setattr(GR, "_run_unit", run_unit)


def test_the_scheduled_run_commits_the_table_and_its_event_names_the_left_out_file(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    main_sha = S175.git(repo, "rev-parse", "main")
    with monkeypatch.context() as m:
        _spoil_units(m, {A})
        out = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: test")
    assert out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["committed"], out["reach"]
    t = GR.read_table(repo / S175.TABLE)
    assert (t.commit, sorted(t.units)) == (main_sha, [B, C])
    (ev,) = S175._reach_events(repo)
    assert ev["outcome"] == "recorded" and ev["refused_rows"] == t.refused_rows == {A: "1 hook error(s)"}
    assert "1 test file(s) left out" in S175.git(repo, "log", "-1", "--format=%s", "main")
    # Nothing new on main: the table stands, and the event still names what it lacks.
    again = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: again")
    assert again["reach"]["outcome"] == GATE.REACH_CURRENT and again["reach"]["refused_rows"] == t.refused_rows
    # Main moves and the file records well: its row is back.
    _next(repo)
    third = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: later")
    assert third["reach"]["outcome"] == GATE.REACH_RECORDED and third["reach"]["refused_rows"] == {}
    assert sorted(GR.read_table(repo / S175.TABLE).units) == UNITS


def test_a_scheduled_recording_with_no_good_row_commits_nothing(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    before = S175.git(repo, "rev-parse", "main")
    _spoil_units(monkeypatch, set(UNITS))
    out = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: test")
    assert out["reach"]["outcome"] == GATE.REACH_NOT_RECORDED and out["reach"]["reason"].startswith("table:")
    assert S175.git(repo, "rev-parse", "main") == before and not (repo / S175.TABLE).exists()


def test_a_scheduled_recording_that_crossed_its_ceiling_writes_no_table(tmp_path, monkeypatch):
    # Whatever its rows say, the recording did not finish.
    repo = S175.make_repo(tmp_path)
    real = GR.record
    monkeypatch.setattr(GR, "record", lambda *a, **k: {**real(*a, **k), "ceiling": True})
    out = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: test")
    assert out["reach"]["outcome"] == GATE.REACH_NOT_RECORDED
    assert out["reach"]["reason"].startswith("wall_ceiling_s") and not (repo / S175.TABLE).exists()
