"""SEL-267 (filing 38940c97, squiddy SQ-233): the reach recorder runs each unit under the project's declared interpreter,
and a unit whose interpreter has no coverage.py fails the recording by name.

`cc_tasks/2026-12-18_SEL-267_filing_38940c97_is_answered_the_recorder_runs_under_the_projects_declared_interpreter_and_fails_without_coverage.md`.
Before: `gate_reach._run_unit` formatted `{python}` as `sys.executable` (the dispatcher's interpreter, where squiddy's
test files fail on `linkml_runtime`), and the hook's `_start_coverage` returned silently on `ImportError`, so a unit run
without coverage.py was a row with no executed functions and the table it made under-selects. These tests run the
recorder for real on SEL-175's scaffold project:

- a project that declares `dispatch.stations.interpreter` has each unit run under it, by `record` and by the scheduled
  run; a project that declares none has `{python}` the dispatcher's interpreter, as before;
- an interpreter that cannot import coverage fails the recording before any unit runs, with the reason named, and the
  scheduled run writes and commits no table;
- a unit whose processes ran without coverage.py some other way (the unit command names its own interpreter) is a row
  that says so, and no table is made from it.
"""
from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.core import gate_reach as GR
from tests.test_sel175_the_scheduled_run_re_records_the_reach_table import (RECORD, TABLE, _cfg, _clean_env,  # noqa: F401
                                                                            _reach_events, git, make_repo, rcfg)

#: A test file that writes the interpreter running it, so a test can see which one ran the unit.
WHICH = ("import os, sys\n\n\ndef test_which():\n"
         "    p = os.environ.get('SEL267_WHICH_LOG')\n"
         "    if p:\n        with open(p, 'a') as fh:\n            fh.write(sys.executable + '\\n')\n")


def wrapper(tmp_path: Path, name: str, *, block_coverage: bool = False) -> Path:
    """An executable that stands for a project's declared interpreter: it logs its own path and runs this python. With
    `block_coverage`, a `coverage` package that raises ImportError is put on its `PYTHONPATH` after the hook's
    directory, so the interpreter under it cannot import coverage.py (squiddy's locked environment before SQ-234)."""
    d = tmp_path / name / "bin"
    d.mkdir(parents=True)
    pre = ""
    if block_coverage:
        blk = tmp_path / name / "blocker" / "coverage"
        blk.mkdir(parents=True)
        (blk / "__init__.py").write_text("raise ImportError('no coverage.py in this environment (SEL-267 test)')\n")
        # Appended, not prepended: the hook's directory stays first so its sitecustomize is the one imported.
        pre = f'PYTHONPATH="${{PYTHONPATH:+$PYTHONPATH:}}{blk.parent}"; export PYTHONPATH\n'
    p = d / "python"
    p.write_text(f'#!/bin/sh\necho "$0" >> "{tmp_path / (name + ".log")}"\n{pre}exec "{sys.executable}" "$@"\n')
    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return p


def with_which(tmp_path: Path, **kw) -> Path:
    repo = make_repo(tmp_path, **kw)
    (repo / "tests" / "test_d.py").write_text(WHICH, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "which")
    return repo


def calls(tmp_path: Path, name: str) -> list:
    p = tmp_path / (name + ".log")
    return p.read_text().splitlines() if p.exists() else []


@pytest.fixture(autouse=True)
def _which(monkeypatch, tmp_path):
    monkeypatch.setenv("SEL267_WHICH_LOG", str(tmp_path / "which.log"))


def which(tmp_path: Path) -> list:
    p = tmp_path / "which.log"
    return p.read_text().splitlines() if p.exists() else []


# ============================================================================================ the declared interpreter

def test_a_declared_interpreter_runs_every_unit(tmp_path):
    repo = with_which(tmp_path)
    py = wrapper(tmp_path, "venv")
    out = tmp_path / "out"
    got = GR.record(repo, out, rcfg(), {}, primary=None, env_primary=repo, interpreter=str(py), say=lambda m: None)
    assert got["failures"] == 0 and got["failing_tests"] == []
    # Each of the four units started the declared interpreter (the coverage probe adds one call).
    assert len(calls(tmp_path, "venv")) >= 4 and set(calls(tmp_path, "venv")) == {str(py)}
    GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"], commit=got["commit"],
                             rcfg=rcfg(), copies={}, source="test")
    table = GR.read_table(tmp_path / "t.json.gz")
    assert table.by_func[("pkg/core.py", "child_only")] == {"tests/test_b.py"}


