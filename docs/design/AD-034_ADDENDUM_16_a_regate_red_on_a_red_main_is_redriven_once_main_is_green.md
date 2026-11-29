# AD-034 ADDENDUM 16: a re-gate that is red because main is red is redriven by code once main is green

**Date:** 2026-11-29. **Status:** Accepted, **not built**. Ruled by SEL-065
(`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`),
whose rule is that a fix needing a decision none held gets its ruling and is not built in the same task.
**Answers:** factory `29aca810` item 3 (a red re-gate that is main's, not the task's). Items 1 and 2 are answered
elsewhere: item 1 by AD-038-R37 (SEL-052), item 2 by AD-038-R48 (AD-038 ADDENDUM 18).
**Extends:** AD-034-R39 as amended (a red scheduled run closes the merges that can change a test, and the merge round
records `main_red`). **New:** AD-034-R42.

## 1. Evidence

factory FAC-61 counted seven `regate_red` merge blocks in 30 days in two repositories. Five of them passed on a later
launch with no change to the branch: HB-217, HB-223, SEL-043 and SEL-051 twice. One was replayed (SEL-045). SEL-041's
gate was killed at its time limit (`exit_code -9`, `timed_out`). Each of the five was redriven by a person or an OODA
task. Since SEL-055 the merge round records the red scheduled run it answered to (`merge.main_red`,
`gate_plan.main_red`). So the record already says when main itself was red at the rebase. Nothing acts on that.

## 2. Prior art

### External

Cited from memory (this task's Network line is `none`).

- **Merge queues** (bors-ng, GitHub's merge queue, GitLab merge trains). A candidate whose batch fails because the
  base is broken goes back to the queue when the base is fixed. It is not charged with the failure.
- **"The tree is closed"** (Chromium's sheriffing, Mozilla's tree rules). While trunk is red, landing waits, and
  candidates are retried once trunk is green. Telling a broken base from a broken change is culprit finding (Google
  TAP; Memon et al., "Taming Google-scale continuous testing", ICSE-SEIP 2017).

### Internal

- AD-034-R39 as amended (SEL-055, SEL-062): `main_red` on the merge record, and the closure.
- AD-038-R2: the automatic redrive, which answers named block reasons (`database_unavailable`) without a person.
- factory F-027 item 2: a task red twice on its own change is parked, not redriven again.

## 3. Rulings

- **AD-034-R42. A task blocked `regate_red` whose merge recorded `main_red` (main's newest scheduled run was red at the base it rebased onto) is redriven by the pass once a later scheduled run on main is green; a task that is red again on a green main is left blocked for a person, and is never redriven by this rule a second time.**
  This applies only where the project declares a schedule. With no schedule there is no record of main's own colour,
  so nothing is redriven. A follow-up task builds it, with a red test of the HB-217 shape: red on a red main, green on
  the redrive with the branch unchanged.
