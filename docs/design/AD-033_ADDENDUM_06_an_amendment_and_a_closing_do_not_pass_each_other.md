# AD-033 ADDENDUM 06: an amendment and a closing of one record do not pass each other between checkouts

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-374
(`cc_tasks/2026-12-29_SEL-374_an_amendment_and_a_closing_of_one_record_do_not_pass_each_other_between_checkouts.md`), from REVIEW-028
F-02 and F-05. The operator may override it afterwards.
**Adds:** AD-033-R18. **Amends:** AD-033-R17 (ADDENDUM 05), whose refusals of an id and of a status change stand as they are.
**Reads, does not amend:** AD-034-R80 (two tasks that share only the pending directory run together); AD-033-R3 and R8 (amendments).
**Code:** `seldon/core/decisions.py` (`_refuse_taken`, `_amended_elsewhere`, `_while_it_stands`, `amend`, `create`, `transition`, `next_id`).
**Tests:** `tests/test_sel373_an_amendment_and_a_closing_between_checkouts.py`.

## 1. What was wrong

One checkout refuses an amendment of a record that is not active. Across two, nothing did. One branch could deprecate a record while
the other amended it; if the closing merged first, the register held an amendment of a closed record and still verified. The look that
AD-033-R17 added passed over amendments, and `amend` did not look at all.

The same look listed the files of every checkout and then read them. A worktree removed in between, or a pending record numbered in
between, ended it in a FileNotFoundError.

It had not happened when this was written: in the registers of seldon, squiddy and factory no amendment stands after a closing.

## 2. Prior art

- Optimistic concurrency control: a write is checked against what others wrote since it was read, and refused where they conflict.
  *Followed.* This is from the task file; no held copy was read.
- AD-033-R17's look and lock. *Extended*, with no second mechanism beside it.

## 3. The ruling

**AD-033-R18.** An amendment is refused at its write when another checkout holds a rejection, deprecation or supersession of the record that this one does not. Rejecting, deprecating or superseding a record is refused at its write when another checkout holds a pending amendment of it that the register has not numbered. A new record that names a record in `amends` counts as an amendment of it, in both directions. An amendment already numbered on main refuses no closing, two amendments of one record are both kept, and an amendment and an acceptance do not refuse each other. While the checkouts are read, a file that is gone is listed again if its checkout still stands, a checkout that is gone holds nothing, and a file that is listed and cannot be read refuses the write.

## 4. Why the closing is refused, and not reported at the merge

- **A report at the merge comes too late.** It would block a finished task, and a session would have to be opened again to change it. A
  refusal at the write meets a session that can still act.
- **It will be rare.** The three registers held 22 closings and 963 amendments on 2026-12-30.
- **A settled order refuses nothing.** When main has numbered the amendment, the closing can only come after it. A branch cut earlier
  cannot bring main in, so refusing it would leave it no way to finish.

## 5. What follows from it

- **An abandoned worktree with a pending amendment holds the record open** until it merges or is removed. The refusal names the file.
- **What it does not see:** a branch whose worktree is gone and that was not merged. If such a branch is merged later, its amendment can
  still follow a closing. The merge does not check for that.
- **Main is read last**, because a record goes from its branch to main. One that lands during the look is still met.

## 6. What to watch

The number of amendments that stand after a closing of their record: 0 in the three registers. One written after this ruling would
refute it, unless its branch's worktree was gone when the record was closed.
