# AD-037 ADDENDUM 08: an andon read from the branch's own store counts only in the stop command's shape and inside its launch

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-070
(`cc_tasks/2026-11-29_SEL-070_launch_premise_waits_lane_slots_desktop_deletions_and_the_guards_residual_spellings_hold_what_their_rulings_say.md`),
from REVIEW-002 F-09
(`docs/reviews/2026-11-29_REVIEW-002_review_2864_changed_lines_of_seldon_code_merged_since_078b80d0/review.md`).
**Amends:** AD-037-R25.
**Code:** `seldon/commands/dispatch_worktree.py` (`launch_andon_stops`).
**Tests:** `tests/test_sel070_part_b.py` (the branch-andon tests, red at `2eb32d4`); `tests/test_sel065_seven_filings.py`
(`test_an_andon_committed_on_the_branch_is_read_by_the_finish`, whose 2099 date now falls outside the launch).

## 1. Evidence

`launch_andon_stops` appended every event in the branch's committed store and kept those of type `session_stop`,
kind `andon`, for the task, dated at or after the launch. The branch's store is written by the session itself, so it
is a second trust root for events. The reach is self-denial (a session can only stop its own merge), which is why
REVIEW-002 rated it a note and PLAUSIBLE.

## 2. Prior art

Cited from memory (Network `none`). **Least privilege** (Saltzer and Schroeder 1975): a record from a less-trusted
writer is accepted only in the one shape the trusted command writes. **Validity windows** (an X.509 certificate's
`notBefore`/`notAfter`): a record dated outside the interval it can have been written in is not read.

## 3. Rulings

- **Amends AD-037-R25: A launch on which an andon was pulled (`session_stop` of kind `andon`, by the session or the operator) is never merged or completed: its finish is `session_stopped`, the task is blocked with the stop's reason, and `seldon dispatch redrive` can run it again; the stop is read from the primary's store, and from the branch's committed store only in `seldon dispatch stop`'s own shape (station `operator`, the event's actor its `by`) and dated from the launch to the read; `seldon dispatch stop` run from a linked worktree writes to the primary's.**
  The branch read is marked `# KLUDGE:` in the code: it serves only a stop written by a seldon older than SEL-065
  (which wrote to the worktree's store), and it is torn down once no launch on record predates SEL-065's merge.
