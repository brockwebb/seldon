"""SEL-247 (filing seldon:4eb6980e, factory FAC-429): the date a waiting premise is shown and timed by is the date its
check compares against, not the first date its prose statement names. SEL-065's four cases stay in
`tests/test_sel065_seven_filings.py` and are unchanged."""
from datetime import datetime, timezone

from seldon.core import stations as Q

#: factory FAC-349's premise as it is on disk (factory cc_tasks/2026-12-09_FAC-349_..., line 15).
FAC_349 = {"statement": "seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08 "
                        "(2026-12-16 or later)",
           "command": 'sh -c "test $(date +%Y%m%d) -ge 20261216"'}


def test_fac349s_wait_reads_the_date_its_check_waits_for():
    assert Q.premise_until(FAC_349) == "2026-12-16"


def test_the_commands_date_wins_over_a_later_date_in_the_statement():
    p = {"statement": "after the 2026-12-20 review", "command": "test $(date +%Y%m%d) -ge 20261210"}
    assert Q.premise_until(p) == "2026-12-10"


def test_a_statement_with_two_dates_and_no_dated_command_gives_the_latest():
    assert Q.premise_until({"statement": "opted in on 2026-12-08 (2026-12-16 or later)"}) == "2026-12-16"
    assert Q.premise_until({"statement": "due 2026-12-16, opted in 2026-12-08",
                            "command": "test -f out.json"}) == "2026-12-16"


def test_an_invalid_date_in_the_command_falls_back_to_the_statement():
    assert Q.premise_until({"statement": "a week has passed (2026-12-05 or later)",
                            "command": "test $(date +%Y%m%d) -ge 20261345"}) == "2026-12-05"


def test_sel070s_timeout_counts_from_the_checks_date_for_fac349():
    """The FAC-349 wait began 2026-12-09; with the check's date its one-day timeout has not passed on 2026-12-12."""
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    assert not Q.premise_wait_expired("2026-12-09T21:05:16Z", Q.premise_until(FAC_349), 86400, now)
