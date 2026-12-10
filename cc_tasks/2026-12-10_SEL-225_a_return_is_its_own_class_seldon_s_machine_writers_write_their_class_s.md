# SEL-225: a return is its own class, seldon's machine writers write their class's stored median as Spend, and an authored departure from it is recorded at registration

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-10. **Authored by:** factory OODA-372 (the coordinator's check-in), from SEL-216's RESULT, section "What should happen next" (recommended option, steps 1 to 3). SEL-216 stopped at its stop condition and changed nothing.
**Governing:** the operator's words of 2026-12-07 07:47 EST quoted in SEL-170 ADDENDUM 02 ("make sure the data that we are collecting from monitoring we can actually use to improve the overall estimation"); SEL-216's RESULT; SEL-170 (the record and `seldon qc spend-points`); SEL-066 (registration prints a reference class).
**Prior art:** reference class forecasting, Flyvbjerg 2006 p. 13 as SEL-216's RESULT reads it (the 50th percentile for a portfolio where overruns and underruns offset; the 80th for a stand-alone budget that must not overrun), and Flyvbjerg's step 1 (identify a relevant reference class). Read the held copy before citing it further. Internal: SEL-140 wrote verdict work's computed figure by hand; SEL-170 stored the deviation points as parameters in `seldon.yaml`.
**Model:** primary
**Spend:** est. 0.8M tokens. Basis: SEL-216 recorded its reading of the same code; this is one class rule, one stored figure, two writers and one registration record, with tests, about SEL-170's size.
**Parts:** A 1.0.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the estimate a dispatched task is given).
**Exclusive:** no
**Touches:** seldon/core/stations.py, seldon/core/returns.py, seldon/core/spend_investigation.py, seldon/core/qc.py, seldon/commands/qc.py, seldon/core/reference_class.py, seldon/commands/cc.py, seldon.yaml, tests/test_a_class_median_is_written_by_machine_writers_and_a_departure_is_recorded.py, docs/evidence/class_estimate/

## Why

SEL-216 found that refusing a departure from the class's computed estimate would refuse machine-written tasks first:
- returns are classed under their repository's prefix and carry a constant 0.1M;
- seldon's spend investigation carries a constant 450k;
- factory's tick templates carry constants of 1.7 to 3 times their classes' actuals.

Its recommended order is:
1. give the classes kinds of work;
2. have machine writers write the class's stored median;
3. test only authored tasks for departure.

Estimates now run about 2.5 times actuals (median actual/estimate 0.39, SEL-170).

OODA-372 decided the point SEL-216 left to the coordinator. The finish record's class changes for returns only.
OODA, REVIEW and DIAG already have their own file prefix, so their class does not change. Factory's FAC-324 table
reads the new `return` class from the date this merges.

## Part A: class, stored median, writers, recorded departure

1. Read SEL-216's RESULT and `docs/evidence/sel216/`, SEL-170's RESULT, `stations.task_class`,
   `returns.DEFAULT_HEADERS`, `spend_investigation.SPEND_TOKENS`, `reference_class.py` and `seldon qc spend-points`.
   Write what you find to `docs/evidence/class_estimate/observed.md`.
2. Tests first, red, in the new test file, with planted records and no model calls:
   - a task carrying a `**Returns:**` header is classed `return`;
   - every other class is unchanged;
   - `seldon qc spend-points --write` stores each class's median actual beside `mean_log`/`sd_log`, and the same
     records give the same figure;
   - a return written by `write_return` and an investigation filed by `spend_investigation` carry their class's
     stored median as Spend, with a Basis naming the class, its n and the date stored;
   - a class below `min_class_n` keeps today's constant, and its Basis says so;
   - registration records both figures (the author's and the class median) and the departure ratio on the
     registration event, and refuses nothing.
3. Make them pass, then run `seldon qc spend-points --write` once and commit the stored block.
4. Refusal stays off in this task. The machine writers of other repositories (factory's tick templates) still write
   constants, so a refusal would refuse them first, which is SEL-216's stop condition. In the RESULT, name the
   refusal as the next step and the condition that opens it: factory's templates take the stored median.
5. RESULT:
   - the stored medians per class, with n;
   - the departure ratios that registration now records, read from this session's registrations if any;
   - a `## For factory` section saying where the stored medians are and that the tick's templates (OODA, REVIEW,
     DIAG) should read them in place of their constants.

Do not: refuse a registration on Spend; change a stop, a kill point or a band; change the class of any task that has
no `**Returns:**` header; run the whole suite.

Acceptance:
- `check: python -m pytest tests/test_a_class_median_is_written_by_machine_writers_and_a_departure_is_recorded.py -q` passes.
- `check: test -s docs/evidence/class_estimate/observed.md` passes.
