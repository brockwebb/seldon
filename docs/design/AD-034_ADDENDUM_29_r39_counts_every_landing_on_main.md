# AD-034 ADDENDUM 29: R39 counts every landing on main

**Date:** 2026-12-05. **Status:** Accepted. Decided by the coordinator (factory OODA-275) in the task that builds it,
SEL-141 (`cc_tasks/2026-12-04_SEL-141_r39_counts_every_landing_on_main.md`), from SEL-135's RESULT ("Limits stated, not
fixed", first item). The operator may override it afterwards. The task named this file ADDENDUM 28; 28 was taken by
SEL-139 Part B before the build, so it is 29.
**Amends:** AD-034-R39 as amended by ADDENDUM 13 (SEL-055) and SEL-062 (after a merge under the closure the scheduled
full run is due at once; a merge on a passing full gate of its tip clears the red). **Reads, does not amend:**
AD-034-R41 as amended by ADDENDUM 25 and 27 (`parts_not_in_merge`, `return_unfiled (merged)`), AD-034 ADDENDUM 26
and SEL-135 (`stations.LANDED_OUTCOMES`, `stations.finish_landed`).
**Code:** `seldon/core/gate_plan.py`: `merged_after` (R39's first exit) and `_merged_on_full_pass` (R39's second exit,
read by `main_red`) call `stations.finish_landed`, imported, not copied.
**Tests:** `tests/test_sel141_r39_counts_every_landing.py` (17; 6 red on the base, listed in the task's RESULT).

## 1. Why

SEL-135 made `stations.finish_landed(payload)` the one test of "this finish's branch landed on main": `merged`,
`return_unfiled` (merged, then blocked on its return) and `parts_not_in_merge` (merged, then held on its Parts). Its
RESULT left R39's two readers testing the literal `outcome == "merged"`. A `return_unfiled` or `parts_not_in_merge`
finish has fast-forwarded main all the same, so after one a red scheduled run describes a tree that is no longer main,
and R39 did not make the schedule due; and such a finish on a passing full gate of its tip is the same evidence of a
green main that a `merged` one is, and R39 did not clear the red on it. SEL-125 already reads `full_pass_evidence` of
a `return_unfiled (merged)` finish for R41: the evidence predicate was shared, the outcome test was not.

## 2. Prior art

- **Single source of truth**: one definition every reader imports. SEL-135 applied it to five readers of
  `dispatch_finished.outcome`; R39's two are the sixth and seventh.
- **Continuous integration**: a mainline is re-tested after any commit lands on it (Fowler, "Continuous
  Integration", 2006: "every commit should build the mainline on an integration machine"). Which completion path a
  landed merge then took is not a property of the tree main holds.

## 3. Ruling

AD-034-R39 is amended (record `seldon:AD-034-R39`, an amend event). <a id="AD-034-R39-SEL-141"></a>Amendment 29.1:
wherever R39 says a task "merged" (the first exit: main is red and a task merged after the red scheduled run, so the
full run is due at once; the second exit: a merge whose gate evidence is a passing full gate of the tip that became
main clears the red), "merged" means landed on main: a `dispatch_finished` whose payload `stations.finish_landed`
admits. A new landed outcome added to `stations.LANDED_OUTCOMES` reaches R39 without a change here. The evidence half
of the second exit is unchanged (`gate_plan.full_pass_evidence`). The schedule's reason code stays `main_red_merged`,
the word recorded runs already carry; its prose says "landed".

## 4. What it does not do

- It does not change the R9 baseline counters (`qc.py`, `optimistic.reading`), a fixed merged-vs-blocked population
  SEL-135 left on purpose, nor `completion_gate.MERGED_FINISH_OUTCOMES` (what completes is not what lands, ADDENDUM 25),
  nor any sweep.
- It rewrites no recorded event. A past `return_unfiled` finish on a passing full gate now clears a red that preceded
  it when `main_red` is next read; that is the rule's intent, not a migration.
