"""The merge decision's rules, tested in process (AD-041-R1, R2, R5; SEL-195, plan item 5).

`seldon/core/merge_rule.py` holds three decisions that `commands/dispatch_worktree.py:_merge` used to take inline.
Each test here is the rule claim of a whole-pass test in `tests/test_dispatch_parallel.py`, made on that test's own
facts: the files its tasks write, its `merge=union` event store and its configuration. The whole-pass test that keeps
its pass names the wiring claim it still makes (SEL-195's RESULT). No git, file, graph, child process or clock.
"""
from __future__ import annotations

import json

import pytest

from seldon.core import merge_rule as MR
from seldon.core import worktree as WT

STORE = "seldon_events.jsonl"      # the scaffold's tracked event store, marked `merge=union`
KEY = "event_id"                   # the scaffold's `union_unique_key`
LEDGER = "state/spend_ledger.jsonl"


# ============================================================ 1. the re-gate on overlap

# `test_main_moving_under_the_write_set_reruns_the_gate`: a replaces line one of shared.txt and merges first; b
# replaces line six and writes out/b/mark. Both append to the store, and each commits its RESULT.
A_WRITES = ["cc_tasks/a_RESULT.md", "shared.txt", STORE]
B_WRITES = ["cc_tasks/b_RESULT.md", "out/b/mark", "shared.txt", STORE]


def test_main_moving_under_the_write_set_regates_on_the_files_both_changed_and_not_on_the_union_store():
    """The claim of `[green]` and `[red]`: main moved by a's merge, b rebased over it, and the re-gate is due on
    shared.txt alone. The store is in both write sets, but it is a union file, so it is not counted."""
    got = MR.regate_decision(A_WRITES, B_WRITES, [STORE], gate_declared=True)
    assert got == {"action": MR.REGATE, "overlap": ["shared.txt"]}


def test_without_a_declared_gate_an_overlap_is_regate_unavailable_and_names_the_files():
    got = MR.regate_decision(A_WRITES, B_WRITES, [STORE], gate_declared=False)
    assert got == {"action": MR.REGATE_UNAVAILABLE, "overlap": ["shared.txt"]}
    assert MR.REGATE_UNAVAILABLE == "regate_unavailable", "the merge-blocked reason on record"


@pytest.mark.parametrize("gate_declared", [True, False])
def test_main_moving_only_elsewhere_or_only_in_union_files_needs_no_regate(gate_declared):
    """Disjoint writes, and an overlap made only of union files, need no re-gate. The decision is the same with or
    without a gate, so a serial project with no gate merges such a task."""
    assert MR.regate_decision(["out/a/1.txt", STORE], ["out/b/1.txt", STORE], [STORE], gate_declared) == {
        "action": MR.NO_REGATE, "overlap": []}
    assert MR.regate_decision([], B_WRITES, [STORE], gate_declared)["action"] == MR.NO_REGATE


def test_the_overlap_is_sorted_and_counts_each_file_once():
    got = MR.regate_decision(["z.txt", "a.txt", "a.txt", "m.txt"], ["m.txt", "z.txt", "a.txt"], [], True)
    assert got["overlap"] == ["a.txt", "m.txt", "z.txt"]


# ============================================================ 2. main moved only by housekeeping

def test_a_busy_shared_ledger_is_housekeeping_so_the_round_rebases_inside_the_lease():
    """The claim of `test_a_busy_shared_ledger_does_not_cost_a_merge_attempt`: with `shared_paths` naming the ledger,
    a ledger line committed to main while the round gated is housekeeping. The round rebases over it and does not
    spend its one merge attempt."""
    assert MR.housekeeping_only([LEDGER], [], [LEDGER]) is True


def test_a_union_file_is_housekeeping_and_any_other_file_is_a_real_change():
    assert MR.housekeeping_only([STORE], [STORE], []) is True
    assert MR.housekeeping_only([STORE, LEDGER], [STORE], [LEDGER]) is True
    assert MR.housekeeping_only([LEDGER], [], []) is False, "the ledger is housekeeping only when declared shared"
    assert MR.housekeeping_only([STORE, "shared.txt"], [STORE], [LEDGER]) is False
    assert MR.housekeeping_only([], [], []) is True, "nothing arrived: nothing to start a round for"


# ============================================================ 3. the union verdict

def _line(event_id: str, **payload) -> str:
    return json.dumps({"event_id": event_id, "event_type": "note_recorded", "payload": payload}) + "\n"


def test_a_duplicate_event_id_in_a_union_file_blocks_and_names_the_file_and_the_id():
    """The claim of `test_a_duplicate_event_id_in_a_union_file_is_merge_blocked`: the session appended a copy of the
    store's first line. The union driver keeps both, the verdict names the store and the id, and the round blocks
    `union_invalid` on it."""
    base = (_line("e1", stem="x") + _line("e2", stem="y")).encode()
    tip = base + _line("e1", stem="x").encode()
    assert MR.union_verdict({STORE: (tip, base)}, KEY) == {
        STORE: {"malformed_lines": [], "duplicate_ids": ["e1"]}}


def test_a_fused_line_is_named_as_malformed_and_a_clean_append_passes():
    base = _line("e1").encode()
    fused = base + (_line("e2").rstrip("\n") + _line("e3")).encode()
    assert MR.union_verdict({STORE: (fused, base)}, KEY) == {STORE: {"malformed_lines": [2], "duplicate_ids": []}}
    assert MR.union_verdict({STORE: (base + _line("e2").encode(), base)}, KEY) == {}


def test_only_the_files_that_fail_are_named_and_a_file_new_on_the_branch_is_judged_whole():
    base = _line("e1").encode()
    texts = {STORE: (base + _line("e2").encode(), base),
             "other.jsonl": ((_line("k") + _line("k")).encode(), None)}
    assert MR.union_verdict(texts, KEY) == {"other.jsonl": {"malformed_lines": [], "duplicate_ids": ["k"]}}
    assert MR.union_verdict({}, KEY) == {}


def test_the_union_check_keeps_its_name_in_the_git_module():
    """`worktree.check_union_text` moved to the rule module unchanged. Its callers keep the old name."""
    assert WT.check_union_text is MR.check_union_text
