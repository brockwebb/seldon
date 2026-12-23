# RESULT: SEL-276, filing cee8e866 is answered: no gate runs while a pass holds the filing lock

**Every merge a dispatcher pass makes itself now runs after the pass has released the filing lock.** That covers the
three paths the task named and a fourth it did not: the landing of a dead supervisor's work. The new test file fails
19 of 23 on the old code and passes 23 of 23 on the change.

**Not run:** the full suite (the merge gate selects its own tests). Nothing has been measured live: the fix reaches a
repository when its dispatcher runs a release that carries it.

Recall used: seldon:AD-034-R18, seldon:2026-12-22_SEL-273_a_re_merge_a_launch_hold_and_a_release_link_keep_the_bounds_their_rules_state_RESULT, seldon:AD-037-R29, seldon:AD-038-R20, seldon:AD-034-R42

**Failure class:** filing_lock_timeout | seen before: first | cause: every merge the pass makes itself ran before the pass released the filing lock, and each can run the project's gate or a kept task's checks; SEL-273 moved one path, three named ones remained, and so did a fourth, the landing of a dead supervisor's work (record: docs/evidence/gate_under_filing_lock/reading.md; factory .git/seldon/events.jsonl gate_run of 2026-12-22T19:41:12Z and 19:54:05Z) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What was found

| Path | What it ran under the lock | How often, over nine repositories |
|---|---|---|
| `regate` | always the task's own checks; a gate when those are not enough | 72 attempts, 1 with a gate (183 s) |
| `remerge_breaker_green` | a gate, when main changed a file the branch changed or no evidence counts | 3 merges, no gate |
| `land_lost_pending` | the same | never used |
| `land_lost`, from the reap of a dead supervisor (**not named by the task**) | the same | 1 landing, with a 543 s gate |

**The regate's checks were the largest hold left.** In squiddy they ran 7,211 s in all, the longest 1,804 s, which is
longer than the 25 minutes the filing reports. The lock keeps no journal, so these come from what each pass ran.

## What changed

- **The four paths run in a new step, `_land_kept_work`,** after `_release_filing` and before R42's re-gate and any
  launch, in the serial and the parallel pass.
- **A dead supervisor's work** is found under the lock, recorded nowhere, and landed after the release. If the pass dies
  in between, the next pass finds the same state.
- **A project whose gate record is made at merge** (`gate_record.at: merge`) now merges in the pass that finds the work.
  It used to take two passes.
- **The automatic redrive** now runs before the regate, so it leaves alone a branch this pass is about to regate.
  Otherwise it could relaunch work whose checks pass.
- **AD-034-R18 is amended** by ADDENDUM 46 (45 was taken), with one pending register record that is numbered at merge.
  The old words covered only the declared record command and required the two-pass route.

Two effects to know about:

- **A task waiting on one of these merges launches one pass later,** because the queue is read before them.
- **A landing that raises no longer ends the pass.** It is printed as `NOT done` and tried again by the next pass.

## The filing's other two questions

**Should `heartbeat_at` move during a pass? No, and I did not change it.** The lock is a kernel `flock`, which is freed
the moment its holder dies. If a filing is refused, the holder is alive. `heartbeat_at` is written once, when the lock is
taken, and nothing decides anything from it. Moving it would need a timer thread in the pass, and would say no more than
the refusal already does. To see what a long pass is doing, read the pass lease (`.seldon/dispatch.lock`) or run `seldon
dispatch status`: they name the gate and its log.

**What should a filing thread do when it meets the lock?** Let `seldon_cc_file` wait its 120 s. If it is refused, nothing
was filed, so call it again with the same text. Do not delete or reap the lock. If a second try is refused after the
release with this fix is running, that is a new fault: file it with the refusal line and the output of `seldon dispatch
status`.

## Tests

- `tests/test_no_gate_runs_under_the_filing_lock.py`: each path, serial and parallel, with a green gate and a red one.
  During the gate and the checks, a separate process tries to take the lock. `red.txt` and `green.txt` are beside
  `reading.md`.
- **One part is forced.** The regate's round gates only for a session whose full gate was deferred, so its test makes
  the session read as one.
- **Three existing tests were changed** because they fixed the old order: `test_sel024_gate_record.py` (the merge now
  comes in the first pass), `test_sel127_release_pass.py` and `test_sel145_own_code_merged_routes.py` (the pass's
  sweep and reconcile now come before the merge; what must not follow it is still checked).
- **Related files:** the 57 test files that touch the changed functions gave 944 passed, 0 failed. Only comments
  changed in `seldon/` after that run, and the new file was run again on the final code (`green.txt`).
- **Receipts:** `seldon prior-art verify` checks the whole AD-034 family and **exits 2**, on 10 receipts in older notes
  (ADDENDUM_14, ADDENDUM_19, ADDENDUM_22) that this task did not write. None is in ADDENDUM 46.

## Still open

1. **The two-pass route has no caller in the pass now** (`record_ready_under_lock`, `run_record=False`,
   `gate_record_pending`). I left it, because it still refuses a caller that holds the lock and answers records an
   earlier release left. It can be removed once no store holds a pending record.
2. **The filing lock still keeps no journal,** so a long hold can only be inferred. The pass and merge locks have one.

## Files outside the task's Touches

`seldon/core/redrive.py` (the redrive's new exception) and the three tests above. The addendum is numbered 46. The
prior-art log lines were committed by the tool itself.

## For factory

Filing cee8e866 is answered. Your reading was right: a gate was running inside the lock. The pass of 19:28Z re-gated two
kept branches one after the other, 735 s and 753 s, and held the filing lock throughout.

No gate and no kept task's check runs under that lock any more. SEL-273 moved the path you hit. This task moved the
other three it had named, and a fourth: landing the work of a supervisor that died. A pass now holds the lock only while
it reads the tree and the queue.

`heartbeat_at` is not meant to move. It is written once, when the lock is taken. The lock is freed the moment its holder
dies, so if you are refused, the holder is alive.

When a filing is refused, nothing was filed: call `seldon_cc_file` again with the same text, and leave the lock file
alone. Until factory's dispatcher runs a seldon release with this fix, a refusal can still last as long as a gate;
`seldon dispatch status` shows the gate that is running. After that, a second refusal in a row is a new fault, so please
file it with the refusal line.

One change you may notice: a task that waits on a branch merged this way starts one pass later than before.

There is nothing for factory to change. To check that a seldon checkout has the fix:
`grep -q '_land_kept_work' seldon/commands/dispatch.py`.
