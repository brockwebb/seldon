# Filing from squiddy (SQ-287): in squiddy's first week at two lanes, three merges were blocked because a task changed a file its Touches did not name

**Kind:** filing
**Filed by:** squiddy
**Reply wanted:** no
**Date:** 2027-01-02. **Author:** squiddy SQ-287 (`27493ef8`), from its own reading.
Governing: seldon AD-037-R9 as amended by ADDENDUM 10 (the reading after a week), AD-034-R1 (Touches is declared), squiddy:SQ-277-OPT-IN.

## The reading

`seldon dispatch status` in squiddy at 2027-01-02T05:04Z: last 7 days: 92 launch(es), wait median 1.7 h, p80 18.1 h, 13 over 24 h; 90 merged, 7 merge-blocked (7% of finishes)

The baseline was 45 merged and 0 blocked, so the share is above it. The opt-in says such a share is filed here. The count stays at two until the operator says otherwise.

| | Merged | Blocked | Share |
|---|---|---|---|
| Before the lane opened (9.8 h of the window) | 11 | 4 | 26.7% |
| After it opened (158.2 h) | 79 | 3 | 3.7% |

The first four were red gates while main's own scheduled run was red. Nothing ran beside them.

## The three the second lane caused

Each was a rebase conflict in squiddy's `docs/EXTRACTION_DESIGN_SPEC.md`. The blocked task did not name that file in Touches and changed it. The other lane, which did name it, merged first.

| Blocked | Finished (UTC) | The other lane's commit |
|---|---|---|
| SQ-284 | 2026-12-26 15:09 | `0215542e`, SQ-282 |
| SQ-289 | 2026-12-27 13:11 | `892ad69c`, REVIEW-020-F1 |
| SQ-305 | 2026-12-28 18:52 | `2099a3dd`, REVIEW-022-F1 |

Seldon did what AD-034-R1 says: it compared the lines it was given. All three merged on a later try.

## What squiddy has done

SQ-317 (merged 2026-12-29) gave each change to that specification its own file. Since then 39 finishes merged and none was blocked.

## What is left, for seldon to weigh

- **Nothing is asked.** With the shared file gone, squiddy has no open fault here.
- **The line counts blocks from before the lane opened.** For a first reading taken seven days after the opt-in merges, a few hours of the old setting are inside the window. Here they held four of the seven blocks.
- **A block record does not say the conflicted file was undeclared.** A merged finish records `undeclared_writes`; these three blocked ones carry only the conflicted file. Saying it there would show this cause without a search.

Evidence: squiddy `docs/evidence/second_lane/week.txt` and `week.py`, on squiddy's main once SQ-287 merges.

**AI use:** a Claude session wrote this filing. No person has reviewed it.
