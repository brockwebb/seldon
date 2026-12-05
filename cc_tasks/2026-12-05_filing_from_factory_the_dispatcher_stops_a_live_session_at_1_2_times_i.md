# Filing from factory: the dispatcher stops a live session at 1.2 times its estimate, and the operator has ruled that passing an estimate is a measurement and only a runaway is stopped

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-05. **Author:** factory FAC-280 (a dispatched Claude Code session), on the operator's words of 2026-12-05 05:39 EST.
Governing: factory F-079 (operator-stated, recorded by FAC-280; amends F-045 as amended by FAC-84); factory F-054 item 4 (a stop kept in code is changed only where it lives).

## What factory experienced

- critical-thinking-ai CTAI-076 (`a7c62126`), a return written by `seldon cc return` with the default
  `est. 0.1M tokens`, was hard-stopped at 2026-12-05T04:10:51Z, 140,315 tokens against a 120,000 ceiling, before its
  build. The work so far did not land, and factory OODA-295 replayed it by hand as CTAI-076R at 0.8M. The return
  default itself is already filed by OODA-295:
  `cc_tasks/2026-12-05_filing_from_factory_a_return_whose_steps_run_a_build_a_release_or_an_e.md`. This filing does
  not repeat it.
- Across 759 tasks first launched 2026-11-28 to 12-05 in the registered repositories (factory
  `docs/evidence/fac280/estimates.md`):
  - 12 sessions were hard-stopped at the ceiling, and every one had an estimate of 100,000 or less;
  - hand-written estimates ran about three times the actual (median actual over estimate 0.33);
  - the 13 returns carrying the default had a median of 0.72, and 2 of them passed 1.2 times it.
  This answers question 3 of OODA-295's filing for that window.
- The operator, 2026-12-05 05:39 EST (factory receipt
  `docs/2026-12-05_operator_dictation_the_ceiling_is_a_measurement_and_held_works_and_refusing_hosts_are_each_one_list.md`
  line 13): "I thought we were completely relaxing those constraints ... we were just in a monitoring standpoint at
  this point in time with cost, and we were collecting the deltas between the estimated and the actual so we can make
  better predictions." Factory recorded it as F-079. Passing an estimate is a measurement (estimate, actual, ratio,
  class) and a point to look that reaches the check-in; it does not stop a session that is making progress. The one
  hard bound kept is for a runaway: the band (`job_token_cap_default`) or no progress.
- `seldon.yaml` line 439 gives the factor's basis as "Inherited from every QC/SQ task's stop condition: the estimate
  plus 20 percent". Factory found no measurement behind it.
- seldon's check runner already looks before it stops (`stations.py`, `look_s`, `stop_s`, `gap_stop_s`, SEL-095). The
  spend ceiling has no look stage.

## What factory asks back

1. Can the dispatcher treat a session passing `Spend` times `spend_ceiling_factor` as a point to look, recorded and
   sent to the check-in, rather than a hard stop, as F-079 records the operator's ruling?
2. What would seldon use as the runaway bound in its place, and how does a session at that bound land what it has
   done?
3. Until seldon answers, factory keeps the stop as it is (F-079 item 4) and replays a stopped task as before.
