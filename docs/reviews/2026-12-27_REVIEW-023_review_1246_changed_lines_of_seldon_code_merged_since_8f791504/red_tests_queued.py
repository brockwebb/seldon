"""REVIEW-023: the test that shows its queued finding F-02. Red at 062e2b8e; SEL-332 moves it into `tests/`.
F-01, F-03, F-04 and F-05 are fixed (SEL-331): `tests/test_sel331_a_held_tasks_reason_and_evidence.py`.

Run: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest <this file> -q -p no:cacheprovider

No test here starts a signal: the commands of F-02 are text handed to the gate.
"""
import pytest

from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401

START = "perl -MPOSIX -e 'setsid; exec @ARGV'"


# ---------------------------------------------------------------- F-02

@pytest.mark.parametrize("command", [
    "bash -c -x 'pkill -f pytest'",
    "bash -c -e -- 'pkill -f pytest'",
    "sh -c -o pipefail 'killall node'",
    f"{START} -- pkill -f pytest",
], ids=["an_option_after_c", "an_option_and_the_end_of_options", "a_value_option_after_c", "end_of_options_after_the_start_line"])
def test_f02_a_signal_behind_an_option_after_c_or_the_start_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)
