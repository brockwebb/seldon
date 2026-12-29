# SEL-372: a month of finishes that name removed tests is read, on 1 February

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-29. **Authored by:** factory OODA-655 (the coordinator's check-in; F-044, DN-003), change 2, so that the reading SEL-363 promised is scheduled.
**Governing:** AD-034 (the merge gate and what it reads); SEL-363, "The number to watch".
**Prior art:** internal: SEL-362 and SEL-363 (`docs/evidence/deleted_tests/`, the count, the replay and their tools); SEL-311 (a dated reading). External: none, a reading.
**Failure class:** none (a dated reading)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 150k tokens. A reading, not a stop. Basis: judgment: two existing scripts run and one page written.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/deleted_tests/month_one.md
**Premises:**
- premise: thirty days have passed since SEL-363 merged and had time to be released (2027-02-01 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20270201" | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

Since SEL-363 a finish names each test its branch removed or newly skips when neither the task file nor the RESULT says it by name, and the Stop gate tells the session once. Replayed over the 78 earlier merges that did so, it names 59. Sessions had not been asked then, so the share should fall.

## Part A

1. For each repository, find when its dispatcher first wrote `tests_removed_unsaid` on a finish. The window starts there. If a repository has fewer than 30 days, give what there is and say so.
2. Over that window count the merges that removed a test or newly skipped an old one, with `docs/evidence/deleted_tests/count.py` (write its rows outside the tracked `rows.csv`), and the finishes with a non-empty `tests_removed_unsaid`, a null one, and how often the Stop gate asked.
3. Read each named case: did the RESULT say it in other words, was it said nowhere, or was a check on living code lost?
4. Write `docs/evidence/deleted_tests/month_one.md`: the two shares side by side with both counts, and what the cases show. With few merges say that the share is weak evidence. If a check on living code was lost, file the repair in the repository that owns it.

Acceptance:
- `check: test -s docs/evidence/deleted_tests/month_one.md` passes.

## What not to do

- Do not change the sensor, and do not turn it into a refusal. If the reading argues for either, say so in the RESULT.

**AI use:** a Claude session wrote this task. No person has reviewed it.
