# SEL-226: the prediction for `dispatch.gate.red_alone` at 300 s, written before the change

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-226_seldons_merge_gate_runs_a_reds_failed_files_alone_red_alone_is_switched_on_at_300_s.md`.
**Governing:** AD-034 ADDENDUM 40 (Amendment 40.1 of AD-034-R42); SEL-174R ADDENDUM 02 (a switch-on is its own change,
after the release that reads the key is promoted). **Committed before** `seldon.yaml` declares the key (task step 2).

## 1. Where the numbers come from

Nothing new was measured for this file. Every number is SEL-214's
(`cc_tasks/2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an_RESULT.md`,
"Hypothesis", "The number to watch after this lands"; `docs/evidence/red_run_alone/replay.md`):

- 8 of seldon's 9 reds of mechanism T since 12-01 were flakes.
- The records misclassed 6 of the 10 blocks the pair classed: 4 flakes called `unshared`, and 2 of the branch's own
  reds called `unshared` (SEL-168R, SEL-204).
- Today's records class about 6 `regate_red` blocks a week `unshared`.
- 20 of 22 pairs finished under 600 s. The median pair took 162 s, 0.044 of its own red gate. The slowest finished
  run took 247 s at load 60 to 85.
- 11 of 11 gave the same class on two tries.

The release check (task step 1) was run on 2026-12-10. `seldon release status` read `current: 6e87970b`. Running
`git merge-base --is-ancestor e95cb88b 6e87970b8f4bb00fa1c58d81dbc4ebfb4ef768a5` exited 0, so current carries
SEL-214's code and seldon follows current.

The recorded baseline: 23 `merge_blocked` finishes with reason `regate_red` are in seldon's store. The newest is
2026-12-09T17:45Z. None carries `merge.red_class`, because SEL-163's writer (`7300941c`) landed at 2026-12-10T01:45Z,
after the last of them. So the first classes the store records will come from this change's population.

## 2. The prediction

Population: seldon's first 10 `dispatch_finished` events with outcome `merge_blocked` and `merge.reason` `regate_red`
after this task merges.

| | predicted |
|---|---|
| classed `unshared` (`merge.red_class.class`) | **at most 2 of 10** |
| carrying `merge.red_alone` with both runs (tip and base) | **every one whose gate named failed files** |
| median pair (tip seconds + base seconds) | **under 300 s** |

**Refuted by** either of these:

- More than half of the 10 carry no class from the pair. That means a ceiling hit, a run naming none of its files, or
  a checkout git refuses, so the class fell back to the records.
- The median pair is above 600 s.

**Remedy if refuted:** change `timeout_s` with a one-line task, or switch the key off (`red_alone: none`). The record
says why.

## 3. How to read it

The command is in the task's RESULT, section "The number to watch". It reads the store through
`seldon.core.events.read_events` in the primary checkout.
