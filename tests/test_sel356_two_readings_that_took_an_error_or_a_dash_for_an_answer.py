"""SEL-356 (REVIEW-025 F-04, F-06): two readings that took something else for an answer.

F-04: a cut-over commit git cannot show was read as one that did not cut over. F-06: bash takes its long options with one
dash too, and the signal guard read such a word as letters.

**No shell command below is run.** Each is text handed to the tool gate, which reads it and answers.
"""
from __future__ import annotations

import subprocess

import pytest

from seldon.core import event_ref as ER
from seldon.core import events as EV
from tests.dispatch_scaffold import git, make_project
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_an_ignored_event_store_keeps_its_sessions_lines import _seeded
from tests.test_sel103_cut_over import _cut


# ---------------------------------------------------------------- F-04: an unreadable commit is not "no cut-over"

def _runner(p):
    def run(*args):
        done = subprocess.run(["git", *args], cwd=p, capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr
    return run


def _rev(p, name: str) -> str:
    return git(p, "rev-parse", name).stdout.strip()


def _lose(p, name: str) -> None:
    """Take one loose object out of the repository, as a damaged or partial copy lacks it."""
    sha = _rev(p, name)
    (p / ".git" / "objects" / sha[:2] / sha[2:]).unlink()


def test_f04_a_cut_over_commit_git_cannot_show_is_not_read_as_no_cut_over():
    def git_(*args):
        if args[0] == "log":
            return 0, f"{'a' * 40} {EV.CUT_OVER_SUBJECT}\n", ""
        return 128, "", "fatal: unable to read tree"
    with pytest.raises(EV.EventStoreConfigError):
        EV.cut_over_commit(git_)


@pytest.mark.parametrize("lost", ["HEAD:seldon.yaml", "HEAD^:seldon.yaml", "HEAD^{tree}", "HEAD^^{tree}"],
                         ids=["its_config", "its_parents_config", "its_tree", "its_parents_tree"])
def test_f04_an_object_git_lacks_makes_the_answer_unknown(tmp_path, lost):
    """The store git ignored leaves the cut-over's commit as its only trace: read as none, a new empty store is made."""
    p = _seeded(tmp_path)
    assert _cut(p).exit_code == 0
    assert EV._history_elsewhere(p)
    _lose(p, lost)
    with pytest.raises(EV.EventStoreConfigError):
        EV.cut_over_commit(_runner(p))


def test_git_never_packs_a_fixtures_repository_by_itself(tmp_path, monkeypatch):
    """SEL-387: `_lose` removes an object by its path, and git's own upkeep after a commit or a push could have packed it
    first. Here git is told to repack every time, and in the foreground, so that a pack is there to be seen. A config file
    says it, since git does not hand `GIT_CONFIG_COUNT` on to the receiving side of a push."""
    forced = tmp_path / "forced.gitconfig"
    forced.write_text("[maintenance]\n\tautoDetach = false\n[maintenance \"geometric-repack\"]\n\tauto = -1\n",
                      encoding="utf-8")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(forced))
    p = make_project(tmp_path)
    git(p, "commit", "-q", "--allow-empty", "-m", "one more")
    git(p, "push", "-q")
    sha = _rev(p, "HEAD")
    for objects in (p / ".git" / "objects", tmp_path / "origin.git" / "objects"):
        assert (objects / sha[:2] / sha[2:]).is_file(), f"{objects}: the commit is not a loose object"
        assert list(objects.glob("pack/*.pack")) == [], f"{objects}: git packed it"


def _repo(p, *configs):
    """A repository with one commit per config, each with the cut-over's subject. None: the commit holds no seldon.yaml."""
    p.mkdir()
    git(p, "init", "-q", "-b", "main")
    for text in configs:
        cfg = p / "seldon.yaml"
        cfg.unlink(missing_ok=True)
        if text is not None:
            cfg.write_text(text, encoding="utf-8")
        git(p, "add", "-A")
        git(p, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty",
            "-m", EV.CUT_OVER_SUBJECT)
    return p


TREE = "event_store: {placement: working_tree}\n"
COMMON = "event_store: {placement: common_dir}\n"


