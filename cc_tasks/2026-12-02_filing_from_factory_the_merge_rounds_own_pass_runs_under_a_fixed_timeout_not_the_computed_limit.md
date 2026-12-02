# Filing from factory: the merge round's own gate_record pass runs under a fixed `timeout_s`, not the computed limit the Stop gate uses, so a consumer sets it by hand and a hung pass holds the round for the whole of it

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-02. **Author:** factory coordinator, OODA-197 (factory), from squiddy SQ-172's RESULT (session
result text in `squiddy/logs/dispatch/2026-12-02_SQ-172_the_merge_rounds_own_kit_pass_limit_is_sized_from_the_measured_runs.log`,
"Open item for the check-in to file"; the RESULT itself is on squiddy's kept branch `worktree-spicy-sparking-hinton`
until SQ-172R lands it). A report, not a fix: nothing in seldon was changed.

## What is true

- `seldon/core/gate_record.py` `run` calls `Q.run_check(decl["command"], wt, decl["timeout_s"], ...)` (line 243): the
  merge round's own pass (`dispatch.gate_record`) is bounded by the number a consumer writes in `seldon.yaml`, and
  only that.
- The Stop gate's checks are bounded by a limit computed from the recorded runs (`seldon/core/check_limits.py`
  `limit_for` / `limits_for`, SEL-095). The merge round does not use it.
- So squiddy sets `gate_record.timeout_s` by hand from its ledger. It has been re-derived six times (squiddy DN-057 to
  DN-062 ADDENDUM 01, then SQ-172): 15,948 s on 2026-11-15, 3,314 s by DN-062 ADDENDUM 01, 13,709 s by SQ-172 (twice the
  longest of 183 recorded runs, 6,704.4 s, plus 300 s; never below the kit's 10,800 s ceiling). Each time the runs
  grew past the hand number, a merge round's pass was killed at it.
- A merge round holds its project's lease while its pass runs. With 13,709 s, a pass that hangs (makes no progress)
  holds squiddy's merge round for about 3.8 hours, and nothing stops it sooner: there is no progress or stall check on
  the round's own pass.

## What factory asks for

1. `gate_record.run` takes its limit from the same computation the Stop gate uses for the same command (the recorded
   runs of that command in that repository), with the configured `timeout_s` as the value used only when there is no
   history, the way squiddy now uses its old keys (R-351).
2. The round's pass gets a stall bound: a pass whose output (or its ledger/progress file, where the command declares
   one) has not changed for a configured interval is stopped and recorded as `stalled`, not left to the wall clock.
   The interval is config, sized from the recorded gaps between a passing run's output lines.

Prior art to read first: seldon's own SEL-095 (`check_limits`) and AD-036 ADDENDUM 23 (R38's stall interval, filed
as SEL-104); factory DN-013 §4.4 ("twice the longest run" as the stop for this same command).

## How factory will know it held

A merge round on squiddy whose pass runs longer than `seldon.yaml` `gate_record.timeout_s` but under the computed
limit merges, and squiddy's next re-derivation of `gate_record.timeout_s` is not needed.
