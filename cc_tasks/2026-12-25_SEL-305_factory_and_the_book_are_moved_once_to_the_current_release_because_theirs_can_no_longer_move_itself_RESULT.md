# RESULT: SEL-305, factory is on the current seldon release; the book is not, because its own main is red

**Factory moved at 16:46Z on 2026-12-25,** from `0c288196` to `13a4c86b`, by its own trial: 4,334 tests, none failed. The limit on `pkill` (SEL-302) now covers it.

**The book stayed where it was.** Three of its 1,304 tests failed, all in `tests/test_review010f1.py`. The same three fail under the
old release, so seldon is not the cause. Until it moves, the `pkill` limit does nothing there.

**What happens next, with nothing for Brock to do:**

- **CTAI-193** (`critical-thinking-ai:d16804a8`) repairs the test. It reads every page named `chapter_<number>`, and three review pages added today are not the kind it checks.
- **SEL-308** (`seldon:12e3f6bd`) waits on that and runs the book's trial again. The book's old copy cannot start one by itself.

**Date:** 2026-12-25. **Task:** `cc_tasks/2026-12-25_SEL-305_factory_and_the_book_are_moved_once_to_the_current_release_because_theirs_can_no_longer_move_itself.md`. No addendum.
**Failure class:** none (no class holds a release trial that never starts) | seen before: first | cause: at `0c288196` the release trial is called only by the one-lane pass, and factory and critical-thinking-ai went to two lanes on 2026-12-25 (record: seldon:docs/evidence/release_move/README.md) | change: removes the cause | sfv: unclassed
**Recall used:** seldon:AD-037-R34, seldon:AD-034-R72, seldon:2026-12-24_SEL-294_mains_whole_run_the_recording_and_the_release_trial_stop_holding_the_queue_RESULT, seldon:LESSON-004

## Part A

1. **The cause is as the task says.** No trial had run since it was written. The lanes opened at 04:43Z (the book) and 05:12Z (factory), and no pass in either log asked for a trial after that.
2. **Both trials ran** on the current release's own code, one after the other, through `trial_if_due`. No link was moved by hand.
3. **The book's failure** is written down and filed, as above.
4. **Factory's next two passes** ran on `13a4c86b` with two sessions open. The first started main's whole run beside them; the second found it running.
   No pass has yet started a trial with two lanes open, because factory now owes none. The same call asks for both.
5. **No other registered project** has the gap and more than one lane. Three have the old code at one lane: hazbrief-mcp, ai-readiness-kg and aacps-ai-policy.
   All three are stopped by their own stop files. Any of them that opened a second lane before moving would get stuck the same way.

Evidence: `docs/evidence/release_move/README.md`. No seldon code changed, so no test was added or run here.

## Departure

SEL-308 is one filing more than the task asked for. Without it nothing would start the book's second trial.
