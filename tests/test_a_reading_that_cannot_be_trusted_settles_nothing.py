"""SEL-396 (REVIEW-032 F-01 to F-05): a reading that cannot be relied on settles nothing, and two messages say why.

A gate on a tree with uncommitted files answers no red of its branch (AD-034-R31, Amendment 72.2). A pending register
record that cannot be read refuses a closing (AD-033-R18). A closure of main whose commit cannot be placed keeps a
blocked branch waiting (AD-034-R42). A refused merge names the cause that applied, and `seldon gate plan` says why a
branch's own red file is run. No Neo4j.
"""
from __future__ import annotations

import pytest

from seldon.commands.gate import _print_plan
from seldon.core import completion_gate as CG
from seldon.core import decisions as dr
from seldon.core import gate_plan as GP
from tests import test_a_block_on_mains_red_is_regated_when_the_red_files_pass as R42
from tests import test_a_gate_runs_the_file_its_own_branch_was_last_red_on as OWN
from tests.test_a_gate_runs_the_file_its_own_branch_was_last_red_on import repo as own_repo  # noqa: F401
from tests.test_loop001_register_seq import repo  # noqa: F401
from tests.test_sel373_an_amendment_and_a_closing_between_checkouts import _amending_record, _deprecate


# ------------------------------------------------------- F-01: a pass on a dirty tree does not answer the branch's red

def test_f01_a_pass_on_a_dirty_tree_leaves_the_branchs_red_a_candidate(own_repo):  # noqa: F811
    p = OWN.plan(own_repo, [OWN.gate(3, OWN.MINE, **OWN.RED_HERE),
                            OWN.gate(2, OWN.MINE, tests=[OWN.RED, OWN.OWN], dirty=True)])
    assert OWN.RED in p["tests"]


# ------------------------------------------- F-02: an amending record that cannot be read refuses the closing (R18)

def test_f02_a_pending_record_that_cannot_be_read_refuses_a_closing(repo):  # noqa: F811
    wa = repo.parent / "wt-a"
    _amending_record(wa)
    [p] = dr.Register("proj", wa).pending_files()
    p.write_text("<<<<<<< ours\n\t: [", encoding="utf-8")
    with pytest.raises(dr.RegisterError, match="cannot be read"):
        _deprecate(repo.parent / "wt-b")


# ----------------------------------------------- F-03: a closure whose commit cannot be placed is still main's red

@pytest.mark.parametrize("commit", [None, "e" * 40], ids=["no_commit", "not_on_main"])
def test_f03_a_standing_closure_that_cannot_be_placed_keeps_the_block_waiting(commit):
    events = [*R42._block(), *R42._landing("fix", R42.FIX, 35), R42._whole("s1", commit, 158, (R42.OTHER,))]
    assert R42._waits(R42._due(events))


# ------------------------------------------------------ F-04: the refusal says what made the evidence short

def test_f04_a_merge_over_a_red_scoped_gate_is_not_said_to_have_deferred_it(tmp_path):
    gate = {"outcome": "fail", "failed_files": ["tests/test_x.py"]}
    events = [{"event_type": "stop_gate", "event_id": "sg", "timestamp": "2026-12-30T10:00:00Z",
               "payload": {"task_id": "me", "verdict": "no_progress", "failed": ["gate"], "gate": gate}},
              {"event_type": "dispatch_finished", "event_id": "fin", "timestamp": "2026-12-30T11:00:00Z",
               "payload": {"task_id": "me", "outcome": "return_unfiled", "stop_gate": {"event_id": "sg"},
                           "merge": {"commit": "a" * 40, "gate_evidence": {
                               "source": "kept_regate", "regate_id": "rg", "checks": 1}}}}]
    got, why = CG.merged_finish(tmp_path, "main", events, "me")
    assert got is None and "kept_regate" in why, why
    assert "had deferred" not in why, why


# ------------------------------------------------------ F-05: `seldon gate plan` says why an own red is in the plan

