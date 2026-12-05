"""SEL-061 Part B.2 (AD-031-R8): the touch selection hands the RESULT of the previous task of the same series.

SEL-061 Part A counted the week of sessions SEL-060's selection chose hits for: the RESULT of the latest earlier task
with the same code prefix (`OODA-279` for `OODA-280`, `SEL-060` for `SEL-061`), when recall did not hand it, was opened
unprompted by 131 of 637 sessions (20.6%), against 5.0% for the file-history hits recall did hand
(`docs/evidence/sel061/part_b.md`). These tests pin the stage that hands it: first, ahead of what the task cites (its handed
and unprompted open rates both exceed the cited stage's), at most `max_previous_hits`, absent meaning off. On main before SEL-061 there is no such stage, so the tests
that expect the hit fail there.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import recall as R
from tests.test_sel060_recall_selection import NEW_TASK, SELECTION, _commit, _config, repo  # noqa: F401 (fixture)

STEM = "2026-02-01_TASK-010_frob"
PREV = "demo:2026-01-03_TASK-003_gamma_RESULT"


def test_the_previous_task_of_the_series_comes_first_then_the_cited_then_file_history(repo: Path):
    r = R.recall(repo, _config({**SELECTION, "max_previous_hits": 1}), NEW_TASK, task_stem=STEM)
    assert [h.id for h in r.hits] == [PREV, "demo:2026-01-02_TASK-002_beta_RESULT",
                                      "demo:2026-01-01_TASK-001_alpha_RESULT"]
    h = next(h for h in r.hits if h.id == PREV)
    assert h.arms == ["previous"]
    assert h.why == "TASK-003 is the latest earlier TASK task with a RESULT"


def test_absent_or_zero_is_off_and_the_list_is_sel060s(repo: Path):
    for sel in (SELECTION, {**SELECTION, "max_previous_hits": 0}):
        r = R.recall(repo, _config(sel), NEW_TASK, task_stem=STEM)
        assert PREV not in [h.id for h in r.hits]


def test_a_cited_predecessor_is_not_handed_twice(repo: Path):
    text = NEW_TASK.replace("It follows TASK-002", "It follows TASK-003")
    r = R.recall(repo, _config({**SELECTION, "max_previous_hits": 1}), text, task_stem=STEM)
    ids = [h.id for h in r.hits]
    assert ids.count(PREV) == 1
    assert r.hits[0].id == PREV and r.hits[0].arms == ["cited"] and r.hits[0].why == "the task cites TASK-003"
    # The stage does not reach past the latest one to fill its slot.
    assert "demo:2026-01-02_TASK-002_beta_RESULT" not in ids


def test_only_an_earlier_number_of_the_same_prefix_in_the_own_repository(repo: Path):
    _commit(repo, "TASK-020 later, OTHER-009 another series", {
        "cc_tasks/2026-01-05_TASK-020_later_RESULT.md": "# RESULT: TASK-020\n",
        "cc_tasks/2026-01-05_OTHER-009_other_RESULT.md": "# RESULT: OTHER-009\n"}, "2026-01-05T12:00:00")
    r = R.recall(repo, _config({**SELECTION, "max_previous_hits": 1}), NEW_TASK, task_stem=STEM)
    prev = [h.id for h in r.hits if h.arms == ["previous"]]
    assert prev == [PREV]


def test_as_of_picks_the_predecessor_the_record_held_that_day(repo: Path):
    r = R.recall(repo, _config({**SELECTION, "max_previous_hits": 1}), NEW_TASK, task_stem=STEM, as_of="2026-01-02")
    assert [h.id for h in r.hits if h.arms == ["previous"]] == []  # TASK-002 is cited, so stage 1 already has it
    assert "demo:2026-01-03_TASK-003_gamma_RESULT" not in [h.id for h in r.hits]


def test_a_task_without_a_code_gets_no_predecessor(repo: Path):
    r = R.recall(repo, _config({**SELECTION, "max_previous_hits": 1}), NEW_TASK, task_stem="frob_notes")
    assert all(h.arms != ["previous"] for h in r.hits)


@pytest.mark.parametrize("bad", [-1, True, 1.5, "1"])
def test_a_malformed_value_is_refused(bad):
    with pytest.raises(R.RecallError, match="max_previous_hits"):
        R.selection_of({**SELECTION, "max_previous_hits": bad})


def test_seldons_own_block_hands_one_predecessor():
    import yaml

    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text())
    assert R.settings(cfg).selection["max_previous_hits"] == 1
