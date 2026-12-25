"""SEL-297 (AD-034 ADDENDUM 54, AD-034-R73 and R74): the reach table is drawn whole every few days, and between two only
the test files it cannot speak for are recorded.

`cc_tasks/2026-12-25_SEL-297_the_map_of_which_test_reaches_which_code_is_redrawn_only_where_it_is_out_of_date.md`. The
task's hypothesis (record again also each row whose reached code changed) was refuted by its replay
(`docs/evidence/map_redrawn_where_out_of_date/prediction.md`), so a changed function alone redraws nothing here.

Real recordings of the small project of SEL-175's tests; no Neo4j.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from seldon.commands import dispatch as S
from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175

ROOT = Path(__file__).resolve().parents[1]
A, B, C, D = (f"tests/test_{x}.py" for x in "abcd")
CORE = S175.FILES["pkg/core.py"]
#: A test file that also reaches `used`, which only test_a reached before.
TEST_D = "from pkg.core import used\n\n\ndef test_d():\n    assert used() == 1\n"
T0 = 1_700_000_000


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    # SEL-175's `_clean_env`, which a fixture of another module cannot share: the units are real pytest processes.
    for k in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_TESTRUNUID", "PYTEST_CURRENT_TEST"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv(S175.RAN_LOG_ENV, str(tmp_path / "ran.log"))
    monkeypatch.setenv("SEL175_TEST_SLEEP", "0")


def commit(repo: Path, files: dict, at: int | None = None, msg: str = "change") -> str:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    S175.git(repo, "add", "-A", "--", *files)
    env = {**os.environ, **({f"GIT_{w}_DATE": f"@{at} +0000" for w in ("AUTHOR", "COMMITTER")} if at else {})}
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", msg], cwd=repo, env=env, check=True)
    return S175.git(repo, "rev-parse", "HEAD")


def scheduled(repo: Path, **kw) -> dict:
    """One passing run on main; its reach block."""
    out = GATE.run_scheduled(repo, S175._cfg(repo, "true"), "due: test", **kw)
    assert out["ok"] and out["reach"]["outcome"] != GATE.REACH_NOT_RECORDED, out["reach"]
    return out["reach"]


def units_run(monkeypatch, spoil=()) -> list:
    """The units the recorder starts from here on, in order. `spoil`: those whose row comes back with a hook error."""
    seen, real = [], GR._run_unit

    def run_unit(unit, *a, **k):
        seen.append(unit)
        row = real(unit, *a, **k)
        return {**row, "hook_errors": 1} if unit in spoil else row
    monkeypatch.setattr(GR, "_run_unit", run_unit)
    return seen


def drawn(repo: Path) -> GR.Table:
    return GR.read_table(repo / S175.TABLE)


# ============================================================================================ between two drawings

def test_a_changed_function_and_a_new_test_file_record_the_new_file_alone_and_the_record_counts_it(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    first = scheduled(repo)
    assert (first["drawn"], first["rows_run"], first["rows_kept"]) == ("whole", 3, 0)
    whole_on, before = drawn(repo).commit, drawn(repo).units
    head = commit(repo, {"pkg/core.py": CORE.replace("CONST - 4", "CONST - 4 + 0"), D: TEST_D})
    seen = units_run(monkeypatch)
    got = scheduled(repo)
    assert seen == [D]
    assert (got["outcome"], got["committed"], got["drawn"], got["rows_run"], got["rows_kept"], got["units"]) == (
        GATE.REACH_RECORDED, True, "part", 1, 3, 4)
    assert got["why"] == {GR.ROW_NEW: 1}
    t = drawn(repo)
    assert {u: t.units[u] for u in before} == before and t.by_func[("pkg/core.py", "used")] == {A, D}
    assert t.commit == whole_on and t.recorded_to == head
    assert t.made_on(A) == (whole_on, GR.recorder_version()) and t.made_on(D) == (head, GR.recorder_version())
    assert t.drawn == {"commit": head, "whole": False, "why": None, "kept": 3, "run": {D: GR.ROW_NEW}}
    ev = S175._reach_events(repo)[-1]
    assert (ev["rows_run"], ev["rows_kept"], ev["why"]) == (1, 3, {GR.ROW_NEW: 1})
    assert "1 recorded, the other rows kept" in S175.git(repo, "log", "-1", "--format=%s", "main")


def test_a_changed_test_file_is_recorded_and_the_next_run_compares_it_from_there(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    scheduled(repo)
    commit(repo, {B: S175.FILES[B] + "\n\ndef test_b2():\n    from pkg.core import used\n    assert used() == 1\n"})
    seen = units_run(monkeypatch)
    assert scheduled(repo)["why"] == {GR.ROW_CHANGED: 1} and seen == [B]
    assert drawn(repo).by_func[("pkg/core.py", "used")] == {A, B}
    commit(repo, {"pkg/core.py": CORE + "\n\ndef more():\n    return 4\n"})
    again = scheduled(repo)
    assert (again["outcome"], again["rows_run"], again["rows_kept"]) == (GATE.REACH_CURRENT, 0, 3) and seen == [B]


def test_a_deleted_test_file_leaves_the_table(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    scheduled(repo)
    S175.git(repo, "rm", "-q", C)
    commit(repo, {D: TEST_D})
    seen = units_run(monkeypatch)
    scheduled(repo)
    assert seen == [D] and sorted(drawn(repo).units) == [A, B, D]


def test_a_refused_row_and_a_failing_one_are_tried_again_when_main_moves_and_not_before(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    with monkeypatch.context() as m:
        units_run(m, spoil={A})
        m.setenv("SEL175_TEST_FAIL", "always")
        assert scheduled(repo)["failing_tests"] == [C]
    assert drawn(repo).failing == [C] and list(drawn(repo).refused_rows) == [A]
    seen = units_run(monkeypatch)
    assert scheduled(repo)["outcome"] == GATE.REACH_CURRENT and seen == []
    commit(repo, {"data/more.txt": "more\n"})
    got = scheduled(repo)
    assert seen == [A, C] and got["why"] == {GR.ROW_REFUSED: 1, GR.ROW_FAILING: 1}
    t = drawn(repo)
    assert sorted(t.units) == [A, B, C] and t.refused_rows == {} and t.failing == []


def test_a_recording_that_was_lost_leaves_its_rows_out_of_date(tmp_path, monkeypatch):
    """ADDENDUM 02 section 3: what to draw is read from the committed table, never from the last recording."""
    repo = S175.make_repo(tmp_path)
    scheduled(repo)
    commit(repo, {D: TEST_D})
    pending: dict = {}
    scheduled(repo, pending=pending)        # the child built it, and no pass took it in
    assert set(pending["table"]) == {"built", "message", "reach"}
    assert D not in drawn(repo).units
    shutil.rmtree(repo / ".seldon" / "reach_record")
    seen = units_run(monkeypatch)
    assert scheduled(repo)["rows_run"] == 1 and seen == [D] and D in drawn(repo).units


# ============================================================================================ the whole map

def _table(repo: Path, **over) -> GR.Table:
    """A table on `repo`'s head that holds its three test files, written, not recorded."""
    units = {A: {"reach": {"pkg/core.py": ["<module>", "used"]}, "lists": ["pkg"], "seconds": 1.0},
             B: {"reach": {"pkg/core.py": ["<module>"]}, "seconds": 2.0}, C: {"reach": {}, "seconds": 3.0}}
    doc = {"commit": S175.git(repo, "rev-parse", "HEAD"), "recorder": GR.recorder_version(), "copies": {},
           "code_roots": ["pkg", "tests"], "test_roots": ["tests"], "units": units, "source": "test", **over}
    GR.write_table(repo / S175.TABLE, **doc)
    return drawn(repo)


