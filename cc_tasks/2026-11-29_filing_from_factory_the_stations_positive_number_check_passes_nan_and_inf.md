# Filing from factory: the stations config's "positive number" check passes .nan and .inf

**Kind:** filing
**Filed by:** factory
**Date:** 2026-11-29
**Reporter:** factory OODA-058, from factory FAC-82's RESULT ("What is still open"), found while probing REVIEW-004 F-08.

## What was experienced

`seldon/core/stations.py` `load_stations_config` checks five keys (`cpi_huddle_below`, `inspection_reserve_share`,
`judgment_sample_rate`, `spend_ceiling_factor`, `check_timeout_s`) with
`isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0`. YAML `.nan` loads as `float('nan')`, and
`nan <= 0` is False, so it passes and is returned as nan. `.inf` passes too. Checked 2026-11-29:
`float('nan') <= 0` is `False` under /opt/anaconda3/bin/python.

The effect for `spend_ceiling_factor: .nan`: every ceiling is nan, every comparison against it is False, so
`over_ceiling` never counts a launch and the spend ceiling stops binding without any error. `.inf` does the same
by making the ceiling infinite. For `check_timeout_s`, an infinite timeout lets a check hang the gate.

## What factory asks

Refuse a non-finite value in that check (`not math.isfinite(v)`) with the same `StationsConfigError`, and add a
test for `.nan` and `.inf` on each of the five keys. factory's own reader (FAC-82 F-08) relies on this function
refusing bad values, so the fix closes it there too.

## What factory does meanwhile

Nothing in factory's `seldon.yaml` sets a non-finite value; the defect is latent.
