# DN-006 ADDENDUM 10: the last-pass record names what waited

**Date:** 2026-12-27. **Status:** AMENDS DN-006 decision 7 (where a standing condition is shown) and extends ADDENDUM 09's
rule to the waits it left out ("c1, c3 and c6 also have no branch"). Does not supersede anything. DN-006 is
ai-readiness-kg's `docs/design/2026-09-15_DN-006_standing_dispatcher.md`; its addenda 01 to 08 are there, 09 is here.
**Written by:** SEL-343, answering factory's filings `8d5a7a97`, `daedf226` and `3131b993`.
**Evidence:** `docs/evidence/waits_in_the_record/answers.md` (what the code did, what ends each wait),
`docs/evidence/waits_in_the_record/red.txt`.

## The condition

A ready task that must wait for another was named only in a pass log that is rotated away. When its holder was a lane
task already running, or a claim in place, it was named nowhere. `.seldon/dispatch_last_pass.json` listed refusals only,
and was written before the pass planned. Factory read the log to learn why a slot stood idle, and spent a model check-in
on finding that a wait was right (OODA-322).

## Prior art

Internal. SEL-126 found the gap and named the fix: a list beside `refused`, in the file overwritten each pass
(`docs/evidence/sel126/finding_concurrency_deferral_unrecorded.md`). SEL-137 put a pass's outcome and its premise waits in
the same record. ADDENDUM 09 names a candidate held by its predecessor, and cites the schedulers that print a waiting
job's reason. This adds the one kind of wait still missing, so no outside search was made.

## Decision

**DN-006-A10-R1. The last-pass record lists every candidate that c6 alone holds, in `deferred`: its task id and file, the
reason, the tasks it waits on, the paths they share, and `since`, when that wait was first seen. `deferred_at` is when
the plan was made. `since` is kept while the task waits for the same reason. A pass that ends before its plan is final
leaves the last list with its own `deferred_at`, and a dry run writes nothing. A wait writes no event.**

**DN-006-A10-R2. A wait is not a stuck streak while something will end it. Two conditions no later pass ends are counted
as one: an in-place claim made under another host name (`in_place_claim`), and a registered task whose file fails a
static check (its reason code). The reasons a task is meant to be no candidate (`filing`, `future`, `dispatch_hand`,
`no_source_file`) are never counted.**

**One reading for the line and the record.** `dispatch.concurrency_waits` reads the evaluated rows, not the plan. So the
log's `waits (<reason>) on <id8s>` line and the record's entry come from one place, and a holder that was already running
is named like one chosen in the same pass. The line's form is unchanged, because factory reads it by pattern.

**Not a refusal.** SEL-199's design gave `first_refusal_reason` a c6 branch. That would have put a right wait in `refused`
and in the stuck streak, and printed a second form of line. The wait is kept apart instead.

**Written before the launch.** An in-place launch holds its pass for the session's hours, and the record is what is read
meanwhile. The list is the plan's: when a chosen task's claim is then refused, the entries that name it stand until the
next pass plans again.

**A task with a defect of its own is refused, not waiting.** `deferred` holds only rows that failed c6 and nothing else.

**The serial pass.** Its other eligible tasks are recorded as `max_parallel` behind the one it chose. No line is printed
for them, as before.

## What this does not change

- What a pass decides: which task launches, and when.
- `premise_waits` and `refused`, which name the other two kinds of wait: on a premise, and on a predecessor or a release.
- `seldon task list`'s ready mark, which is the graph's own view.
