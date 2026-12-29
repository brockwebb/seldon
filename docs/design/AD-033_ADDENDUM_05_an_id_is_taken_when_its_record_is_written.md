# AD-033 ADDENDUM 05: a new record's id is taken when the record is written, in any open checkout

**Date:** 2026-12-29. **Status:** Accepted. Decided in the task that builds it, SEL-359
(`cc_tasks/2026-12-28_SEL-359_two_tasks_that_each_add_a_decision_record_run_side_by_side_the_registe.md`), from factory's diagnosis
DIAG-049. The operator may override it afterwards.
**Adds:** AD-033-R17. **Amends:** AD-038-R1 (section 4).
**Reads, does not amend:** AD-033-R12 (`seq` is given at the merge, ADDENDUM 01); AD-038-R13 (`seldon task number`).
**Code:** `seldon/core/decisions.py` (`_refuse_taken`, `next_id`, `_ids_held`, `_checkouts`); `seldon/commands/decision.py`
(`next`); `seldon/commands/dispatch_worktree.py` (`commit_register`); `seldon/core/reconcile.py` (`_numbered_twin`).
**Tests:** `tests/test_two_tasks_that_each_add_a_decision_record_run_side_by_side.py`.
**Evidence:** `docs/evidence/pending_register_holds_no_task_apart/how_ids_are_taken.md`.

## 1. What was wrong

A session chooses a new record's id by reading the register, and reads only its own branch's copy. ADDENDUM 01 took the `seq` out of
the branch's hands. The id stayed there. Two sessions side by side would read the same highest number, and the second would learn it at
its merge, as a blocked task ("two branches decided the same id").

It has not happened, because the planner kept any two such tasks apart for another reason. AD-034-R80 removes that reason, so the id
has to be safe first.

## 2. Prior art

- `seldon/core/numbering.py` (AD-038-R13): read what is taken in the primary and every open worktree, propose the next number, and check
  uniqueness where the key is committed. *Followed*, with two differences: the check stands at the write of the record, not at a
  registration, and it is made under one lock, because two sessions may write in the same second.
- ADDENDUM 01: an append-only log gives positions at the commit point. *Not followed for the id.* The id stands in the design note's
  heading and in the record's quoted source, so a merge that changed it would change text its author wrote.
- `_verify_pending`'s refusal of a second create of one id. *Kept unchanged*, as the last check.
- saved receipt: cc66ae1df71b208f
- saved receipt: 7ff09dd79407f639
- saved receipt: 9e1d4c377ad4a0c4
- saved receipt: 5a92b8e0c7040923

External: the graphs search returned no work on allocating keys across branches; its rows are named for the query and were not relied on.

- saved receipt: f764b6d33b6a1589

## 3. The ruling

**AD-033-R17.** A new record's id is taken when its record is written, in any open checkout of the repository. `propose`, `accept` and `supersede` read the register's files in the primary checkout and in every open worktree, committed or not, and refuse an id one of them holds, naming where and the next free id. Accepting, rejecting, deprecating or superseding an existing record is refused the same way when another checkout holds such a change to it that this one does not. The look and the write are one step under one lock for all the repository's checkouts. `seldon decision next <prefix>` prints the next unused id, read from the same registers and from the design notes' labels; it reserves nothing. The merge's own refusal of a second record under one id stays as the last check.

## 4. What follows from it

- **A session does nothing new unless it is refused.** It may ask `seldon decision next R-` first. If refused, it renames the heading in its
  note to the id the refusal names and writes again. Nothing was written, so nothing is undone.
- **Two changes of one record's status.** The same wait kept two branches from each superseding one record. In one checkout that is
  refused; across two, the second would have silently won. It is now refused at the write.
- **Two amendments of one record are both kept**, in the order the branches merge. Where both change the same field, the later merge's
  value stands. That was so before for branches one after another.
- **Lessons and operator catches**, whose ids seldon itself gives, take the next number over every checkout too.
- **What it does not see:** a branch whose worktree is gone and that was not merged. If such a branch is merged later under an id main has
  since taken, the merge refuses it, as before.
- **An abandoned worktree holds its ids** until it is removed. Numbers are not scarce; the next one is taken.
- **The number of a design addendum's file** (`AD-034 ADDENDUM 67`) is chosen by hand and is not an id of the register. Two branches can
  still choose one number for two files.

SEL-359 ADDENDUM 01 amends AD-038-R1. A numbering whose commit fails leaves its pending files deleted and uncommitted, and the
reconciler left every deletion for c7, so squiddy's whole queue was refused on 2026-12-28T04:07:40Z. The numbering's git writes now wait
up to `filings.index_lock_wait_s` for a held index, and never remove a lock. When they still fail, the next pass commits the deletion of a
pending record whose numbered file holds the same content: the same provisional id, recomputed, and an intact record hash. Any other
deleted register file is still left for c7.

## 5. What to watch

A merge refused with "two branches decided the same id": none is on record, and one now would refute this ruling.
