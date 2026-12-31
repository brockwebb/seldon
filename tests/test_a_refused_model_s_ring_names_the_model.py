"""SEL-384 (AD-035 ADDENDUM 05, SEL-052): what clears a block whose model the vendor refused is a usable model.

SEL-373 put the refused model into the block's reason. The ring still told the reader to make the RESULT and its checks
pass and regate, though the session had no model to work with. Each reason here is what `_finish_unmerged` itself
hands to the block, so the words the remedy reads cannot drift from the words the finish writes.
"""
from __future__ import annotations

import pytest

from seldon.commands import dispatch as S
from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D
from seldon.core import finish_rule as FR
from seldon.core import returns as RT
from seldon.core import usage_limit as UL

TASK = "abcdef12-0000-4000-8000-000000000000"
MODEL = "claude-opus-5-5"
REGATE_WORDS = "make the RESULT and its checks pass in the kept worktree, then `seldon dispatch regate abcdef12`"
REDRIVE_WORDS = "clear the cause, then `seldon dispatch redrive abcdef12` (`seldon dispatch status` shows the block)"
MERGE_WORDS = ("resolve what its merge_blocked Issue names in the kept worktree, then "
               "`seldon dispatch redrive abcdef12`")


@pytest.fixture
def reason_of(monkeypatch, tmp_path):
    """The block reason `_finish_unmerged` writes for an outcome; only its writes to the graph and git are stood in."""
    def reason(outcome: str, model: str | None = None, status: int | None = 404) -> str:
        said = []
        monkeypatch.setattr(S, "_block", lambda *_a, reason, **_k: said.append(reason))
        monkeypatch.setattr(S, "_state_of", lambda *_a: "in_progress")
        for module, name in ((S, "_emit"), (S, "_notify"), (S, "_record_and_push"), (S, "update_artifact"),
                             (W, "update_artifact"), (W, "_record_kept"), (W, "_reconcile_at_finish")):
            monkeypatch.setattr(module, name, lambda *_a, **_k: None, raising=False)
        monkeypatch.setattr(W, "_merge_issue", lambda *_a, **_k: "issue-id")
        finish = {"task_id": TASK, "exit_code": 1, "log_path": "logs/s.log", "worktree": "wt", "wall_clock_s": 1,
                  "usage_limit": {"rate_limit_type": "five_hour", "resets_at": "2026-12-30T20:00:00Z"},
                  "model_receipt": {"refused": {"model": model, "status": status}} if model else {}}
        merge = {"reason": "rebase_conflict", "files": ["a.py"]} if outcome == "merge_blocked" else None
        W._finish_unmerged(tmp_path, {}, None, None, None, "s1", {}, finish, "t1", outcome, merge=merge)
        assert len(said) == 1
        return said[0]
    return reason


@pytest.mark.parametrize("status", [404, None])
@pytest.mark.parametrize("model", [MODEL, "claude-opus-5-5[1m]"])
@pytest.mark.parametrize("outcome", [FR.STOP_GATE_UNPASSED, FR.SESSION_FAILED])
def test_the_remedy_of_a_refused_model_is_a_usable_model_and_a_redrive(reason_of, outcome, model, status):
    remedy = D.held_remedy(TASK, reason_of(outcome, model, status))
    assert f"refused {model}," in remedy
    assert "make a usable model available for the task's role" in remedy
    assert "`seldon dispatch redrive abcdef12`" in remedy
    assert "make the RESULT and its checks pass" not in remedy and "clear the cause" not in remedy


def test_only_a_stop_gate_block_also_names_the_regate_and_after_the_redrive(reason_of):
    """AD-034-R10 regates a kept branch with a committed RESULT, and only for this outcome. The reason does not say
    whether there is one, so the remedy names both."""
    remedy = D.held_remedy(TASK, reason_of(FR.STOP_GATE_UNPASSED, MODEL))
    assert remedy.index("redrive abcdef12") < remedy.index("committed RESULT") < remedy.index("regate abcdef12")
    assert "regate" not in D.held_remedy(TASK, reason_of(FR.SESSION_FAILED, MODEL))


@pytest.mark.parametrize("outcome, model, words", [
    (FR.STOP_GATE_UNPASSED, None, REGATE_WORDS),
    (FR.SESSION_FAILED, None, REDRIVE_WORDS),
    ("merge_blocked", None, MERGE_WORDS),
    ("merge_blocked", MODEL, MERGE_WORDS),
    (UL.USAGE_LIMIT, None, REDRIVE_WORDS),
    (UL.USAGE_LIMIT, MODEL, REDRIVE_WORDS),
])
def test_every_other_remedy_keeps_its_words(reason_of, outcome, model, words):
    assert D.held_remedy(TASK, reason_of(outcome, model)) == words


def test_an_unfiled_return_keeps_its_words_whatever_its_refusal_says():
    reason = W.unfiled_block_reason(f"{RT.RETURN_UNFILED}: model_unavailable: the vendor refused {MODEL}")
    remedy = D.held_remedy(TASK, reason, "cc_tasks/t1.md")
    assert remedy.startswith("its merge stands; file its return with `seldon cc return abcdef12`")
