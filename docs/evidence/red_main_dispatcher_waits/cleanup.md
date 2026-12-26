# A gate whose tests all pass is red: a finish is still deleting its tree

**Cause: hypothesis A holds.** A test ended while its supervisor was still working in the session's folder. The session
then deleted that folder under it, and `rmdir` met a file that had just been written.

## Reproduced

`held_removal.py`: one real pass, one real supervisor, and a `git` that goes on writing in the merged tree for 20 s before
it removes it. The test waits with the wait `test_sel098_optimistic_launch.py` has in that checkout.

| Tests of | Result | Record |
|---|---|---|
| main `e4a44058` | 1 passed, **exit 1**, `Directory not empty` from `pytest_basetemp.py` line 111 | `red_cleanup.txt` |
| main `e4a44058`, the `git` writing more slowly | 1 passed, exit 0, and the folder **left on disk with nothing said** | seen once, 09:16Z; not kept |
| this branch | 1 passed, exit 0, no folder left | run 2026-12-26T09:20Z |

The second row is the same fault: the removal finished first and the finish then made the folder again.

## The record it explains

SEL-314's merge gate (event `fbfa9862`). The folder that would not go was worker `gw1`'s. That worker's
`test_a_merge_meeting_a_held_path_waits_then_proceeds_and_records_the_lapse` ended at 08:54:35Z. One test of 4 s that starts
no supervisor followed, and the session ended at 08:54:39Z (the gate's `order.jsonl`). The first test waits only for the
leases, which a finish gives back before it deletes (AD-034-R76). The folder was gone when this was read, so which file was
left in it is not known.

## Which test files start a real supervisor, and what they waited for

Read before the change, by a scaffold project with a second slot or a check-in lane that runs a pass.

| Waited for | Files (`tests/test_…`) |
|---|---|
| The removal too | `dispatch_parallel` and those that import its wait: `a_usage_limit_hold_is_tried_and_retired`, `dispatch_disk`, `premise_wait_releases_parallel_slot`, `sel017_links_hook_parts`, `sel038_journals_and_held_releases`, `sel078_store_lock`, `sel094_lock_times`, `usage_limit_stop_is_redriven_at_its_reset` |
| The removal, in its main test, by its own wait | `a_finish_gives_the_lock_back_before_it_removes_the_merged_tree` |
| The supervisor's own end | `a_serial_pass_launches_a_build_beside_its_check_in` (SEL-217 met this same fault there and corrected it in that file alone) |
| The leases only | `sel098_kept_hold`, `sel098_optimistic_launch`, `sel097_writes_edge_dispatch`, `an_order_written_during_a_pass_is_kept`, `sel290_…`, `sel096_store_placement`, `sel103_cut_over`, `dispatch_parallel_held`, `sel113_held_to_one_lane`, `the_context_managers_thin_callers_in_seldon`, `sel273_…` |
| The finish's record only | `disp004r_cross_repo_push`, `a_finish_names_the_addenda_its_session_was_not_given`, `sel054_launch_path`, `sel055_scheduled_gate`, `sel066_part_a_…`, `sel164_foreign_spec_modified` |

## What changed

1. **Every test now ends after the supervisors its passes started.** `run_cli` in the scaffold remembers their pids, and a
   fixture in `pytest_basetemp.py` waits for them after each test. No file has to ask for it, so a new file cannot forget it.
2. **A supervisor that stops moving is ended, and its test fails naming it.** The gate then has a test file to blame.
3. **At the session's end, any other process still working under the folder is named on stderr and waited for,** up to 120 s.
4. **A folder that still cannot be removed is an error, as SEL-166 has it.** The error now says what is still in there.

Can a gate still be red with no failed test? Yes, in one case: the folder cannot be removed although nothing works in it, or
something is still at work after 120 s. That is a real leak and it is meant to be red.
