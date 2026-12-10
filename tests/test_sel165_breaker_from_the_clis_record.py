"""SEL-165: the classifier breaker is read only from the CLI's own record, and a session the network cut off is
`interrupted` ahead of it (filing `dc4c5ad8`; `cc_tasks/2026-12-06_SEL-165_..._interrupted.md`).

SEL-110's session read `seldon/core/stations.py`, which holds the breaker text, and the network then cut it off. Its
finish was recorded `classifier_breaker` with zero `classifier_block` events, because `_classifier_reading` tested the
text over every byte of the log. The fixture `docs/evidence/sel165/sel110_log_tail.jsonl` is that session's real
stream, cut by `docs/evidence/sel165/cut_fixture.py`.

Where the CLI writes its breaker (`docs/evidence/sel165/record.md`): CLI 2.1.337 throws `Agent aborted: too many
classifier denials in headless mode` as an error; a turn that throws ends in the run's final `result` record,
subtype `error_during_execution`, with the message in its `errors` list. Its stderr, merged into the log, is the
CLI's other own channel. A `user` tool result and `assistant` text are conversation, and never the CLI's status.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import finish_rule as FR
from seldon.core import interruption as INT
from seldon.core import stations as QS
from seldon.core.events import read_events
from tests.dispatch_scaffold import (
    RESEARCH_YAML, add_task, make_project, register, run_cli, task_states, write_stub,
)

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "docs" / "evidence" / "sel165" / "sel110_log_tail.jsonl"
#: The CLI's own record of its breaker: the run's final `result`, as CLI 2.1.337 builds it for a thrown error.
CLI_BREAKER_RECORD = {"type": "result", "subtype": "error_during_execution", "is_error": True,
                      "errors": ["Agent aborted: " + QS.CLASSIFIER_BREAKER_TEXT]}
HEADER = "=== 2026-12-03T10:11:34Z | dispatch | claude -p 'Read CLAUDE.md, then execute cc_tasks/x.md'"
INIT = {"type": "system", "subtype": "init", "cwd": "/w", "session_id": "s"}
NO_SLEEP = {"read": True, "sleeps": [], "error": None}


def _log(tmp_path: Path, body: list) -> Path:
    """A session log as `_run` writes it: its header, the CLI's records, `EXIT=`."""
    log = tmp_path / "logs" / "s.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("\n".join([HEADER] + body + ["EXIT=1", ""]), encoding="utf-8")
    return log


def _reading(tmp_path: Path, body: list) -> dict:
    p = make_project(tmp_path / "p")
    return S._classifier_reading(p, "child", _log(tmp_path, body), 0)


def _fixture_lines() -> list:
    return FIXTURE.read_text(encoding="utf-8").splitlines()


def test_the_fixture_is_sel110s_cut_off_session_holding_the_breaker_text_in_a_tool_result():
    recs = [json.loads(x) for x in _fixture_lines()]
    holders = [r["type"] for r in recs if QS.CLASSIFIER_BREAKER_TEXT in json.dumps(r)]
    assert holders == ["user"]
    assert "ENOTFOUND" in json.dumps(recs[-2]) and recs[-1]["type"] == "result"


def test_sel110s_tail_is_not_a_breaker(tmp_path):
    assert _reading(tmp_path, [json.dumps(INIT)] + _fixture_lines())["breaker"] is False


def test_breaker_text_only_in_a_user_tool_result_is_not_a_breaker(tmp_path):
    user = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": "t", "content": "Agent aborted: " + QS.CLASSIFIER_BREAKER_TEXT}]}}
    assistant = {"type": "assistant", "message": {"role": "assistant", "model": "m", "content": [
        {"type": "text", "text": "the CLI says: Agent aborted: " + QS.CLASSIFIER_BREAKER_TEXT}]}}
    assert _reading(tmp_path, [json.dumps(INIT), json.dumps(user), json.dumps(assistant)])["breaker"] is False


def test_breaker_text_in_a_success_result_is_the_models_answer_not_a_breaker(tmp_path):
    """A `result` record's `result` field is the final assistant text, so it is conversation too."""
    answer = {"type": "result", "subtype": "success", "is_error": False,
              "result": "I read `" + QS.CLASSIFIER_BREAKER_TEXT + "` in stations.py"}
    assert _reading(tmp_path, [json.dumps(INIT), json.dumps(answer)])["breaker"] is False


def test_the_clis_result_record_is_still_a_breaker(tmp_path):
    r = _reading(tmp_path, [json.dumps(INIT), json.dumps(CLI_BREAKER_RECORD)])
    assert r["breaker"] is True and r["breaker_from"] == "result.errors"


