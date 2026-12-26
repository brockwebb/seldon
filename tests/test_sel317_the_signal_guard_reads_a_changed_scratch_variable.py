"""SEL-317 (REVIEW-021 F-04 and F-05; AD-038-R44 as amended by ADDENDUM 33): the signal guard knows when the line has
changed `$TMPDIR`, and reads a signal the line spells out behind a wrapper, a keyword or a shell's input.

**Nothing here is run.** Every command is text handed to the gate, which reads it and answers. No test may start one.
"""
import pytest

from seldon.core import controls as C
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401

RESET = {
    "unset": 'unset TMPDIR; pkill -f "$TMPDIR/"',
    "read": 'read TMPDIR < f; pkill -f "$TMPDIR"',
    "printf_v": "printf -v TMPDIR ''; pkill -f \"$TMPDIR\"",
    # the same change, reached another way
    "unset_and": 'unset TMPDIR && pkill -f "${TMPDIR}/bin/python"',
    "unset_with_others": 'unset -v FOO TMPDIR; pkill -f "$TMPDIR/"',
    "builtin_unset": 'builtin unset TMPDIR; pkill -f "$TMPDIR/"',
    "read_array_attached": 'read -raTMPDIR < f; pkill -f "$TMPDIR"',
    "read_with_a_zsh_prompt": 'read "TMPDIR?where: "; pkill -f "$TMPDIR"',
    "printf_v_attached": "printf -vTMPDIR ''; pkill -f \"$TMPDIR\"",
    "mapfile": 'mapfile -t TMPDIR < f; pkill -f "$TMPDIR"',
    "getopts": 'getopts ab TMPDIR; pkill -f "$TMPDIR"',
    "for": 'for TMPDIR in /; do pkill -f "$TMPDIR"; done',
    "local": 'f() { local TMPDIR; pkill -f "$TMPDIR/"; }; f',
    "in_an_eval": 'eval "unset TMPDIR"; pkill -f "$TMPDIR/"',
    # and seen by a string the line runs afterwards
    "then_a_shell": "unset TMPDIR; sh -c 'pkill -f \"$TMPDIR/\"'",
    "then_an_eval": "TMPDIR=/; eval 'pkill -f \"$TMPDIR\"'",
    "then_a_substitution": 'unset TMPDIR; echo $(pkill -f "$TMPDIR/")',
    "for_one_shell": "TMPDIR=/ sh -c 'pkill -f \"$TMPDIR\"'",
    "env_for_one_shell": "env TMPDIR=/ sh -c 'pkill -f \"$TMPDIR\"'",
    "env_unset": "env -u TMPDIR sh -c 'pkill -f \"$TMPDIR/\"'",
    "env_empty": "env -i sh -c 'pkill -f \"$TMPDIR/\"'",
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
    # the same places, in their other forms
    "zsh_flags_quoted": 'kill "${(@f)$(pgrep neo4j)}"',
    "zsh_flags_nested": 'kill ${${(f)"$(pgrep neo4j)"}[1]}',
    "zsh_flags_of_a_variable": "P=$(pgrep neo4j); kill ${(f)P}",
    "zsh_flags_in_an_array": 'P=(${(f)"$(pgrep neo4j)"}); kill $P',
    "nocorrect": "nocorrect pkill neo4j",
    "here_string_dash_s": 'bash -s one <<< "pkill neo4j"',
    "heredoc_and_a_bare_dash_c": "bash -c <<'E'\npkill neo4j\nE",
    "here_string_after_an_option_value": 'bash -o pipefail <<< "pkill neo4j"',
    "printf_to_a_shell": "printf 'cd x\\npkill neo4j\\n' | sh",
    "printf_with_a_format": "printf '%s\\n' 'pkill neo4j' | sh",
    "heredoc_through_cat": "cat <<'E' | bash\npkill neo4j\nE",
    "function_keyword_parens": "function f() { pkill neo4j; }",
    "function_on_two_lines": "function f\n{\n  pkill neo4j\n}",
    "repeat_do": "repeat 2; do pkill neo4j; done",
    "find_second_exec": "find . -exec echo {} \\; -exec pkill neo4j \\;",
    "find_exec_after_a_plus": "find . -exec ls {} + -execdir pkill neo4j {} +",
    "find_exec_a_shell": "find . -name x -ok sh -c 'pkill neo4j' \\;",
    "find_with_a_flag": "find -X . -exec pkill neo4j \\;",
    "find_exec_printed": "find . -exec pgrep neo4j \\; | xargs kill",
    "env_s_attached": "env -S'pkill neo4j'",
    "env_s_with_flags": 'env -i -vS "FOO=1 pkill" neo4j',
    "env_split_string": 'env --split-string="pkill neo4j"',
    "env_s_of_a_search": 'env -S "pgrep neo4j" | xargs kill',
    "env_s_given_a_search": 'pgrep neo4j | xargs env -S "kill -9"',
    "env_long": "env --unset FOO pkill neo4j",
    "nice_long": "nice --adjustment 5 pkill neo4j",
    "time_output": "/usr/bin/time -o f pkill neo4j",
    "xargs_long": "pgrep neo4j | xargs --max-args 1 kill",
}
#: Held to the session's own processes, or no signal: the wider reading must not refuse these.
GOES_THROUGH = {
    "another_variable_unset": 'unset FOO; pkill -f "$TMPDIR/run.sh"',
    "a_function_unset": 'unset -f TMPDIR; pkill -f "$TMPDIR/run.sh"',
    "another_variable_read": 'read -r FOO < f; pkill -f "$TMPDIR/run.sh"',
    "printf_prints_the_name": 'printf "%s" TMPDIR; pkill -f "$TMPDIR/run.sh"',
    "exported": 'export TMPDIR; pkill -f "$TMPDIR/run.sh"',
    "own_in_a_shell": "sh -c 'pkill -f \"$TMPDIR/run.sh\"'",
    "own_here_string": "bash <<< 'pkill -f \"$TMPDIR/run.sh\"'",
    "own_in_a_shell_given_a_path": "env PATH=\"$TMPDIR/bin\" FOO=$TMPDIR sh -c 'pkill -f \"$TMPDIR/run.sh\"'",
    "text_about_env_s": "env FOO=1 echo env -S 'pkill neo4j'",
    "own_env_s": 'env -S "kill 4242"',
    "own_find_exec": "find . -name run.pid -exec pkill -F {} \\;",
    "own_zsh_flags": 'kill ${(f)"$(cat $TMPDIR/run.pid)"}',
    "own_wrappers": "timeout --signal KILL 5 pkill -P 4242",
    "find_for_the_word": "find . -name pkill -print",
    "echo_to_a_file_then_a_shell": 'echo "pkill neo4j" > note; bash run.sh',
    "echo_to_grep": 'echo "pkill neo4j" | grep kill',
    "echo_to_a_script_file": 'echo "pkill neo4j" | bash read_it.sh',
    "here_string_to_cat": 'cat <<< "pkill neo4j"',
}


@pytest.mark.parametrize("command", RESET.values(), ids=list(RESET))
def test_f04_a_scratch_variable_the_line_has_changed_is_not_the_sessions(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", SPELLINGS.values(), ids=list(SPELLINGS))
def test_f05_a_signal_written_out_on_the_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", GOES_THROUGH.values(), ids=list(GOES_THROUGH))
def test_a_line_held_to_the_session_or_with_no_signal_still_goes_through(session, command):  # noqa: F811
    assert _why(session, command) is None


def test_a_changed_scratch_variable_is_planted_before_a_launch():
    planted = {spelling: admit for spelling, _, admit in C._SIGNAL_PLANTS}
    assert planted.get("pkill_unset_scratch") is False
