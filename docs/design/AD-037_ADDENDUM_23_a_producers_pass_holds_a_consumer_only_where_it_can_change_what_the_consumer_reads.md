# AD-037 ADDENDUM 23: a producer's pass holds a consumer only where it can change what the consumer reads

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-375
(`cc_tasks/2026-12-30_SEL-375_filing_b77fa2c8_is_answered_what_in_seldon_s_pass_still_has_to_stop_an.md`), which answers factory's
filing b77fa2c8. The operator may override it afterwards.
**Amends:** AD-037-R17 (Amendment 23.1), as ADDENDUM 05 and ADDENDUM 16 left it. No new ruling.
**Reads, does not amend:** SEL-004 decision 6 (a pass never waits on a held lease); AD-037-R33 to R35 (a consumer runs its own release).
**Code:** `seldon/core/dispatch.py` (`STRETCH_OPENING` and the three after it); `seldon/core/stations.py` (`QUIET_PASS_STRETCHES`, `_holds`,
`environment_premise`); `seldon/commands/dispatch.py` (`pass_stretch`, `_pass`, `dispatch once`); `seldon/commands/dispatch_worktree.py`
(`pass_parallel`).
**Tests:** `tests/test_a_consumer_is_held_only_for_what_a_pass_changes.py`.
**Evidence:** `docs/evidence/pass_hold_rest/` (`reading.md`, `criterion.md`, `tools/replay.py` and its outputs).

## 1. What was wrong

On 2026-12-27 five factory passes in a row were refused whole for seldon's pass, which had no task, and factory launched nothing for 36
minutes. ADDENDUM 16 let a consumer through seldon's release step and left the rest of the pass "to a task of its own". Over 2026-12-26
to 12-29 factory lost 206 passes this way, at least 135 of them in steps that change nothing it reads.

## 2. Prior art

### Internal

- ADDENDUM 05 (R17): a consumer waits only while what it reads can change. *Followed*, for the rest of the pass.
- ADDENDUM 16 (SEL-218): a stretch is named on the lease, the phase stays `pass`, and a name a reader does not know holds. *Followed.*
- factory FAC-397 (2026-12-12): the two dispatchers' passes are not in step. Their periods differ, and their offsets fall evenly.
  *Followed* in section 3.
- saved receipt: dc1f1c9682b31f21

### External

- **Floyd and Jacobson 1994**, on periodic timers that fall into step: not held, cited by its metadata as ADDENDUM 16 has it (requires
  verification). *Not followed:* FAC-397 found no such step here.
- saved receipt: 6cad7ae69b697473

  By the lines the search printed, no row is about how long a lock is held. The task's Network line is `none`, so nothing was fetched.

## 3. The choice

- **Chosen: the lease names the stretches that change nothing a consumer reads.** The task put it the other way round, naming those that
  write. Named this way, a step someone adds later holds until it has been read, and so does a lease from an older release.
- **The consumer looks again within its own pass.** It would amend SEL-004 decision 6 and lengthen the consumer's pass, to wait out work
  that cannot harm it.
- **A random part in the timers.** FAC-397: refusals run at the share of time a producer's pass takes, which a random start does not lower.

## 4. The ruling, as amended

<a id="AD-037-R17-SEL-375-1"></a>Amendment 23.1, of AD-037-R17: Within the `pass` phase the producer's lease also names four stretches that hold no consumer, pinned to a release or not: `opening` (whether a second lane is open), `sweep` (the project's own ended worktrees, their branches and scratch folders), `queue` (the queue's evaluation and the alarms) and `launch` (from the usage-limit gate to the end of the pass, its closing push included). Everything else in the pass holds as before: the release step for a consumer with no link, the filing-lock wait, the reaping of a dead holder, the automatic redrive, returns, main's run, the reconcile, the OODA source, the cadence, kept work and re-gates. So do the merge phase, a stretch the reader does not know, a lease with no phase, and, in any stretch, a task that writes the consumer by path.

## 5. What follows from it

- **It needs both sides.** The producer's pass must name its stretches, and the consumer's release must know the names. Until then a pass
  holds as before.
- **Squiddy's pass is let through on the same terms.** It runs seldon's code, and these stretches write no file in its checkout.
- **More launches overlap a producer's pass.** A consumer now starts work the machine used to hold back for a few minutes.

## 6. What to watch

**Factory's passes a day refused for a producer in phase `pass`, as a share of its passes**, by
`docs/evidence/diag007/tools/refusals.py <factory checkout> <since>`.

- Before: 206 of 1,044 (20%) on 2026-12-26 to 12-29, about 52 a day.
- Predicted, on a whole day with both producers running and this release in all three: about 4%, or 10 to 15 a day (18% of the refusals that
  could be placed fell in what still holds).
- Refuted by more than 10% on such a day, or by one refusal record whose held lease names `opening`, `sweep`, `queue` or `launch` and no write by path.

A sensor: nothing new rings.
