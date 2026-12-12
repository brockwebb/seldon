"""SEL-232 Part B (answers factory filing `c9b931e4`; DIAG-009 conditions 3 and 4): an `ungated` refusal says what
the Stop gate ran, and the hold's remedy for an `ungated` block names what clears it.

The refusal text dated from SEL-042, when any check counted. Since SEL-062 and SEL-076 only a check that begins with
a declared evidence command does, and AR-009's finish (ai-readiness-kg store line 52840, `checks_run: 3,
checks_evidential: 0`) read "no Stop gate check ran". The hold's one remedy for every `merge_blocked` was a redrive,
which launches the same checks against the same main and blocks the same way (DIAG-009 section 4).

Each test was seen to fail on main's code at `6dd084f9` before the change.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from seldon.commands import dispatch_worktree as W
from seldon.core import dispatch as D

#: The two recorded finishes' Stop gate readings (ai-readiness-kg `seldon_events.jsonl` lines 51109 and 52840).
AR005 = {"passed": True, "verdict": "pass", "runs": 1, "checks_run": 0, "checks_evidential": 0}
AR009 = {"passed": True, "verdict": "pass", "runs": 1, "checks_run": 3, "checks_evidential": 0}


def test_a_finish_that_ran_no_check_is_told_no_check_ran():
    why = W.ungated_why(AR005, D.DEFAULT_EVIDENCE_COMMANDS)
    assert "no Stop gate check ran" in why
    assert "`dispatch.gate_command`" in why and "`pytest`" in why


def test_a_finish_that_ran_checks_none_evidence_is_told_the_count_and_the_commands():
    why = W.ungated_why(AR009, D.DEFAULT_EVIDENCE_COMMANDS)
    assert "no Stop gate check ran" not in why
    assert "ran 3 check(s)" in why
    assert "none begins with an evidence command" in why
    assert "`pytest`" in why and "`dispatch.evidence_commands`" in why


def test_the_two_texts_cannot_be_produced_for_each_other():
    a, b = W.ungated_why(AR005, D.DEFAULT_EVIDENCE_COMMANDS), W.ungated_why(AR009, D.DEFAULT_EVIDENCE_COMMANDS)
    assert a != b and "ran 3 check(s)" not in a


def test_declared_evidence_commands_are_named():
    why = W.ungated_why(AR009, D.load_evidence_commands(["uv run pytest", "seldon gate run"]))
    assert "`uv run pytest`" in why and "`seldon gate run`" in why


def test_evidential_checks_that_were_not_taken_are_not_called_none():
    """A Stop gate whose evidential checks the round did not take (a deferred full gate, main red, an R42 re-merge,
    an unrecordable reading) is not told that none of its checks was evidence."""
    why = W.ungated_why({**AR009, "checks_evidential": 1}, D.DEFAULT_EVIDENCE_COMMANDS)
    assert "none begins with an evidence command" not in why
    assert "1 evidence check(s)" in why


# ══════════════════════════════════════════════════════════════════════════════
# The hold's remedy
# ══════════════════════════════════════════════════════════════════════════════

REASON = "dispatcher: merge_blocked (exit 0; log logs/dispatch/x.log)"


def test_an_ungated_hold_names_what_clears_it_and_no_redrive_alone():
    remedy = D.held_remedy("75f34da7-dd83", REASON, "cc_tasks/x.md", merge_reason=W.UNGATED)
    assert "`dispatch.gate_command`" in remedy
    assert "evidence check" in remedy and "kept branch" in remedy
    assert "a redrive alone blocks the same way" in remedy
    # The redrive it names comes only after the gate is declared on main.
    assert remedy.index("`dispatch.gate_command`") < remedy.index("seldon dispatch redrive 75f34da7")


@pytest.mark.parametrize("merge_reason", [None, "conflict", "spec_modified", "regate_red", "uncommitted_changes"])
def test_every_other_merge_blocked_keeps_its_remedy(merge_reason):
    assert D.held_remedy("75f34da7-dd83", REASON, None, merge_reason=merge_reason) == (
        "resolve what its merge_blocked Issue names in the kept worktree, then `seldon dispatch redrive 75f34da7`")


def test_the_merge_reason_is_read_from_the_finish_that_set_the_block():
    events = [
        {"event_type": "dispatch_finished", "payload": {"task_id": "t1", "outcome": "merge_blocked",
                                                        "merge": {"reason": "conflict"}}},
        {"event_type": "dispatch_finished", "payload": {"task_id": "t2", "outcome": "merge_blocked",
                                                        "merge": {"reason": "ungated"}}},
        {"event_type": "dispatch_finished", "payload": {"task_id": "t1", "outcome": "merge_blocked",
                                                        "merge": {"reason": "ungated"}}},
        {"event_type": "dispatch_held", "payload": {"task_id": "t1", "merge": {"reason": "conflict"}}},
        {"event_type": "dispatch_finished", "payload": {"task_id": "t3", "outcome": "stop_gate_unpassed"}},
    ]
    assert D.finish_merge_reasons(events, {"t1", "t2", "t3", "t4"}) == {"t1": "ungated", "t2": "ungated",
                                                                       "t3": None}


def test_the_ring_for_an_ungated_block_carries_the_ungated_remedy(tmp_path, monkeypatch):
    """`_held` reads the merge reason from the store and the ring's recorded remedy is the `ungated` one."""
    from seldon.commands import dispatch as CD
    store = tmp_path / "seldon_events.jsonl"
    store.write_text(json.dumps({"event_type": "dispatch_finished", "timestamp": "2026-12-11T19:25:36Z",
                                 "payload": {"task_id": "75f34da7-dd83", "outcome": "merge_blocked",
                                             "merge": {"reason": "ungated"}}}) + "\n", encoding="utf-8")
    monkeypatch.setattr(CD, "_blocked_tasks", lambda *a: {"75f34da7-dd83": {
        "blocked_at": "2026-12-10T00:00:00Z", "reason": REASON, "name": "AR-009", "source_file": "cc_tasks/x.md"}})
    monkeypatch.setattr(CD, "_landed_by", lambda *a: {})
    emitted = []
    monkeypatch.setattr(CD, "_emit", lambda _p, _s, et, payload: emitted.append((et, payload)))
    monkeypatch.setattr(D, "read_held_state", lambda *a: {})
    monkeypatch.setattr(D, "write_held_state", lambda *a: None)
    monkeypatch.setattr(CD, "_run_notifier", lambda *a, **k: None)
    cfg = {"held_alarm_after_s": 0, "held_repeat_s": 0, "stop_file": ".seldon/DISPATCH_STOP",
           "lease_file": ".seldon/dispatch.lock", "notify": None, D.EVIDENCE_COMMANDS_KEY: D.DEFAULT_EVIDENCE_COMMANDS}
    CD._held(Path(tmp_path), "s", cfg, None, "db", dry_run=False)
    held = [p for et, p in emitted if et == D.EVENT_HELD]
    assert held and "`dispatch.gate_command`" in held[0]["remedy"], emitted
    assert held[0]["merge_reason"] == "ungated"
