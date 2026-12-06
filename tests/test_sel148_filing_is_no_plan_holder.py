"""SEL-148 Part A (REVIEW-014 F-02): a filing that quotes a plan item is not that item's holder.

SEL-133's `plan_item_refusal` read every registered, unfreed task as a possible holder of a plan item, filings
included. A filing's headers are not read (AD-036-R17), and registration already skips the check for a filing as a
filer (`seldon/commands/cc.py`, the SEL-133 comment before `plan_item_refusal`); the holder side did not. So a
filing from another repository whose header block quoted `**Plan:** <path>#<item>` held that item, and the real task
filed to answer it was refused `plan_item_taken`. The holder query now excludes `task_kind: filing`.
"""
from __future__ import annotations

import pytest

from seldon.core import filing as F
from tests.test_num001r_task_numbers_allocated import repo  # noqa: F401  (fixture)
from tests.test_plan_item_filed_once import PLAN, _register, _text, neo4j

LINE = f"**Plan:** factory:{PLAN}#W3"

FILING = f"""# Consumer filing from factory: the plan's W3 needs the producer

**Kind:** filing
**Filed by:** factory
{LINE}
**Date:** 2026-12-05. A report of what the consumer observed; no candidacy headers.

## What the consumer observed

1. W3 of the plan waits on the producer. This filing proposes no fix.
"""


@neo4j
def test_an_open_filing_quoting_a_plan_item_does_not_hold_it(repo, neo4j_driver):  # noqa: F811
    filing = _register(repo, neo4j_driver, "2026-12-05_factory_filing_w3.md", FILING)
    assert filing["artifact_id"] and not filing["existing"]
    # The task filed to answer it, naming the same item, registers.
    out = _register(repo, neo4j_driver, "2026-12-05_SEL-500_w3.md", _text("SEL-500", LINE))
    assert out["artifact_id"] and not out["existing"]


@neo4j
def test_an_open_task_quoting_the_same_line_still_holds_it(repo, neo4j_driver):  # noqa: F811
    _register(repo, neo4j_driver, "2026-12-05_factory_filing_w3.md", FILING)
    held = _register(repo, neo4j_driver, "2026-12-05_SEL-500_w3.md", _text("SEL-500", LINE))
    with pytest.raises(ValueError, match=rf"{F.PLAN_ITEM_TAKEN}: .*W3.*SEL-500.*{held['artifact_id'][:8]}"):
        _register(repo, neo4j_driver, "2026-12-05_SEL-501_w3_again.md", _text("SEL-501", LINE))
