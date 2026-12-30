# SEL-386 Part A: the blocks for a missing Part, read on 2026-12-30

**Yes, this is worth code.** Four of the last five such blocks were a Part left on purpose. A redrive fitted one of the four. Code
could have ended two of the others, and in one of those the two tasks were waiting on each other.

Read by `episodes.py` beside this file, from the event store of each of the twelve registered repositories (and the unregistered ones
under `~/GitHub`) up to 2026-12-30T22:32Z. **No new case since 2026-12-29T13:52Z:** the newest finish of this kind is FAC-747's own.

## 1. The cases

| | squiddy SQ-277 | slosh-pipe trunk study | squiddy SQ-298 | factory FAC-747 | squiddy SQ-257 |
|---|---|---|---|---|---|
| Blocked | 12-25 22:20Z | 12-26 00:50Z | 12-28 02:46Z | 12-29 13:52Z | 12-24 00:09Z |
| Parts missing | A of A | A, B, C of three | B of A, B | B of A, B, C | A, B of A, B |
| On purpose or forgotten | on purpose | on purpose, an answer was owed | on purpose | on purpose | forgotten (before SEL-298) |
| What carried the rest | SQ-285, by its `**Lands:**` header | itself, redriven | SQ-304 | FAC-749 | itself, redriven |
| Did that task exist when the session ended | no: a filing in seldon did | not needed | yes, 11 minutes | no: a check-in filed it 34 minutes after | not needed |
| What ended the block | SQ-285's session, by hand, 16.4 h | addendum and redrive by a thread, 8 min | a check-in, by hand, 14.3 h | a check-in, by hand, 0.6 h | redrive, 1.1 h |

## 2. The carrying task does wait on the block: the filing is right

It did happen. Squiddy's record holds what the filing looked for and did not find. At 2026-12-28T04:07:42Z a pass refused SQ-304
with `failed: ["c2", "c7"]` (`dispatch_stuck`, line 21303, event `ea8ac3c1`). `c2` is the rule that a predecessor has finished, and
SQ-298 was the only one. The refusal was reported as `dirty_tree` because that reason is printed first.

In the code, `c2_criterion` accepts a predecessor only in `completed`, `verified`, `superseded` or `withdrawn`. `blocked` is not one.
`test_the_carrying_task_may_start_while_the_block_stands` shows both sides: c2 refuses the task until the pass
has written its edge, and accepts it after.

## 3. What each way would have ended without a person

The number set before Part B: **a code change is not worth it if it would have ended fewer than two of the four, or if a check-in
closes such blocks without any task having waited on one.** Four is a small count, so this is a judgment and not a rate.

| Way | SQ-277 | slosh-pipe | SQ-298 | FAC-747 | Ended with no person |
|---|---|---|---|---|---|
| A record, read by the finish and the pass | yes, when SQ-285 completed | no, its redrive is right | yes, when SQ-304 completes | no: a check-in must file FAC-749. The block would then end by itself | 2 of 4 |
| Only the block's words change | no | no | no | no | 0 of 4. The finish cannot see why a Part is missing, so the words would be a guess |
| Nothing changes | no | no | no | no | 0 of 4 |

- **It is not faster in every case.** SQ-304 has not run yet: it waits for a kit pass expected by 2027-01-05. By code, SQ-298's block
  would still stand today. It would say what it waits for and ask nothing of anyone.
- **What doing nothing costs:** three check-ins or sessions closed blocks by hand, the watch raised two and filed DIAG-050 on one, and
  SQ-304 could not have started until a check-in acted.
- **What the records cannot show:** whether those sessions would have used a new command. SEL-298's message was followed each time.
