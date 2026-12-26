# AD-034 ADDENDUM 59: a merged task completes when its return is filed

**Date:** 2026-12-26. **Status:** Accepted. Decided in the task that builds it, SEL-328
(`cc_tasks/2026-12-26_SEL-328_a_merged_task_held_for_its_unfiled_return_is_completed_by_the_dispatch.md`), from factory filing
`454661b4` (DIAG-013). The operator may override it afterwards.
**Amends:** AD-034-R41 (Amendment 59.1, which replaces Amendment 27.1's evidence and adds the pass's act).
**Reads, does not amend:** AD-034-R26 as amended by SEL-132 and Amendment 51.9 (what a merge is made on); AD-034-R37 as amended by
Amendment 51.2 (a merge gate runs a bounded set); AD-034 ADDENDUM 25 (`parts_not_in_merge`); AD-036-R16 and R17 (the return,
and the filing it closes).
**Code:** `seldon/core/completion_gate.py` (`merged_finish`, `ruled_short`, `blocked_after`, `return_owed`);
`seldon/commands/dispatch_worktree.py` (`complete_returned`); `seldon/commands/dispatch.py` (`_complete_returned`);
`seldon/core/returns.py` (`work_on_main`); `seldon/core/dispatch.py` (`held_remedy`).
**Tests:** `tests/test_a_merged_task_completes_when_its_return_is_filed.py`, `tests/test_sel125_r41_reads_a_merged_finish.py`.
**Evidence:** `docs/evidence/return_filed_completes/` (`red.txt`, `prediction.md`, `replay.md`).

## 1. Why

A task can merge and be blocked at the same finish, because the answer it owes another project could not be delivered. When the
answer was delivered later, nothing ended the block. Two causes:

- **Nothing re-read it.** The remedy was a session that ran `seldon cc complete`. DIAG-013 counted eight sessions for one completion.
- **The command then refused.** One recorded merge met two bars. At a finish, any R26 evidence completes the task. For the same
  merge held for its return, Amendment 27.1 asked a passing full gate. Since SEL-293 a merge gate runs a bounded set, so nearly
  every held merge failed that.

Three squiddy tasks stood this way on 2026-12-26: SQ-180 and SQ-183 for 23 days, SQ-267 for one.

## 2. Prior art

### Internal

- AD-034 ADDENDUM 27 (SEL-125): the finish's merge record is the commit record, read and not proved again. *Followed*, and
  carried to its end: the evidence the merge was made on is part of that record.
- SEL-235 (AD-038-R55): the pass lifts a block whose wait is met, only when the block is of the kind it wrote for waits, and
  leaves every other to a hand. *Followed.*
- saved receipt: 8a50b08fdfb876ab

### External

The task's Network line is `none`; nothing was fetched.

- **Gray and Reuter 1993**, the commit record, as ADDENDUM 27 section 2 cites it: once the record is durable, recovery finishes
  the transaction from it. *Followed.* From that citation; requires verification against a held copy.
- saved receipt: 0630d4f8c6e48fd4

  The rows printed share words with the query (commit, restart, pending). None is about finishing a committed transaction.

## 3. What REVIEW-001 F-03 protects

The full gate came from F-03: `completion_evidence` had accepted a scoped gate of main's own clean tree. Such a gate has no change
to select tests by, so it passes having run nothing. It was offered as evidence for work that reached main by hand.

A merge the dispatcher made is another case. Its gate was planned from the branch's own change, before main moved, and R26
judged it then. So the wider rule loses nothing F-03 protects. `completion_evidence` still takes only a full gate, for every
held task whose finish records no merge that counts.

## 4. The ruling, as amended

<a id="AD-034-R41-SEL-328"></a>Amendment 59.1, of AD-034-R41: A held task passes on the merge its newest finish records, judged by the test the dispatcher's own completion applies at a finish (`evidence_refusal`), when the record that evidence names is in the store and passed, the merge commit is on the dispatch branch, and the task's return is filed. A scoped gate, a scoped pass record and a Stop gate that deferred nothing therefore count. Not admitted: evidence short of the gate the Stop gate deferred to the merge round (SEL-132, Amendment 51.9); a finish whose outcome is not `merged` or `return_unfiled`; a merge commit no longer on the branch; a task blocked again after that finish. On every pass with no session in place, the dispatcher completes each task that it blocked `return_unfiled (merged)` and that now passes: it closes the filing the task answered, then walks the task to `completed`, and starts no session. When it may not, it writes the present refusal as the block's reason, once per change. It never touches a block it did not write.

## 5. What follows from it

- **The guard asks for the return.** `seldon task close` never did, and the full gate used to stop it by accident. A held merge
  on a full gate is admitted as before.
- **The filing closes before the task completes.** If the closing fails, the task stays held and the next pass tries both again.
- **A return filed late closes its filing at once,** because the merge has already happened (`returns.work_on_main`).
- **A consumer that cannot be read changes nothing.** The pass says so and reads again next time.
- **A full gate of an older head does not count** for evidence ruled short, which DIAG-013 also asked. No task is held for that
  reason now, and since SEL-293 the merge round runs its own gate when the Stop gate deferred one, so no new one should be.

## 6. What to watch

Tasks blocked `return_unfiled (merged)` whose return is filed for longer than one pass. It was 3 on 2026-12-26; expected 0 once
the release that holds this is `current` in squiddy.