def _ask(repo: Path, table: GR.Table | None, redraw_s: float = 432000) -> tuple:
    cmap = S175._cfg(repo, "true")["gate"]["coverage_map"]
    return GR.to_draw(repo, table, S175.TABLE, cmap, GR.units_of(repo, cmap["record"]),
                      S175.git(repo, "rev-parse", "HEAD"), redraw_s)


@pytest.mark.parametrize("age, whole", [(431999, False), (432000, True)])
def test_the_whole_map_is_drawn_again_once_its_last_drawing_is_old_enough(tmp_path, age, whole):
    repo = S175.make_repo(tmp_path)
    commit(repo, {"data/more.txt": "1\n"}, at=T0)
    table = _table(repo)
    commit(repo, {"data/more.txt": "2\n"}, at=T0 + age)
    why, run = _ask(repo, table, S175._cfg(repo, "true")["gate"]["reach_redraw_s"])
    assert run == {} and (f"is {age} s old" in (why or "")) == whole


def test_a_table_no_row_of_which_can_be_kept_is_drawn_whole(tmp_path):
    repo = S175.make_repo(tmp_path)
    good = _table(repo)
    assert _ask(repo, good) == (None, {})
    assert _ask(repo, good, 0)[0] is not None, "0 draws it on every run"
    assert "no readable table" in _ask(repo, None)[0]
    assert "format" in _ask(repo, _table(repo, row_format="2"))[0]
    assert "copies" in _ask(repo, _table(repo, copies={"x.py": "pkg/core.py"}))[0]
    assert "roots" in _ask(repo, _table(repo, code_roots=["pkg"]))[0]
    assert "history" in _ask(repo, _table(repo, commit="0" * 40))[0]


