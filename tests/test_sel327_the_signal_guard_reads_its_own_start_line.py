"""SEL-327 (REVIEW-022 F-03; AD-038-R44 as amended by ADDENDUM 33): the signal guard reads a script after `-c --`, a
wrapper's value option at the end of a cluster, and the command behind the start line its own refusal recommends.

**Nothing here is run.** Every command is text handed to the gate, which reads it and answers. No test may start one.
"""
import pytest

from seldon.core import controls as C
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401

START = "perl -MPOSIX -e 'setsid; exec @ARGV'"

SPELLINGS = {
    "end_of_options_after_c": "bash -c -- 'pkill -f pytest'",
    "sudo_cluster": "sudo -nu root pkill -f pytest",
    "the_start_line_it_recommends": f"{START} sh -c 'pkill -f pytest' > out.log 2>&1 &",
    # the same three places, met another way
    "end_of_options_with_a_positional": "pgrep neo4j | xargs sh -c -- 'kill \"$@\"' sh",
    "xargs_cluster": "pgrep neo4j | xargs -0n 1 kill",
    "env_cluster_before_a_split_string": "env -iu FOO -S 'pkill neo4j'",
    "the_start_line_and_the_program_itself": f"{START} pkill -f pytest",
    "the_start_line_and_one_quoted_command": f"{START} 'pkill -f pytest'",
    "the_start_line_behind_a_wrapper": f"nohup {START} env FOO=1 pkill -f pytest",
    "the_start_line_given_a_script": f"echo 'pkill -f pytest' | {START} sh",
    "the_start_line_given_a_search": f"pgrep neo4j | xargs {START} kill",
    "the_start_line_after_a_changed_scratch": f"unset TMPDIR; {START} sh -c 'pkill -f \"$TMPDIR/\"'",
}
#: Held to the session's own processes, or no signal: the wider reading must not refuse these.
GOES_THROUGH = {
    "the_start_line_and_a_harmless_command": f"{START} sh -c 'python -m pytest tests/ -k kill' > out.log 2>&1 &",
    "the_start_line_and_a_held_pkill": f"{START} sh -c 'pkill -f \"$TMPDIR/run.sh\"'",
    "the_start_line_and_a_held_pkill_itself": f"{START} pkill -P 4242",
    "the_start_line_and_a_kill_of_a_pid": f"{START} sh -c 'sleep 5; kill 4242'",
    "the_start_line_then_a_kill_of_its_group":
        f"{START} sh -c 'sleep 60' & echo $! > \"$TMPDIR/run.pid\"; kill -- \"-$(cat \"$TMPDIR/run.pid\")\"",
    "end_of_options_and_a_held_pkill": "bash -c -- 'pkill -f \"$TMPDIR/run.sh\"'",
    "sudo_cluster_and_a_held_pkill": "sudo -nu root pkill -P 4242",
    "a_value_joined_inside_a_cluster": "sudo -nuroot pkill -P 4242",
    "a_cluster_whose_value_is_the_word": "sudo -nu pkill ls",
}


@pytest.mark.parametrize("command", SPELLINGS.values(), ids=list(SPELLINGS))
def test_f03_a_signal_written_out_on_the_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", GOES_THROUGH.values(), ids=list(GOES_THROUGH))
def test_a_line_held_to_the_session_or_with_no_signal_still_goes_through(session, command):  # noqa: F811
    assert _why(session, command) is None


def test_a_value_joined_to_its_letter_takes_no_further_word(session):  # noqa: F811
    assert _why(session, "sudo -nuroot pkill -f pytest")


def test_the_start_line_the_refusal_prints_is_the_one_the_guard_reads(session):  # noqa: F811
    """The line a session copies out of the refusal, with a signal put where it says YOUR COMMAND."""
    printed = next(x.strip() for x in _why(session, "pkill -f pytest").splitlines() if "YOUR COMMAND" in x)
    assert printed.startswith(C.START_LINE)
    assert _why(session, printed) is None
    assert _why(session, printed.replace("YOUR COMMAND", "pkill -f pytest"))


def test_another_interpreter_string_stays_the_stated_limit():
    """ADDENDUM 33 section 5: only the recommended start line is read, not what any other `perl` runs."""
    own = C._own_places(None)
    assert C._signal_reach("perl -e 'exec @ARGV' pkill x", own)[0] is None
