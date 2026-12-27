"""REVIEW-024: tests that show the queued findings, red on 473e37ba. Each follow-up moves its own into `tests/`.

Run from the repository's root: `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest <this file>`.
Every shell command below is text handed to the tool gate; nothing here runs one.
"""
from __future__ import annotations

import pytest

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as Q
from tests.dispatch_scaffold import git
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_a_task_held_for_a_release_is_waiting import (  # noqa: F401
    FILE, MERGED_AT, PROMOTED_AT, _ev, _registered, _waits, world)
from tests.test_a_task_runs_on_a_release_that_holds_its_change import _commit, _task
from tests.test_an_answering_session_hears_what_its_consumer_would_refuse import (  # noqa: F401
    SENTENCE, domain_config, other_db, pair)
from tests.test_sel103_cut_over import _cut
from tests.test_sel331_a_held_tasks_reason_and_evidence import _also_ignored, _in_head


# ---------------------------------------------------------------- F-01: every landed finish is a merge

@pytest.mark.parametrize("outcome", Q.LANDED_OUTCOMES)
@pytest.mark.parametrize("state", ["blocked", "completed"])
def test_f01_a_release_that_holds_the_merge_launches_the_task_whatever_the_landed_outcome(world, outcome, state):  # noqa: F811
    world.events += _registered(state)
    world.events.append(_ev(D.EVENT_FINISHED, MERGED_AT, outcome=outcome, source_file=FILE,
                            merge={"commit": world.tip}))
    world.promote(world.change)
    row = _task(world.repo, "SQ-285", "SEL-212")
    held = S.release_holds_change(world.repo, [row], seldon_events=world.events, own_events=[],
                                  release={"sha": world.change, "root": "/nowhere", "source": str(world.src),
                                           "live": False})
    assert held == [], row["criteria"]["c20"]["message"]


# ---------------------------------------------------------------- F-02: a return cannot be sent as a filing

@pytest.mark.parametrize("headers", [f"**Kind:** filing\n**Touches:** {SENTENCE}\n",
                                     "**Kind:** filing\n**Filed by:** consumer\n"], ids=["unchecked", "never_launched"])
@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f02_a_section_that_calls_its_return_a_filing_is_refused(pair, headers):  # noqa: F811
    pair.result(headers)
    gate = pair.reading()
    assert gate["outcome"] == "fail" and "Kind" in gate["message"], gate


# ---------------------------------------------------------------- F-03: a rollback did not bring the change

def test_f03_a_rollback_to_a_release_without_the_change_is_not_its_arrival(world):  # noqa: F811
    """`current` got SEL-300's release and was rolled back by hand to one that lacks it."""
    world.pin()
    later = _commit(world.src, "seldon/a.py", "feat(SEL-300): a later change")
    file = "cc_tasks/2026-12-20_SEL-300_later.md"
    world.events += _registered("completed", file)
    world.events.append(_ev(D.EVENT_FINISHED, MERGED_AT, outcome="merged", source_file=file, merge={"commit": later}))
    world.promote(later)
    world.events.append(_ev(REL.EVENT_RELEASE_ROLLED_BACK, "2026-12-26T14:00:00.000000Z", **{"from": later},
                            to=world.change))
    said = {needs: "\n".join(S._refusal_lines([world.row(needs)], {})) for needs in ("SEL-300", later[:12])}
    for needs, line in said.items():
        assert "has held" not in line, (needs, line)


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
