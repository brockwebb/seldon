"""SEL-346 (AD-035-R6 as amended by ADDENDUM 04): a session is judged by the model that served its own turns.

Factory's FAC-598 asked some of its readers to run on a second model. They wrote more than the session did, so the
largest count in `modelUsage` was theirs, and a finished session was blocked `model_substituted`. The streams here are
cut down from that log: the token counts are its own.
"""
from __future__ import annotations

import json

import pytest

from seldon.commands import dispatch as S

ASKED, OTHER, HAIKU = "claude-opus-5-6", "claude-fable-5-2", "claude-haiku-5-5"
SPEC = {"model": ASKED, "effort": "medium", "role": "primary", "cli_version": "2.1.357", "resolved_on": "2026-12-24"}


def _turn(model, parent=None) -> dict:
    return {"type": "assistant", "parent_tool_use_id": parent, "session_id": "s",
            "message": {"model": model, "role": "assistant", "content": [{"type": "text", "text": "x"}]}}


def _result(own_output: int, **output) -> dict:
    return {"type": "result", "subtype": "success", "usage": {"output_tokens": own_output},
            "modelUsage": {m: {"outputTokens": n, "inputTokens": 1} for m, n in output.items()}}


def _read(tmp_path, *records, before: str = "") -> dict:
    log = tmp_path / "t.log"
    log.write_text(before + "=== 2026-12-25T00:46:06Z | dispatch | claude -p\n"
                   + "".join(json.dumps(r) + "\n" for r in records) + "\nEXIT=0\n", encoding="utf-8")
    return S._model_receipt(log, len(before.encode()), SPEC)


def test_subagents_on_another_model_that_wrote_more_do_not_make_the_session_substituted(tmp_path):
    r = _read(tmp_path, {"type": "system", "subtype": "init", "model": ASKED}, _turn(ASKED),
              _turn(ASKED, "toolu_1"), _turn(OTHER, "toolu_2"), _turn(ASKED),
              _result(42819, **{ASKED: 130567, OTHER: 147304}))
    assert (r["ok"], r["served"], r["side_models"]) == (True, ASKED, [OTHER])


def test_a_swapped_session_is_caught_when_its_subagents_on_the_asked_model_wrote_more(tmp_path):
    r = _read(tmp_path, _turn(OTHER), _turn(ASKED, "toolu_1"), _turn(OTHER),
              _result(42819, **{ASKED: 147304, OTHER: 130567}))
    assert (r["ok"], r["served"], r["side_models"]) == (False, OTHER, [ASKED])


@pytest.mark.parametrize("turns", [(ASKED, OTHER, ASKED), (ASKED, ASKED, OTHER), (OTHER, ASKED, ASKED)])
def test_one_own_turn_served_by_another_model_is_a_substitution(tmp_path, turns):
    """The CLI's fallback is scoped to a turn, so a session can be swapped for one turn and come back."""
    r = _read(tmp_path, *map(_turn, turns), _result(900, **{ASKED: 800, OTHER: 100}))
    assert (r["ok"], r["served"], r["side_models"]) == (False, OTHER, [ASKED])


def test_a_message_the_cli_wrote_itself_is_not_a_swap(tmp_path):
    r = _read(tmp_path, _turn(ASKED), _turn("<synthetic>"), _result(7, **{ASKED: 7}))
    assert (r["ok"], r["served"], r["side_models"]) == (True, ASKED, [])


def test_a_small_side_call_is_listed_and_does_not_decide(tmp_path):
    r = _read(tmp_path, _turn(ASKED), _result(7, **{HAIKU: 1, ASKED: 7}))
    assert (r["ok"], r["served"], r["side_models"]) == (True, ASKED, [HAIKU])


@pytest.mark.parametrize("own", [[], [_turn("<synthetic>")], [{"type": "assistant", "message": {"content": []}}]])
def test_a_session_whose_own_turns_name_no_model_is_read_from_its_envelope(tmp_path, own):
    assert _read(tmp_path, *own, _result(7, **{ASKED: 7}))["ok"] is True
    assert _read(tmp_path, *own, _result(7, **{OTHER: 7}))["served"] == OTHER


@pytest.mark.parametrize("end", [[], [{"type": "result", "subtype": "error_during_execution"}]])
def test_own_turns_with_no_served_model_in_a_result_are_still_no_receipt(tmp_path, end):
    r = _read(tmp_path, _turn(ASKED), *end)
    assert (r["ok"], r["served"]) == (False, None)


def test_an_earlier_launch_in_the_same_log_is_not_read(tmp_path):
    before = json.dumps(_turn(OTHER)) + "\n"
    assert _read(tmp_path, _turn(ASKED), _result(7, **{ASKED: 7}), before=before)["ok"] is True
