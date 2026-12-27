"""SEL-332 (REVIEW-023 F-02; AD-038-R44 as amended by ADDENDUM 33): the signal guard reads a shell's options to their end
before it takes the script, and passes the `--` that perl drops behind the start line.

**Nothing here is run.** Every command is text handed to the gate, which reads it and answers. No test may start one.
"""
import pytest

from seldon.core import controls as C
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401

START = "perl -MPOSIX -e 'setsid; exec @ARGV'"
HELD = "'pkill -f \"$TMPDIR/run.sh\"'"


# Moved from REVIEW-023's red_tests_queued.py.
@pytest.mark.parametrize("command", [
    "bash -c -x 'pkill -f pytest'",
    "bash -c -e -- 'pkill -f pytest'",
    "sh -c -o pipefail 'killall node'",
    f"{START} -- pkill -f pytest",
], ids=["an_option_after_c", "an_option_and_the_end_of_options", "a_value_option_after_c", "end_of_options_after_the_start_line"])
def test_f02_a_signal_behind_an_option_after_c_or_the_start_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


#: The same two readings, met another way. Each shell was tried with `echo` as the script (`docs/evidence/guard_signals/sel332.md`).
SAME_READING = {
    "a_value_at_the_end_of_the_c_cluster": "bash -ceo pipefail 'pkill -f pytest'",
    "a_value_at_the_end_of_a_later_cluster": "zsh -c -eo pipefail 'pkill -f pytest'",
    "bash_shopt": "bash -c -O extglob 'pkill -f pytest'",
    "an_option_turned_off": "sh -c +e +o pipefail 'pkill -f pytest'",
    "a_lone_dash_ends_the_options": "bash -c -e - 'pkill -f pytest'",
    "c_said_twice": "sh -c -x -c 'pkill -f pytest'",
    "bash_takes_a_value_for_an_o_inside_a_cluster": "bash -oc pipefail 'pkill -f pytest'",
    "zsh_joins_the_value_to_its_o": "zsh -c -opipefail 'pkill -f pytest'",
    "zsh_has_no_value_for_a_capital_o": "zsh -cO 'pkill -f pytest'",
    "positionals_after_the_script": "pgrep neo4j | xargs sh -c -e -- 'kill \"$@\"' sh",
    "the_start_line_its_end_of_options_and_a_shell": f"{START} -- sh -c -x 'pkill -f pytest' > out.log 2>&1 &",
    "the_start_line_its_end_of_options_and_one_quoted_command": f"{START} -- 'pkill -f pytest'",
    "a_script_on_stdin_after_a_value_option": "echo 'pkill -f pytest' | bash -eo pipefail",
}
#: Harmless, or held to the session's own processes.
GOES_THROUGH = {
    "an_option_and_a_harmless_script": "bash -c -x 'python -m pytest tests/ -k kill'",
    "the_end_of_options_and_a_harmless_script": "bash -c -e -- 'echo kill'",
    "a_value_option_and_a_harmless_script": "sh -c -o pipefail 'ls | grep kill'",
    "the_start_line_and_a_harmless_command": f"{START} -- python -m pytest tests/ -k kill",
    "an_option_and_a_held_pkill": f"bash -c -x {HELD}",
    "the_end_of_options_and_a_held_pkill": f"bash -c -e -- {HELD}",
    "a_value_option_and_a_held_pkill": f"sh -c -o pipefail {HELD}",
    "the_start_line_and_a_held_pkill": f"{START} -- pkill -P 4242",
    "the_start_line_and_a_kill_of_a_pid": f"{START} -- sh -c -x 'sleep 5; kill 4242'",
    # what follows the script is its `$0`, `$1`...: not an option, and not run
    "a_later_argument_that_is_an_option": "bash -c 'echo \"$@\"' sh -x 'pkill -f pytest'",
    "a_first_argument_that_is_an_option": "bash -c -e 'echo \"$0 $1\"' -o 'pkill -f pytest'",
    "a_later_argument_that_is_the_end_of_options": "sh -c 'echo \"$@\"' -- 'pkill -f pytest'",
    "a_later_c": "sh -c -x 'echo \"$@\"' sh -c 'pkill -f pytest'",
}


@pytest.mark.parametrize("command", SAME_READING.values(), ids=list(SAME_READING))
def test_the_script_is_the_first_operand_after_the_options(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", GOES_THROUGH.values(), ids=list(GOES_THROUGH))
def test_a_harmless_or_held_script_behind_an_option_still_goes_through(session, command):  # noqa: F811
    assert _why(session, command) is None


def test_only_one_end_of_options_is_passed_after_the_start_line():
    """perl drops one `--`; a second is the program's name, and nothing runs."""
    assert C._unwrapped([*C._START_WORDS, "--", "--", "ls"])[0] == "--"
