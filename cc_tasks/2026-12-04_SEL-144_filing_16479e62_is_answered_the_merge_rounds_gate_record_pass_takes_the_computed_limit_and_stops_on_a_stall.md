# SEL-144: filing 16479e62 is answered: the merge round's own gate_record pass takes the computed check limit and stops on a stall

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-278 (the coordinator's check-in), answering filing `16479e62`, which had waited 48.3 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_the_merge_rounds_own_pass_runs_under_a_fixed_timeout_not_the_computed_limit
**Filing answered:** `16479e62`, `cc_tasks/2026-12-02_filing_from_factory_the_merge_rounds_own_pass_runs_under_a_fixed_timeout_not_the_computed_limit.md`. Not in seldon's code at main `b6190c14` on 2026-12-04 (read by OODA-278): `seldon/core/gate_record.py:243` `run` calls `Q.run_check(decl["command"], wt, decl["timeout_s"], ...)` with the configured number only; its one caller, `seldon/commands/dispatch_worktree.py:2386`, passes no limit; `seldon/core/check_limits.py` `limit_for` (line 422) and `limits_for` (line 480) are read by the Stop gate (`seldon/core/stations.py:1048`, `:1617`) and not by the merge round.
**Governing:** AD-034 (the merge round) and its ADDENDUM 23 (SEL-095, the computed check limit); AD-036 ADDENDUM 23 (R38's stall interval, SEL-104); AD-036-R16 and R17 (an answer files its own return); AD-038-R48 (a registered header is not edited in place).
**Prior art:** seldon's own SEL-095 (`check_limits`, the limit computed from recorded runs) and SEL-104 (R38's stall interval); factory DN-013 §4.4 ("twice the longest run" for this same command). Outside: the watchdog / progress-timeout pattern (a job killed on no output for an interval rather than on a wall clock), as in GitLab CI's `timeout` versus a no-output timeout and Jenkins' `timeout(activity: true)` (the "Build Timeout" plugin's "no activity" strategy). The session verifies each against its documentation and records the verdict in the decision file.
**Failure class:** seldon:filing | seen before: first (no class holds 16479e62; the lookup's register is partial and could not read seldon's events) | cause: the merge round's gate_record pass is bounded only by a hand-set `timeout_s` and has no stall check, so squiddy re-derived it six times and a hung pass holds the round for up to 13,709 s (record: seldon/core/gate_record.py:243; squiddy DN-057 to DN-062 ADDENDUM 01 and SQ-172) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.6M tokens. Basis: one Part of the SEL-126 build class (actual median 226k, 80th percentile 351k) with two behaviours (the limit and the stall) plus a decision paragraph with a prior-art read and the full seldon suite run once.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/gate_record.py, seldon/core/check_limits.py, seldon/core/stations.py, seldon/commands/dispatch_worktree.py, tests/test_gate_record_computed_limit.py, docs/evidence/gate_record_limit/

Read first: the filing in full; `seldon/core/check_limits.py` (`limit_for`, `limits_for`, `nested_for`, and how the
Stop gate reaches them); SEL-095's and SEL-104's RESULTs; `run` in `seldon/core/gate_record.py` and `run_check` in
`seldon/core/stations.py`; the merge round's call at `seldon/commands/dispatch_worktree.py:2386`. Glob and read every
sibling `*SEL-144*ADDENDUM*.md`.

## Part A: the round's pass is bounded by the computed limit and a stall interval

1. Write `docs/evidence/gate_record_limit/decision.md`: how the merge round reads the computed limit for the
   `gate_record` command (the same computation and history the Stop gate uses for that command in that repository),
   with the configured `timeout_s` used only when there is no history, and the stall bound: a pass whose output (or
   its declared ledger or progress file) has not changed for a configured interval is stopped and recorded with
   outcome `stalled`, not left to the wall clock. Size the interval's default from recorded gaps between a passing
   run's output lines where the record holds them, else state the default's basis; it is config, never a literal in
   code. Cite the prior art above with what was verified. Write the rule as the next rule number of the AD that owns
   the merge round.
2. Test first (`tests/test_gate_record_computed_limit.py`) and see it fail: with a recorded history whose computed
   limit is above `timeout_s`, a pass that runs longer than `timeout_s` and under the computed limit passes; with no
   history, `timeout_s` bounds it exactly as before; a pass that prints nothing for longer than the stall interval is
   stopped and its row's outcome is `stalled`, with the interval named in its tail; a pass that keeps printing is not
   stopped by the stall bound. Use short synthetic commands and seconds-scale config, not the real kit.
3. Build it, then run the full seldon suite once.

Acceptance:
- `check: test -f docs/evidence/gate_record_limit/decision.md` passes.
- `check: /opt/anaconda3/bin/python -m pytest tests/test_gate_record_computed_limit.py -q -p no:cacheprovider` passes.

## For factory

The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124): the rule
number; which history the merge round now reads for the limit; the stall interval's config key and default; and
what squiddy may now drop (whether `gate_record.timeout_s` stays only as the no-history value, so its next
re-derivation is not needed). If nothing, its first line is `**Nothing to build:** <reason>`.

## What NOT to do

- Do not change squiddy's `seldon.yaml`; squiddy's side follows the return.
- Do not change the Stop gate's own limits or how `limit_for` computes; the merge round reads them.
- Do not edit any registered task's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not write any factory file; factory's side is the return.
- Nothing is asked of the operator; write no `for_operator` item.
