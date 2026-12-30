# RESULT: SEL-375, a producer's pass now stops another repository's launch only where it can change what that launch reads

1. **What still stops another repository's launch:** a merge, the steps that commit files (reconcile, OODA, cadence, main's run),
   kept work that can merge, the automatic redrive, and, for a repository with no release of its own, seldon's release step.
2. **What no longer does:** the opening of a pass, the sweep of its own ended worktrees, the reading of its queue, and its launches.
   This holds for squiddy's pass as well as seldon's.
3. **How much that covers:** 135 of the 206 factory passes refused for a producer's pass on 2026-12-26 to 12-29 (66%). 42 of the 206
   could not be placed and count as still held. Of the 164 that could be placed, it is 82%. On 2026-12-30 so far it is 35 of 40.
4. **Of the filing's own five passes it covers three.** The other two met steps that can commit or merge, though neither did so then.

**Task:** `cc_tasks/2026-12-30_SEL-375_filing_b77fa2c8_is_answered_what_in_seldon_s_pass_still_has_to_stop_an.md`; no addendum.
**Branch:** `worktree-binary-petting-dahl`.
Recall used: seldon:AD-037-R17, seldon:2026-12-10_SEL-218_filing_d59d94e1_is_answered_a_consumer_s_pass_is_held_on_its_producer_RESULT

## For factory

**Nothing to build:** the change is in seldon's dispatcher, and it reaches factory with a release.

- **Was the task ADDENDUM 16 left "to a task of its own" filed?** No. This is that task.
- **Was seldon's pass changing anything factory's launch reads in the five refusals?** No. Seldon's main got no commit at any of the
  five moments. At 12:23 and 12:36 it was sweeping ended worktrees, and at 12:42 waiting for a session it had launched. Those no
  longer hold. At 12:11 it was at the OODA step and at 12:29 looking for kept work to land. Those still hold, because they can commit or merge.
- **The count beside the prediction:** ADDENDUM 16 predicted about 11 a day. `refusals.py` reads 54, 34, 21 and 12 for seldon's pass on
  12-26 to 12-29, and 13, 43, 14 and 11 for squiddy's.
- **The release:** the first one built from a main that holds SEL-375's merge. The commit is not known until the merge; a task that needs it
  can say `**Needs seldon:** SEL-375`. Both sides need it: the producer's pass names its stretches, and factory's release must know the names.

## The choice, and what would refute it

- **The lease names four stretches that hold nobody.** The task's wording named the ones that write. This way round, a step added later holds until
  someone has read it, and so does a lease from an older release.
- **Not taken:** a second look inside factory's pass, which would amend SEL-004 decision 6. Nor a random part in the timers: factory's FAC-397
  measured that the passes are not in step.
- **Predicted:** factory's passes refused for a producer's pass fall from 20% of its passes (about 52 a day) to about 4% (10 to 15 a day), on a whole
  day with both producers running and the release in all three.
- **Refuted by** more than 10%, or by one refusal whose lease names one of the four stretches with no write by path.
- **Nobody is assigned that reading.** No task is filed for it.

## What to know before relying on this

- **The first count fell just short of the bar.** I committed the bar first: under one third let through, and nothing is built. The first run said 67 of 206
  (32.5%). 88 readings had no place, because the tool read factory's time only from records factory did not write before 2026-12-26 19:57Z.
  With factory's refusal records as a second source it is 75 (36%). The bar did not move; both runs are kept.
- **Two of the four stretches came after that count**, when it showed the filing's own passes fell there. They take it from 75 to 135.
- **Let through is not launched.** The replay says the lease would not have refused; it does not say a task was ready.
- **More work will overlap.** A repository that used to wait five minutes now starts beside a producer's pass.
- **DIAG-054** was read. It filed nothing in seldon and left this task as it was.
- **The task says neither producer had a pass that evaluates on 2026-12-30.** Both have since.

## Evidence

- **Reading, bar and replay:** `docs/evidence/pass_hold_rest/` (`reading.md`, `criterion.md`, `tools/replay.py`, three outputs).
- **Decision:** AD-037 ADDENDUM 23 and `docs/decisions/register/pending/00001_d629ee83266c059d_seldon-ad-037-r17_amend.yaml`.
- **Failing first:** `red.txt`, 8 failed and 6 passed with only the names in place. The other two stretches joined the test with their code,
  so those cases were not seen red.
- **Files outside Touches:** `seldon/commands/dispatch_worktree.py` (the two-lane pass lives there) and the addendum.

## Tests

Each row ran on its own while the machine was at a load of 50 to 130. The whole suite was not run.

| Files | Result |
|---|---|
| the new test file (real passes with one lane and with two), on the final code | 20 passed |
| the parallel hold and the unused-import check, on the final code | 11 passed |
| the environment window (SEL-043, SEL-218) | passed |
| orders during a pass, usage-limit trials, a build beside its check-in | 25 passed |
| parallel dispatch | 17 passed |
| step times, the reach recording, the running gate | passed |
| the serial transcript and the filing guard, on the final code | 42 passed |
| `tests/test_sel063_part_a.py` | **2 failed, and not from this change:** `_touch_hits()` lacks an argument. The gate's plan names the file as red on main already |

Rows without "on the final code" ran before one last fix: two tests of the parallel hold failed because my helper expected every configuration
to name a lease file. It now marks nothing when there is none, as the merge round's own helper does.

The prior-art check of AD-037 with its addenda passed (`seldon prior-art verify`, exit 0).

**AI use:** a Claude session wrote this. No person has reviewed it.