def test_an_undeclared_interpreter_is_the_dispatchers_as_before(tmp_path):
    repo = with_which(tmp_path)
    got = GR.record(repo, tmp_path / "out", rcfg(), {}, primary=None, env_primary=repo, say=lambda m: None)
    assert got["failures"] == 0
    assert which(tmp_path) == [sys.executable]


def test_the_scheduled_run_records_under_the_projects_declared_interpreter(tmp_path):
    repo = with_which(tmp_path)
    py = wrapper(tmp_path, "venv")
    cfg = {**_cfg(repo, "true"), "stations": {"interpreter": str(py)}}
    out = GATE.run_scheduled(repo, cfg, "due: test")
    assert out["ok"] and out["reach"]["outcome"] == GATE.REACH_RECORDED and out["reach"]["committed"]
    assert out["reach"]["interpreter"] == str(py)
    assert len(calls(tmp_path, "venv")) >= 4


# ============================================================================================ no coverage.py

def test_an_interpreter_without_coverage_fails_the_recording_before_any_unit_runs(tmp_path):
    repo = with_which(tmp_path)
    py = wrapper(tmp_path, "bare", block_coverage=True)
    with pytest.raises(GR.RecordError) as exc:
        GR.record(repo, tmp_path / "out", rcfg(), {}, primary=None, env_primary=repo, interpreter=str(py),
                  say=lambda m: None)
    assert GR.NO_COVERAGE in str(exc.value) and str(py) in str(exc.value)
    assert which(tmp_path) == [], "no unit ran"


def test_the_scheduled_run_under_an_interpreter_without_coverage_writes_and_commits_no_table(tmp_path):
    repo = with_which(tmp_path)
    py = wrapper(tmp_path, "bare", block_coverage=True)
    before = git(repo, "rev-parse", "main")
    out = GATE.run_scheduled(repo, {**_cfg(repo, "true"), "stations": {"interpreter": str(py)}}, "due: test")
    assert out["ok"], "the gate's own outcome stands"
    assert out["reach"]["outcome"] == GATE.REACH_NOT_RECORDED and GR.NO_COVERAGE in out["reach"]["reason"]
    assert git(repo, "rev-parse", "main") == before and not (repo / TABLE).exists()
    (ev,) = _reach_events(repo)
    assert ev["outcome"] == "not_recorded" and GR.NO_COVERAGE in ev["reason"]


def test_a_unit_whose_own_command_runs_without_coverage_is_a_row_that_says_so_and_makes_no_table(tmp_path):
    # The unit command names its interpreter itself (squiddy's "$SELDON_PRIMARY_CHECKOUT/.venv/bin/python" form), so
    # the probe of `{python}` passes and the unit runs where coverage.py cannot start.
    repo = with_which(tmp_path)
    py = wrapper(tmp_path, "bare", block_coverage=True)
    cfg = rcfg(unit_command=RECORD["unit_command"].replace("{python}", str(py)), retries=0)
    out = tmp_path / "out"
    got = GR.record(repo, out, cfg, {}, primary=None, env_primary=repo, say=lambda m: None)
    assert got["failures"] == len(got["units"])
    rows = [json.loads(x) for x in (out / GR.CHECKPOINT).read_text().splitlines()]
    # The row names the interpreter that ran without it (the wrapper execs this python, which is what it reports).
    assert rows and all(r["no_coverage"] == [sys.executable] for r in rows), [r.get("no_coverage") for r in rows]
    with pytest.raises(GR.RecordError) as exc:
        GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                 commit=got["commit"], rcfg=cfg, copies={}, source="test")
    assert GR.NO_COVERAGE in str(exc.value)
    assert not (tmp_path / "t.json.gz").exists()
