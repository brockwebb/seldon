"""REVIEW-025: the tests that show the queued findings, each red on the reviewed code. A follow-up moves its own into tests/.

    python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest <this file> -q -p no:cacheprovider

No shell command below is run. Each is text handed to the tool gate, which reads it and answers.
"""
from __future__ import annotations

import pytest

from seldon.core import events as EV
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401


# ---------------------------------------------------------------- F-04: an unreadable commit is not "no cut-over"

def test_f04_a_cut_over_commit_git_cannot_show_is_not_read_as_no_cut_over():
    def git_(*args):
        if args[0] == "log":
            return 0, f"{'a' * 40} {EV.CUT_OVER_SUBJECT}\n", ""
        return 128, "", "fatal: unable to read tree"
    with pytest.raises(EV.EventStoreConfigError):
        EV.cut_over_commit(git_)


# ---------------------------------------------------------------- F-06: bash takes its long options with one dash too

@pytest.mark.parametrize("command", [
    "bash -rcfile /dev/null -c 'pkill claude'",
    "bash -rcfile /dev/null <<< 'pkill -f pytest'",
    "bash -init-file /dev/null <<< 'pkill -f pytest'",
    "echo 'pkill -f pytest' | sh -init-file /dev/null",
    # The control, refused already: `bash -norc -c "pkill -f pytest"`.
])
def test_f06_a_long_option_with_one_dash_is_read_as_the_shell_reads_it(session, command):  # noqa: F811
    assert _why(session, command)
