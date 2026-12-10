# SEL-213 step 1: what the pass reads from factory's register today, and what holds a launch

Read at HEAD `39e8117e` (2026-12-10), before any change.

## What the pass reads from the register

One reader, `seldon/core/fix_first.py` `read_register(path)` (SEL-162, AD-034 ADDENDUM 35,
`docs/design/AD-034_ADDENDUM_35_a_fix_for_a_fault_that_has_recurred_launches_after_finished_work_and_before_the_rest.md`).

- Called once per pass from `fix_first.annotate`, inside `evaluate_queue` (`seldon/commands/dispatch.py`), and only
  when `dispatch.recurring_fix_first` is set. Seldon sets it: `register: ../factory/state/failure_classes.json`,
  resolved against the primary checkout.
- It keeps, per failure class and for every key the class carries, `{id, tasks}`, where `tasks` is the register's
  `instance_tasks`. It skips candidate groups (FAC-272). An unreadable file is not raised: `error` is set, and every
  claim is judged `register_unreadable`.
- It reads nothing else. The register also carries, per class, `instance_list` (`{repo, code, line, at, key}`, `at`
  in ISO UTC; 0 of the instances read on 2026-12-10 lack `at`), `fix_list`, `cause` (`{filed, in_place, ...}`),
  `later_causes` (`{ref, record, filed}`, no `in_place`), `instances_since_cause`, `first` and `last`.
- The register on 2026-12-10T04:27Z: 214 classes, 69 of them candidate groups; 716 KB.

## How a pass orders and records

- `evaluate_queue` evaluates every task (`dispatch.evaluate`, criteria c1 to c18), annotates the recurring-fix class,
  then orders with `D.fifo(rows, lane, first=_redrive_first(...), fixes=...)`: the lane, finished work waiting to
  land, the fix class, the rest, first filed within each. `mark_lane_rows` sets each lane row's c6.
- `pass_alarms` writes the last-pass record, the stuck streak, the held alarm and SEL-162's
  `dispatch_fix_first_ordinary` records (none on a dry run).
- The serial pass (`dispatch.once`) and the parallel pass (`dispatch_worktree`) both call `evaluate_queue` then
  `pass_alarms`, then launch only rows with `eligible` true. So a criterion set on a row after `fifo` reaches both
  passes and every status view.

## What can hold a launch today

| Holder | Where | Scope |
|---|---|---|
| stop file `dispatch.stop_file`, `enabled: false` | c8 in `evaluate` | every launch, the fix and the lane too |
| `_launch_gates` (the stale reach table, SEL-208; usage limit; project premises) | ends the pass before any launch | every launch |
| a false premise (c13), a failed launch (c15), union attribute (c16), cross-project wait (c17), OODA wait (c18) | `evaluate` | one task |
| band (c4), network (c5), claim (c6), tree (c7), concurrency (c10), worktree (c11), disk (c12) | `evaluate` | one task or the checkout |
| a blocked task | not a candidate | one task |

Nothing holds the ordinary build launches of one repository while letting that repository's fixes, finished work
and lane through. The stop file is the only machine-wide stop and it holds the fix too, which is the after-action's
finding (report section 3; proposal 3 in section 9).
