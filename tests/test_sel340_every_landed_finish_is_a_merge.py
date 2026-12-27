"""SEL-340 (REVIEW-024 F-01, F-03): which seldon change a repository's release holds, read from seldon's record.

F-01: a merge is a merge whatever its finish still owes (`stations.LANDED_OUTCOMES`, the one definition since SEL-135).
F-03: a by-hand move of `current` did not bring a change its release lacks; a pass's own promotion after the merge did,
whatever the containment test says (AD-037 ADDENDUM 22 section 4).
"""
from __future__ import annotations

import pytest

from seldon import release as REL
from seldon.commands import dispatch as S
from seldon.core import dispatch as D
from seldon.core import stations as Q
from tests.test_a_task_held_for_a_release_is_waiting import (  # noqa: F401
    FILE, MERGED_AT, _ev, _registered, _waits, world)
from tests.test_a_task_runs_on_a_release_that_holds_its_change import _commit, _task

LATER = "2026-12-26T14:00:00.000000Z"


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


@pytest.mark.parametrize("outcome", ["merge_blocked", "session_failed", "breaker_tripped_merged"])
def test_a_finish_that_did_not_land_is_no_merge(outcome):
    """`breaker_tripped_merged` is a notification's word; the finish of such a merge says `merged`."""
    assert S.merge_event_of([_ev(D.EVENT_FINISHED, outcome=outcome, source_file=FILE, merge={"commit": "a" * 40})],
                            "SEL-212") is None


@pytest.mark.parametrize("outcomes", [("parts_not_in_merge", "merged"), ("merged", "return_unfiled")])
def test_of_two_landed_finishes_the_newest_decides(outcomes):
    events = [_ev(D.EVENT_FINISHED, outcome=o, source_file=FILE, merge={"commit": c * 40})
              for o, c in zip(outcomes, "ab")]
    assert S.merged_commit_of(events, "SEL-212") == "b" * 40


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


def _both_forms(world):  # noqa: F811
    """The held row for the task and for its commit: the header's two forms must read the same history alike."""
    return [world.row("SEL-212"), world.row(world.change[:12])]


def test_a_promotion_by_hand_of_a_release_without_the_change_is_not_its_arrival(world):  # noqa: F811
    """`seldon release promote <sha>` takes any commit, so it promises nothing about a merge before it."""
    world.pin()
    world.merge()
    world.events.append(_ev(REL.EVENT_RELEASE_PROMOTED, LATER, to=world.base, by="command"))
    for row in _both_forms(world):
        assert _waits(row)
        assert "waits for seldon's next release" in "\n".join(S._refusal_lines([row], {}))


@pytest.mark.parametrize("kind", [REL.EVENT_RELEASE_PROMOTED, REL.EVENT_RELEASE_ROLLED_BACK])
def test_a_by_hand_move_to_a_release_that_holds_the_change_is_its_arrival(world, kind):  # noqa: F811
    world.pin()
    world.merge()
    world.events.append(_ev(kind, LATER, to=world.change, by="command"))
    for row in _both_forms(world):
        assert "has held" in "\n".join(S._refusal_lines([row], {}))
