"""SEL-171: the merge gate selects tests for a code change from the recorded reach table (AD-034 ADDENDUM 32, amending
AD-034-R30 to R32).

`cc_tasks/2026-12-06_SEL-171_the_merge_gate_selects_tests_for_a_code_change_from_the_recorded_reach_table_as_sel169s_note_sets_out.md`
Part A step 2 names six behaviours, each a test below, written before the planner was built and shown red on main:
a change inside one function plans only the test files the table says executed it; a module-level change plans by
names; a path in the forced set plans everything; a test file the table does not hold is always planned; the tests
that failed last time are always planned; a table older than the code it describes plans everything. The rest pin the
edges the addendum rules on (drift since the table, source readers, measured reads, a missing or mis-declared table,
the record) and seldon's own switch-on (Part B). No Neo4j: every repository is a temporary git checkout.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR
from seldon.core.events import make_event

PY = sys.executable
PYTEST = f"{PY} -m pytest -q -p no:cacheprovider -o addopts="
ROOT = Path(__file__).resolve().parents[1]
DAY = 86400

MOD = '''"""The module under test."""
LIMIT = 3


def alpha():
    return 1


def beta():
    return LIMIT + 1


def gamma():
    return 0
'''
OTHER = '''from pkg import mod


def delta():
    return mod.LIMIT
'''
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": MOD,
    "pkg/other.py": OTHER,
    "tests/test_alpha.py": "def test_alpha():\n    assert True\n",
    "tests/test_beta.py": "def test_beta():\n    assert True\n",
    "tests/test_import.py": "def test_import():\n    assert True\n",
    "tests/test_reader.py": "def test_reader():\n    assert True\n",
    "tests/test_delta.py": "def test_delta():\n    assert True\n",
    "tests/test_data.py": "def test_data():\n    assert True\n",
    "data/fixture.txt": "one\n",
    "data/unread.txt": "nobody reads this\n",
    "docs/guide.md": "# guide\n",
    "reach/recorder/hook.py": "# the recorder\n",
    ".gitignore": "__pycache__/\n",
}
#: What each test file executed and read when the table was recorded (the fixture's stand-in for a recording).
UNITS = {
    "tests/test_alpha.py": {"reach": {"pkg/mod.py": ["<module>", "alpha"]}, "seconds": 5.0},
    "tests/test_beta.py": {"reach": {"pkg/mod.py": ["<module>", "beta"]}, "seconds": 5.0},
    "tests/test_import.py": {"reach": {"pkg/mod.py": ["<module>"]}, "seconds": 1.0},
    "tests/test_reader.py": {"reach": {"pkg/mod.py": ["<module>"]}, "seconds": 2.0},
    "tests/test_delta.py": {"reach": {"pkg/mod.py": ["<module>"], "pkg/other.py": ["<module>", "delta"]},
                            "seconds": 3.0},
    "tests/test_data.py": {"reach": {}, "reads": ["data/fixture.txt"], "seconds": 1.0},
}
TABLE = "reach/table.json.gz"
COPIES = {"plugin_copy.py": "pkg/other.py"}


def git(cwd: Path, *args: str, env: dict | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                       env={**os.environ, **(env or {})})
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.strip()


def write(root: Path, files: dict) -> None:
    for rel, text in files.items():
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")


def commit(root: Path, msg: str, when: int | None = None) -> str:
    git(root, "add", "-A")
    env = {}
    if when is not None:
        stamp = f"@{when} +0000"
        env = {"GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp}
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg, env=env)
    return git(root, "rev-parse", "HEAD")


def cmap(**over) -> dict:
    m = {"table": TABLE, "copies": dict(COPIES), "forced": ["reach/recorder/**"],
         "source_readers": {"tests/test_reader.py": ["pkg/other.py"]}, "max_age_s": 2 * DAY}
    m.update(over)
    return m


def gcfg(**over) -> dict:
    block = {"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
             "test_command": f"{PYTEST} {{tests}}", "coverage_map": cmap(**over)}
    return GP.load_gate_config(block, f"{PYTEST} tests")


T0 = 1_780_000_000


@pytest.fixture
def repo(tmp_path) -> Path:
    """main: the code at T0 (`recorded`), then the table describing it; the branch `feat` forks from there."""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    git(r, "config", "user.email", "t@t")
    git(r, "config", "user.name", "t")
    write(r, FILES)
    recorded = commit(r, "code", T0)
    GR.write_table(r / TABLE, commit=recorded, recorder=GR.recorder_version(), copies=COPIES, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="the test fixture")
    commit(r, "table", T0 + 60)
    git(r, "checkout", "-q", "-b", "feat")
    return r


def plan(r: Path, cfg: dict | None = None, events: list | None = None) -> dict:
    return GP.plan(r, cfg or gcfg(), base="main", gate_command=f"{PYTEST} tests", events=events or [],
                   branch="feat")


def edit(r: Path, rel: str, old: str, new: str) -> None:
    f = r / rel
    text = f.read_text(encoding="utf-8")
    assert old in text, (rel, old)
    f.write_text(text.replace(old, new, 1), encoding="utf-8")


# ======================================================================== Part A step 2: the six named behaviours

def test_a_change_inside_one_function_plans_only_the_test_files_that_executed_it(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py"]
    assert p["selection"] == GR.KIND
    assert p["reach"]["paths"]["pkg/mod.py"]["by"] == ["functions"]


def test_a_module_level_change_plans_by_the_names_its_statement_binds(repo):
    # LIMIT is loaded by beta (same file) and by delta (pkg/other.py imports pkg.mod); the cheapest test file that ran
    # the module's import-time block (test_import, 1 s) runs too, so a broken import is seen. alpha's tests are not
    # selected: alpha does not load LIMIT.
    edit(repo, "pkg/mod.py", "LIMIT = 3\n", "LIMIT = 4\n")
    commit(repo, "limit", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_beta.py", "tests/test_delta.py", "tests/test_import.py"]
    assert p["reach"]["paths"]["pkg/mod.py"]["by"] == ["names"]


def test_a_module_level_side_effect_plans_every_importer(repo):
    edit(repo, "pkg/mod.py", "LIMIT = 3\n", "LIMIT = 3\nprint('loaded')\n")
    commit(repo, "side effect", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py", "tests/test_beta.py", "tests/test_delta.py",
                          "tests/test_import.py", "tests/test_reader.py"]
    assert p["reach"]["paths"]["pkg/mod.py"]["by"] == ["side_effect"]


@pytest.mark.parametrize("path", ["reach/recorder/hook.py", TABLE])
def test_a_path_in_the_forced_set_plans_a_bounded_set(repo, path):
    # The declared forced globs, and the table itself: a changed table is not yet a verified one.
    f = repo / path
    f.write_bytes(f.read_bytes() + (b"\n# changed\n" if path.endswith(".py") else b""))
    if path == TABLE:
        GR.write_table(f, commit=git(repo, "rev-parse", "HEAD~1"), recorder="other", copies=COPIES,
                       code_roots=["pkg", "tests"], test_roots=["tests"], units=UNITS, source="re-recorded")
    commit(repo, "forced", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED
    assert f"coverage_forced: {path}" in p["owed"]


def test_a_test_file_the_table_does_not_hold_is_always_planned(repo):
    git(repo, "checkout", "-q", "main")
    write(repo, {"tests/test_new.py": "def test_new():\n    assert True\n"})
    commit(repo, "a new test on main", T0 + 90)
    git(repo, "checkout", "-q", "feat")
    git(repo, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py", "tests/test_new.py"]
    assert p["always"]["not_in_table"] == ["tests/test_new.py"]


def test_the_tests_that_failed_last_time_are_always_planned(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    ev = make_event(GP.EVENT_GATE_RUN, "t", "accepted", {"tier": "scoped", "outcome": "fail", "call_site": "cli",
                                                         "failed_files": ["tests/test_beta.py"]})
    p = plan(repo, events=[ev])
    assert p["tests"] == ["tests/test_alpha.py", "tests/test_beta.py"]
    assert p["always"]["last_failed"] == ["tests/test_beta.py"]


def test_a_table_older_than_the_code_it_describes_still_selects(repo):
    # main moves on three days past the table's commit; max_age_s is two days.
    git(repo, "checkout", "-q", "main")
    write(repo, {"docs/later.md": "# later\n"})
    commit(repo, "main moves on", T0 + 3 * DAY)
    git(repo, "checkout", "-q", "feat")
    git(repo, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 3 * DAY + 60)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED and p["tests"] == ["tests/test_alpha.py"]
    assert p["owed"][0].startswith("coverage_map_stale: ")
    assert "max_age_s" in p["owed"][0]


# ======================================================================== the edges the addendum rules on

def test_a_table_recorded_on_a_commit_outside_the_branchs_history_plans_a_bounded_set(repo):
    git(repo, "checkout", "-q", "-b", "elsewhere", "main~1")
    write(repo, {"docs/x.md": "# x\n"})
    other = commit(repo, "elsewhere", T0 + 30)
    git(repo, "checkout", "-q", "feat")
    GR.write_table(repo / TABLE, commit=other, recorder=GR.recorder_version(), copies=COPIES, code_roots=["pkg", "tests"],
                   test_roots=["tests"], units=UNITS, source="recorded on another branch")
    # The table change itself is forced. SEL-209R2 (AD-034 ADDENDUM 37, Amendment 37.1 of R32): no other path reaches
    # the table, so its staleness is recorded as the plan's `reach.untrusted` field, not as a cause in `owed`.
    # tests/test_sel209_an_untrusted_table_makes_whole_only_a_change_it_plans.py holds the off-history table with a code
    # path, where it is a cause in `owed` too.
    commit(repo, "foreign table", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"] == [f"coverage_forced: {TABLE}"]
    assert any(r.startswith("coverage_map_stale: ") and "not in the branch's history" in r
               for r in p["reach"]["untrusted"])


def test_a_function_main_added_after_the_table_plans_every_importer(repo):
    git(repo, "checkout", "-q", "main")
    edit(repo, "pkg/mod.py", "def gamma():\n", "def zeta():\n    return alpha()\n\n\ndef gamma():\n")
    commit(repo, "zeta on main after the table", T0 + 90)
    git(repo, "checkout", "-q", "feat")
    git(repo, "-c", "core.hooksPath=/dev/null", "rebase", "-q", "main")
    edit(repo, "pkg/mod.py", "    return alpha()\n", "    return alpha() + 1\n")
    commit(repo, "zeta", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_alpha.py", "tests/test_beta.py", "tests/test_delta.py",
                          "tests/test_import.py", "tests/test_reader.py"]
    assert p["reach"]["widened"] == ["pkg/mod.py:zeta"]


def test_a_function_new_on_the_branch_selects_through_its_changed_caller(repo):
    edit(repo, "pkg/mod.py", "def alpha():\n    return 1\n",
         "def helper():\n    return 1\n\n\ndef alpha():\n    return helper()\n")
    commit(repo, "helper", T0 + 120)
    p = plan(repo)
    assert p["tests"] == ["tests/test_alpha.py"]
    assert p["reach"]["widened"] == []


def test_a_function_no_test_executed_selects_nothing(repo):
    edit(repo, "pkg/mod.py", "    return 0\n", "    return -1\n")
    commit(repo, "gamma", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == []
    assert p["reason"].startswith("reach_none")


def test_a_comment_only_change_selects_nothing(repo):
    edit(repo, "pkg/mod.py", "def alpha():\n", "def alpha():\n    # why it returns one\n")
    commit(repo, "comment", T0 + 120)
    p = plan(repo)
    assert p["tests"] == []
    assert p["reach"]["paths"]["pkg/mod.py"]["skipped"] == 1


def test_a_declared_source_reader_runs_when_the_module_it_reads_changes(repo):
    edit(repo, "pkg/other.py", "    return mod.LIMIT\n", "    return mod.LIMIT + 0\n")
    commit(repo, "delta", T0 + 120)
    p = plan(repo)
    assert p["tests"] == ["tests/test_delta.py", "tests/test_reader.py"]
    assert "source_reader" in p["reach"]["paths"]["pkg/other.py"]["by"]


def test_a_non_code_path_no_slice_names_selects_the_test_files_that_read_it(repo):
    write(repo, {"data/fixture.txt": "two\n", "data/unread.txt": "still nobody\n"})
    commit(repo, "data", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_data.py"]
    assert p["unmatched"] == []
    assert p["reach"]["paths"]["data/fixture.txt"]["by"] == ["reads"]
    assert p["reach"]["paths"]["data/unread.txt"]["by"] == ["unread"]


def test_without_a_coverage_map_an_unmatched_code_path_is_bounded_and_owed(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    cfg = GP.load_gate_config({"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
                               "test_command": f"{PYTEST} {{tests}}"}, f"{PYTEST} tests")
    p = plan(repo, cfg)
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"] == ["unmatched: pkg/mod.py"]
    assert "selection" not in p and "reach" not in p


def test_a_missing_table_plans_a_bounded_set(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    p = plan(repo, gcfg(table="reach/absent.json.gz"))
    assert p["tier"] == GP.TIER_SCOPED
    assert p["owed"][0] == "coverage_map_missing: reach/absent.json.gz"


def test_a_table_recorded_with_other_copies_still_selects(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    p = plan(repo, gcfg(copies={}))
    assert p["tier"] == GP.TIER_SCOPED and p["tests"] == ["tests/test_alpha.py"]
    assert p["owed"][0].startswith("coverage_map_stale: ") and "copies" in p["owed"][0]


def test_the_record_names_the_selection_and_the_table(repo):
    edit(repo, "pkg/mod.py", "    return 1\n", "    return 11\n")
    commit(repo, "alpha", T0 + 120)
    p = plan(repo)
    rec = GP.record_payload(p, {"seconds": 1.0, "outcome": "pass", "exit_code": 0}, call_site="cli", events=[])
    assert rec["selection"] == GR.KIND
    assert rec["reach"]["table_commit"] == git(repo, "rev-parse", "main~1")
    assert rec["tests"] == ["tests/test_alpha.py"]


@pytest.mark.parametrize("bad, word", [
    ({"table": TABLE}, "missing key"),
    ({**cmap(), "extra": 1}, "unknown key"),
    ({**cmap(), "max_age_s": 0}, "max_age_s"),
    ({**cmap(), "table": "/abs.json.gz"}, "repository-relative"),
    ({**cmap(), "source_readers": {"tests/test_reader.py": []}}, "source_readers"),
    ({**cmap(), "copies": {"a/b.py": "pkg/mod.py"}}, "bare file name"),
])
def test_a_mis_declared_coverage_map_is_refused_at_load(bad, word):
    with pytest.raises(GP.GateConfigError, match=word):
        GP.load_gate_config({"slices": [{"name": "documents", "paths": ["docs/**"], "tests": "none"}],
                             "test_command": f"{PYTEST} {{tests}}", "coverage_map": bad}, f"{PYTEST} tests")


def test_a_coverage_map_without_slices_is_planned():
    cfg = GP.load_gate_config({"test_command": f"{PYTEST} {{tests}}", "coverage_map": cmap()}, f"{PYTEST} tests")
    assert cfg["slices"] == [] and GP.declared(cfg)


# ======================================================================== Part B: seldon's own switch-on

def _seldon_map() -> dict:
    doc = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))
    d = doc["dispatch"]
    return GP.load_gate_config(d["gate"], d["gate_command"])["coverage_map"]


def test_seldon_names_a_readable_table_recorded_with_its_declared_copies():
    m = _seldon_map()
    assert m is not None, "seldon.yaml's dispatch.gate.coverage_map is none"
    t = GR.read_table(ROOT / m["table"])
    assert t.copies == m["copies"]
    assert subprocess.run(["git", "merge-base", "--is-ancestor", t.commit, "HEAD"], cwd=ROOT).returncode == 0
    assert len(t.units) >= 300


def test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader():
    # Note section 7 (d): a test that reads code as text is named, so that a change to that code selects it from the
    # reader's merge on. Since SEL-274 the recorder sees every such read, by getsource or not, once the table is
    # re-recorded (tests/test_sel274_a_gate_counts_only_what_ran.py); this list covers the time before that.
    readers = _seldon_map()["source_readers"]
    found = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tests").glob("test_*.py")
                   if re.search(r"\binspect\.getsource\(", p.read_text(encoding="utf-8")))
    assert found, "the scan found no reader: the pattern no longer matches how the suite reads source"
    missing = [f for f in found if f not in readers]
    assert not missing, f"read source as text but are not in coverage_map.source_readers: {missing}"
    # SEL-259: a reader may read test files as text (this test does), so a glob names code or test files.
    named = [str(p.relative_to(ROOT)) for p in [*(ROOT / "seldon").rglob("*.py"), *(ROOT / "tests").rglob("*.py")]]
    for t, globs in readers.items():
        assert (ROOT / t).is_file(), t
        for g in globs:
            assert any(GP.glob_match(p, g) for p in named), (t, g)
    # This test reads every test file as text: declared over them, it runs whenever one is added or changed (SEL-259),
    # so a new reader is refused at its own gate and not at the next scheduled run on main.
    assert readers.get(str(Path(__file__).relative_to(ROOT))) == ["tests/test_*.py"]


def test_the_converter_names_the_recorders_roots():
    # make_table.py restates reach_run.CODE_DIRS (importing reach_run reads its settings at import): keep them in step,
    # or the planner would treat code the recorder never measured as code the table can speak for.
    import ast
    tools = ROOT / "docs" / "evidence"
    src = (tools / "sel163" / "tools" / "reach_run.py").read_text(encoding="utf-8")
    dirs = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "CODE_DIRS")
    conv = (tools / "sel171" / "tools" / "make_table.py").read_text(encoding="utf-8")
    roots = next(ast.literal_eval(n.value) for n in ast.parse(conv).body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "CODE_ROOTS")
    assert sorted(dirs) == sorted(roots)
    t = GR.read_table(ROOT / _seldon_map()["table"])
    assert sorted(t.code_roots) == sorted(dirs)
