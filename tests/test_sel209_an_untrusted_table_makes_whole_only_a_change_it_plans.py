"""SEL-209R2: a reach table that cannot be trusted makes the gate whole only for a change that has a path the table
plans (AD-034 ADDENDUM 37, Amendment 37.1 of AD-034-R32).

`cc_tasks/2026-12-09_SEL-209R2_a_reach_table_that_cannot_be_trusted_makes_whole_only_a_change_that_has_a_path_the_table_plans.md`
Part A step 2 names the behaviours, each a test below, written before the rule and shown red on the base code:
(a) under a table of another row format, a change of slice-named paths only is scoped by its slices; (b) a change
with one code path no slice names is still full and names `coverage_map_stale`; (c) the same two for a missing table
and for a table recorded off the branch's history; (d) a changed test file beside slice-named paths is scoped and the
test file runs (R31). The rest pin what step 3 rules on: the record carries the table's state as a field, a plan
already full by another cause does not gain the table's reason, and a plan that never reads the table is planned as
before ADDENDUM 32 (no not-held test files, no budget). No Neo4j: every repository is a temporary git checkout.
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
DAY = 86400
T0 = 1_780_000_000

MOD = '''"""The module under test."""
LIMIT = 3


def alpha():
    return 1
'''
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": MOD,
    "tests/test_alpha.py": "def test_alpha():\n    assert True\n",
    "tests/test_data.py": "def test_data():\n    assert True\n",
    "data/fixture.txt": "one\n",
    "docs/guide.md": "# guide\n",
    ".gitignore": "__pycache__/\n",
}
UNITS = {
    "tests/test_alpha.py": {"reach": {"pkg/mod.py": ["<module>", "alpha"]}, "seconds": 5.0},
    "tests/test_data.py": {"reach": {}, "reads": ["data/fixture.txt"], "seconds": 1.0},
}
TABLE = "reach/table.json.gz"
BUDGET = {"seconds": 1, "failure_window_s": 43200, "execution_window_s": 172800, "recent_window_s": 604800,
          "min_points": 10}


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


def gcfg(table: str = TABLE, budget: dict | None = None) -> dict:
    block = {"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"},
                        {"name": "fixtures", "paths": ["data/**"], "tests": ["tests/test_data.py"]}],
             "test_command": f"{PYTEST} {{tests}}",
             "coverage_map": {"table": table, "copies": {}, "forced": ["reach/recorder/**"], "source_readers": {},
                              "max_age_s": 2 * DAY}}
    if budget is not None:
        block["budget"] = budget
    return GP.load_gate_config(block, f"{PYTEST} tests")


def plan(r: Path, cfg: dict | None = None) -> dict:
    return GP.plan(r, cfg or gcfg(), base="main", gate_command=f"{PYTEST} tests", events=[], branch="feat")


def _repo(tmp_path: Path) -> tuple:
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
    return r, recorded


@pytest.fixture
def stale(tmp_path) -> tuple:
    """The table holds rows of another format (SEL-297: its age alone is no cause); `feat` forks three days on."""
    r, recorded = _repo(tmp_path)
    GR.write_table(r / TABLE, commit=recorded, recorder="an older one", copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="the test fixture", row_format="0")
    write(r, {"docs/later.md": "# later\n"})
    commit(r, "main moves on", T0 + 3 * DAY)
    git(r, "checkout", "-q", "-b", "feat")
    return r, recorded


@pytest.fixture
def off_history(tmp_path) -> tuple:
    """main carries a table recorded on a commit of another branch, so it describes code main does not hold."""
    r, _ = _repo(tmp_path)
    git(r, "checkout", "-q", "-b", "elsewhere", "main~1")
    write(r, {"docs/x.md": "# x\n"})
    other = commit(r, "elsewhere", T0 + 30)
    git(r, "checkout", "-q", "main")
    GR.write_table(r / TABLE, commit=other, recorder=GR.recorder_version(), copies={}, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="recorded on another branch")
    commit(r, "foreign table on main", T0 + 90)
    git(r, "checkout", "-q", "-b", "feat")
    return r, other


@pytest.fixture
def fresh(tmp_path) -> Path:
    r, _ = _repo(tmp_path)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def slice_only(r: Path, when: int) -> None:
    write(r, {"docs/guide.md": "# guide, revised\n", "data/fixture.txt": "two\n"})
    commit(r, "documents and a fixture", when)


def one_code_path(r: Path, when: int) -> None:
    write(r, {"docs/guide.md": "# guide, revised\n", "pkg/mod.py": MOD.replace("return 1", "return 11")})
    commit(r, "a document and code no slice names", when)


def _table_reasons(p: dict) -> list:
    return [x for x in p["reasons"] if x.startswith(("coverage_map_stale", "coverage_map_missing",
                                                     "coverage_map_unreadable"))]


# ============================================================================ (a) and (b): a table of another row format

def test_a_stale_table_leaves_a_change_of_slice_named_paths_scoped_by_its_slices(stale):
    r, recorded = stale
    slice_only(r, T0 + 3 * DAY + 60)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["reasons"] == []
    assert p["tests"] == ["tests/test_data.py"]
    assert p["reason"] == "scoped: documents, fixtures"


def test_b_a_stale_table_makes_a_change_with_one_code_path_no_slice_names_owed(stale):
    r, _ = stale
    one_code_path(r, T0 + 3 * DAY + 60)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"][0].startswith("coverage_map_stale: ") and "rows of format 0" in p["owed"][0]
    assert list(p["reach"]["paths"]) == ["pkg/mod.py"]


# ============================================================================ (c): a missing table, a table off history

def test_c_a_missing_table_leaves_a_change_of_slice_named_paths_scoped(fresh):
    slice_only(fresh, T0 + 120)
    p = plan(fresh, gcfg(table="reach/absent.json.gz"))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_data.py"]


def test_c_a_missing_table_makes_a_change_with_a_code_path_no_slice_names_owed(fresh):
    one_code_path(fresh, T0 + 120)
    p = plan(fresh, gcfg(table="reach/absent.json.gz"))
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"][0] == "coverage_map_missing: reach/absent.json.gz"


def test_c_a_table_off_the_branchs_history_leaves_a_change_of_slice_named_paths_scoped(off_history):
    r, _ = off_history
    slice_only(r, T0 + 120)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_data.py"]


def test_c_a_table_off_the_branchs_history_makes_a_change_with_a_code_path_owed(off_history):
    r, _ = off_history
    one_code_path(r, T0 + 120)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"][0].startswith("coverage_map_stale: ") and "not in the branch's history" in p["owed"][0]


# ============================================================================ (d): a changed test file (R31)

def test_d_a_changed_test_file_beside_slice_named_paths_is_scoped_and_runs(stale):
    r, _ = stale
    write(r, {"docs/guide.md": "# guide, revised\n",
              "tests/test_alpha.py": "def test_alpha():\n    assert 1 == 1\n"})
    commit(r, "a document and a test", T0 + 3 * DAY + 60)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py"]
    assert p["always"]["changed_tests"] == ["tests/test_alpha.py"]


# ============================================================================ step 3: what the rule records and reads

def test_the_record_carries_the_tables_state_as_a_field_not_a_reason(stale):
    r, recorded = stale
    slice_only(r, T0 + 3 * DAY + 60)
    p = plan(r)
    assert p["reach"]["table_commit"] == recorded
    assert len(p["reach"]["untrusted"]) == 1 and p["reach"]["untrusted"][0].startswith("coverage_map_stale: ")
    rec = GP.record_payload(p, {"seconds": 1.0, "outcome": "pass", "exit_code": 0}, call_site="merge_gate", events=[])
    assert rec["reach"]["untrusted"] == p["reach"]["untrusted"]
    assert rec["reach"]["table_commit"] == recorded
    assert _table_reasons(rec) == []


def test_a_trusted_tables_record_has_no_untrusted_field(fresh):
    slice_only(fresh, T0 + 120)
    p = plan(fresh)
    assert "untrusted" not in p["reach"]
    rec = GP.record_payload(p, {"seconds": 1.0, "outcome": "pass", "exit_code": 0}, call_site="merge_gate", events=[])
    assert "untrusted" not in rec["reach"]


def test_a_plan_owed_by_conftest_does_not_gain_the_tables_reason(stale):
    r, _ = stale
    write(r, {"docs/guide.md": "# guide, revised\n", "tests/conftest.py": "# shared fixtures\n"})
    commit(r, "a document and a conftest", T0 + 3 * DAY + 60)
    p = plan(r)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"] == ["conftest: tests/conftest.py"]
    assert p["reach"]["untrusted"][0].startswith("coverage_map_stale: ")


def test_a_plan_that_never_reads_the_untrusted_table_adds_no_not_held_files(stale):
    # Planned as before ADDENDUM 32: a test file the stale table does not hold is not added (R31's third clause reads
    # the table). The budget (R56 as amended by SEL-293) is on every plan, and trims nothing here.
    r, _ = stale
    git(r, "checkout", "-q", "main")
    write(r, {"tests/test_new.py": "def test_new():\n    assert True\n"})
    commit(r, "a new test on main", T0 + 3 * DAY + 30)
    git(r, "checkout", "-q", "feat")
    git(r, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")
    slice_only(r, T0 + 3 * DAY + 60)
    p = plan(r, gcfg(budget=BUDGET))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_data.py"]
    assert "not_in_table" not in p["always"]
    assert p["budget"]["left_out"] == []


def test_a_trusted_table_still_adds_not_held_files_and_the_budget(fresh):
    # The control: the same change under a trusted table is planned as ADDENDA 32 and 34 rule.
    git(fresh, "checkout", "-q", "main")
    write(fresh, {"tests/test_new.py": "def test_new():\n    assert True\n"})
    commit(fresh, "a new test on main", T0 + 90)
    git(fresh, "checkout", "-q", "feat")
    git(fresh, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")
    slice_only(fresh, T0 + 120)
    p = plan(fresh, gcfg(budget=BUDGET))
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["always"]["not_in_table"] == ["tests/test_new.py"]
    assert "budget" in p
