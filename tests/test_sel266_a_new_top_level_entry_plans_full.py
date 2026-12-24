"""SEL-266 Part A (filing 12f7057b, squiddy SQ-230 seed S12): a new top-level entry is what no selection can judge
(SEL-293: the plan is bounded and the entry is owed to main's whole run; it was full before).

A test that lists the repository root or the tracked tree (squiddy's `tests/test_sq124_gate_record.py` runs `git
ls-files`) reads the root's listing, which neither the reach table's recorder sees (a non-Python child given no path)
nor `gate_reach.Table.readers` asks for (it adds the listings of the directories above a path, never the root's). So a
branch that adds or removes a top-level entry changes an input no selection can vouch for, and R32 records that in
`owed`: `coverage_forced: new top-level entry <name>`. An edit under an existing top-level entry changes no listing
of the root and plans as before.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.core import gate_plan as GP
from seldon.core import gate_reach as GR

PYTEST = f"{sys.executable} -m pytest -q -p no:cacheprovider -o addopts="
TABLE = "reach/table.json.gz"
FILES = {
    "pkg/__init__.py": "",
    "pkg/mod.py": "def alpha():\n    return 1\n",
    "tests/test_alpha.py": "def test_alpha():\n    assert True\n",
    "tests/test_tree.py": "def test_tree():\n    assert True\n",
    "data/fixture.txt": "one\n",
    "docs/guide.md": "# guide\n",
    "old/notes.txt": "a whole top-level entry the branch removes\n",
    "TOP.txt": "a top-level file\n",
}
UNITS = {
    "tests/test_alpha.py": {"reach": {"pkg/mod.py": ["<module>", "alpha"]}, "seconds": 1.0},
    "tests/test_tree.py": {"reach": {}, "reads": ["data/fixture.txt"], "seconds": 1.0},
}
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


def gcfg(with_table: bool = True) -> dict:
    block = {"slices": [{"name": "documents", "paths": ["docs/**", "**/*.md"], "tests": "none"}],
             "test_command": f"{PYTEST} {{tests}}"}
    if with_table:
        block["coverage_map"] = {"table": TABLE, "copies": {}, "forced": [], "source_readers": {}, "max_age_s": 2 * 86400}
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


def test_a_branch_that_adds_a_new_top_level_directory_is_owed_with_the_reason(repo):
    # Seed S12's shape: a README under a directory main does not have. `**/*.md` is declared `tests: none`, and before
    # SEL-266 the plan was `declared_none` (or, under the table alone, `reach_none`), selecting nothing.
    write(repo, {"newdir/README.md": "# new\n"})
    commit(repo, "new top-level directory", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p
    assert p["owed"][0] == "coverage_forced: new top-level entry newdir"
    assert "coverage_forced: new top-level entry newdir" in p["owed"]


def test_a_new_top_level_file_is_owed(repo):
    write(repo, {"NEWS.txt": "a new top-level file\n"})
    commit(repo, "new top-level file", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p
    assert p["owed"][0] == "coverage_forced: new top-level entry NEWS.txt"


def test_a_new_top_level_entry_is_owed_without_a_reach_table_too(repo):
    # The listing is an input of every test that lists the root whatever selects the tests: a slice's declaration
    # vouches for the paths it names, not for the root's listing.
    write(repo, {"newdir/README.md": "# new\n"})
    commit(repo, "new top-level directory", T0 + 120)
    p = plan(repo, gcfg(with_table=False))
    assert p["tier"] == GP.TIER_SCOPED, p
    assert p["owed"][0] == "coverage_forced: new top-level entry newdir"


def test_an_edit_under_an_existing_top_level_directory_plans_as_before(repo):
    write(repo, {"data/fixture.txt": "two\n", "docs/more.md": "# more\n"})
    commit(repo, "edits under existing entries", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p["reasons"]
    assert p["tests"] == ["tests/test_tree.py"]
    assert not any("new top-level entry" in r for r in p["owed"])


def test_a_branch_that_removes_a_whole_top_level_entry_is_owed(repo):
    git(repo, "rm", "-q", "-r", "old")
    commit(repo, "remove a top-level directory", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p
    assert p["owed"][0] == "coverage_forced: new top-level entry old"


def test_a_removed_top_level_file_is_owed(repo):
    git(repo, "rm", "-q", "TOP.txt")
    commit(repo, "remove a top-level file", T0 + 120)
    p = plan(repo)
    assert p["tier"] == GP.TIER_SCOPED, p
    assert p["owed"][0] == "coverage_forced: new top-level entry TOP.txt"


def test_removing_one_file_of_an_entry_that_stays_plans_as_before(repo):
    write(repo, {"old/more.txt": "the entry stays\n"})
    commit(repo, "a second file under old/", T0 + 90)
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", "feat")
    git(repo, "checkout", "-q", "feat")
    git(repo, "rm", "-q", "old/notes.txt")
    commit(repo, "remove one file of old/", T0 + 120)
    p = plan(repo)
    assert not any("new top-level entry" in r for r in p["owed"]), p["owed"]


def test_an_entry_main_gained_after_the_fork_is_not_new(repo):
    # The comparison is against main (the base), not the fork: an entry main already has is no change to its listing.
    git(repo, "checkout", "-q", "main")
    write(repo, {"later/file.txt": "main took this\n"})
    commit(repo, "main gains later/", T0 + 90)
    git(repo, "checkout", "-q", "feat")
    git(repo, "merge", "-q", "--ff-only", "main")
    write(repo, {"later/file.txt": "the branch edits it\n"})
    commit(repo, "edit under later/", T0 + 120)
    p = plan(repo)
    assert not any("new top-level entry" in r for r in p["owed"]), p["owed"]


def test_the_rule_names_each_new_entry_once(repo):
    write(repo, {"newdir/a.txt": "a\n", "newdir/b.txt": "b\n"})
    commit(repo, "two files under one new entry", T0 + 120)
    p = plan(repo)
    assert [r for r in p["owed"] if "new top-level entry" in r] == ["coverage_forced: new top-level entry newdir"]
