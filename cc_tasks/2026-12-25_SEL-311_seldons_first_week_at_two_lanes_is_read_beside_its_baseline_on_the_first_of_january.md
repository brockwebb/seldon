# SEL-311: seldon's first week at two lanes is read beside its baseline, on 1 January

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-25. **Authored by:** SEL-309, its step 5.
**Governing:** seldon:SEL-309-OPT-IN; seldon AD-037-R9 as amended by AD-037 ADDENDUM 10.
**Prior art:** internal: SEL-309 (`docs/evidence/second_lane/opt_in.md`, the baseline), SEL-263 (the cause of each block, and the tools), SEL-179 (`docs/evidence/sel179/sensors.py`), factory FAC-618 (the same reading there). External: none, a reading.
**Failure class:** none (a dated reading)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 200,000 tokens. A reading, not a stop. Basis: an assumption, SEL-309's reading without its setting.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/second_lane/, docs/decisions/register/pending/
**Premises:**
- premise: seven days have passed since seldon opened its second lane (2027-01-01 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20270101" | at: launch
- premise: seldon still runs two lanes | check: grep -q "max_parallel: 2" seldon.yaml | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

Seldon opened a second lane on 2026-12-25 on his word. The baseline week had 9 of 47 finishes blocked at the merge (0.1915). This task reads the first week at two and puts it beside that.

## Part A

1. **The reading.** Run `seldon dispatch status` once, detached, and save it whole in `docs/evidence/second_lane/`. Say how many hours of its seven days ran at two, from the merge of SEL-309.
2. **What the line leaves out.** Run `docs/evidence/filing_rulings_2026_12_18/tools/blocks.py` and `docs/evidence/sel179/sensors.py` over the same window. Give the cause of each block and whether the other lane had a part in it, and how many overlapping pairs both changed code under `seldon/`. The baseline is a weak bar: all 9 of its blocks came at whole-suite merge gates that have since ended, and the 11 merges after the last of those had none.
3. **Write it** in `docs/evidence/second_lane/week_one.md` beside the baseline, and as an accepted record anchored at AD-037-R9 with scope `[seldon]`, the new `last 7 days: ...` line word for word in its statement. Accept it beside `seldon:SEL-309-OPT-IN`; do not supersede that.
4. **Judge it.** A merge-blocked share above 0.1915 is said at the top of the RESULT, for him, and a task is filed in seldon for its cause. The count stays at two either way.

Acceptance:
- `check: test -s docs/evidence/second_lane/week_one.md` passes.

## What not to do

- Do not go back to one lane, and do not set three, without his word.
- Do not change another repository's setting.
- Do not run the whole suite.
