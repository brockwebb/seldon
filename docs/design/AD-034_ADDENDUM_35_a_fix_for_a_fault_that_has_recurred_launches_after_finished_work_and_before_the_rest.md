# AD-034 ADDENDUM 35: a fix for a fault that has recurred launches after finished work and before the rest

**Date:** 2026-12-09. **Status:** Accepted. Decided in the task that builds it, SEL-162
(`cc_tasks/2026-12-06_SEL-162_a_fix_for_a_fault_that_has_recurred_launches_ahead_of_other_work_as_a_class_named_once_in_configuration.md`),
from the after-action of 2026-12-06 (SEL-157, report sections 2, 3 and 9 item 2). The operator may override it
afterwards.
**Amends:** DN-006 decision 9 as already amended by AD-038-R40 and AD-034 ADDENDUM 30: a third class goes ahead of
first filed, first launched.
**Reads, does not amend:** AD-038-R40 (the lane goes first); AD-034 ADDENDUM 30 (finished work goes next).
**Code:** `seldon/core/fix_first.py`; `seldon/core/dispatch.py` `fifo` (`fixes`), `load_dispatch_config`;
`seldon/commands/dispatch.py` `evaluate_queue`, `_fix_first_records`. **Config:** `seldon.yaml`
`dispatch.recurring_fix_first`. **Tests:** `tests/test_sel162_a_recurring_faults_fix_launches_first.py`.
**Evidence:** `docs/evidence/sel162/` (`observed.md`, `replay.py`, `replay.out.txt`, `replay_rows.json`).

## 1. Why

Over 2026-12-01 to 12-06 a fix waited exactly as long as other work: seldon 8.3 h median filed to launch against
8.4 h, squiddy 11.3 h against 11.4 h, with seldon's lane busy 90 per cent of the time. Candidates are ordered by filing
time and nothing tells a fix for the line from other work. Meanwhile the fixed classes recurred 24 times in 9 tasks
(SEL-147's class 11 times in 28 hours).

## 2. Prior art

- Reinertsen 2011 (QCon slides, held as factory_kg:reinertsen2011qcon, slide 23): queueing disciplines listed beside
  FIFO include "High Cost of Delay First". A recurring fault's cost of delay is its recurrences while its fix waits.
- Lunney et al. 2017 (held as factory_kg:lunney2017postmortemactions, p. 3): "outstanding P1 AIs have been open
  almost as long as outstanding P3 AIs". The same finding as 8.3 h against 8.4 h.
- Reinertsen 2011 (IPAC, held, p. 1979): queues grow "geometrically larger" as utilisation nears 100 per cent; at 90
  per cent the order inside the queue decides the wait.
- The form, a class named once by the operator and not a priority per job: Slurm's QOS and Kubernetes'
  PriorityClass, as the lane (`seldon/core/lane.py`) already cites.
- Non-preemptive priority-class queueing (Cobham 1954): *requires verification*; not held. Schrage 1968 and the SPT
  works are closed as not verified (factory FAC-286) and are not cited here.
- The class's line is factory DN-019 D3's `**Failure class:**` line, read with factory's own grammar
  (`scripts/failure_classes.py` `LINE_RE`, as amended by FAC-246); candidate groups are not failure classes (FAC-272).

## 3. Ruling

<a id="AD-034-ADDENDUM-35-SEL-162"></a>Amendment 35.1: with `dispatch.recurring_fix_first` set, a candidate whose task file's
`**Failure class:**` line says "seen before" at least `min_seen` times and "change: removes the cause", and whose key
the register (`register`) holds as a failure class (not a candidate group) counting at least `min_seen` tasks, is a
member. The order is: the coordination lane, finished work waiting to land, members, everything else; first filed
within each. No task file sets a priority: both the author's count and the register's must reach the parameter.

Amendment 35.2: a task whose line claims the class (count and change) without the register behind it is ordered as
ordinary work, and one `dispatch_fix_first_ordinary` record per task, key and reason says why (`no_register_entry`,
`register_count_below_min_seen`, `register_unreadable`). An unreadable register admits no claim; the pass goes on.

Amendment 35.3: with no `register` configured, the header alone decides (the task's stop condition's reading for a
repository whose register seldon cannot read). Seldon configures factory's register.

Amendment 35.4: `min_seen` defaults to 2 (once is an event, twice a recurrence). Over the week it held 5 per cent of
seldon's tasks and 2 per cent of the four repositories' (11 of 449), below the fifth the task set as the bound for
tightening.

## 4. Predicted and refuted by

Replayed over the week (`replay.out.txt`): seldon's 5 members' median filed-to-launch 6.7 h actual, 0.6 h replayed;
other tasks 8.5 h to 8.8 h. Factory 0.8 h to 0.4 h, squiddy (1 member) 7.3 h to 2.4 h. The replay ignores a member's
own holds, so its wait is a lower bound.

The number that shows it worked: the median filed-to-launch of members, from `dispatch_launched` against the task's
registration, under 1 hour (the after-action's N7 target for the class). Refuted if, over the first full week with the
key on, seldon's members' median is not below other tasks' median, or members exceed a fifth of launches.
