# SEL-140: filing b33fcbdd is answered: a task above the band is refused at registration with both numbers, alarmed on its first refused pass, and the verdict batch size is measured

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-04. **Authored by:** factory OODA-269 (the coordinator's check-in), answering filing `b33fcbdd`, which had waited 48.3 h with no answering task.
**Answers:** seldon:2026-12-02_filing_from_factory_a_task_above_the_band_registers_without_a_word_and_its_alarm_waits_three_passes
**Filing answered:** `b33fcbdd`, `cc_tasks/2026-12-02_filing_from_factory_a_task_above_the_band_registers_without_a_word_and_its_alarm_waits_three_passes.md`. Read on 2026-12-04 at seldon main: `static_checks` (`seldon/core/dispatch.py` line 1713) still does not hold the declared tokens against the band; `STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT` (line 849) names `dirty_tree` and `api_key_present` only; `SPEND_TOKENS_DEFAULT` in `seldon/core/verdict_work.py` line 59 is still 550,000. None of the filing's five asks has landed.
**Governing:** SEL-011 (registration refuses what dispatch would refuse: `spend_unreadable`, `network_undeclared`, `concurrency_undeclared`); AD-038 ADDENDUM 04 section 4 (c4 left to the pass because the band is a live reference); DESK-001 Part B step 6 and SEL-022 (a refusal that never clears by itself alarms on its first pass); AD-038-R11 (Spend is read from the base file only); AD-036-R16 and R17 (an answer files its own return).
**Prior art:** the filing's own reading and factory DIAG-002's evidence (`factory/docs/evidence/diag002/`); fail-fast validation at the boundary (Shore, "Fail Fast", IEEE Software 2004): a condition no later step can change is refused where it is first known; admission control in batch schedulers (Slurm rejects at `sbatch` a job whose request exceeds the partition's limits, `EnforcePartLimits`, rather than leaving it pending forever); seldon's own precedent for first-pass alarms on non-clearing refusals (`dirty_tree`, `api_key_present`).
**Failure class:** refused:above_band | seen before: first | cause: registration does not hold a task's declared Spend against the resolved band, and the stuck alarm waits three passes for a refusal no later pass can clear (record: seldon/core/dispatch.py:1713 and seldon/core/dispatch.py:849) | change: removes the cause | sfv: unclassed
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.7M tokens. Basis: two small changes in `seldon/core/dispatch.py` and one config value, each with its test, plus one AD sentence; the SEL-126 build class (actual median 226k, 80th percentile 351k) twice, plus the full seldon suite.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/core/verdict_work.py, seldon/commands/cc.py, docs/design/AD-038_ADDENDUM_04_registration_runs_the_dispatchers_static_checks.md, tests/test_above_band_at_registration.py, docs/evidence/above_band_at_registration/

Read first: the filing in full; factory `cc_tasks/2026-12-02_DIAG-002_why_refused_above_band_keeps_waiting_diagnosed_read_only_RESULT.md`; `seldon/core/dispatch.py` `static_checks`, `resolve_standing_band`, the c4 criterion (around line 3238) and `STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT`; `seldon/core/verdict_work.py` `SPEND_TOKENS_DEFAULT`; SEL-011's RESULT. Glob and read every sibling `*SEL-140*ADDENDUM*.md`. If a file named in `Touches` is not where the change belongs (for example the AD-038 text lives elsewhere), change the file that holds it and say so in the RESULT.

## Part A: above the band is said at registration and alarmed at once

1. Write the test first (`tests/test_above_band_at_registration.py`) and see it fail:
   - `seldon cc file` and `seldon cc register` refuse a task file whose `Spend` is above the band as it resolves at
     that moment, with a reason `above_band` that carries both numbers (declared tokens and standing band) and the
     band's reference; a file at or under the band registers as today; a `**Kind:** filing` file is not held to it.
   - a candidate refused `above_band` raises `dispatch_stuck` on its first refused pass (add `above_band: 1` to
     `STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT`, with a comment citing this filing beside DESK-001's and SEL-022's).
   - the `dispatch_stuck` payload for c4 carries `declared_tokens` and `standing_band`.
2. Make them pass. Keep c4 in the pass for a band that moves after registration (AD-038 ADDENDUM 04 section 4).
3. Set `SPEND_TOKENS_DEFAULT` from the measured one-note verdict runs the filing lists (SEL-082 118k, CTAI-040 93k,
   FAC-168 87k, SEL-094 395k for three notes): name the value and its basis in the constant's comment. If a script
   that files a batch of verdict tasks is still in use (`scripts/sel089/render_tasks.py`), make it hold each task's
   total against the band before filing and split when over; if it is a one-off, say so and leave it.
4. Add one sentence to AD-038 ADDENDUM 04 (beside its section 4) on whose `above_band` is: the filer's, to re-file within the band; the operator is asked
   only when the work cannot be split under it.
5. Run the full suite. Write a `## For factory` section in the RESULT saying what factory does with what landed
   (FAC-188's first-sight raise of an above-band task stays useful for a band that moves later, or is now redundant:
   say which), and file the return with `seldon cc return`.

Acceptance:
- `check: python -m pytest tests/test_above_band_at_registration.py -q` passes.
