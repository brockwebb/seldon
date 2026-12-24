"""SEL-284 Part B (factory filing b7971d42, FAC-513): a declared `source_readers` entry whose globs name a settings file
selects its reader when such a file is added, changed or deleted.

Before, `gate_plan.plan` planned a path that is neither code nor a test file from the reach table's `readers` alone. The
recorder keeps no listing of `scripts` (the import system lists it), and a file new on the branch has no `reads` row, so
a new `scripts/new_extract.toml` reached none of the tests that list `scripts/`, even one declared as its reader.
No Neo4j: every repository is a temporary git checkout.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from tests.test_a_source_reader_of_test_files_runs_when_a_test_file_changes import (
    FILES, T0, TABLE, commit, gcfg, git, plan, write)

LISTER = "tests/test_text_reader.py"
READ_BY_TABLE = "tests/test_alpha.py"
READERS = {LISTER: ["scripts/*.toml"], "tests/test_code_reader.py": ["pkg/other.py"]}
KNOWN = "scripts/known.toml"


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    write(r, {**FILES, KNOWN: "a = 1\n", "scripts/other.yaml": "a: 1\n"})
    recorded = commit(r, "code", T0)
    units = {f: {"reach": {}, "seconds": 1.0} for f in FILES if f.startswith("tests/")}
    # The table's own row: this test opened the settings file when the table was recorded.
    units[READ_BY_TABLE]["reads"] = [KNOWN]
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=units, source="the test fixture")
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def _changed(repo, files: dict) -> None:
    write(repo, files)
    commit(repo, "change", T0 + 120)


def test_a_new_settings_file_selects_the_reader_whose_glob_names_it(repo):
    _changed(repo, {"scripts/new_extract.toml": "a = 1\n"})
    p = plan(repo, gcfg(READERS))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == [LISTER]
    assert p["reach"]["paths"]["scripts/new_extract.toml"] == {"by": ["source_reader"], "tests": 1}


def test_the_tables_own_readers_are_still_added(repo):
    _changed(repo, {KNOWN: "a = 2\n"})
    p = plan(repo, gcfg(READERS))
    assert p["tests"] == sorted([LISTER, READ_BY_TABLE])
    assert p["reach"]["paths"][KNOWN] == {"by": ["reads", "source_reader"], "tests": 2}


def test_a_deleted_settings_file_selects_its_declared_reader(repo):
    git(repo, "rm", "-q", KNOWN)
    commit(repo, "gone", T0 + 120)
    assert LISTER in plan(repo, gcfg(READERS))["tests"]


@pytest.mark.parametrize("path", ["scripts/new.yaml", "scripts/other.yaml", "scripts/sub/new.toml"])
def test_a_path_no_glob_names_plans_as_before(repo, path):
    _changed(repo, {path: "b: 2\n"})
    p = plan(repo, gcfg(READERS))
    assert p["tests"] == [] and p["reach"]["paths"][path] == {"by": ["unread"], "tests": 0}


@pytest.mark.parametrize("path, by, tests", [("scripts/new_extract.toml", ["unread"], []),
                                             (KNOWN, ["reads"], [READ_BY_TABLE])], ids=["new", "known"])
def test_a_project_that_declares_no_reader_plans_as_before(repo, path, by, tests):
    _changed(repo, {path: "a = 3\n"})
    p = plan(repo, gcfg({}))
    assert p["tests"] == tests and p["reach"]["paths"][path] == {"by": by, "tests": len(tests)}
