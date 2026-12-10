"""SEL-203: this repository's seldon.yaml turns the record tier on (AD-036-R48, built by SEL-178R).

SEL-178R left `prior_art.internal.record_include` out of seldon.yaml until its release was promoted; its RESULT
("For factory" item 1) gives the value. Every consumer takes seldon's `prior_art` block by `ref`, so the key is read
here through seldon's own settings reader, the path every consumer's search takes.
"""
from pathlib import Path

import yaml

from seldon.core import prior_art as pa

REPO = Path(__file__).resolve().parent.parent

# The first value, from AD-036 ADDENDUM 26 and SEL-178R's RESULT.
RECORD_INCLUDE = ("cc_tasks/**", "docs/after_action/**", "docs/evidence/**")


def _settings() -> pa.Settings:
    return pa.settings(REPO, yaml.safe_load((REPO / "seldon.yaml").read_text()))


def test_record_include_is_the_value_sel178r_gives():
    assert _settings().record_include == RECORD_INCLUDE


def test_the_record_tier_has_roots():
    s = _settings()
    assert s.record_roots
    # One record root per design-tier root, by the same name, searching the record globs (R48).
    assert [r.name for r in s.record_roots] == [r.name for r in s.roots]
    assert all(r.include == RECORD_INCLUDE for r in s.record_roots)
