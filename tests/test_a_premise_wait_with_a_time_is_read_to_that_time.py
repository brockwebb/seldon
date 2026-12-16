"""SEL-261 (seldon DIAG-012, condition 1): a waiting premise whose check compares a time is read to that time, in the
zone its check runs in, and registration says when a dated check's moment cannot be read.

Before: `premise_until` read a date only when a word boundary followed the day, so factory FAC-468's
`202612161803` and FAC-341's `2026121023` were read as no date, factory's age watch counted FAC-468 as build work that
could launch, and `seldon cc return` could write a return `After:` it. SEL-247's whole-day cases are kept in
`tests/test_a_premise_wait_date_is_its_checks_date.py` and repeated here unchanged.

The machine's zone is fixed in each test (`TZ`, `time.tzset`), so a local reading is the same on every machine.
No database: the return reader is driven on real task files in a scratch consumer.
"""
from __future__ import annotations

import inspect
import time
from datetime import date, datetime, timezone

import pytest

from seldon.core import returns as RT
from seldon.core import stations as Q

#: factory FAC-468's and FAC-341's launch premises as they are on disk (docs/evidence/diag012/forms.txt).
FAC_468 = {"statement": "it is 2026-12-16T18:03Z or later",
           "command": 'sh -c "test $(date -u +%Y%m%d%H%M) -ge 202612161803"'}
FAC_341 = {"statement": "48 hours of the cut-over have passed",
           "command": 'sh -c "test $(date -u +%Y%m%d%H) -ge 2026121023"'}
#: factory FAC-349's (SEL-247's case).
FAC_349 = {"statement": "seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08 "
                        "(2026-12-16 or later)",
           "command": 'sh -c "test $(date +%Y%m%d) -ge 20261216"'}


@pytest.fixture(autouse=True)
def new_york(monkeypatch):
    """The machine's zone, fixed: America/New_York (UTC-5 in December)."""
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


# -- the reader -------------------------------------------------------------------------------------------------------

def test_fac468s_wait_reads_the_minute_its_check_compares_against_in_utc():
    assert Q.premise_until(FAC_468) == "2026-12-16T18:03:00Z"


def test_fac341s_wait_reads_the_hour_its_check_compares_against_in_utc():
    assert Q.premise_until(FAC_341) == "2026-12-10T23:00:00Z"


def test_the_same_checks_without_u_read_the_machines_zone():
    assert Q.premise_until({"statement": "s", "command": 'sh -c "test $(date +%Y%m%d%H%M) -ge 202612161803"'}) \
        == "2026-12-16T18:03:00-05:00"
    assert Q.premise_until({"statement": "s", "command": 'sh -c "test $(date +%Y%m%d%H) -ge 2026121023"'}) \
        == "2026-12-10T23:00:00-05:00"


def test_a_whole_day_under_date_u_is_utc_midnight():
    # factory FAC-397's form; FAC-465 read it as the machine's midnight, five hours late.
    assert Q.premise_until({"statement": "s", "command": 'sh -c "test $(date -u +%Y%m%d) -ge 20261213"'}) \
        == "2026-12-13T00:00:00Z"


def test_a_whole_local_day_still_answers_the_day():
    assert Q.premise_until(FAC_349) == "2026-12-16"


def test_an_iso_moment_in_a_statement_keeps_its_offset():
    assert Q.premise_until({"statement": "it is 2026-12-16T18:03Z or later", "command": "test -f out.json"}) \
        == "2026-12-16T18:03:00Z"
    assert Q.premise_until({"statement": "after 2026-12-16T13:03:00-05:00", "command": "test -f out.json"}) \
        == "2026-12-16T13:03:00-05:00"
    assert Q.premise_until({"statement": "after 2026-12-16T18:03+02:00"}) == "2026-12-16T18:03:00+02:00"


def test_an_iso_moment_with_no_offset_is_read_in_the_machines_zone():
    # RFC 3339 section 4.4: no offset is an unknown local offset; a bare date is the machine's day (FAC-465).
    assert Q.premise_until({"statement": "after 2026-12-16T18:03"}) == "2026-12-16T18:03:00-05:00"


