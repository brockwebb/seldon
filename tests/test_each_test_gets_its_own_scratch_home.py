"""SEL-283 ADDENDUM 01: one test's scratch home is not seen by the next.

`tests/conftest.py` gave every test of a worker one `SELDON_SCRATCH_HOME`. `sweep_scratch` returns early while that home
does not exist, so a test whose project has no `seldon.yaml` passed or failed by whether an earlier test had made a
launch folder: the merge gate failed twice on `tests/test_sel086_part_a.py`, which passed alone each time. The two cases
below do the same thing on purpose; whichever runs second fails when the home is shared.
"""
from __future__ import annotations

import pytest

from seldon.core import dispatch as D


@pytest.mark.parametrize("child", ["1111aaaa", "2222bbbb"])
def test_a_test_starts_with_no_scratch_home_whatever_ran_before(child):
    assert not D.scratch_home().exists(), "an earlier test's launch folders are in this test's scratch home"
    assert D.make_scratch("SEL-283_a_task", child)["scratch"]
