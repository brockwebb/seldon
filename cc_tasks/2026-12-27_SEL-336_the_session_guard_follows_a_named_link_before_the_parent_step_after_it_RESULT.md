# RESULT: SEL-336, the session guard follows a named link before the parent step after it

`cat dlink/../secr*/x` is refused now in the guard's own words, as a relative and as an absolute path. No recorded call changes its answer.

**Task:** `cc_tasks/2026-12-27_SEL-336_the_session_guard_follows_a_named_link_before_the_parent_step_after_it.md` (no addenda). **Date:** 2026-12-27.

Recall used: seldon:2026-12-26_SEL-322_the_session_guard_reads_a_word_whose_wildcard_goes_away_when_its_path_is_shortened_RESULT, seldon:AD-038-R44

## What changed (`seldon/core/controls.py`)

- **The fix:** a new function, `_shortened`, resolves the folder named before a word's first wildcard with its links followed. Only what comes after
  that is still shortened as text.
- **A working folder that is itself a link** had the same fault (`cat ../secr*/x` run in it). The same change fixes it.
- **If the folder cannot be resolved,** the word is read as it was before.

## Old guard against new

`docs/evidence/guard_named_link/compare.py`. It runs none of the commands. Where a random call's answer changed, Python's `glob` listed what the command would open.

| Old guard -> new guard | Random calls | Recorded Bash calls, 4 days |
|---|---:|---:|
| Refused -> through | 10 | 0 |
| Through -> refused, opens a guarded folder | 26 | 0 |
| Through -> refused, opens nothing guarded | 108 | 0 |
| Same answer | 22,592 | 25,305 |
| No wildcard, not judged | | 14,519 |
| **All** | **22,736** | **39,824** |

- **Refused -> through is the right answer.** None of the 10 opens a guarded folder. In the examples kept, the link leads away from it, as in
  `cat out/../s?crets/x` where `out` links to an unguarded folder.
- **Through -> refused, opens nothing guarded:** in the examples kept, the wildcard can match the guarded folder but the rest of the word does not
  exist there, as in `ls ../*/dir`. The guard already refuses such words elsewhere.
- **The recorded calls** are all those in 2,185 transcripts. A call with no wildcard never reaches the changed line. 398 calls hold the `..` before a
  wildcard that the change is about.
- **Time:** `compare.txt` (one day of calls, and the random calls above) took 48 s. The four-day run took 185 s and is in `compare_4_days.txt`.

The prediction held: no recorded call went from refused to through, and the words of step 1 went from through to refused.

**The number to watch** is how many recorded calls change their answer when `compare.py` is run again. It is 0.

## What still goes through

- **`cat d*/../secrets/x` and `cat d*/../secr*/x`, where `d*` expands to a link.** This is the known gap the task keeps. A test records it.
- **A link named after the first wildcard, then `..`** (`d*/../link/../secr*/x`). The task leaves that part of a word as it was. I found this by
  reading the code and did not run it. The code's comment now names it.

## Tests

- **Red first:** 7 of the 12 new cases failed on the old code (`red.txt`, which holds the end of that run). The other 5 passed before and after.
- **The acceptance check's two files:** 26 passed.
- **The 27 test files that a search for the guard's module finds,** those two and `tests/test_sel073_part_a.py` among them: 859 passed, in 65 minutes
  on a busy machine.
- The whole suite was not run here; that is the merge gate's.

No file outside Touches was changed.
