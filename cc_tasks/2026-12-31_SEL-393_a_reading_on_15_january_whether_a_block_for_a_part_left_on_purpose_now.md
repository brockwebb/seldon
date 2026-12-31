# SEL-393: a reading on 15 January, whether a block for a Part left on purpose now ends without a hand

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-31. **Authored by:** factory OODA-685 (the coordinator's check-in; F-044, DN-003), change 2, so that the reading SEL-386 and SEL-389 describe is scheduled.
**Governing:** AD-037-R39 as amended by SEL-389; `docs/evidence/part_left_on_purpose/prediction.md`.
**Prior art:** internal: SEL-386 (the prediction and its script `episodes.py`); SEL-372 and SEL-382 (dated readings). External: none, a reading.
**Failure class:** none (a dated reading)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 100k tokens. A reading, not a stop. Basis: SEL-382, a larger dated reading, was filed at 150k; this is one script and one page.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/part_left_on_purpose/two_weeks.md
**Premises:**
- premise: two weeks have passed since SEL-389 merged (2027-01-15 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20270115" | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

A session sometimes leaves a Part of its task undone on purpose. The task is then blocked, and until 2026-12-30 a person or a check-in had to close that block by hand: 3 of 4 between 12-25 and 12-29. SEL-386 made the dispatcher close it once the task carrying the rest completes. SEL-389 made that work at two lanes, where most repositories run. The prediction says what to count and what refutes it. Nobody was scheduled to count.

## Part A: the reading

1. Read `docs/evidence/part_left_on_purpose/prediction.md` and SEL-389's RESULT.
2. Find when each repository's dispatcher first ran a release that holds SEL-386, and one that holds SEL-389. A project runs its own pinned release, so this can be later than the merge. Count a repository from that day; at two lanes, from the day it held SEL-389. A repository that still holds neither is named and not counted.
3. Run `PYTHONPATH=. python docs/evidence/part_left_on_purpose/episodes.py 2026-12-31 <each registered repository's primary checkout>`.
4. For each finish it lists: did it carry `parts.left` with a reason; which task carried the rest; who ended the block (the actor of the move to `superseded`); and was every Part done by then. Check that last one against the carrying task's RESULT, because a block ended with a Part not done refutes the change by itself.
5. Write `docs/evidence/part_left_on_purpose/two_weeks.md`: one row per finish, the count of blocks closed by hand after the carrying task was known (expected 0), and one conclusion: held, refuted, or too few cases. The prediction asks for four Parts left on purpose. With fewer, report what there is, claim nothing, and name a later date.

If it is refuted, name the change in the RESULT for the check-in to file. Do not edit `prediction.md` or any code.

Acceptance:
- `check: test -s docs/evidence/part_left_on_purpose/two_weeks.md` passes.

**AI use:** a Claude session wrote this task. No person has reviewed it.