def test_the_latest_value_within_one_text_is_taken_across_days_and_moments():
    assert Q.premise_until({"statement": "between 2026-12-16 and 2026-12-16T18:03Z"}) == "2026-12-16T18:03:00Z"
    assert Q.premise_until({"statement": "2026-12-16T18:03Z, or failing that 2026-12-17"}) == "2026-12-17"


def test_the_commands_moment_wins_over_a_later_date_in_the_statement():
    p = {"statement": "before the 2026-12-20 review", "command": FAC_468["command"]}
    assert Q.premise_until(p) == "2026-12-16T18:03:00Z"


def test_an_impossible_hour_is_no_date():
    assert Q.premise_until({"statement": "s", "command": 'sh -c "test $(date -u +%Y%m%d%H%M) -ge 202612162503"'}) \
        is None
    assert Q.premise_until({"statement": "after 2026-12-16T25:03Z"}) is None


def test_an_impossible_hour_falls_back_to_the_statement():
    assert Q.premise_until({"statement": "due 2026-12-17",
                            "command": 'sh -c "test $(date -u +%Y%m%d%H%M) -ge 202612162503"'}) == "2026-12-17"


def test_a_twelve_digit_number_in_a_command_that_runs_no_date_is_no_date():
    assert Q.premise_until({"statement": "s", "command": 'sh -c "test $(wc -c < out.bin) -ge 202612161803"'}) is None


# -- SEL-247's cases, unchanged -----------------------------------------------------------------------------------------

def test_sel247_the_commands_date_wins_over_a_later_date_in_the_statement():
    p = {"statement": "after the 2026-12-20 review", "command": "test $(date +%Y%m%d) -ge 20261210"}
    assert Q.premise_until(p) == "2026-12-10"


def test_sel247_a_statement_with_two_dates_and_no_dated_command_gives_the_latest():
    assert Q.premise_until({"statement": "opted in on 2026-12-08 (2026-12-16 or later)"}) == "2026-12-16"
    assert Q.premise_until({"statement": "due 2026-12-16, opted in 2026-12-08",
                            "command": "test -f out.json"}) == "2026-12-16"


def test_sel247_an_invalid_date_in_the_command_falls_back_to_the_statement():
    assert Q.premise_until({"statement": "a week has passed (2026-12-05 or later)",
                            "command": "test $(date +%Y%m%d) -ge 20261345"}) == "2026-12-05"


def test_sel247_timeout_counts_from_the_checks_date_for_fac349():
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    assert not Q.premise_wait_expired("2026-12-09T21:05:16Z", Q.premise_until(FAC_349), 86400, now)


# -- premise_wait_expired keeps a given offset -------------------------------------------------------------------------

def test_the_timeout_counts_from_a_moment_with_its_own_offset():
    # 18:03 at -05:00 is 23:03Z. Read as 18:03Z (the offset overwritten), a one-hour timeout would have passed at 23:30Z.
    now = datetime(2026, 12, 16, 23, 30, tzinfo=timezone.utc)
    assert not Q.premise_wait_expired("2026-12-16T00:00:00Z", "2026-12-16T18:03:00-05:00", 3600, now)
    assert Q.premise_wait_expired("2026-12-16T00:00:00Z", "2026-12-16T18:03:00-05:00", 3600,
                                  datetime(2026, 12, 17, 0, 4, tzinfo=timezone.utc))


def test_the_timeout_reads_a_z_moment_on_python_310():
    # `datetime.fromisoformat` reads no `Z` before 3.11, and requires-python is 3.10.
    now = datetime(2026, 12, 16, 19, 0, tzinfo=timezone.utc)
    assert not Q.premise_wait_expired("2026-12-16T00:00:00Z", "2026-12-16T18:03:00Z", 3600, now)
    assert Q.premise_wait_expired("2026-12-16T00:00:00Z", "2026-12-16T18:03:00Z", 3600,
                                  datetime(2026, 12, 16, 19, 4, tzinfo=timezone.utc))