# ============================================================================================ ADDENDUM 01: the recorder

def test_a_changed_recorder_keeps_every_row_and_each_new_one_names_the_recorder_that_made_it(tmp_path, monkeypatch):
    repo = S175.make_repo(tmp_path)
    scheduled(repo)
    old = drawn(repo).recorder
    commit(repo, {D: TEST_D})
    monkeypatch.setattr(GR, "recorder_version", lambda: "another00000")
    seen = units_run(monkeypatch)
    assert scheduled(repo)["rows_kept"] == 3 and seen == [D]
    t = drawn(repo)
    assert (t.recorder, t.made_on(A)[1], t.made_on(D)[1]) == (old, old, "another00000")
    cmap = S175._cfg(repo, "true")["gate"]["coverage_map"]
    assert GR.load(repo, cmap, S175.git(repo, "rev-parse", "HEAD"))[1] == []


def test_a_table_written_before_the_row_format_was_named_is_read_by_the_recorder_that_made_it():
    doc = {"commit": "c", "units": {}}
    assert GR.Table({**doc, "recorder": "df64e9c52664"}, "t").row_format == GR.ROW_FORMAT
    assert GR.row_format_mismatch(GR.Table({**doc, "recorder": "edc2b555eda8"}, "t"), "t").startswith("coverage_map_stale")


def _try(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "seldon.core.gate_reach", "try", str(repo)], capture_output=True,
                          text=True, cwd=repo.parent,
                          env={**{k: v for k, v in os.environ.items() if k != "SELDON_PRIMARY_CHECKOUT"},
                               "PYTHONPATH": str(ROOT)})


def test_the_branchs_own_test_files_are_recorded_and_a_refused_row_fails(tmp_path):
    repo = S175.make_repo(tmp_path)
    S175.git(repo, "checkout", "-qb", "task")
    none = _try(repo)
    assert none.returncode == 0 and "0 added or changed" in none.stdout, none.stderr
    (repo / D).write_text(TEST_D, encoding="utf-8")                     # not committed yet
    good = _try(repo)
    assert good.returncode == 0 and "1 added or changed test file(s) recorded, 0 refused" in good.stdout, good.stderr
    # What SEL-267's own test file did: a process of it runs the project's code under a python with no coverage.py.
    commit(repo, {D: "import subprocess, sys\n\n\ndef test_d():\n"
                     "    subprocess.run([sys.executable, '-S', '-c', 'import sitecustomize; import pkg.core'], check=True)\n"})
    bad = _try(repo)
    assert bad.returncode == 1 and f"REFUSED {D}: {GR.NO_COVERAGE}" in bad.stderr, (bad.stdout, bad.stderr)


def test_seldon_tries_a_change_to_the_recorder_before_it_merges():
    gate = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]["gate"]
    (s,) = [s for s in gate["slices"] if s["name"] == "reach_recorder"]
    for p in ("seldon/core/gate_reach.py", "seldon/core/gate_reach_hook/sitecustomize.py"):
        assert any(GP.glob_match(p, g) for g in s["paths"]), p
    assert all((ROOT / t).is_file() for t in s["tests"])
    assert [c for c in s["commands"] if c.endswith("python -m seldon.core.gate_reach try .")]


