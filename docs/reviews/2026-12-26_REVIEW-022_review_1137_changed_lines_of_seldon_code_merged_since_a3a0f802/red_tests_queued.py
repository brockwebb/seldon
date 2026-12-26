"""REVIEW-022: the tests that show the queued findings F-01 to F-04, red on the reviewed code. Not collected by the suite:

    python -m dotenv -f .env run -- python -m pytest -p tests.conftest <this file> -v

No command of the guard's tests is run: each is text handed to the gate.
"""
import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core.events import append_event, make_event
from seldon.core import gate_plan as GP
from tests import test_a_kept_sessions_registered_task_reaches_main_with_its_file as KEPT
from tests import test_sel315_a_red_main_stops_the_merge_under_way as S315
from tests import test_sel318_a_failed_commit_leaves_the_primary_clean as S318
from tests.dispatch_scaffold import git
from tests.test_a_kept_sessions_registered_task_reaches_main_with_its_file import _no_api_key, dc  # noqa: F401
from tests.test_a_session_stops_only_what_it_started import _why, session  # noqa: F401
from tests.test_sel318_a_failed_commit_leaves_the_primary_clean import suite  # noqa: F401


# ================================================================ F-01: an emptied test file under a derived -m

def test_f01_a_chosen_file_that_holds_no_test_is_red_also_where_the_command_deselects(suite):  # noqa: F811
    """No test was deselected: there was none. Without `-m` the same file is red (SEL-318's own test)."""
    (suite / "tests" / "test_empty.py").write_text("")
    got = S318.gate(suite, f"{S318.PYTEST} tests -q -p no:cacheprovider -m 'not live'", ["tests/test_empty.py"])
    assert not got["ok"], "a file with no test at all is not a deselected one"


# ================================================================ F-02: the re-gate of the newest attempt is the evidence

LINES = "".join(f"line {n}\n" for n in range(1, 21))


def _main_moves_in_the_first_gate(monkeypatch, p, *records) -> list:
    """While the round's first gate runs, main gets a change of the same file, lines away, and `records`."""
    real, ran = W._gate, []

    def gate(*a, **kw):
        out = real(*a, **kw)
        ran.append((kw["call_site"], out))
        if len(ran) == 1:
            path = p / "src" / "s.txt"
            path.write_text(path.read_text().replace("line 20\n", "main's 20\n"))
            git(p, "commit", "-q", "-m", "main's own change", "--", "src/s.txt")
            for r in records:
                append_event(p, make_event(GP.EVENT_GATE_RUN, "main", "accepted", r))
        return out
    monkeypatch.setattr(W, "_gate", gate)
    return ran


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("red", [True, False], ids=["main_went_red", "main_is_green"])
def test_f02_a_green_regate_is_the_rounds_evidence(tmp_path, neo4j_driver, dc, monkeypatch, red):  # noqa: F811
    p = S315.project(tmp_path)
    (p / "src" / "s.txt").write_text(LINES)
    git(p, "commit", "-q", "-am", "a longer file")
    records = [S315.whole("fail", S315.BROKEN)] if red else []
    ran = _main_moves_in_the_first_gate(monkeypatch, p, *records)
    fix = {"replace": {"src/s.txt": ["line 1\n", "branch's 1\n"], **({S315.BROKEN: ["RED", "fixed"]} if red else {})}}
    fin = S315.finish(p, neo4j_driver, dc, **fix)
    assert fin["outcome"] == "merged" and fin["merge"]["attempts"] == 2, fin["merge"]
    assert [site for site, _ in ran] == ["merge_gate", "regate"], "the tip of attempt 2 is gated once"
    assert fin["merge"]["gate_evidence"]["source"] == "regate", "the evidence is the gate of the tip that merged"


# ================================================================ F-03: spellings of forms the guard says it reads

SPELLINGS = {
    "end_of_options_after_c": "bash -c -- 'pkill -f pytest'",
    "sudo_cluster": "sudo -nu root pkill -f pytest",
    "the_start_line_it_recommends": "perl -MPOSIX -e 'setsid; exec @ARGV' sh -c 'pkill -f pytest' > out.log 2>&1 &",
}


@pytest.mark.parametrize("command", SPELLINGS.values(), ids=list(SPELLINGS))
def test_f03_a_signal_written_out_on_the_line_is_read(session, command):  # noqa: F811
    assert _why(session, command)


# ================================================================ F-04: files left behind are on the record

@pytest.mark.usefixtures("neo4j_available", "clean_test_db")
def test_f04_an_addendum_left_behind_with_a_discarded_parent_is_on_the_record(tmp_path, neo4j_driver, dc):  # noqa: F811
    k = KEPT.Kept(tmp_path, neo4j_driver, dc, None, addendum=True)
    (k.p / KEPT.CHILD).write_text(k.text)
    git(k.p, "add", "--", KEPT.CHILD)
    git(k.p, "commit", "-q", "-m", "by hand", "--", KEPT.CHILD)
    k.end("withdrawn")
    assert KEPT._state(neo4j_driver, k.child)[0] == "proposed", "the task itself stays open"
    named = [r["path"] for rec in KEPT._records(k.p) for r in rec["not_landed"]]
    assert named == [KEPT.ADDENDUM], "what was not brought is in the one record, not on a log line alone"
