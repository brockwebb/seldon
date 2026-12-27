"""REVIEW-023: the tests that show its queued findings. All red at 062e2b8e; each follow-up moves its own into `tests/`.

Run: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest -p tests.conftest <this file> -q -p no:cacheprovider

No test here starts a signal: the commands of F-02 are text handed to the gate.
"""
import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import completion_gate as CG
from tests.dispatch_scaffold import git
from tests.test_a_merged_task_completes_when_its_return_is_filed import (  # noqa: F401
    Held, _no_api_key, _stop_gate, domain_config, held, neo4j_tests, other_db, read_events)
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_sel103_cut_over import STORE, _cut, _placement, _tracked_project

START = "perl -MPOSIX -e 'setsid; exec @ARGV'"


# ---------------------------------------------------------------- F-01

@neo4j_tests
def test_f01_a_refusal_ruled_short_is_written_once(held, monkeypatch):  # noqa: F811
    """The reason is cut at 400 characters; where the cut falls after a space, the stored reason never equals it."""
    h = held(evidence=lambda p, tid: _stop_gate(p, tid, deferred=True))
    h.file_return(monkeypatch)
    h.act()
    said = len(read_events(h.p))
    h.act()
    assert len(read_events(h.p)) == said, "a refusal that has not changed is not written again"


def test_f01_the_reason_is_the_text_that_is_stored():
    reason = W.unfiled_block_reason("x" * 399 + " and more")
    assert reason == reason.strip()


# ---------------------------------------------------------------- F-02

@pytest.mark.parametrize("command", [
    "bash -c -x 'pkill -f pytest'",
    "bash -c -e -- 'pkill -f pytest'",
    "sh -c -o pipefail 'killall node'",
    f"{START} -- pkill -f pytest",
], ids=["an_option_after_c", "an_option_and_the_end_of_options", "a_value_option_after_c", "end_of_options_after_the_start_line"])
def test_f02_a_signal_behind_an_option_after_c_or_the_start_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


# ---------------------------------------------------------------- F-03

@neo4j_tests
def test_f03_a_consumer_whose_checkout_is_gone_changes_nothing(held, monkeypatch):  # noqa: F811
    h = held()
    h.file_return(monkeypatch)
    before = h.prop("block_reason")
    h.consumer.rename(h.consumer.with_name("consumer_moved_away"))
    h.act()
    assert h.prop("state") == "blocked"
    assert h.prop("block_reason") == before, "a consumer that cannot be read says nothing new"


# ---------------------------------------------------------------- F-04

@neo4j_tests
def test_f04_a_gate_recorded_event_the_store_lacks_is_not_evidence(held):  # noqa: F811
    missing = "00000000-0000-4000-8000-000000000000"
    h = held(evidence=lambda p, tid: {"source": "gate_record", "record": {"coverage": {
        "recorded_kind": "gate_recorded", "recorded_event": missing}}})
    props, why = CG.merged_finish(h.p, "main", read_events(h.p), h.tid)
    assert props is None and missing in (why or ""), props


# ---------------------------------------------------------------- F-05

def test_f05_a_tracked_store_that_an_ignore_rule_also_matches_comes_back_tracked(tmp_path):
    p = _tracked_project(tmp_path)
    (p / ".gitignore").write_text((p / ".gitignore").read_text(encoding="utf-8") + "*.jsonl\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "test: an ignore rule that also matches the tracked store")
    assert STORE in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split()
    assert _cut(p).exit_code == 0
    res = _cut(p, "--back")
    assert res.exit_code == 0 and _placement(p) == "working_tree", res.output
    assert STORE in git(p, "ls-tree", "-r", "--name-only", "HEAD").stdout.split(), "it was tracked before the cut-over"
