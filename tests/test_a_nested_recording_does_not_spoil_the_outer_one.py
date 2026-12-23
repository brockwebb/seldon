"""SEL-277: a recording made inside a recorded unit reads its own environment, not the outer unit's.

`cc_tasks/2026-12-23_SEL-277_seldon_s_reach_table_is_recorded_again_a_test_that_runs_an_interpreter.md`. Seldon's own
tests run the reach recorder, so when the scheduled run records those test files the recorder runs inside a unit. The
nested recorder copied `os.environ`, which there holds the outer unit's measurement variables:

- its coverage probe started an interpreter without coverage.py on purpose, and the hook wrote `no_coverage` (or, for a
  stand-in coverage package, `hook_error`) to the OUTER unit's log, so no table was made from 2026-12-19 on;
- its units inherited `COVERAGE_PROCESS_CONFIG`, which coverage.py's `patch = subprocess` exports and prefers to
  `COVERAGE_PROCESS_START`, so they were measured by the outer unit's settings and the nested rows lost their reach.

These tests record, for real, a SEL-175 scaffold project whose units themselves record a second one. A unit whose OWN
process ran without coverage.py is still refused (SEL-267).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.core import gate_reach as GR
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests.test_sel175_the_scheduled_run_re_records_the_reach_table import _clean_env  # noqa: F401  (autouse fixture)
from tests.test_sel267_the_recorder_runs_under_the_declared_interpreter import wrapper

ROOT = Path(__file__).resolve().parents[1]
NESTED = "tests/test_nested.py"

#: The nested recorder is this checkout's seldon, whatever seldon the unit's interpreter has installed.
_HEAD = ("import json, sys\nfrom pathlib import Path\nsys.path.insert(0, {root!r})\n"
         "from seldon.core import gate_reach as GR\n\nINNER, OUT = Path({inner!r}), Path({out!r})\n\n\n")


def _outer(tmp_path: Path, body: str, **names) -> Path:
    """A scaffold project with one more unit, `test_nested.py`, which holds `body`; `INNER` in it is a second scaffold
    project to record and `OUT` a scratch directory."""
    inner = S175.make_repo(tmp_path, name="inner")
    outer = S175.make_repo(tmp_path, name="outer")
    text = _HEAD.format(root=str(ROOT), inner=str(inner), out=str(tmp_path / "inner_out"))
    (outer / NESTED).write_text(text + body.format(record=S175.RECORD, **names), encoding="utf-8")
    S175.git(outer, "add", "-A")
    S175.git(outer, "commit", "-qm", "nested")
    return outer


def _record(outer: Path, tmp_path: Path, **over) -> tuple:
    """Record the nested unit of `outer`; the recorder's result and the unit's row."""
    cfg = S175.rcfg(retries=0, **over)
    out = tmp_path / "outer_out"
    got = GR.record(outer, out, cfg, {}, primary=None, env_primary=outer, only=[NESTED], say=lambda m: None)
    (row,) = [json.loads(x) for x in (out / GR.CHECKPOINT).read_text().splitlines()]
    return got, row, cfg


def _table(tmp_path: Path, got: dict, cfg: dict) -> GR.Table:
    return GR.table_from_checkpoint(tmp_path / "outer_out" / GR.CHECKPOINT, tmp_path / "t.json.gz",
                                    units=got["units"], commit=got["commit"], rcfg=cfg, copies={}, source="test")


def test_a_unit_that_records_with_a_blocked_interpreter_gives_a_row_with_no_no_coverage(tmp_path):
    py = wrapper(tmp_path, "bare", block_coverage=True)
    outer = _outer(tmp_path, (
        "def test_nested():\n"
        "    try:\n"
        "        GR.record(INNER, OUT, GR.load_record_config({record!r}), {{}}, primary=None, env_primary=INNER,\n"
        "                  interpreter={py!r}, say=lambda m: None)\n"
        "    except GR.RecordError as exc:\n        assert GR.NO_COVERAGE in str(exc)\n"
        "    else:\n        raise AssertionError('the probe passed an interpreter without coverage.py')\n"), py=str(py))
    got, row, cfg = _record(outer, tmp_path)
    assert row["exit"] == 0, row["summary"]
    assert (row["no_coverage"], row["hook_errors"]) == ([], 0)
    assert got["failures"] == 0
    assert NESTED in _table(tmp_path, got, cfg).units


def test_a_unit_that_probes_a_stand_in_coverage_package_gives_a_row_with_no_hook_error(tmp_path):
    # SEL-274's version test: a `coverage` package that imports and has no `process_startup`.
    fake = tmp_path / "fake"
    (fake / "coverage").mkdir(parents=True)
    (fake / "coverage" / "__init__.py").write_text("__version__ = '6.5'\n", encoding="utf-8")
    outer = _outer(tmp_path, (
        "def test_nested():\n"
        "    try:\n        GR.coverage_probe(Path({fake!r}), sys.executable, 60)\n"
        "    except GR.RecordError as exc:\n        assert '6.5' in str(exc)\n"
        "    else:\n        raise AssertionError('the probe passed coverage 6.5')\n"), fake=str(fake))
    _, row, _ = _record(outer, tmp_path)
    assert row["exit"] == 0, row["summary"]
    assert (row["no_coverage"], row["hook_errors"]) == ([], 0)


def test_a_nested_recordings_units_are_measured_by_the_nested_recorder(tmp_path):
    outer = _outer(tmp_path, (
        "def test_nested():\n"
        "    GR.record(INNER, OUT, GR.load_record_config({record!r}), {{}}, primary=None, env_primary=INNER,\n"
        "              only=['tests/test_a.py'], say=lambda m: None)\n"
        "    rows = [json.loads(x) for x in (OUT / GR.CHECKPOINT).read_text().splitlines()]\n"
        "    assert [r['reach'].get('pkg/core.py') for r in rows] == [['<module>', 'used']], rows\n"))
    got, row, cfg = _record(outer, tmp_path)
    assert row["exit"] == 0, (tmp_path / "outer_out" / "cov" / NESTED.replace("/", "__") / "pytest.out").read_text()
    assert got["failures"] == 0
    assert NESTED in _table(tmp_path, got, cfg).units


def test_a_unit_whose_own_process_ran_without_coverage_is_still_refused(tmp_path):
    # The unit command names its interpreter itself, so the probe of `{python}` passes and the unit's own pytest runs
    # where coverage.py cannot start.
    py = wrapper(tmp_path, "bare", block_coverage=True)
    outer = _outer(tmp_path, "def test_nested():\n    assert INNER.is_dir()\n")
    got, row, cfg = _record(outer, tmp_path, unit_command=S175.RECORD["unit_command"].replace("{python}", str(py)))
    assert row["exit"] == 0 and len(row["no_coverage"]) == 1, row
    assert got["failures"] == 1
    with pytest.raises(GR.RecordError, match=GR.NO_COVERAGE):
        _table(tmp_path, got, cfg)


def test_a_child_a_unit_starts_without_coverage_itself_is_still_refused(tmp_path):
    # Not a nested recorder's probe: the unit's own child, which ran the project's code and which nothing measured
    # (SEL-280: a child that runs none of it is accepted, so this one runs `pkg.child`).
    py = wrapper(tmp_path, "bare", block_coverage=True)
    outer = _outer(tmp_path, ("def test_nested():\n    import subprocess\n"
                              "    subprocess.run([{py!r}, '-m', 'pkg.child'], check=True)\n"), py=str(py))
    got, row, cfg = _record(outer, tmp_path)
    assert row["exit"] == 0 and len(row["no_coverage"]) == 1, row
    with pytest.raises(GR.RecordError, match=GR.NO_COVERAGE):
        _table(tmp_path, got, cfg)


def test_an_interpreter_that_cannot_be_started_is_named_by_the_probe(tmp_path):
    with pytest.raises(GR.RecordError, match="could not be started") as exc:
        GR.coverage_probe(tmp_path, str(tmp_path / "absent" / "python"), 60)
    assert GR.NO_COVERAGE in str(exc.value) and "absent" in str(exc.value)