@pytest.mark.parametrize("configs", [(None,), (TREE, None)], ids=["root", "later"])
def test_a_readable_commit_that_holds_no_config_did_not_cut_over(tmp_path, configs):
    assert EV.cut_over_commit(_runner(_repo(tmp_path / "r", *configs))) is None


def test_a_readable_parent_that_holds_no_config_set_no_placement(tmp_path):
    p = _repo(tmp_path / "r", None, COMMON)
    assert EV.cut_over_commit(_runner(p)) == _rev(p, "HEAD")


def test_a_root_commit_that_holds_the_placement_set_it(tmp_path):
    """It has no parent, so nothing came before it: the placement is its own."""
    p = _repo(tmp_path / "r", COMMON)
    assert EV.cut_over_commit(_runner(p)) == _rev(p, "HEAD")


def test_a_parent_a_shallow_clone_lacks_makes_the_answer_unknown(tmp_path):
    """The commit names a parent the clone does not hold, so git cannot say what it changed. The message says how to get it."""
    p = _repo(tmp_path / "r", TREE, COMMON)
    git(tmp_path, "clone", "-q", "--depth", "1", p.as_uri(), "shallow")
    with pytest.raises(EV.EventStoreConfigError, match="git fetch --unshallow"):
        EV.cut_over_commit(_runner(tmp_path / "shallow"))
    git(tmp_path / "shallow", "fetch", "-q", "--unshallow")
    assert EV.cut_over_commit(_runner(tmp_path / "shallow")) == _rev(p, "HEAD")


def test_both_callers_pass_the_unknown_on(tmp_path):
    p = _seeded(tmp_path)
    assert _cut(p).exit_code == 0
    _lose(p, "HEAD:seldon.yaml")
    with pytest.raises(EV.EventStoreConfigError, match="cannot tell whether"):
        EV._history_elsewhere(p)
    with pytest.raises(ER.CutOverRefused, match="cannot tell whether"):
        ER._back_ignored(p, EV.EVENTS_FILENAME)


# ---------------------------------------------------------------- F-06: bash takes its long options with one dash too

@pytest.mark.parametrize("command", [
    "bash -rcfile /dev/null -c 'pkill claude'",
    "bash -rcfile /dev/null <<< 'pkill -f pytest'",
    "bash -init-file /dev/null <<< 'pkill -f pytest'",
    "echo 'pkill -f pytest' | sh -init-file /dev/null",
])
def test_f06_a_long_option_with_one_dash_is_read_as_the_shell_reads_it(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", [
    "sh -init-file /dev/null -c 'pkill claude'",
    "bash --norc -rcfile /dev/null -c 'pkill claude'",
    "bash -rcfile /dev/null -norc -e -c 'pkill claude'",
    "bash -noprofile -rcfile /dev/null -eo pipefail <<< 'pkill -f pytest'",
    # refused before too, and still
    "bash -norc -c 'pkill claude'",
    "bash -norc <<< 'pkill -f pytest'",
    "bash -posix -c 'pkill claude'",
    # after a short option bash reads the word as letters, and its `c` is `-c`: FILE's place is the script's
    "bash -e -rcfile 'pkill claude'",
])
def test_the_same_reading_met_another_way(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", [
    # a harmless script
    "bash -rcfile /dev/null -c 'echo kill'",
    "bash -rcfile /dev/null <<< 'echo kill'",
    "sh -init-file /dev/null <<< 'echo kill'",
    "bash -norc -c 'echo kill'",
    # a script file after the value: what comes on stdin is its input, not its script
    "bash -rcfile /dev/null run.sh <<< 'pkill -f pytest'",
    "bash -init-file /dev/null run.sh <<< 'pkill -f pytest'",
    # a long option without a value: the next word is the script file
    "bash -norc run.sh <<< 'pkill -f pytest'",
    "bash -posix run.sh <<< 'pkill -f pytest'",
    # held to the session's own
    "bash -rcfile /dev/null -c 'pkill -f \"$TMPDIR/run.sh\"'",
    "bash -rcfile /dev/null -c 'kill -- -4242'",
    "bash -init-file /dev/null <<< 'kill 4242'",
])
def test_what_must_stay_allowed_behind_a_long_option_with_one_dash(session, command):  # noqa: F811
    assert _why(session, command) is None
