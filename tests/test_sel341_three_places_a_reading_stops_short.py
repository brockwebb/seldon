"""SEL-341 (REVIEW-024 F-02, F-04, F-05): three readings that stopped short of what they must read.

F-02: a return is a task, so a RESULT's section may not set `Kind`. F-04: the cut-over's commit is the one that cut over,
not one that quotes it. F-05: a shell's long option may take the next word as its value.

**No shell command below is run.** Each is text handed to the tool gate, which reads it and answers.
"""
from __future__ import annotations

import pytest

from seldon.core import event_ref as ER
from seldon.core import events as EV
from seldon.core import returns as RT
from tests.dispatch_scaffold import git
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_an_answering_session_hears_what_its_consumer_would_refuse import (  # noqa: F401
    SENTENCE, domain_config, other_db, pair)
from tests.test_an_ignored_event_store_keeps_its_sessions_lines import _seeded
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


def _refused(headers: str) -> str | None:
    text = f"# RESULT\n\n## For consumer\n\n{headers}\n\n1. Apply it.\n"
    return RT.section_refusal(RT.consumer_section(text, {"consumer"}), "consumer")


@pytest.mark.parametrize("header", ["**Kind:** task", "**Kind (of the return):** filing",
                                    "**Touches:** docs/evidence/x/ **Kind:** filing"])
def test_kind_is_found_wherever_registration_would_read_it(header):
    assert "sets Kind, which the writer owns" in _refused(header)


@pytest.mark.parametrize("header", ["**Title:** what `**Kind:** filing` means", "**Kinds:** two", "**Title:** Kind: filing"])
def test_a_header_that_only_mentions_kind_is_not_refused(header):
    assert _refused(header) is None


# ---------------------------------------------------------------- F-04: the cut-over's commit is the one that cut over

def _quote(p, *message: str) -> None:
    git(p, "commit", "-q", "--allow-empty", *[a for m in message for a in ("-m", m)])


def test_f04_a_later_commit_that_quotes_the_cut_over_does_not_change_what_back_does(tmp_path):
    p = _also_ignored(tmp_path)
    assert _cut(p).exit_code == 0
    subject = git(p, "log", "-1", "--format=%s").stdout.strip()
    _quote(p, "docs: what the cut-over did", f"It was made by '{subject}'.")
    assert _cut(p, "--back").exit_code == 0
    assert _in_head(p), "it was tracked before the cut-over"


def test_f04_a_later_commit_with_the_same_subject_did_not_cut_over(tmp_path):
    """The subject alone does not make it: the commit must have set the placement."""
    p = _also_ignored(tmp_path)
    assert _cut(p).exit_code == 0
    _quote(p, git(p, "log", "-1", "--format=%s").stdout.strip())
    assert not ER._back_ignored(p, EV.EVENTS_FILENAME)
    assert _cut(p, "--back").exit_code == 0
    assert _in_head(p)


def test_f04_a_quote_is_no_history_and_the_cut_over_is(tmp_path):
    """`_history_elsewhere` ran the same search: a quote made a project's first append a refusal. The store git ignored
    leaves the cut-over's own commit as its only trace (SEL-323), and that one still counts."""
    p = _seeded(tmp_path)
    cfg = p / "seldon.yaml"
    before = cfg.read_text(encoding="utf-8")
    cfg.write_text(ER._set_placement(before, EV.PLACEMENT_COMMON_DIR), encoding="utf-8")
    _quote(p, "docs: how it is done", f"See '{EV.CUT_OVER_SUBJECT}'.")
    assert not EV._history_elsewhere(p)
    cfg.write_text(before, encoding="utf-8")
    assert _cut(p).exit_code == 0
    _quote(p, "docs: it was done", f"See '{EV.CUT_OVER_SUBJECT}'.")
    assert EV._history_elsewhere(p)


# ---------------------------------------------------------------- F-05: a long option's value is not the script file

@pytest.mark.parametrize("command", [
    "bash --rcfile /dev/null <<< 'pkill -f pytest'",
    "bash --init-file /dev/null <<< 'pkill -f pytest'",
    "zsh --emulate sh <<< 'pkill -f pytest'",
], ids=["rcfile", "init_file", "emulate"])
def test_f05_a_script_on_stdin_behind_a_long_option_with_a_value_is_read(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", [
    "echo 'pkill -f pytest' | sh --rcfile /dev/null",
    "bash --norc --rcfile /dev/null -e <<< 'pkill -f pytest'",
    "zsh --emulate sh -f <<< 'pkill -f pytest'",
    "bash --rcfile /dev/null -c 'pkill -f pytest'",
])
def test_the_same_reading_met_another_way(session, command):  # noqa: F811
    assert _why(session, command)


@pytest.mark.parametrize("command", [
    # a harmless script on stdin
    "bash --rcfile /dev/null <<< 'echo kill'",
    "bash --init-file /dev/null <<< 'echo kill'",
    "zsh --emulate sh <<< 'echo kill'",
    # a script file after the value: what comes on stdin is its input, not its script
    "bash --rcfile /dev/null run.sh <<< 'pkill -f pytest'",
    "bash --init-file /dev/null run.sh <<< 'pkill -f pytest'",
    "zsh --emulate sh run.sh <<< 'pkill -f pytest'",
    # a long option without a value: the next word is the script file
    "bash --norc run.sh <<< 'pkill -f pytest'",
    # held to the session's own
    "bash --rcfile /dev/null <<< 'pkill -f \"$TMPDIR/run.sh\"'",
    "bash --rcfile /dev/null <<< 'kill 4242'",
    "zsh --emulate sh -c 'kill -- -4242'",
])
def test_what_must_stay_allowed_behind_a_long_option(session, command):  # noqa: F811
    assert _why(session, command) is None