# ============================================================================================ age alone

def test_an_old_table_is_no_cause_in_owed_and_makes_no_run_due(tmp_path):
    """Both roads of ADDENDUM 02 section 2."""
    repo = S175.make_repo(tmp_path)
    commit(repo, {"data/more.txt": "1\n"}, at=T0)
    _table(repo)
    commit(repo, {S175.TABLE.replace("table", "note"): "x"}, at=T0 + 1)
    S175.git(repo, "add", "-A")
    commit(repo, {"data/more.txt": "2\n"}, at=T0 + 30 * 86400)
    S175.git(repo, "checkout", "-qb", "task")
    commit(repo, {"pkg/core.py": CORE.replace("CONST - 4", "CONST - 4 + 0")}, at=T0 + 30 * 86400 + 1)
    cfg = S175._cfg(repo, "true")
    p = GP.plan(repo, cfg["gate"], base="main", gate_command="true", events=[], branch="task")
    assert p["owed"] == [] and p["tests"] == [A], p
    now = datetime.now(timezone.utc)
    ran = {"event_type": GP.EVENT_GATE_RUN, "event_id": "s1", "timestamp": (now - timedelta(hours=30)).isoformat(),
           "payload": {"call_site": GP.CALL_SITE_SCHEDULED, "tier": GP.TIER_FULL, "outcome": "pass"}}
    assert GP.scheduled_due([ran], cfg["gate"], idle=False, now=now) is None
    # The status line still says how old it is.
    got = S._reach_table_age(repo, cfg)
    assert got["age_s"] == 30 * 86400 and "drawn whole on" in S._reach_table_line(got)


def test_a_map_without_max_age_s_loads():
    cmap = {"table": S175.TABLE, "copies": {}, "forced": [], "source_readers": {}}
    assert "max_age_s" not in GR.load_map_config(cmap)
    assert GR.load_map_config({**cmap, "max_age_s": 5})["max_age_s"] == 5


@pytest.mark.parametrize("bad", [-1, True, "5 days", None])
def test_the_cadence_is_a_number_of_seconds(bad):
    with pytest.raises(GP.GateConfigError, match="reach_redraw_s"):
        GP.load_gate_config({"reach_redraw_s": bad}, "pytest tests/")


# ============================================================================================ the planner on such a table

def test_a_function_only_a_newer_row_knows_still_selects_every_importer(tmp_path):
    """`extra` came to main after the whole drawing. Only test_d's row, made since, can name it; test_a or test_b may
    reach it too, and their rows are too old to say."""
    repo = S175.make_repo(tmp_path)
    table = _table(repo)
    head = commit(repo, {"pkg/core.py": CORE + "\n\ndef extra():\n    return 9\n", D: TEST_D})
    table = _table(repo, commit=table.commit, later={D: {"commit": head, "recorder": "r"}},
                   units={**table.units, D: {"reach": {"pkg/core.py": ["<module>", "extra"]}, "seconds": 1.0}})
    S175.git(repo, "checkout", "-qb", "task")
    commit(repo, {"pkg/core.py": CORE + "\n\ndef extra():\n    return 10\n"})
    cmap = S175._cfg(repo, "true")["gate"]["coverage_map"]
    got = GR.select_code(repo, "main", "pkg/core.py", table, cmap, {})
    assert got["tests"] == {A, B, D} and got["widened"] == ["extra"]


def test_a_newer_rows_listing_of_a_newer_directory_is_asked(tmp_path):
    repo = S175.make_repo(tmp_path)
    table = _table(repo)
    head = commit(repo, {"pkg/new/__init__.py": "", D: TEST_D})
    table = _table(repo, commit=table.commit, later={D: {"commit": head, "recorder": "r"}},
                   units={**table.units, D: {"reach": {}, "lists": ["pkg/new"], "seconds": 1.0}})
    S175.git(repo, "checkout", "-qb", "task")
    commit(repo, {"pkg/new/more.py": "X = 1\n"})
    cmap = S175._cfg(repo, "true")["gate"]["coverage_map"]
    assert GR.select_code(repo, "main", "pkg/new/more.py", table, cmap, {})["tests"] >= {A, D}
