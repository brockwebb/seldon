# RESULT: SEL-292, a rebuilt release is searched under the segment rule it recorded

**Done: Part A.** An older release that recorded its segment rule now answers the same after squiddy's default moves.
All 137 receipts seldon's notes hold on seldon-biblio still pass.

Recall used: squiddy:2026-12-24_SQ-260_filings_fb2498b3_and_f4264d8e_are_answered_a_search_reads_its_releases_segment_rule_and_a_claimed_text_is_found_by_its_hash_RESULT, seldon:LESSON-004

**Failure class:** id_not_returned | seen before: 2 (seldon:SEL-282, squiddy:SQ-260) | cause: `release_segments` opened a rebuilt release under the installed segment rule, not the one the release recorded (record: seldon ae6f6c1d seldon/core/prior_art.py:1599) | change: removes the cause | sfv: unclassed

**Addenda read:** 01 and 02 (both filed after the first session; see Landed). **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## squiddy's three steps

| Step | What was done |
|---|---|
| 1. Cut the next seldon-biblio release under this kit | **Not done.** No release was cut; the open Issue is under Filed |
| 2. Pass the recorded rule in `release_segments` | **Done.** If squiddy refuses to name the rule, the receipt reads `release_unavailable` with squiddy's reason |
| 3. Keep the two `KIT_BLOCK_KINDS` lines for `076422bb` | **Kept.** 56 of the 137 receipts still need them. The comment now says what the list is for |

squiddy expected `earlier_searches` to yield nothing for a release that recorded its rule. It had not run that; a test here
now confirms it.

`f4264d8e` is critical-thinking-ai's filing. Nothing in it is seldon's to apply.

## Main was red before this change

SQ-260's kit broke six of SEL-282's tests on seldon's main, because squiddy is installed here from its working checkout.
The tests build a release with the installed kit and assumed it records no rule. The fixture now takes the record out for
those tests, which is the state `076422bb` is in. No assertion in them was changed.

## Evidence

| Check | Result |
|---|---|
| The six SEL-282 tests, before | failed |
| The test file with the old code (`docs/evidence/sel292/red.txt`) | 2 failed, 18 passed |
| The same file with the change (`green.txt`) | 20 passed |
| All 137 seldon-biblio receipts, served and rebuilt | 0 failing on either |
| Sixteen other test files on the prior-art arm | all passed, 1 skipped (needs the live library, off by default) |

Three of the five new tests also pass on the old code: they pin squiddy's side and the unrecorded case. The full suite was not
run here; the merge gate selects its own tests.

**Files outside Touches:** `seldon/core/prior_art.py` and the SEL-282 test file. The change squiddy asked for is there.

## Landed (ADDENDUM 01)

`git cherry` showed the work was not on main, so `0030f31e` was cherry-picked here as `5c2eaf84`. There was no conflict.
These ran side by side on the combined branch, 2026-12-24:

| Run | Result |
|---|---|
| `tests/test_a_receipt_that_passed_on_a_release_passes_on_it_again.py` | 20 passed |
| `tests/test_sel098_optimistic_launch.py` (red in the first merge gate) | 18 passed |
| SEL-293's first pytest check (the bounded-set file) | 47 passed |
| SEL-293's second pytest check (four planner files) | 78 passed |

**This merge also carries SEL-293**, nine commits, picked in order without a conflict: `496921a9`, `702bc818`, `da851021`,
`483e0282`, `830475d9`, `3d55ec01`, `408ef598`, `4033fa07`, `563e8661` (on its own branch, `56f71523` to `f3eb921f`).
SEL-293's own merge gate ended with 6 failed and 7,117 passed. All six are in the receipt file above, which this task repairs.

The whole suite was not run here. The merge gate runs next.

## Filed

Issue `9ad2f066` (seldon, low): none of seldon-biblio's three releases records a segment rule (`docs/evidence/sel292/releases.py`).
The next one cut will, with no further change. Until then, if squiddy's default moves, `KIT_BLOCK_KINDS` needs one more
line, and the failing receipt says so.
