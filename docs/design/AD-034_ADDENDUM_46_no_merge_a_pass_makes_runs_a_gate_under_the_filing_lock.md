# AD-034 ADDENDUM 46: no merge a pass makes runs a gate under the filing lock

**Date:** 2026-12-22. **Status:** Accepted. Decided in the task that builds it, SEL-276
(`cc_tasks/2026-12-23_SEL-276_filing_cee8e866_is_answered_no_merge_gate_runs_while_a_pass_holds_the.md`, filed by
factory OODA-535). The operator may override it afterwards.
**Answers:** factory filing `cee8e866`
(`cc_tasks/2026-12-22_filing_from_factory_a_dispatch_pass_held_the_filing_lock_for_25_minutes_and_two_filings_timed_out.md`).
**Amends:** AD-034-R18 (Amendment 46.1). No new ruling.
**Reads, does not amend:** AD-034-R10 (the regate), AD-034-R42 (main's red), AD-037-R29 (a merge of seldon's own code
ends the pass), AD-037-R30 (a dead supervisor's green work is landed), AD-038-R20 (what a pass holds the lock for).
**Numbering:** the task named 45, which SEL-275 took. 46 is the next free number.
**Code:** `seldon/commands/dispatch.py` (`_land_kept_work`), `seldon/commands/dispatch_worktree.py`
(`_end_dead_holder`, `regates_awaited`), `seldon/core/redrive.py` (`auto_redrive`).
**Tests:** `tests/test_no_gate_runs_under_the_filing_lock.py`.
**Evidence:** `docs/evidence/gate_under_filing_lock/` (`reading.md`, `count.txt`, `red.txt`, `green.txt`).

## 1. Why

R18 says the gate command never runs under the filing lock, but the ruling and the code covered only the declared
record command (`dispatch.gate_record`). A project's `gate_command`, a scoped plan's tests and a kept task's own checks
still ran there. A filer waits 120 s. On 2026-12-22 one pass in factory held the lock for about 25 minutes, and two
filings were refused. In squiddy a regate's checks once held it for 1,804 s.

## 2. Prior art

### External

- **Do not hold a lock across a long operation** (Goetz et al., "Java Concurrency in Practice", 2006, section 2.5;
  named by the task, not held here, requires verification). *Followed:* the gate runs after the release.
- saved receipt: 33c40b3060af4703

  The two graphs returned text that matches the words "hold", "lock" and "operation" and is not about concurrency.

### Internal

- SEL-273 (commit `70635814`): R42's re-gate runs after `_release_filing`. *Followed* for every other merge.
- AD-034 ADDENDUM 08, R18's choice between three designs. It rejected releasing the lock around the gate and taking it
  again. *Followed:* the lock is released once and never taken again. It chose to leave the record for a later step and
  merge on the next pass, because the merges themselves had to stay under the lock. *Departed from:* they do not. A
  supervisor's merge has never held this lock, and the round already handles a main that moves.
- saved receipt: dc3b95f97e14921a

## 3. The ruling, as amended

<a id="AD-034-R18-SEL-276"></a>Amendment 46.1, of AD-034-R18: No gate runs while the pass holds the project's filing lock, whatever starts it: the declared record command, `dispatch.gate_command`, a scoped plan's tests, or a kept task's own checks. Every merge the pass makes itself (the breaker's re-merge, the regate, R42's re-gate, and the landing of a dead supervisor's work) runs after `_release_filing` and before any launch, and its round runs a declared record command itself, so the pass that finds the work merges it. `gate_record_pending` is left only by a caller that still holds the lock; the pass has none, and its record step stays for records an earlier release left.

## 4. What follows from it

- **A successor launches one pass later.** The queue is evaluated before these merges, so a task that waits on one of
  them launches in the next pass (300 s in seldon).
- **A dead supervisor's work waits for the release of the lock, not for another pass.** The pass finds it under the
  lock and records nothing. It lands the work after the release, and reads the evidence again then. If the pass dies in
  between, the next one finds the same state.
- **A landing that raises no longer ends the pass.** It is printed as `supervisor_lost: NOT done`, as the other steps
  are, and the next pass tries again.
- **The automatic redrive leaves a branch that is about to be regated.** If the regate fails, the next pass redrives it.
- **After a merge of seldon's own code the pass still ends** (AD-037-R29). Its sweep, reconcile and cadence have
  already run by then, on the code the pass started with.

## 5. What to watch

`filing_lock_timeout` refusals naming `the pass reads the tree` as the holder. There were two on 2026-12-22. One after
the release that carries this means something else in the pass holds the lock too long.
