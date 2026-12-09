"""SEL-197 (filing ccb65b31, AD-036-R58): a return's default prefix is never one the consumer's coordination lane matches.

`seldon cc return` with no `--prefix` numbers a return into a consumer by the prefix most of the consumer's numbered
tasks carry (AD-036-R18). In factory that became `OODA`, its check-in lane (`^OODA-\\d+`), whose branches may write only
`cc_tasks/**` and `for_operator/`, so a build-work return was refused `lane_wrote_outside` at the merge (OODA-306 and
six more). These tests build the consumer's graph holders and `seldon.yaml` and read the prefix `_prefix_for` picks.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from seldon.core import numbering as N
from seldon.core import returns as R


def _consumer(tmp_path: Path, lane: dict | None) -> Path:
    root = tmp_path / "consumer"
    root.mkdir()
    cfg = {"project": {"name": "consumer"}}
    if lane is not None:
        cfg["dispatch"] = {"coordination_lane": lane}
    (root / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return root


def _holders(monkeypatch, counts: dict) -> None:
    holders = []
    for prefix, n in counts.items():
        for i in range(1, n + 1):
            f = f"cc_tasks/2026-12-01_{prefix}-{i:03d}_x.md"
            holders.append(N.Holder(N.file_token(f), f"id-{prefix}-{i}", "completed", f, "graph"))
    monkeypatch.setattr(N, "graph_holders", lambda driver, database: holders)


def _answered(root: Path) -> R.Answered:
    return R.Answered(project="consumer", ref="abcd1234", root=root, artifact_id="abcd1234-0000",
                      source_file="cc_tasks/2026-12-05_filing_from_consumer_x.md", local=True, graph="seldon")


LANE = {"name_pattern": r"^OODA-\d+", "slots": 1, "writes": ["cc_tasks/**", "for_operator/[0-9]*.md"]}


def test_the_majority_prefix_the_lane_matches_is_skipped(tmp_path, monkeypatch):
    root = _consumer(tmp_path, LANE)
    _holders(monkeypatch, {"OODA": 310, "FAC": 294, "DIAG": 7})
    assert R._prefix_for(_answered(root), None, driver=object(), database="consumer") == "FAC"


def test_a_consumer_with_no_lane_keeps_the_majority_prefix(tmp_path, monkeypatch):
    root = _consumer(tmp_path, None)
    _holders(monkeypatch, {"OODA": 310, "FAC": 294})
    assert R._prefix_for(_answered(root), None, driver=object(), database="consumer") == "OODA"


def test_every_prefix_in_the_lane_is_refused_naming_prefix(tmp_path, monkeypatch):
    root = _consumer(tmp_path, LANE)
    _holders(monkeypatch, {"OODA": 3})
    with pytest.raises(R.ReturnError, match="--prefix"):
        R._prefix_for(_answered(root), None, driver=object(), database="consumer")


def test_an_explicit_prefix_still_wins_over_the_vote(tmp_path, monkeypatch):
    root = _consumer(tmp_path, LANE)
    _holders(monkeypatch, {"OODA": 310, "FAC": 294})
    assert R._prefix_for(_answered(root), "ooda", driver=object(), database="consumer") == "OODA"


def test_a_malformed_lane_is_refused_not_read_as_no_lane(tmp_path, monkeypatch):
    root = _consumer(tmp_path, {"name_pattern": "(", "slots": 1, "writes": ["cc_tasks/**"]})
    _holders(monkeypatch, {"OODA": 310, "FAC": 294})
    with pytest.raises(R.ReturnError, match="coordination_lane"):
        R._prefix_for(_answered(root), None, driver=object(), database="consumer")
