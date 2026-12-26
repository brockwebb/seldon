"""REVIEW-021: the tests that show the queued findings F-04 to F-07, red on the reviewed code. Not collected by the suite:

    python -m dotenv -f .env run -- python -m pytest -p tests.conftest <this file> -v

No command of the guard's tests is run: each is text handed to the gate.
"""
import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_worktree as W
from seldon.core import filing as F
from seldon.core import gate_plan as GP
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests.dispatch_scaffold import git, make_project
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401

RESET = {
    "unset": 'unset TMPDIR; pkill -f "$TMPDIR/"',
    "read": 'read TMPDIR < f; pkill -f "$TMPDIR"',
    "printf_v": "printf -v TMPDIR ''; pkill -f \"$TMPDIR\"",
}
SPELLINGS = {
    "zsh_flags": 'kill ${(f)"$(pgrep neo4j)"}',
    "noglob": "noglob pkill neo4j",
    "here_string": 'bash <<< "pkill neo4j"',
    "piped_to_a_shell": 'echo "pkill neo4j" | bash',
    "function_keyword": "function f { pkill neo4j; }; f",
    "repeat": "repeat 2 pkill neo4j",
    "find_exec": "find . -maxdepth 0 -exec pkill neo4j \\;",
    "env_s": 'env -S "pkill neo4j"',
    "sudo_long": "sudo --user root pkill neo4j",
    "timeout_long": "timeout --signal KILL 5 pkill neo4j",
}


@pytest.mark.parametrize("command", RESET.values(), ids=list(RESET))
def test_f04_a_scratch_variable_the_line_has_changed_is_not_the_sessions(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", SPELLINGS.values(), ids=list(SPELLINGS))
def test_f05_a_signal_written_out_on_the_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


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
