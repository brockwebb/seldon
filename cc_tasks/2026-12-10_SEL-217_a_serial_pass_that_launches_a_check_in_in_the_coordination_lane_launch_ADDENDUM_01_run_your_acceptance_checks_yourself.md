# ADDENDUM 01 to 2026-12-10_SEL-217_a_serial_pass_that_launches_a_check_in_in_the_coordination_lane_launch: run your Acceptance checks yourself, because the Stop gate does not read them

**Author:** factory OODA-372 (the coordinator's check-in), 2026-12-10.
**Source:** factory `cc_tasks/2026-12-10_OODA-372_the_coordinators_check_in_found_5_changes_that_need_judgment_RESULT.md`, change 5.

## What changes

Your `check:` lines at the end of your Part are list items with no `Acceptance:` label above them. seldon's Part
reader (`stations.part_criteria`) reads only a labelled list or a bare line at column 0. Today it reads none of yours
(`checks: []`), so your Stop gate would run no check. SEL-215 was filed the same way and finished with its checks
never run. The finish then opened a `check_unrunnable` huddle, which counts toward the hold SEL-213 places on
seldon's build queue.

An addendum cannot change which checks the gate reads, so do this:

1. Before writing your RESULT, run each `check:` command from your file in this worktree, exactly as written, after
   your last code commit.
2. In the RESULT, under `## Checks`, give each command with its exit code. A check that fails is fixed before the
   RESULT, as if the gate had run it.
3. If your launch's release already carries SEL-224 (it reads this list form), the gate runs them too. Say which
   happened.

Nothing else in the task changes.
