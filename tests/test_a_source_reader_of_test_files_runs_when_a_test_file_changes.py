"""SEL-259 (answers filing 7d2348b1, factory FAC-445): a `coverage_map.source_readers` entry whose globs name test files
selects its reader when a test file it names is added or changed.

`cc_tasks/2026-12-15_SEL-259_filing_7d2348b1_is_answered_a_source_reader_of_test_files_is_selected_when_a_test_file_changes.md`
Part A step 2. Before the change, `gate_plan.plan` took a path matching `test_globs` as a changed test (R31) and never
asked `source_readers` about it: only a path sent to `gate_reach.select_code` was matched against them, so a reader
declared over `tests/*.py` (factory's `tests/test_factory_code_selection_coverage_map.py`, `tests/test_fac127.py`) never
ran for the changes it exists to catch. Decision and prior art: `docs/evidence/source_reader_of_test_files/decision.md`.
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

PY = sys.executable
PYTEST = f"{PY} -m pytest -q -p no:cacheprovider -o addopts="

MOD = "def alpha():\n    return 1\n"
OTHER = "from pkg import mod\n\n\ndef delta():\n    return mod.alpha()\n"
#: The reader of test files as text, and a reader whose globs name test files the changes below never touch.
TEXT_READER = "tests/test_text_reader.py"
SUBDIR_READER = "tests/test_subdir_reader.py"
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": MOD,
    "pkg/other.py": OTHER,
    "tests/test_alpha.py": "def test_alpha():\n    assert True\n",
    "tests/test_delta.py": "def test_delta():\n    assert True\n",
    "tests/test_code_reader.py": "def test_code_reader():\n    assert True\n",
    TEXT_READER: "def test_text_reader():\n    assert True\n",
    SUBDIR_READER: "def test_subdir_reader():\n    assert True\n",
    "docs/guide.md": "# guide\n",
    ".gitignore": "__pycache__/\n",
}
#: Every test file is in the table, so a reader is never planned as a test file the table does not hold (R31): what
#: selects it below is its `source_readers` entry alone.
UNITS = {
    "tests/test_alpha.py": {"reach": {"pkg/mod.py": ["<module>", "alpha"]}, "seconds": 1.0},
    "tests/test_delta.py": {"reach": {"pkg/mod.py": ["<module>"], "pkg/other.py": ["<module>", "delta"]},
                            "seconds": 1.0},
    "tests/test_code_reader.py": {"reach": {}, "seconds": 1.0},
    TEXT_READER: {"reach": {}, "seconds": 1.0},
    SUBDIR_READER: {"reach": {}, "seconds": 1.0},
}
TABLE = "reach/table.json.gz"
READERS = {"tests/test_code_reader.py": ["pkg/other.py"], TEXT_READER: ["tests/*.py"],
           SUBDIR_READER: ["tests/unit/*.py"]}
T0 = 1_780_000_000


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


def gcfg(readers: dict | None = None) -> dict:
    cmap = {"table": TABLE, "copies": {}, "forced": [], "source_readers": dict(READERS if readers is None else readers),
            "max_age_s": 86400 * 2}
    block = {"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
             "test_command": f"{PYTEST} {{tests}}", "coverage_map": cmap}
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
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="the test fixture")
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def plan(r: Path, cfg: dict | None = None) -> dict:
    return GP.plan(r, cfg or gcfg(), base="main", gate_command=f"{PYTEST} tests", events=[], branch="feat")


def test_an_added_test_file_plans_itself_and_the_reader_of_test_files(repo):
    write(repo, {"tests/test_added.py": "def test_added():\n    assert True\n"})
    commit(repo, "a new test", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_added.py", TEXT_READER]
    assert p["reach"]["paths"]["tests/test_added.py"]["by"] == ["source_reader"]
    assert p["reach"]["paths"]["tests/test_added.py"]["tests"] == 1


def test_a_changed_test_file_plans_itself_and_the_reader_of_test_files(repo):
    write(repo, {"tests/test_alpha.py": "import inspect\n\n\ndef test_alpha():\n    assert inspect\n"})
    commit(repo, "a changed test", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py", TEXT_READER]
    assert p["always"]["changed_tests"] == ["tests/test_alpha.py"]
    assert p["reach"]["paths"]["tests/test_alpha.py"]["by"] == ["source_reader"]


def test_a_deleted_test_file_selects_the_reader_whose_globs_named_it(repo):
    # SEL-264 (filing 6dc2072b) amended R31: a deletion is a change to what a declared reader reads, so the reader of
    # `tests/*.py` runs; the deleted file itself has nothing to run. Was SEL-259's `..._selects_nothing_new`.
    git(repo, "rm", "-q", "tests/test_alpha.py")
    commit(repo, "a deleted test", T0 + 120)
    p = plan(repo)
    assert p["tests"] == [TEXT_READER]
    assert p["reach"]["paths"]["tests/test_alpha.py"]["by"] == ["source_reader"]


def test_a_reader_whose_globs_do_not_match_the_changed_test_is_not_selected(repo):
    write(repo, {"tests/test_alpha.py": "def test_alpha():\n    assert 1\n"})
    commit(repo, "a changed test", T0 + 120)
    p = plan(repo)
    assert SUBDIR_READER not in p["tests"]
    assert "tests/test_code_reader.py" not in p["tests"]


def test_a_code_change_still_selects_its_readers_as_before(repo):
    write(repo, {"pkg/other.py": OTHER.replace("mod.alpha()", "mod.alpha() + 0")})
    commit(repo, "delta", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_code_reader.py", "tests/test_delta.py"]
    assert "source_reader" in p["reach"]["paths"]["pkg/other.py"]["by"]


@pytest.mark.parametrize("change", [
    {"docs/guide.md": "# guide, edited\n"},
    {"pkg/mod.py": MOD.replace("return 1", "return 11")},
    {"pkg/other.py": OTHER.replace("mod.alpha()", "mod.alpha() + 0")},
], ids=["slice", "code", "code_with_a_reader"])
def test_a_change_no_test_file_glob_touches_plans_as_without_the_entry(repo, change):
    write(repo, change)
    commit(repo, "change", T0 + 120)
    without = {k: v for k, v in READERS.items() if k != TEXT_READER}
    assert plan(repo) == plan(repo, gcfg(without))
