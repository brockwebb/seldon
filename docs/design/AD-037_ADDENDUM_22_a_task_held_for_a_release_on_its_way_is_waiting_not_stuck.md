# AD-037 ADDENDUM 22: a task held for a seldon release that is on its way is waiting, not stuck

**Date:** 2026-12-27. **Status:** Accepted. Written by SEL-334
(`cc_tasks/2026-12-27_SEL-334_a_task_held_for_a_seldon_release_is_waiting_not_stuck.md`), from factory DIAG-046.
**Amends:** AD-037-R37 (Amendment 22.1): when its hold counts toward `dispatch_stuck`. No new ruling.
**Reads, does not amend:** AD-037-R34 (a pinned repository's link moves at its trial), AD-037-R37 as amended by ADDENDUM 21 (what
a release holds), DN-006-A09-R1 (a task behind its predecessor is not a stuck streak).
**Code:** `seldon/commands/release.py` (`release_ahead`, `_arrived`); `seldon/commands/dispatch.py` (`_release_waits`,
`_waits_for_release`, `_stuck_refusals`, `_stuck`, `_refusal_lines`).
**Tests:** `tests/test_a_task_held_for_a_release_is_waiting.py`.
**Evidence:** `docs/evidence/held_for_a_release_is_waiting/replay.md`.

## 1. What was wrong

ADDENDUM 17 says the hold "counts toward `dispatch_stuck` like any refusal" and expected it to cost "at most one pass interval in
the common case". The three tasks that carried the header on 2026-12-26 all rang on their third pass, and the dispatcher launched
all three itself. When two of them rang, the event that ends the hold was still ahead: SEL-325's merge for squiddy SQ-288, and
factory's own trial for FAC-678. A pinned repository's trials are six hours apart, so three passes cannot be enough there.

The alarm's record also kept nothing of what c20 read, and its line ended `dirty: (none)`.

## 2. Prior art

### Internal

- DN-006 ADDENDUM 09 (SEL-241): a task behind its predecessor is "waiting by design"; the thing to watch is the predecessor's own
  state, which its line names. *Followed*, for a wait on seldon's task, its release or the repository's trial.
- AD-034 ADDENDUM 36 (SEL-213): the recurring-class hold is left out of the streak in the same place. *Followed.*
- SEL-140: the alarm for `above_band` carries what c4 held. *Followed* for c20.
- saved receipt: fa353d49f9c47966

### External

The task's Network line is `none`; nothing was fetched.

- Beyer et al. 2016, *Site Reliability Engineering*, chapter 6, "Monitoring Distributed Systems" (held: factory
  `corpus/inbox/sre2016monitoring.html`, sha256 `3117d94aca6d`): "Every page should be actionable." *Followed.*
- saved receipt: db6f78b07d407f89

## 3. The ruling, as amended

<a id="AD-037-R37-SEL-334"></a>Amendment 22.1, of AD-037-R37: The hold counts toward `dispatch_stuck` only once the event that would end it has passed. It is still ahead, and the hold is a wait, for a needed seldon task that has no recorded merge and is open in seldon's record; and for a change on seldon's branch whose release has not reached `current`, or has reached it while the repository has a link of its own and no trial of a slot that began after that has finished. For every other hold, and when any of this cannot be read, it counts like any refusal, from the pass where the event passed. With several refs, one whose event has passed is enough. A waiting task's line says what it waits for, and the alarm's record carries the refs, the release and the hold's message.

## 4. What follows from it

- **Arrival is read from the promotion's record, not from the containment test.** The first release promoted after a merge was
  recorded is that merge's release. If c20 still fails on it, c20 is wrong, and the hold rings. That was SQ-285.
- **A commit named in the header that is not on seldon's branch counts at once:** no release will be built from it.
- **A trial that will not come is no wait.** The hold counts when a person has rolled that release back from the repository's
  link, and when the trial times cannot be read.
- **A release that failed its smoke** has not reached `current`, so the tasks that need it wait. Its own `release_held` record and
  notification are the signal, and a later seldon merge brings the next release.
- **`stuck_after_passes` is unchanged,** and so is how every other refusal is counted.

## 5. What to watch

`dispatch_stuck` records with criterion `release_lacks_change` whose task the dispatcher then launched with no hand's act between.
Three of three on 2026-12-26; expected zero. It is read from each repository's event store.
