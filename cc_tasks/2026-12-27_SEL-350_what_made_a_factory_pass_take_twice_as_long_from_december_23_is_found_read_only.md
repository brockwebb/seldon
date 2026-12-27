# SEL-350: what made a factory pass take twice as long from December 23 is found, read only

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-27. **Authored by:** factory OODA-632 (the coordinator's check-in; F-044), change 6, from SEL-330's RESULT ("The open question is a different one").
**Governing:** SEL-314 and SEL-330 (the step times and their first reading); factory DIAG-014 (why the queue waited on 2026-12-25); AD-037-R17 (a pass in its pass phase holds the consumers); the diagnosing-bugs and fixing-a-fault skills.
**Prior art:** internal: `docs/evidence/pass_step_times/factory_reading.md`, `read_steps.py` and `factory_shares.py`. External: none needed to read a record; if a method is chosen for separating load from code, name it.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher).
**Model:** primary
**Spend:** est. 0.4M tokens. A reading, not a stop. Basis: judgment: SEL-330, one script over three journals, was estimated at 0.15M; this adds a reading of the commits between a few releases and a small timed comparison.
**Parts:** A 1.0
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/pass_slower_since_1223/

Glob and read every sibling ADDENDUM of this file's own stem first. Read SEL-330's RESULT and `factory_reading.md` whole.

## Why, in plain words

From taking its lock to claiming a task, a factory pass took 26 s at the median on 2026-12-22 and 61 s on 2026-12-27, both at a machine load of 30 or less. So the machine's load is not the whole account. SEL-330 could not say what grew, because no step was timed before 2026-12-26.

It matters beyond the seconds. A pass holds the filing lock, and seldon's own pass holds every consumer's launch while it runs. Filing `b77fa2c8` reports 36 minutes on 2026-12-27 with no factory launch for that reason, and `646834be` reports two filings refused behind one long pass on 2026-12-22. This task answers neither filing; its finding is evidence for both.

## What the record already offers (leads, none confirmed)

- **Factory's seldon release moved** at 2026-12-23T01:40Z from `cbd9b0bd` to `70635814` (REVIEW-016's fixes), at 06:29Z to `f1c08b3d` (SEL-274 to SEL-276), at 12:16Z to `3aa0d9ec` (SEL-277 to SEL-280 and REVIEW-017's first fixes) and at 20:12Z to `8cc96b07`. The events are `release_pinned` in factory's store.
- **`premise_review`** ran for 7 tasks at the median before a claim on 2026-12-26 and 27, at about 2.5 s each. Tasks filed early with an `at: launch` premise are reviewed at every pass until their date. Whether there were fewer of them on 2026-12-22 was not looked at.
- **`evaluate_queue` and `launch_gates`** may read stores and trees that grow every day.

## Part A: which of code, queue and record size grew

1. **Date the change.** Give the lease-to-claim time per factory release, not only per day, at like load, with the count behind each figure. A step at a release move points to code; a slope points to the queue or a file that grows.
2. **Read what each of the three steps does today**: the commands it runs, how many, and what each count grows with. For premises, count the tasks reviewed per pass on 2026-12-20 to 12-22 and on 2026-12-25 to 12-27, from what the stores and journals hold.
3. **Compare code with code.** Where step 1 or 2 names a release, time the suspected functions of the version before and the version after on the same input, in turn and repeated, in throwaway trees under `$TMPDIR` made by `git archive`. Call only functions that read. Never run a pass, a launch or a filing against a real repository or its lock. Give the load with each run and keep the whole comparison to a few minutes.
4. **Say which account holds, and what would refute it.** Give the share of the added 35 s each cause explains and the share left unexplained. If the record cannot separate them, say that and name the one reading that would.
5. Write `docs/evidence/pass_slower_since_1223/finding.md`, with any script beside it. Change no code.

Acceptance:
- `check: test -s docs/evidence/pass_slower_since_1223/finding.md` passes.

## What not to do

- Do not change a pass, a premise, a task's file or a release link.
- Do not propose a new limit, stop or hold.

## The RESULT

- First lines: what made the passes slower, how sure that is, and how many seconds each cause explains.
- What a fix would change and which number would show it worked, so that the check-in that reads this can file it; or that none is worth its cost, with the reason.
- One line each on what this means for filings `b77fa2c8` and `646834be`.
- `Recall used:` as the dispatcher requires.
