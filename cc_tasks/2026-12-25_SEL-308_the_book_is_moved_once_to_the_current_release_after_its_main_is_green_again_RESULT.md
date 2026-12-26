# RESULT: SEL-308, the book is on the current seldon release

**The book moved at 01:22Z on 2026-12-26,** from `0c288196` to `7e888c79`, by its own trial: 1,294 tests, none failed. No link was moved by hand.

**It can move itself from here.** The new release starts trials with two lanes open, which the old one could not. It also holds the limit on `pkill` (SEL-302).

**Nothing for Brock to do.**

**Date:** 2026-12-26 UTC. **Task:** `cc_tasks/2026-12-25_SEL-308_the_book_is_moved_once_to_the_current_release_after_its_main_is_green_again.md`. No addendum.
**Failure class:** none (no class holds a release trial that never starts) | seen before: 1 (SEL-305) | cause: the book was pinned to `0c288196`, whose two-lane pass never starts a release trial, and the one SEL-305 ran by hand failed on three tests the book's own main was red on (record: seldon:docs/evidence/release_move/README.md) | change: removes the cause | sfv: unclassed
**Recall used:** seldon:AD-037-R34, seldon:AD-034-R72, seldon:LESSON-004

## Part A

1. **The book was still on the old release,** and the 00:00Z time had no trial yet.
2. **The trial ran once,** with SEL-305's script. It waited 63 minutes for other projects' runs, then took 15. seldon released again during the wait, so it tried the newer release.
3. **Two later passes of the book ran on `7e888c79`.** Neither printed a `main's run` line, because nothing was due.
4. **SEL-305's open point is closed.** Factory's own passes have since started trials twice with two lanes set.

Evidence: `docs/evidence/release_move/README.md`, last section. No seldon code changed, so no test was added or run here.

## Seen, not fixed

- **Factory did not move at 00:00Z.** One test of its own fails: `tests/test_factory_code_selection_coverage_map.py` allows 4 files and there are 5. Three factory sessions reported it, and I found no task there that fixes it. It will block each move until one does.
- **arnold did not move either.** `test_set_duration.py` failed. I did not look for the cause.

Filed: none. The book's trial passed, so step 4 of the task asked for no filing.

Document line: none, no component or interface changes.