def test_f05_the_printed_plan_names_a_file_taken_for_the_branchs_own_red(own_repo, capsys):  # noqa: F811
    p = OWN.plan(own_repo, [OWN.gate(3, OWN.MINE, **OWN.RED_HERE), OWN.gate(2, OWN.OTHER, tests=[OWN.RED])])
    assert p["always"]["own_red"] == [OWN.RED]
    _print_plan(p)
    said = [line for line in capsys.readouterr().out.splitlines() if OWN.RED in line]
    assert any(not line.startswith("  test ") for line in said), said


# ================================================================================ the same readings, from the other side

def test_f01_a_whole_pass_on_a_dirty_tree_answers_nothing_and_the_next_clean_pass_does(own_repo):  # noqa: F811
    red, dirty = OWN.gate(4, OWN.MINE, **OWN.RED_HERE), OWN.gate(3, OWN.MINE, tier="full", dirty=True)
    assert OWN.RED in OWN.plan(own_repo, [red, dirty])["tests"]
    clean = OWN.gate(2, OWN.MINE, tests=[OWN.RED, OWN.OWN], dirty=False)
    assert OWN.RED not in OWN.plan(own_repo, [red, dirty, clean])["tests"]


def test_f01_a_red_gate_on_a_dirty_tree_opens_a_red_and_its_rows_answer_none(own_repo, monkeypatch):  # noqa: F811
    monkeypatch.setattr(GP, "files_passed", lambda run, primary: {OWN.RED})
    first = OWN.gate(4, OWN.MINE, **OWN.RED_HERE)
    later = dict(tests=[OWN.RED, OWN.OWN], failed=[OWN.OWN])
    last = OWN.gate(2, OWN.OTHER, tests=[OWN.OWN])
    got = {dirty: OWN.plan(own_repo, [first, OWN.gate(3, OWN.MINE, dirty=dirty, **later), last])["always"]["own_red"]
           for dirty in (True, False)}
    assert got == {True: [OWN.OWN, OWN.RED], False: [OWN.OWN]}


def test_f02_a_closing_goes_through_once_the_record_can_be_read_and_amends_another(repo):  # noqa: F811
    wa = repo.parent / "wt-a"
    _amending_record(wa)
    [p] = dr.Register("proj", wa).pending_files()
    p.write_text("<<<<<<< ours\n\t: [", encoding="utf-8")
    with pytest.raises(dr.RegisterError, match=p.name):
        _deprecate(repo.parent / "wt-b")
    p.unlink()
    _deprecate(repo.parent / "wt-b")


@pytest.mark.parametrize("commit", [None, "e" * 40], ids=["no_commit", "not_on_main"])
def test_f03_a_repair_waits_too_while_the_standing_closure_cannot_be_placed(commit):
    """`repairs` asks that the branch's gate passed every file main is red on; of such a closure that is not known."""
    block = R42._block()
    block[-1]["payload"]["merge"]["gate"]["failed_files"] = [R42.OTHER]
    gate = R42._ev(GP.EVENT_GATE_RUN, {"task_id": "me", "call_site": "merge_gate", "tier": "scoped", "outcome": "fail",
                                       "failed_files": [R42.OTHER], "fork": R42.BASE,
                                       "started_at": R42._at(-0.5).isoformat()}, -0.2, "g-me")
    events, rows = [block[0], gate, block[1]], {"g-me": {R42.MINE}}
    assert R42._due(events, rows).get("repairs") == {R42.MINE: "base-f-me"}
    assert R42._waits(R42._due([*events, R42._whole("s1", commit, 158, (R42.OTHER,))], rows))


def test_f04_a_deferred_gate_is_still_said_to_be_deferred():
    """The verdict is the same for both causes; only the words differ."""
    kept = {"source": "kept_regate", "regate_id": "rg", "checks": 1}
    plan = {"gate": {"tier": GP.TIER_FULL, "reason": "no_slices", "deferred": CG.DEFERRED_TO_MERGE_ROUND}}
    red = {"gate": {"outcome": "fail", "failed_files": ["tests/test_x.py"]}}
    assert "had deferred" in CG.short_of(kept, plan) and "SEL-132" in CG.short_of(kept, plan)
    assert "`fail` on tests/test_x.py" in CG.short_of(kept, red) and "SEL-392" in CG.short_of(kept, red)
    assert CG.ruled_short(kept, plan) and CG.ruled_short(kept, red) and CG.short_of(kept, {"gate": {}}) is None
