# RESULT: SEL-273, all eight REVIEW-016 findings (F-05 to F-12) are fixed, each with a test

**The acceptance check passes on the committed fix (`70635814`): 41 passed.** The same file, run before any fix, gave
33 failed and 8 passed (`sel273_red_run.txt`, beside the review's `findings.yaml`). The spend stop was not turned on
and no value was chosen for it.

**Not run:** the full suite (the merge gate selects its own tests), `seldon verify`, and `seldon gate plan`.

**One check fails, on older text.** `seldon prior-art verify` on the AD-037 family exits 2. Every receipt in the new
ADDENDUM 18 passes. The two problems are `id_not_returned` in ADDENDUM 05 (line 83) and ADDENDUM 16 (line 78), which
this task did not write or change.

Recall used: seldon:AD-038-R41, seldon:AD-034-R42, seldon:AD-034-R18, seldon:AD-038-R56, seldon:AD-034-R38, seldon:AD-037-R6, seldon:2026-12-06_SEL-170_the_last_spend_stop_the_band_becomes_a_record_and_the_deviation_points_are_stored_as_parameters_as_sel158s_two_addenda_said_RESULT, seldon:LESSON-004

**Failure class:** none (the lookups of seldon/commands/dispatch.py and seldon/commands/dispatch_worktree.py returned only candidate groups) | seen before: first | cause: each path builds or reads its own copy of a fact another path checks (record: docs/reviews/2026-12-22_REVIEW-016_review_14948_changed_lines_of_seldon_code_merged_since_25072c8c/findings.yaml F-05 to F-12) | change: removes the cause | sfv: unclassed

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What changed

| Finding | Before | Now |
|---|---|---|
| F-05 | A lane branch merged by one of the pass's own re-merges skipped the check on where a lane may write. | `merge_extra` reads `lane` from the launch record, and all four sites use it. An outside write is refused; an inside one merges. |
| F-06 | After main went green, the R42 re-merge ran the gate command while the pass held the filing lock. | It runs after the lock is released, in the serial and the parallel pass. |
| F-07 | The usage-limit gate claimed the machine's one trial, even when a later gate refused the launch. | The gate only reads. The trial is claimed just before the launch, and a lost claim holds the pass. The launch beside a lane does the same. |
| F-08 | A scheduled full run that kept raising wrote one record per pass (5 in 5) and never rang. | One record per episode, and it rings at the existing threshold. |
| F-09 | A kept branch holding a Latin-1 file raised `UnicodeDecodeError`. | The three patches are read, and given back to git, with `surrogateescape`. |
| F-10 | A failure-class register of the wrong shape raised. | It is parsed once into typed entries; any other shape is returned as `error`. |
| F-11 | A consumer link to a deleted release stopped that repository's `seldon` and held every promotion. | It runs `current` with a note naming the link. Pin and rollback can replace it, promotion records `release_link_broken` and goes on, and `release status` prints `LINK BROKEN`. `pinned_releases` still raises. |
| F-12 | AD-037-R6 (d), R11 and the README described a spend ceiling that SEL-170 had removed. | AD-037 ADDENDUM 18 amends both rulings, with two pending register records that are numbered at merge. The README and `stop_gate`'s docstring agree with it. |

`findings.yaml` marks all eight `fixed` with their tests. `review_findings.py issues` then updated 8 Issues with 0
failures. Those Issues say fixed now, before this branch has merged.

## Tests

- **Red.** Two of the 33 failures were faults in my tests, not the findings. The control for a lane writing inside its
  paths raced its supervisor's commit, and the F-12 test named the wrong constant. Once corrected, the F-12 test failed
  on the README, as intended.
- **Related tests.** 70 related files gave 1137 passed and 1 failed. The failure was
  `test_part_b_maybe_run_records_an_unexpected_error_and_does_not_raise` in `tests/test_sel062_part_b.py`: its
  hand-built config lacked keys the streak needs. It now uses a real project; its assertions are unchanged.
- **After the last code edits,** the 70 files were not all run again. The new file, that SEL-062 file and the
  usage-limit, serial, parallel, SEL-070 and SEL-170 tests were: 144 passed. After the session protocol text changed,
  the SEL-124 and SEL-062 files passed.

## What to watch

These are predictions; nothing has been measured live. After the release that carries this commit:

- `gate_scheduled_error` records: at most one per episode for one cause. Two in a row for the same exception in one
  episode means F-08 is not fixed.
- Usage-limit trials claimed by a pass that launched nothing: zero, apart from the `claim_failed` case below.
- `release_link_broken`: normally none. One means a link needs repair.

## Still open

1. **Other re-merges can still run the gate under the filing lock.** `remerge_breaker_green`, `regate` and
   `land_lost_pending` do so when main changed a file the branch also changed. F-06 named only the R42 path, so I left
   them. AD-034-R18 forbids this, so it needs its own task.
2. **A trial can still be used up without a launch** when the trial is claimed and the task claim then fails
   (`claim_failed`). It costs one trial interval.
3. **A broken release link is tolerated, not repaired.** Old releases are not deleted until someone runs
   `seldon release promote <sha> --repository <name>` or `seldon release rollback --repository <name>`.
4. **The F-05 end-to-end test plants its `regate_red` block** instead of producing one from a live red gate.

## Files outside the task's Touches

- `tests/test_sel062_part_b.py`: the config fix above.
- `docs/conventions/dispatched_session_protocol.md`: two passages still described the removed spend ceiling. They now
  say what ADDENDUM 18 says.
- `docs/decisions/register/pending/`: the two records Part B asked for.
- The prior-art log lines, which the tool commits itself.
