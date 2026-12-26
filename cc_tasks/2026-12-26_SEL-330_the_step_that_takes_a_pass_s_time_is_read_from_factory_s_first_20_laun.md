# SEL-330: the step that takes a pass's time is read from factory's first 20 launching passes, as SEL-314 set out

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-26. **Authored by:** factory OODA-613 (the coordinator's check-in; F-044, DN-003), change 3, from SEL-314's RESULT ("The number to read afterwards").
**Governing:** SEL-314 (the prediction and its two limits, which this task reads and does not change); factory DIAG-014 (the question the reading settles); factory F-031 (a step already decided is carried by the queue, not by a later session's memory).
**Prior art:** internal: SEL-314's `docs/evidence/pass_step_times/read_steps.py` and `first_reading.md`. External: none needed; nothing is designed, a stated prediction is read.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.15M tokens. A reading, not a stop. Basis: judgment: one script run over three journals and one page written.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/pass_step_times/factory_reading.md
**Premises:**
- premise: factory's journal holds 20 launching passes with step rows (it holds none until factory moves to a release with SEL-314, which needs a passing release trial) | check: sh -c "/opt/anaconda3/bin/python /Users/brock/GitHub/seldon/docs/evidence/pass_step_times/read_steps.py /Users/brock/GitHub/factory/.seldon/lock_journal.jsonl --first 20 | grep -q '^20 launching pass'" | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first.

## Why, in plain words

Factory's queue has waited because a pass takes long between taking its lock and launching a task. SEL-314 made each step write its time, and said which reading decides what happens next. It filed no task to take that reading. This is that task. It waits by itself until the data exists.

What the journals already showed at 2026-12-26T15:36Z, from repositories on the newest release: seldon, 3 launching passes, largest step's median share 49 %; squiddy, 4 passes, 44 %. `launch_gates` was the largest in 6 of the 7. That is a hint about where to look, not the reading: it is another repository's queue and too few passes.

## Part A

1. Run `read_steps.py` on factory's journal with `--first 20`, then on seldon's and squiddy's for comparison. The journals are only read.
2. Read the answer by SEL-314's own limits. Above 50 % at the median: the hypothesis holds and the named step is the cause. No step above 30 %: refuted, and the machine's load is the whole account. Between the two: say that it is neither, and do not move a limit to make it one.
3. If one step is named, read its code and say what it spends the time on (which commands, how many, and whether they grow with the queue). Do not change it.
4. Write `docs/evidence/pass_step_times/factory_reading.md`: the predicted and the actual side by side, the load during those passes where the record holds it, and the three journals' figures.
5. The RESULT gives the answer first. If a step is named, it says what the follow-up task would change and what number would show that it worked, so the check-in that reads it can file that task. It states SEL-314's failure-class line again with the cause found, flush left, when a cause was found.

Acceptance:
- `check: test -s docs/evidence/pass_step_times/factory_reading.md` passes.

## What not to do

- Do not change a pass, a step's name or SEL-314's limits.
- Do not move factory's release link or run a release trial.
