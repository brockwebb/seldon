"""REVIEW-022: the test that shows the queued finding F-03, red on the reviewed code (SEL-326 fixed F-01, F-02
and F-04). Not collected by the suite:

    python -m dotenv -f .env run -- python -m pytest -p tests.conftest <this file> -v

No command of the guard's tests is run: each is text handed to the gate.
"""
import pytest

from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401


# ================================================================ F-03: spellings of forms the guard says it reads

SPELLINGS = {
    "end_of_options_after_c": "bash -c -- 'pkill -f pytest'",
    "sudo_cluster": "sudo -nu root pkill -f pytest",
    "the_start_line_it_recommends": "perl -MPOSIX -e 'setsid; exec @ARGV' sh -c 'pkill -f pytest' > out.log 2>&1 &",
}


@pytest.mark.parametrize("command", SPELLINGS.values(), ids=list(SPELLINGS))
def test_f03_a_signal_written_out_on_the_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)
