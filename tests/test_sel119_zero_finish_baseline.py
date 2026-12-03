"""SEL-119 (REVIEW-010 F-03): R45's opt-in refuses a baseline that counted no finish.

A record anchored at AD-034-R45 whose statement reads "last 7 days: 0 finish(es), 0 blocked on overlapping writes
(...)" parsed to a baseline with `share: None` and counted as an opt-in, after which `state()` could never find the
reading above it and R45's return-to-declared rule never fired. `seldon dispatch status` never prints that form for an
empty window (it prints "no finish in the last 7 days"), and a baseline that measured nothing cannot be a comparator
(`parse_reading_words`' docstring; Nosek et al. 2018 on pre-registered comparators). It is `READING_NO_BASELINE`.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from seldon.core import optimistic as OP

ZERO = ("The project opts in to `dispatch.concurrency: optimistic`; its baseline as `seldon dispatch status` prints "
        "it: last 7 days: 0 finish(es), 0 blocked on overlapping writes (0 rebase_conflict, 0 regate_red on overlap); "
        "its append-only ledgers merge by union (merge=union, AD-034-R47).")


def _rec(rid, text, date="2026-12-01"):
    data = {"rationale": {"anchor": OP.ANCHOR}, "scope": ["proj"], "statement": text, "date": date}
    return SimpleNamespace(id=rid, status="accepted", get=data.get)


def test_a_zero_finish_baseline_is_no_baseline():
    rd = OP.readings([_rec("proj:OPT-0", ZERO)])["proj"][0]
    assert rd["problem"] == OP.READING_NO_BASELINE


def test_optimistic_with_only_a_zero_finish_record_is_refused_naming_it(tmp_path):
    p = tmp_path / "proj"
    p.mkdir()
    block = {"concurrency": OP.OPTIMISTIC}
    with pytest.raises(OP.OptimisticConfigError) as exc:
        OP.load_settings(block, p, {}, records=[_rec("proj:OPT-0", ZERO)])
    assert "proj:OPT-0" in str(exc.value) and "states no baseline" in str(exc.value), str(exc.value)


def test_a_zero_finish_record_is_not_the_opt_in_status_compares_with(tmp_path):
    p = tmp_path / "proj"
    p.mkdir()
    st = OP.state(p, {"concurrency": OP.OPTIMISTIC}, [], [_rec("proj:OPT-0", ZERO)])
    assert st["opt_in"] is None and "baseline in" not in st["line"]
