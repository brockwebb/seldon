"""SEL-318 (REVIEW-021 F-06 to F-08): a commit that fails leaves the primary as it was, and a gate whose chosen files are
all deselected is not red.

`cc_tasks/2026-12-26_SEL-318_a_failed_commit_leaves_the_primary_clean_and_a_gate_that_deselects_a_file_is_not_red.md`.
The `test_f0N_...` tests are the review's; F-06's runs a real gate, because exit 5 is read and the command still derived.
"""
from __future__ import annotations

import os
import shlex
import sys

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import adopt
from seldon.core import dispatch as D
from seldon.core import filing as F
from seldon.core import gate_plan as GP
from seldon.core import kept_events as K
from seldon.core.artifacts import create_artifact
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests.dispatch_scaffold import TASK_BODY, git, make_project
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401

PYTEST = f"{shlex.quote(sys.executable)} -m pytest"
LIVE = "import pytest\n\n\n@pytest.mark.live\ndef test_live():\n    assert {}\n"
PLAIN = "def test_plain():\n    assert {}\n"


# ============================================================== F-06: every test of the chosen files is deselected

@pytest.fixture
def suite(tmp_path):
    p = tmp_path / "proj"
    (p / "tests").mkdir(parents=True)
    (p / "pytest.ini").write_text("[pytest]\nmarkers =\n    live: needs a network\n")
    (p / "tests" / "test_live.py").write_text(LIVE.format(True))
    (p / "tests" / "test_plain.py").write_text(PLAIN.format(True))
    git(p, "init", "-q", "-b", "main")
    git(p, "config", "user.email", "t@example.invalid")
    git(p, "config", "user.name", "t")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "suite")
    return p


def gate(p, command, files, block=None):
    """The merge gate's own runner on `files`."""
    cfg = GP.load_gate_config(block, command)
    assert GP.declared(cfg), cfg["unbounded"]
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    # The gate's pytest is its own: nothing this suite's run was given reaches it.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    return GP.run(p, GP.alone_plan(p, sha, files, "main", "a test"), cfg, gate_command=command, timeout_s=120,
                  log_path=p.parent / "gate.log", primary=p, env=env)


@pytest.mark.parametrize("option", ["-m 'not live'", "-k 'not live'", "-qm 'not live'", "-k'not live'",
                                    "-o addopts='-m \"not live\"'"])
def test_f06_a_gate_whose_chosen_file_is_none_collected_is_not_red(suite, option):
    got = gate(suite, f"{PYTEST} tests -q -p no:cacheprovider {option}", ["tests/test_live.py"])
    assert got["ok"] and got["outcome"] == GP.OUTCOME_PASS and got["exit_code"] == 0, got["tail"]
    assert got["steps"][0]["none_collected"] is True, "the record says that nothing ran"


def test_the_command_adoption_writes_is_read_as_the_derived_one(suite):
    command = f"{PYTEST} tests -q -p no:cacheprovider -m 'not live'"
    assert gate(suite, command, ["tests/test_live.py"], adopt.gate_block(command))["ok"]


def test_a_failing_test_beside_a_deselected_file_is_red(suite):
    (suite / "tests" / "test_plain.py").write_text(PLAIN.format(False))
    got = gate(suite, f"{PYTEST} tests -q -p no:cacheprovider -m 'not live'", ["tests/test_live.py", "tests/test_plain.py"])
    assert not got["ok"] and got["exit_code"] == 1 and got["failed_files"] == ["tests/test_plain.py"]
    (suite / "tests" / "test_live.py").write_text("import no_such_module\n")
    got = gate(suite, f"{PYTEST} tests -q -p no:cacheprovider -m 'not live'", ["tests/test_live.py"])
    assert not got["ok"], "a file that cannot be collected is no deselected one"


@pytest.mark.parametrize("command, block", [
    (f"{PYTEST} tests -q -p no:cacheprovider", None),
    (f"{PYTEST} tests -q -p no:cacheprovider", {"test_command": PYTEST + " {tests} -q -p no:cacheprovider -m 'not live'"}),
], ids=["no_such_option", "the_projects_own_command"])
def test_exit_5_stays_red_where_the_derived_command_does_not_explain_it(suite, command, block):
    (suite / "tests" / "test_empty.py").write_text("")
    got = gate(suite, command, ["tests/test_empty.py"], block)
    assert not got["ok"] and got["exit_code"] == 5


@pytest.mark.parametrize("command, says", [
    ("python -m pytest tests", False), ("python -m pytest tests -p no:mark -n 4 -rfE", False),
    ("python -m pytest tests --maxfail=2 --markers", False), ("python -m pytest -m slow tests", True),
    ("python -m pytest tests -xk slow", True), ("PYTEST_ADDOPTS='-q -m slow' pytest tests", True),
])
def test_which_commands_can_deselect(command, says):
    assert GP.derive_test_command(command)[0] is not None
    assert GP.can_deselect(command) is says


# ============================================================================ F-07: a kept session's registered task