# -- the return's reader (SEL-258) -------------------------------------------------------------------------------------

def _task(root, stem: str, premises: list) -> str:
    (root / "cc_tasks").mkdir(parents=True, exist_ok=True)
    text = "\n".join([f"# {stem}", "", "**Status:** proposed", "**Premises:**", *premises, "", "## Part A", "", "x"])
    (root / "cc_tasks" / f"{stem}.md").write_text(text + "\n", encoding="utf-8")
    return f"cc_tasks/{stem}.md"


FAC_468_LINE = ('- premise: it is 2026-12-16T18:03Z or later | check: sh -c "test $(date -u +%Y%m%d%H%M) -ge '
                '202612161803" | at: launch')


def test_a_return_reads_fac468s_wait_as_a_wait_until_its_moment(tmp_path):
    f = _task(tmp_path, "2026-12-16_FAC-468_waits", [FAC_468_LINE])
    assert RT.dated_wait_until(tmp_path, f, datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)) \
        == "2026-12-16T18:03:00Z"
    assert RT.dated_wait_until(tmp_path, f, datetime(2026, 12, 16, 18, 4, tzinfo=timezone.utc)) is None


def test_a_return_still_reads_a_whole_day_wait_on_the_day_before_and_not_on_the_day(tmp_path):
    f = _task(tmp_path, "2026-12-13_FAC-415_waits",
              ['- premise: it is 2026-12-20 | check: sh -c "test $(date +%Y%m%d) -ge 20261220" | at: launch'])
    assert RT.dated_wait_until(tmp_path, f, datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)) == "2026-12-20"
    assert RT.dated_wait_until(tmp_path, f, datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)) is None
    # SEL-258's day form is kept for `latest_open(today=)`.
    assert RT.dated_wait_until(tmp_path, f, date(2026, 12, 19)) == "2026-12-20"
    assert RT.dated_wait_until(tmp_path, f, date(2026, 12, 20)) is None


def test_the_latest_of_a_day_and_a_moment_is_the_wait(tmp_path):
    f = _task(tmp_path, "2026-12-16_FAC-9_two", [
        FAC_468_LINE,
        '- premise: it is 2026-12-17 | check: sh -c "test $(date +%Y%m%d) -ge 20261217" | at: launch'])
    assert RT.dated_wait_until(tmp_path, f, datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)) == "2026-12-17"


def test_write_return_hands_latest_open_the_moment_of_the_return():
    src = inspect.getsource(RT.write_return)
    assert "latest_open(driver, database, answered.root, now=" in src


# -- the line at registration ------------------------------------------------------------------------------------------

def _text(*premises: str) -> str:
    return "\n".join(["# T", "", "**Premises:**", *premises, "", "## Part A"])


def test_registration_names_a_dated_launch_check_whose_moment_cannot_be_read():
    unread = '- premise: it is late | check: sh -c "test $(date -u +%Y%m%d%H%M) -ge 202612162503" | at: launch'
    lines = Q.undated_wait_lines(_text(unread))
    assert len(lines) == 1
    assert "line 4" in lines[0] and "undated" in lines[0] and "202612162503" in lines[0]


def test_registration_prints_nothing_for_a_readable_or_undated_or_registration_premise():
    assert Q.undated_wait_lines(_text(FAC_468_LINE)) == []
    assert Q.undated_wait_lines(_text("- premise: the report exists | check: test -f out.md | at: launch")) == []
    # not `at: launch`: run at registration, so it never waits
    assert Q.undated_wait_lines(_text(
        '- premise: late | check: sh -c "test $(date -u +%Y%m%d%H%M) -ge 202612162503"')) == []
    assert Q.undated_wait_lines("# no premises\n") == []


def test_registration_prints_the_line_and_refuses_nothing():
    from seldon.commands import cc as CC
    src = inspect.getsource(CC._register_task_file)
    i = src.index("undated_wait_lines(")
    assert "say(" in src[i:i + 200]
