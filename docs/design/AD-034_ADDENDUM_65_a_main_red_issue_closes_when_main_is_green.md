# AD-034 ADDENDUM 65: a main_red Issue closes when main is green

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-345
(`cc_tasks/2026-12-27_SEL-345_filings_315b0420_and_b25650cd_are_answered_a_main_red_issue_closes_whe.md`), from factory's filing
`315b0420`. The operator may override it afterwards.
**Amends:** AD-034-R39 (Amendment 65.1). No new ruling.
**Reads, does not amend:** when main is read as red, what a closed main stops, and what ends the closure (R39 as amended by
29.1, 45.2, 51.4 and 53.2).
**Code:** `seldon/core/gate_plan.py` (`ended_reds`, `_closures`); `seldon/commands/dispatch_gate.py` (`resolve_ended_issues`,
`resolve_at_landing`); `seldon/commands/dispatch_worktree.py` (the three finishes of a branch that landed).
**Tests:** `tests/test_a_main_red_issue_closes_when_main_is_green.py`.
**Evidence:** `docs/evidence/main_red_issue_closes/open_issues.md`.

## 1. What was wrong

A red scheduled run opens one Issue, marked high and "DO NOW". Nothing in seldon ever closed one. On 2026-12-27 seldon's three
such Issues were all open, and main was green.

Factory's filing names the scheduled run that passes. That is one of two ways a red ends. The other is a branch that lands on a
passing full gate, and the next scheduled run then finds no closure to end. Of the 11 closures that had ended in five repositories,
5 ended by a landing. `76e27795`, the Issue the filing asks about, is one of them.

## 2. Prior art

Internal only: the change uses the Issue's own states and the closure's own reading. `prune.py` already resolves an Issue with its
note and its state change in one append, and this does the same. No outside search was made, as the task file says.

## 3. The ruling, as amended

<a id="AD-034-R39-SEL-345"></a>Amendment 65.1, of AD-034-R39: The `main_red` Issue is resolved when its red ends, and its `resolution_notes` name what ended it: the scheduled run that passed, or the task that landed on a passing full gate, with that gate. The scheduled run resolves it in the first case and the landing's finish in the second. Every scheduled run, red or green, also resolves any `main_red` Issue whose red ended earlier and whose closing was missed, and names what ended that red, not itself. An Issue is matched to its red by its `gate_run`; one whose red still holds, or whose `gate_run` this store does not hold, is left as it is. A graph that cannot be read or written is said on stderr: the closure is lifted by the record, and the next scheduled run tries the Issue again.

## 4. What follows from it

- **Nothing about the closure changes.** The merge round reads the records, never the Issue.
- **A person's closing stands.** An Issue already `resolved`, `verified` or `wont_fix` is not touched. One a person opens again
  after its red ended is resolved again by the next scheduled run: a `main_red` Issue says that main is red, and a repair still owed
  needs an Issue of its own.
- **`seldon gate main` with no graph** resolves nothing, and says so. The next run does.

## 5. What to watch

Open `main_red` Issues whose red has ended, in any repository whose pass runs a release that holds this. Expected: none after its
next scheduled run. `docs/evidence/main_red_issue_closes/survey.py` prints them.
