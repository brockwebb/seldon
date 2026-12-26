"""REVIEW-021: the tests that show the queued findings F-06 to F-08, red on the reviewed code. Not collected by the suite:

    python -m dotenv -f .env run -- python -m pytest -p tests.conftest <this file> -v

F-04 and F-05 are fixed: their tests are in `tests/test_sel317_the_signal_guard_reads_a_changed_scratch_variable.py` (SEL-317).
"""
import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import filing as F
from seldon.core import gate_plan as GP
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests.dispatch_scaffold import git, make_project
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401


@pytest.mark.parametrize("option", ["-m 'not live'", "-k 'not live'"])
def test_f06_a_gate_command_that_can_deselect_a_whole_file_is_not_derived(option):
    assert GP.derive_test_command(f"python -m pytest tests -q {option}")[0] is None


@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f07_a_commit_that_raises_leaves_no_task_file_in_the_primary(tmp_path, neo4j_driver, dc, monkeypatch):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None)

    def full(*_a, **_k):
        raise OSError("planted: no space left on device")
    monkeypatch.setattr(W, "commit_paths_on_main", full)
    k.end()
    assert not (k.p / KEPT.CHILD).exists()


def test_f08_a_table_refused_by_a_held_index_leaves_the_primary_clean(tmp_path, monkeypatch):
    p = make_project(tmp_path)
    (p / "table.json").write_text("old\n")
    git(p, "add", "--", "table.json")
    git(p, "commit", "-q", "-m", "a table", "--", "table.json")
    built = tmp_path / "built.json"
    built.write_text("new\n")
    real = F.settings
    monkeypatch.setattr(F, "settings", lambda *a, **k: {**real(*a, **k), "index_lock_wait_s": 0})
    (p / ".git" / "index.lock").write_text("")
    sha = git(p, "rev-parse", "HEAD").stdout.strip()
    assert not GATE.commit_table(p, "table.json", built, sha, "the new table")["committed"]
    assert (p / "table.json").read_text() == "old\n"