def _full(*_a, **_k):
    raise OSError("planted: no space left on device")


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f07_a_commit_that_raises_leaves_no_task_file_in_the_primary(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None)
    monkeypatch.setattr(W, "commit_paths_on_main", _full)
    k.end()
    assert not (k.p / KEPT.CHILD).exists()
    (rec,) = KEPT._records(k.p)
    (row,) = rec["not_landed"]
    assert row["task_id"] == k.child and row["why"] == K.STEP_RAISED and "no space left" in row["stderr"]


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_a_raise_after_the_file_is_staged_leaves_the_index_clean(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None)
    real = F.git_index_waiting

    def commit_raises(project_dir, *args, **kw):
        if args[0] == "commit":
            _full()
        return real(project_dir, *args, **kw)
    k.move("in_progress", "blocked", block_reason="dispatcher: stop_gate_unpassed")
    with monkeypatch.context() as m:
        m.setattr(F, "git_index_waiting", commit_raises)
        k.reconcile()
    assert not (k.p / KEPT.CHILD).exists() and KEPT.CHILD not in k.clean()


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
@pytest.mark.parametrize("parent_ends", ["blocked", "withdrawn"])
def test_a_later_task_that_raises_keeps_what_was_done_before_it_on_record(tmp_path, neo4j_driver, dc, monkeypatch,  # noqa: F811
                                                                          parent_ends):
    """Three tasks registered on the kept branch; the second raises. The first and the third are on the one record."""
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None)
    ids, rels = [k.child], [KEPT.CHILD]
    for stem in ("sel318_second", "sel318_third"):
        rel = f"cc_tasks/{stem}.md"
        (k.wt / rel).write_text(TASK_BODY.format(stem=stem, extra=""))
        ids.append(create_artifact(
            project_dir=k.wt, driver=neo4j_driver, database=KEPT.DB, domain_config=dc, artifact_type="ResearchTask",
            properties={"description": "found by the session", "name": stem, "source_file": rel}, actor="cc",
            authority="accepted", session_id=KEPT.SESSION))
        rels.append(rel)
        git(k.wt, "add", "--", rel)
        git(k.wt, "commit", "-q", "-m", stem, "--", rel)
    KEPT._commit_store(k.wt)
    bring, state_of = W._bring_to_main, W.S._state_of

    def second_raises(project_dir, branch, paths, message):
        return _full() if rels[1] in paths else bring(project_dir, branch, paths, message)

    def second_unread(driver, database, tid):
        return _full() if tid == ids[1] else state_of(driver, database, tid)
    if parent_ends == "blocked":
        monkeypatch.setattr(W, "_bring_to_main", second_raises)
    else:
        monkeypatch.setattr(W.S, "_state_of", second_unread)
    k.end(parent_ends)
    (rec,) = KEPT._records(k.p)
    assert "error" not in rec
    done = rec["landed" if parent_ends == "blocked" else "withdrawn"]
    assert [r["task_id"] for r in done] == [ids[0], ids[2]]
    assert [(r["task_id"], r["path"], r["why"]) for r in rec["not_landed"]] == [(ids[1], rels[1], K.STEP_RAISED)]


# ====================================================================================== F-08: the reach table

@pytest.fixture
def tabled(tmp_path):
    p = make_project(tmp_path)
    (p / "table.json").write_text("old\n")
    git(p, "add", "--", "table.json")
    git(p, "commit", "-q", "-m", "a table", "--", "table.json")
    built = tmp_path / "built.json"
    built.write_text("new\n")
    return p, built, git(p, "rev-parse", "HEAD").stdout.strip()


def test_f08_a_table_refused_by_a_held_index_leaves_the_primary_clean(tabled, monkeypatch):
    p, built, sha = tabled
    real = F.settings
    monkeypatch.setattr(F, "settings", lambda *a, **k: {**real(*a, **k), "index_lock_wait_s": 0})
    (p / ".git" / "index.lock").write_text("")
    assert not GATE.commit_table(p, "table.json", built, sha, "the new table")["committed"]
    assert (p / "table.json").read_text() == "old\n"


@pytest.mark.parametrize("table, before", [("table.json", "old\n"), ("first.json", None)], ids=["replaced", "new"])
@pytest.mark.parametrize("staged", [False, True])
def test_a_table_whose_commit_raises_leaves_the_primary_clean(tabled, monkeypatch, table, before, staged):
    p, built, sha = tabled

    def raises(project_dir, paths, message):
        if staged:
            git(project_dir, "add", "--", *paths)
        _full()
    monkeypatch.setattr(D, "commit_paths", raises)
    was = git(p, "status", "--porcelain").stdout
    with pytest.raises(OSError, match="no space left"):
        GATE.commit_table(p, table, built, sha, "the new table")
    assert ((p / table).read_text() if (p / table).exists() else None) == before
    assert git(p, "status", "--porcelain").stdout == was


def test_a_table_whose_commit_landed_and_then_raised_stays_landed(tabled, monkeypatch):
    """A hook that prints bytes git's reader cannot decode raises after the commit is made."""
    p, built, sha = tabled
    real = D.commit_paths

    def lands_then_raises(*a, **k):
        assert real(*a, **k)["committed"]
        _full()
    monkeypatch.setattr(D, "commit_paths", lands_then_raises)
    was = git(p, "status", "--porcelain").stdout
    with pytest.raises(OSError):
        GATE.commit_table(p, "table.json", built, sha, "the new table")
    assert (p / "table.json").read_text() == "new\n" and git(p, "status", "--porcelain").stdout == was
