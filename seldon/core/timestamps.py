"""The one parser for the timestamps seldon's dispatcher reads from its event store, logs and state files.

SEL-077 (REVIEW-004 F-07): `seldon/core/dispatch.py` defined `_parse_ts` twice (pyflakes F811, the second silently
replacing the first for every caller, the class REVIEW-003 F-21 fixed in `stations.py`), and `stations._parse_ts` left a
naive timestamp naive, so a caller subtracting it from an aware `now` raised `TypeError`. `dispatch`, `stations` and
`interruption` now bind their `_parse_ts` to `parse_ts` here, and `tests/test_sel077_part_b.py` runs pyflakes' F811
over the package.

Not used by `moving._parse_ts`, which raises with the artifact it read (its caller wants the failure), nor by
`handoff._parse_iso`, which also reads Neo4j temporal values.
"""
from __future__ import annotations

from datetime import datetime, timezone


def parse_ts(value) -> datetime | None:
    """An aware UTC datetime from an ISO 8601 string or a datetime, or None when `value` is empty or does not parse.

    A `Z` suffix is UTC (`fromisoformat` reads it only from Python 3.11). A naive value is read as UTC: seldon writes
    every timestamp in UTC, so a naive one lost its suffix, not its zone. An aware value in another zone is converted,
    so every result compares and subtracts with `datetime.now(timezone.utc)`."""
    if not value:
        return None
    if isinstance(value, datetime):
        ts = value
    else:
        try:
            ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    return ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)