def test_the_clis_stderr_line_is_a_breaker_and_the_launch_prompt_is_not(tmp_path):
    """Stderr is merged into the log, so a plain line after the CLI's first record is the CLI's. The launch header's
    prompt runs over several plain lines before any record; those are the dispatcher's, not the CLI's."""
    stderr = "Error: Agent aborted: " + QS.CLASSIFIER_BREAKER_TEXT
    r = _reading(tmp_path, [json.dumps(INIT), stderr])
    assert r["breaker"] is True and r["breaker_from"] == "stderr"
    assert _reading(tmp_path / "b", ["  recall: " + stderr, json.dumps(INIT)])["breaker"] is False


def test_the_reader_starts_at_the_launch_offset(tmp_path):
    p = make_project(tmp_path / "p")
    log = _log(tmp_path, [json.dumps(INIT), json.dumps(CLI_BREAKER_RECORD)])
    end = log.stat().st_size
    with log.open("a", encoding="utf-8") as fh:
        fh.write(HEADER + "\n" + json.dumps(INIT) + "\nEXIT=0\n")
    assert S._classifier_reading(p, "child", log, end)["breaker"] is False


# ------------------------------------------------------------------------------------------------ the finish's order

def _facts(**kw):
    base = {"exit_code": 1, "committed": False, "gate": {"passed": False, "verdict": None}, "green": False,
            "breaker": True, "database_failed": False, "graph_state": "in_progress",
            "terminal_states": ("completed", "abandoned"), "receipt_ok": True, "max_resumes": INT.MAX_RESUMES}
    return {**base, **kw}


def _classify(reading):
    return FR.classify_finish(_facts(), hard_stops=lambda: [], andon=lambda: [],
                              interruption=lambda: (reading, INT.worth_recording(reading)))


def test_a_breaker_with_transport_evidence_is_interrupted():
    out = _classify({"interrupted": True, "evidence": ["retries_exhausted"], "resumes_before": 0})
    assert out["outcome"] == FR.INTERRUPTED


def test_a_breaker_without_transport_evidence_is_still_a_breaker():
    out = _classify({"interrupted": False, "evidence": [], "undecided": None, "resumes_before": 0})
    assert out["outcome"] == FR.CLASSIFIER_BREAKER


def test_a_green_breaker_is_still_merged_without_asking_the_transport():
    """AD-034 ADDENDUM 02 unchanged: green work goes on to the merge, whatever the breaker or the transport."""
    def never():
        raise AssertionError("the interruption reader was asked for green work")
    out = FR.classify_finish(_facts(exit_code=0, committed=True, gate={"passed": True, "verdict": "pass"},
                                    green=True), hard_stops=lambda: [], andon=lambda: [], interruption=never)
    assert out["outcome"] == FR.MERGE


def test_sel110s_tail_is_classed_interrupted_by_its_own_stream():
    lines = _fixture_lines()
    reading = INT.classify(lines=lines, exit_code=1, result_committed=False, gate={"passed": False, "verdict": None},
                           stopped=[], settings=INT.load_settings(None), sleeps=lambda s, e: NO_SLEEP)
    assert reading["interrupted"] and "retries_exhausted" in reading["evidence"]
    assert "transport_error" in reading["evidence"]


# ------------------------------------------------------------------------------------------------ through the dispatcher

@pytest.fixture
def dc():
    from seldon.domain.loader import load_domain_config
    return load_domain_config(RESEARCH_YAML)


def _payloads(p, kind):
    return [e["payload"] for e in read_events(p) if e["event_type"] == kind]


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("blocks", [0, 3])
def test_sel110s_tail_through_the_finish_is_interrupted_with_no_classifier_stop(tmp_path, neo4j_driver, dc,
                                                                                monkeypatch, blocks):
    """SEL-110 as it ran (0 blocks), and the same tail after three real blocks with the CLI's own breaker record
    printed: either way the transport cut it off, so it is `interrupted` and resumed, and no classifier `line` stop
    (which would also exclude it from `interruption.classify`) is recorded."""
    from seldon.commands.dispatch import dispatch_group
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(INT, "host_sleeps", lambda settings, start, end, run=None: NO_SLEEP)
    p = make_project(tmp_path)
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-03T00:00:00Z")
    spec = {"result": False, "tail": str(FIXTURE), "exit": 1, "classifier_blocks": blocks}
    if blocks:
        spec["print"] = json.dumps(CLI_BREAKER_RECORD)
    write_stub(p, {"a": spec})
    assert run_cli(p, dispatch_group, ["once"]).exit_code == 0
    fin = _payloads(p, D.EVENT_FINISHED)[-1]
    assert fin["outcome"] == INT.INTERRUPTED, fin
    assert fin["classifier_blocks"] == blocks
    assert not [s for s in _payloads(p, QS.EVENT_SESSION_STOP) if s.get("station") == "classifier"]
    assert task_states(neo4j_driver)["a"] == "blocked"
