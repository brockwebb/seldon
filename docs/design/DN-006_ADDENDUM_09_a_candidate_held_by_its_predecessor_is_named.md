# DN-006 ADDENDUM 09: a candidate held by its predecessor is named

**Date:** 2026-12-13. **Status:** AMENDS DN-006 decision 7 (the refusal reasons) and SEL-011 Part B's rule (AD-038-R12:
every task a pass counts gets its line). Does not supersede anything. DN-006 is ai-readiness-kg's
`docs/design/2026-09-15_DN-006_standing_dispatcher.md`; its addenda 01 to 08 are there, and this is the next number.
Seldon's record of the dispatcher is `docs/design/2026-09-15_standing_dispatcher.md`.
**Written by:** SEL-241 (task 2a9581dc), answering factory's filing `47ed7cac` (DIAG-020 condition 3).
**Evidence:** `docs/evidence/c2_refusal_line/before.md` (113 passes from 2026-12-11T23:52Z to 2026-12-12T23:40Z
counted a candidate and named none; each was held by c2 alone), `docs/evidence/c2_refusal_line/red.txt`.

## The condition

DN-006 decision 2's c2 holds a task while any `precedes` predecessor it waits on is not in `completed`, `verified`,
`superseded` or `withdrawn`. The criterion was evaluated and recorded (`unsatisfied: [{id, state}]`), but
`first_refusal_reason` had no branch for it. A candidate held only by c2 returned no reason, so `_refusal_lines`
printed no line, `.seldon/dispatch_last_pass.json`'s `refused` list left it out, and `seldon go` showed nothing,
while the pass's `candidates` count included it. A reader of one pass could not tell "nothing is ready" from
"something is ready and did not launch". Factory's age watch read it as the second and raised `idle_slot:unnamed`.

## Prior art

A scheduler that holds a job on a dependency names the dependency in the job's reason. Slurm's `squeue` prints
`(Dependency)` in a pending job's REASON column and `DependencyNeverSatisfied` when the dependency can no longer be met
(slurm.schedmd.com, `squeue`, "JOB REASON CODES"). Kubernetes reports an unschedulable pod with a `PodScheduled`
condition whose reason and message name the unmet constraint. HTCondor's `condor_q -analyze` says why each idle job did
not match. In each, a job counted as waiting carries the reason it waits. SEL-011 Part B (AD-038-R12) applied the rule
to non-candidates: "a pass that printed only '0 candidates' left squiddy SQ-088 and SQ-091 `proposed` for two days
with no reason anywhere". This addendum applies it to the one kind of candidate it missed.

## Decision

**DN-006-A09-R1. A candidate whose first failing criterion, in `first_refusal_reason`'s order, is c2 stays a candidate
and is refused as `predecessor_unfinished`. Its line names each predecessor it waits on, by short id, task code (from
the predecessor's file stem, when it carries one) and state: `waits on 5e1630aa SEL-163 (blocked)`. A `writes` edge is
not waited on (AD-034-R48), so it is never named. The wait is not a stuck streak.**

The filing offered two answers: print the line, or stop counting the task as a candidate. This takes the first, for
three reasons.

1. **Candidacy is static, and c2 is not.** DN-006 decision 2 makes candidacy the task file's own fitness (its
   headers, which registration checks by the same function, AD-038-R12); c2 is a fact about the graph at this pass,
   like c4's band or c7's tree. Moving c2 into candidacy would make a candidate a task that is ready now, and a task's
   `not_a_candidate` reason would change from pass to pass with another task's state.
2. **The count would still not say who holds it.** Dropping the task from `candidates` makes "nothing launched (30
   open, 0 candidate(s))" true, but the reader who wants to know why SEL-229 has not run still has no line: the
   SEL-011 defect again, one level down. Slurm counts a dependency-held job as pending and gives the reason; it does
   not hide it.
3. **The value was already recorded.** c2's `unsatisfied` list carried the id and state. Only the line was missing.

**The order.** `first_refusal_reason` reports the conditions of the pass and the checkout first (c8, c12, c7, c16),
then the task's own defects (c4, c5, c10, c11, c13, c15), then its waits. c2 goes first among the waits: after c15 and
before c17 (the same wait on a task in another graph) and c18 (the OODA that runs on a predecessor once it has
finished). DN-006 decision 7 lists reasons without an order and has no c2 reason; decision 2's table puts c2 second,
ahead of c4. This addendum departs from the table order on purpose: a task's own defect is reported while it waits, so
it is fixed before the wait ends. If the wait came first, an `above_band` task behind a blocked predecessor would
show only the wait, and its own stuck streak would not count until the predecessor finished.

**The names ride on the row, not in the vector.** `evaluate` adds `predecessors_unfinished: [{id, code, state}]` to
the row only when c2 fails. c2's recorded value is unchanged, so every `dispatch_launched` event and the serial
transcript fixture keep the vector they had.

**Not a stuck streak.** `_stuck_refusals` leaves `predecessor_unfinished` out, as it leaves out SEL-213's
`recurring_class_hold`. A successor behind its predecessor is waiting by design. The thing to watch is the
predecessor's own state, which this line now names. A per-successor `dispatch_stuck` would also notify the operator
once per successor for a single blocked predecessor.

**Where it reaches.** The pass's log line (`_echo_refusals`), `.seldon/dispatch_last_pass.json` (`refused` with
`criterion: predecessor_unfinished` and the same `lines`), and `seldon go`'s Dispatcher section, which renders those
lines. `predecessor_unfinished` is declared in `REFUSAL_REASONS` with every other reason.

## What this does not change

- c1, c3 and c6 also have no branch in `first_refusal_reason`. No candidate in the evidence window was held by one of
  them (`before.md`), so they are left as they are.
- Factory's second observation (while an exclusive task runs in place the lease is held and the last-pass record
  stays at the pass before the launch) asks nothing and is not addressed here.
