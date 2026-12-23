"""SEL-264 (answers filing 6dc2072b, factory FAC-463): a branch that deletes a test file runs the declared
`coverage_map.source_readers` entries whose globs named it and the test files whose import statements name its module.

`cc_tasks/2026-12-18_SEL-264_filing_6dc2072b_is_answered_a_branch_that_deletes_a_test_file_runs_its_readers_and_importers.md`
Part A step 2. Before the change, `gate_plan.plan` selected nothing for a deleted path matching `test_globs` (R31: "one
it deleted needs nothing run"), and SEL-259's `source_readers_of` was asked only for a test file on disk. Factory's
probe deleted `tests/test_fac96_protected_and_governed_paths.py` and planned `files_selected: 0`, `declared_none`,
while `tests/test_factory_code_selection_coverage_map.py` (a reader whose glob names it) and `tests/test_fac119.py`
(which imports it) both fail without it. Decision and prior art: `docs/evidence/deleted_test_file_readers/decision.md`.
No Neo4j: every repository is a temporary git checkout.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import make_event

PY = sys.executable
PYTEST = f"{PY} -m pytest -q -p no:cacheprovider -o addopts="
T0 = 1_780_000_000
TABLE = "reach/table.json.gz"

DELETED = "tests/test_b.py"
#: A reader that names the deleted file by its path, and one that names it by a glob (factory's `test_fac119.py` form).
KEY_READER = "tests/test_reads_b.py"
GLOB_READER = "tests/test_reads_b_glob.py"
#: Every import form the task names, one file each.
IMPORTERS = {
    "tests/test_imp_plain.py": "import test_b\n\n\ndef test_plain():\n    assert test_b.X\n",
    "tests/test_imp_from.py": "from test_b import X\n\n\ndef test_from():\n    assert X\n",
    "tests/test_imp_dotted.py": "from tests.test_b import X\n\n\ndef test_dotted():\n    assert X\n",
    "tests/test_imp_package.py": "from tests import test_b\n\n\ndef test_package():\n    assert test_b.X\n",
    "tests/test_imp_relative.py": "from . import test_b\n\n\ndef test_relative():\n    assert test_b.X\n",
    "tests/test_imp_in_function.py": "def test_late():\n    import tests.test_b as b\n    assert b.X\n",
}
#: Files that name the module only in a comment, a string or a longer name: none of them imports it.
NOT_IMPORTERS = {
    "tests/test_mentions.py": ('# import test_b\nTEXT = "from test_b import X"\n\n\n'
                               'def test_mentions():\n    assert TEXT\n'),
    "tests/test_longer_name.py": "import test_bx\n\n\ndef test_longer():\n    assert test_bx\n",
    "tests/test_other_package.py": "from other import test_b\n\n\ndef test_other():\n    assert test_b\n",
}
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": "def alpha():\n    return 1\n",
    "tests/__init__.py": "",
    "tests/test_bx.py": "def test_bx():\n    assert True\n",
    "other/__init__.py": "",
    "other/test_b.py": "X = 1\n",
    DELETED: "X = 1\n\n\ndef test_b():\n    assert X\n",
    "tests/test_lonely.py": "def test_lonely():\n    assert True\n",
    "tests/test_alpha.py": "from pkg.mod import alpha\n\n\ndef test_alpha():\n    assert alpha() == 1\n",
    KEY_READER: "def test_reads_b():\n    assert True\n",
    GLOB_READER: "def test_reads_b_glob():\n    assert True\n",
    **IMPORTERS,
    **NOT_IMPORTERS,
    "docs/guide.md": "# guide\n",
    ".gitignore": "__pycache__/\n",
}
READERS = {KEY_READER: [DELETED], GLOB_READER: ["tests/test_b*.py"], "tests/test_alpha.py": ["pkg/mod.py"]}
TEST_FILES = sorted(f for f in FILES if f.startswith("tests/test_"))
#: Every test file is in the table, each costing 1 s, so nothing below is planned as a file the table does not hold.
UNITS = {f: {"reach": {"pkg/mod.py": ["<module>", "alpha"]} if f == "tests/test_alpha.py" else {}, "seconds": 1.0}
         for f in TEST_FILES}
#: What a deletion of `DELETED` selects: both readers and every importer.
EXPECTED = sorted([KEY_READER, GLOB_READER, *IMPORTERS])


def git(cwd: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def write(root: Path, files: dict) -> None:
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")


def commit(root: Path, msg: str, when: int) -> str:
    git(root, "add", "-A")
    stamp = f"@{when} +0000"
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg,
        env={"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp})
    return git(root, "rev-parse", "HEAD")


def gcfg(*, coverage: bool = True, budget: dict | None = None) -> dict:
    block = {"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
             "test_command": f"{PYTEST} {{tests}}"}
    if coverage:
        block["coverage_map"] = {"table": TABLE, "copies": {}, "forced": [], "source_readers": dict(READERS),
                                 "max_age_s": 86400 * 2}
    if budget is not None:
        block["budget"] = budget
    return GP.load_gate_config(block, f"{PYTEST} tests")


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    write(r, FILES)
    recorded = commit(r, "code", T0)
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg"],
                   test_roots=["tests"], units=UNITS, source="the test fixture")
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def delete(r: Path, *paths: str) -> None:
    git(r, "rm", "-q", *paths)
    commit(r, "delete", T0 + 120)


def on_main(r: Path, files: dict) -> None:
    """Add `files` on main, with the table re-recorded to hold every test file, and restart `feat` there: what the
    branch then changes is its deletion alone, and no file is planned as one the table does not hold."""
    git(r, "checkout", "-q", "main")
    write(r, files)
    recorded = commit(r, "more on main", T0 + 70)
    units = {**UNITS, **{f: {"reach": {}, "seconds": 1.0} for f in files if Path(f).name.startswith("test_")}}
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg"],
                   test_roots=["tests"], units=units, source="the test fixture")
    commit(r, "table again", T0 + 80)
    git(r, "checkout", "-q", "-B", "feat", "main")


def plan(r: Path, cfg: dict | None = None, events: list | None = None) -> dict:
    return GP.plan(r, cfg or gcfg(), base="main", gate_command=f"{PYTEST} tests", events=events or [], branch="feat")


def test_a_deleted_test_file_selects_the_declared_readers_that_named_it(repo):
    delete(repo, DELETED)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert KEY_READER in p["tests"] and GLOB_READER in p["tests"]
    info = p["reach"]["paths"][DELETED]
    assert "source_reader" in info["by"]
    assert p["deleted_tests"][DELETED]["readers"] == sorted([KEY_READER, GLOB_READER])


def test_a_deleted_test_file_selects_every_test_file_that_imports_it_in_each_form(repo):
    delete(repo, DELETED)
    p = plan(repo)
    for f in IMPORTERS:
        assert f in p["tests"], f
    assert "imports" in p["reach"]["paths"][DELETED]["by"]
    assert p["deleted_tests"][DELETED]["importers"] == sorted(IMPORTERS)


def test_a_name_in_a_comment_or_string_or_a_longer_or_other_module_is_no_import(repo):
    delete(repo, DELETED)
    p = plan(repo)
    for f in NOT_IMPORTERS:
        assert f not in p["tests"], f
    assert p["tests"] == EXPECTED


def test_the_importers_are_found_with_no_coverage_map_from_the_test_globs(repo):
    delete(repo, DELETED)
    p = plan(repo, gcfg(coverage=False))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == sorted(IMPORTERS)
    assert p["deleted_tests"][DELETED] == {"readers": [], "importers": sorted(IMPORTERS), "unparsed": []}


def test_a_reader_or_importer_the_branch_also_deleted_is_not_selected(repo):
    delete(repo, DELETED, KEY_READER, "tests/test_imp_plain.py")
    p = plan(repo)
    assert KEY_READER not in p["tests"]
    assert "tests/test_imp_plain.py" not in p["tests"]
    assert GLOB_READER in p["tests"] and "tests/test_imp_from.py" in p["tests"]


def test_an_uncommitted_deletion_selects_the_same(repo):
    (repo / DELETED).unlink()
    p = plan(repo)
    assert p["tests"] == EXPECTED


def test_a_deleted_test_file_nobody_reads_or_imports_still_plans_nothing(repo):
    delete(repo, "tests/test_lonely.py")
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == []
    assert p["reason"].startswith("declared_none")
    assert "tests/test_lonely.py" not in p["reach"]["paths"]


def test_a_test_file_that_cannot_be_parsed_is_selected_as_the_fail_safe(repo):
    write(repo, {"tests/test_broken.py": "def test_broken(:\n    import test_b\n"})
    git(repo, "add", "-A")
    git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "broken")
    delete(repo, DELETED)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert "tests/test_broken.py" in p["tests"]
    assert p["deleted_tests"][DELETED]["unparsed"] == ["tests/test_broken.py"]


def test_a_test_that_imports_the_deleted_module_through_a_helper_or_another_test_is_selected(repo):
    # Static regression test selection closes the dependency graph transitively (Legunsen et al., FSE 2016): a test
    # importing a helper that imports the deleted module fails to collect as surely as a direct importer.
    on_main(repo, {"tests/helpers.py": "from tests.test_b import X\n",
                   "tests/test_via_helper.py": "from tests.helpers import X\n\n\ndef test_via():\n    assert X\n",
                   "tests/test_via_test.py": "import test_imp_from\n\n\ndef test_via_test():\n    assert 1\n"})
    delete(repo, DELETED)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["always"].get("not_in_table") == []
    assert p["tests"] == sorted([*EXPECTED, "tests/test_via_helper.py", "tests/test_via_test.py"])
    assert "tests/helpers.py" not in p["tests"]


def test_a_conftest_that_imports_the_deleted_module_makes_the_plan_full(repo):
    on_main(repo, {"tests/sub/conftest.py": "from tests.test_b import X\n"})
    delete(repo, DELETED)
    p = plan(repo)
    assert p["tier"] == GP.TIER_FULL
    assert p["reason"] == f"conftest_imports_deleted: tests/sub/conftest.py imports {DELETED}"


def test_the_files_a_deletion_selects_are_always_run_under_a_binding_budget(repo):
    # An hour-old full gate ran every file green, so Elbaum's windows mark nothing: only R31's always-run set holds.
    now = GP.datetime.fromtimestamp(T0 + 3600, tz=GP.timezone.utc)
    ran = make_event("gate_run", "test", "accepted", {"call_site": "merge_gate", "tier": "full", "tests": [],
                                                      "failed_files": [], "outcome": "pass", "seconds": 100.0})
    ran["timestamp"] = GP.datetime.fromtimestamp(T0, tz=GP.timezone.utc).isoformat().replace("+00:00", "Z")
    cfg = gcfg(budget={"seconds": 1, "failure_window_s": 43200, "execution_window_s": 86400,
                       "recent_window_s": 7 * 86400, "min_points": 3})
    delete(repo, DELETED)
    p = GP.plan(repo, cfg, base="main", gate_command=f"{PYTEST} tests", events=[ran], branch="feat", now=now)
    b = p["budget"]
    assert b["binding"] is True
    assert p["tests"] == EXPECTED and b["left_out"] == []
    assert p["always"]["deleted_tests"] == EXPECTED
    for f in EXPECTED:
        assert "deleted_tests" in b["always"][f], f
