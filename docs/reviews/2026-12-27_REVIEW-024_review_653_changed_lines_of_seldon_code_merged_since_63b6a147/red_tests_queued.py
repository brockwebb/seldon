"""REVIEW-024: tests that show the queued findings, red on 473e37ba. Each follow-up moves its own into `tests/`.

Run from the repository's root: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest <this file>`.
Every shell command below is text handed to the tool gate; nothing here runs one.
"""
from __future__ import annotations

import pytest

from tests.dispatch_scaffold import git
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_an_answering_session_hears_what_its_consumer_would_refuse import (  # noqa: F401
    SENTENCE, domain_config, other_db, pair)
from tests.test_sel103_cut_over import _cut
from tests.test_sel331_a_held_tasks_reason_and_evidence import _also_ignored, _in_head


# ---------------------------------------------------------------- F-02: a return cannot be sent as a filing

@pytest.mark.parametrize("headers", [f"**Kind:** filing\n**Touches:** {SENTENCE}\n",
                                     "**Kind:** filing\n**Filed by:** consumer\n"], ids=["unchecked", "never_launched"])
@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f02_a_section_that_calls_its_return_a_filing_is_refused(pair, headers):  # noqa: F811
    pair.result(headers)
    gate = pair.reading()
    assert gate["outcome"] == "fail" and "Kind" in gate["message"], gate


# ---------------------------------------------------------------- F-04: the cut-over's commit is the one that cut over

def test_f04_a_later_commit_that_quotes_the_cut_over_does_not_change_what_back_does(tmp_path):
    p = _also_ignored(tmp_path)
    assert _cut(p).exit_code == 0
    subject = git(p, "log", "-1", "--format=%s").stdout.strip()
    git(p, "commit", "-q", "--allow-empty", "-m", "docs: what the cut-over did", "-m", f"It was made by '{subject}'.")
    assert _cut(p, "--back").exit_code == 0
    assert _in_head(p), "it was tracked before the cut-over"


# ---------------------------------------------------------------- F-05: a long option's value is not the script file

@pytest.mark.parametrize("command", [
    "bash --rcfile /dev/null <<< 'pkill -f pytest'",
    "bash --init-file /dev/null <<< 'pkill -f pytest'",
    "zsh --emulate sh <<< 'pkill -f pytest'",
], ids=["rcfile", "init_file", "emulate"])
def test_f05_a_script_on_stdin_behind_a_long_option_with_a_value_is_read(session, command):  # noqa: F811
    assert _why(session, command)
