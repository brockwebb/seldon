"""SEL-401 (AD-034 ADDENDUM 72, Amendments 72.3 to 72.5; REVIEW-033 F-03): a whole gate that passed on a tree with
uncommitted files says nothing of main.

A session that has not committed has main's commit as its HEAD, so its whole pass over an uncommitted repair read as
main being green: it answered main's red, spent a blocked branch's one re-gate, and put off the scheduled run.

Planted records; no Neo4j.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from seldon.core import gate_plan as GP
from tests import test_a_block_on_mains_red_is_regated_when_the_red_files_pass as R42
from tests.test_sel055_scheduled_gate import GCFG


def _dirty(event: dict) -> dict:
    event["payload"]["dirty"] = True
    return event


def test_f03_a_dirty_whole_pass_does_not_make_main_green():
    block = R42._block()
    assert R42._waits(R42._due(block))
    assert R42._waits(R42._due([*block, _dirty(R42._whole("d1", R42.LATER, 60))]))


def test_f03_a_dirty_whole_pass_does_not_answer_mains_red():
    red = R42._whole("s1", R42.FIX, 30, (R42.OTHER,))
    got = GP.main_reds([red, _dirty(R42._whole("d1", R42.LATER, 60))], is_ancestor=R42._anc, main=R42.MAIN,
                       passed=lambda run: set())
    assert got.get(R42.OTHER) == [red], got


def test_f03_a_dirty_whole_pass_does_not_put_off_the_scheduled_run():
    last = R42._whole("s1", R42.BASE, 0)
    now = R42.NOW + timedelta(seconds=GCFG["full_every_s"] + 60)
    assert GP.scheduled_due([last], GCFG, idle=True, now=now)
    dirty = _dirty(R42._whole("d1", R42.LATER, 60))
    dirty["payload"]["call_site"] = "cli"
    assert GP.scheduled_due([last, dirty], GCFG, idle=True, now=now)


def test_the_same_passes_on_a_clean_tree_still_count():
    """What the change must not take away: each reading above, with nothing uncommitted."""
    clean = R42._whole("c1", R42.LATER, 60)
    clean["payload"].update(call_site="cli", dirty=False)
    assert R42._due([*R42._block(), clean])["due"]
    red = R42._whole("s1", R42.FIX, 30, (R42.OTHER,))
    # By hand, not scheduled: the closure still holds, and the file is answered.
    assert GP.main_reds([red, clean], is_ancestor=R42._anc, main=R42.MAIN, passed=lambda run: set()) == {}
    now = R42.NOW + timedelta(seconds=GCFG["full_every_s"] + 60)
    assert GP.scheduled_due([R42._whole("s1", R42.BASE, 0), clean], GCFG, idle=True, now=now) is None


def test_the_status_lines_age_is_read_from_the_same_gate_as_the_schedule():
    last = R42._whole("s1", R42.BASE, 0)
    dirty = _dirty(R42._whole("d1", R42.LATER, 60))
    dirty["payload"]["call_site"] = "cli"
    now = R42.NOW + timedelta(seconds=GCFG["full_every_s"] + 60)
    got = GP.full_gate_age([last, dirty], GCFG, now=now)
    assert got["event_id"] == "s1" and got["state"] == "due", got


def test_a_dirty_run_of_the_red_file_alone_on_main_does_not_answer_it():
    events = R42._block()
    alone = R42._whole("a1", R42.FIX, 30)
    alone["payload"].update(call_site=GP.CALL_SITE_RED_ALONE, tier=GP.TIER_SCOPED, base=R42.FIX, tests=[R42.MINE])
    assert R42._due([*events, alone])["due"]
    assert R42._waits(R42._due([*events, _dirty(alone)]))


@pytest.mark.parametrize("payload, holds", [
    ({"outcome": "pass"}, True),
    ({"outcome": "pass", "dirty": False}, True),
    ({"outcome": "pass", "dirty": True}, False),
    ({"outcome": "fail", "dirty": False}, False),
    ({"outcome": "timeout"}, False),
    ({}, False),
])
def test_a_clean_pass_is_a_pass_with_nothing_uncommitted(payload, holds):
    assert GP.clean_pass(payload) is holds
