# RESULT: SEL-392, a refused Stop round that changed nothing now ends the session, whatever its checks printed

**What now ends a stuck session.** Two refused rounds in a row that ran the same rows with the same ends, on the same commit, in a clean tree.
What the checks printed no longer matters. A round whose output repeats still ends it too, as before.

**What does not end it.** These still run on, and the CLI's own cap is still behind them:

- a commit since the last round;
- a check that ends differently, or a scoped gate that fails on other files;
- a Part recorded since the last round;
- files left uncommitted, unless the output repeats.

**Found on the way, and closed here:** a session let go on a red scoped gate could merge without that gate being run again. Six branches did.

Recall used: seldon:2026-12-31_SEL-387R_sel_387_s_finished_repair_lands_from_its_kept_branch_RESULT, seldon:2026-10-20_LOOP-001_stop_hook_no_progress_rule_RESULT, seldon:2026-12-15_SEL-257_filing_9cdae1cd_is_answered_a_stop_round_whose_only_difference_is_volatile_output_reads_as_no_progress_RESULT, seldon:AD-034-R42, factory:2026-12-29_DIAG-053_why_the_failure_class_kind_stop_gate_unpassed_block_recurs_diagnosed_read_only_RESULT
**Failure class:** kind:stop_gate_unpassed:block | seen before: 4 (as filed) | cause: as filed; the scoped gate's row also held the plan's own changing words | change: removes the cause | sfv: none (a comparison in code that never matched)
**Addenda to the task:** none. **Parts:** A and B done. **Date:** 2026-12-31.

## What the record shows

41 sessions in twelve stores had two or more refused rounds in a row, 128 pairs in all (`docs/evidence/a_round_that_changed_nothing/reading.md`).

- **The new rule lets four sessions go sooner than today's**, each at its third round: REVIEW-015-F1 and SQ-318 (which ran to round 10),
  OODA-518 (round 4) and SEL-387R (which passed at round 4). The built code, replayed over the record, names the same four and no other.
- **None of the four lost work by it.** Two had a check that was written wrong, and two were red on a file of main's.
- **The gain is small:** about 24 minutes of a squiddy slot in all.
- **65 pairs, in 19 sessions, name no commit**, so PA-002 and ICSP-019 could not be replayed.

**One number in the task is different here.** With pytest's counts masked, 26 of the 29 pairs match, not 28. The gate's row also says how many files
the budget left out, and that changed as well (17, then 16). Masking the counts would not have ended SEL-387R.

## What happens to a session whose only failure is main's red

It is let go, and the next pass gates its branch. A red there is classed; if it is main's, AD-034-R42 re-gates the branch once main is repaired.
REVIEW-031 went that way the same night with no person, so SEL-387R would not have waited for a check-in either.

Two gaps in that path are closed:

- **The gate is always run.** The pass re-ran only the task's `check:` lines, and the merge took them as evidence even when the scoped gate was
  what had failed. In the five factory cases the red was also met by another task, and no gate in the two days after was red on that file.
- **A task with no `check:` line** goes to the merge round when the scoped gate was its only failure. Before, it would have stayed blocked.

## What was built

- `seldon/core/stations.py`: `rows_fingerprint`, `changed_nothing`, and `commit` and `rows_fingerprint` on each round's record. The refusal
  message says the new rule.
- `seldon/core/completion_gate.py` and `seldon/commands/dispatch_worktree.py`: the two gaps. **These two files, and
  `docs/conventions/dispatched_session_protocol.md`, are outside `Touches`.** The task's rule on red gates could not hold without the first two.
- Amendments of AD-034-R11, R26 and R10, pending their numbers. The decision, with what was weighed: `decision.md` beside the reading.

## Checks

- **Tests first:** 11 of the 21 new tests failed before the change. One of them showed a branch merged over its own red gate. All 21 pass.
- **The task's acceptance command:** 45 passed.
- **The other test files that touch this code:** 1,282 tests in 76 files, all pass (28 min).
- **The whole suite was not run,** as the task says.

## Limits

- **Progress outside the tree is not seen**, such as a record written to the event store while the check still exits the same. No such session was
  found, but the 65 unread pairs could hold one.
- **Four sessions are few.** `decision.md` says what would count against the rule.
- **An older gap stays:** a task whose own `check:` line fails on main's red is still held by the pass's re-gate until main or its branch changes.

**The number to watch:** sessions that end on `block` with their last two rounds on one commit in a clean tree. There were three such ends in the
record with a known commit. Expected from here: none. Nobody is assigned to read it.

## For factory

**What a check-in should read when a task is blocked with `block` as its last verdict.** Two cases, told apart by the last two `stop_gate` records:

- **They hold `commit` (this change was running).** The session was still changing something when the CLI stopped it, or it left files
  uncommitted. Treat the work as unfinished, and read `dirt`, `failed` and the RESULT.
- **They hold no `commit` (an older release).** It may only have been stuck, as both squiddy sessions were. If the RESULT is committed and says the
  failing check is written wrong, the work is likely sound: correct the check, and do not redo the work.

In both cases read the task's newest `dispatch_regated` first: the pass has already tried the branch again, and `failed` names the check that
still fails. A session that was only stuck now reads `no_progress`.

**The filing's five questions:**

1. **Read progress from what the session did?** Yes, with all rows compared and not only the failing ones, so a newly recorded Part counts as
   progress. The output comparison stays beside it. Each round's record now holds its commit.
2. **Hold one test-order seed per launch?** No. It removes one cause of three, and a project without the plugin refuses the option.
3. **Name the private temp roots in the mask?** No. The new comparison does not read the output, so the list need not grow.
4. **Change the gate's words?** Yes. They now say what the rule does, and that the branch is gated again before any merge.
5. **Decline?** No. The gain is small, but no session in the record was harmed.

**Your prediction held in the replay:** REVIEW-015-F1 ends at its third refusal, and SQ-318 at its third, not its fourth.

**Your open question, whether a session repeated its rows on an unchanged tree and then passed:** three did, SEL-387R, OODA-423 and REVIEW-002.
Today's rule already lets the last two go no later than the new one does.

**The release:** the first one cut after this branch merges. A release holds the change when its `seldon/core/stations.py` has
`def changed_nothing`. factory's own gates run under it once factory's pin moves there.

**One thing that will look different:** a factory branch let go on a red scoped gate now shows `merge_blocked` with a red class, where five of them
merged before. If the class is `main`, leave it to the code.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
