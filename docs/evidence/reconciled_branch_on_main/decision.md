# SEL-256 decision: a kept commit whose only difference from its copy on main is reconciled event lines is on main

**Answers:** factory filing `22d92b9b` (`cc_tasks/2026-12-13_filing_from_factory_a_kept_branch_whose_event_lines_were_reconciled_reads_as_not_on_main_after_a_cherry_pick.md`).
**Governing:** AD-034-R41 as amended by AD-034 ADDENDUM 42 (SEL-233: one "landed on main" definition,
`completion_gate.branch_on_main`); AD-038-R25 (SEL-034: `kept_events_reconciled` appends a kept branch's store lines to
main byte for byte).

## The cause

`branch_on_main` asks `git cherry <main> <branch>`. git-cherry(1) says a commit is on upstream when a commit there
has the same patch id, and git-patch-id(1) says that id is a hash of the diff, with whitespace and line numbers
ignored. ICSP-013's kept commit `3b8bfbf` carried six lines of the tracked `seldon_events.jsonl`. The keep's reconcile
had already appended those lines to main. When the replay cherry-picked the commit, the store hunk was already there
and dropped out. So main's copy had a different diff, a different patch id, and `git cherry` printed `+`.
`drop_reconciled` does not reach this case: it runs before a later *merge* of the same branch, not before a replay by
cherry-pick.

## The decision

**It implements git-cherry(1)'s rule, with git-patch-id(1) as the comparison.** One normalisation step comes first,
applied the same way to both sides.

For each commit `git cherry` lists as `+`:

1. Print its patch.
2. Remove every added line of the store file that main's store holds byte for byte under an event id a
   `kept_events_reconciled` record names (`kept_events.reconciled_lines`). Rewrite the counts of each hunk that lost
   a line. Drop a hunk with no change left, and drop a file section with no hunk left (`completion_gate.without_lines`).
3. If nothing was removed, the commit stays `+` and git's answer stands.
4. If nothing is left at all, the commit carried only lines that are already on main, so it is on main.
5. Otherwise, take `git patch-id --stable` of the filtered patch. Compare it with the patch ids of main's commits
   since the fork (`<branch>..<main>`, which is what `git cherry` compares). Main's commits are filtered the same way,
   and only those that touch one of the same paths are read. A match means the commit is on main.

**What the gate still counts as a difference.** The gate is loosened for nothing else (the task's What not to do):

- any line outside the store
- a removed store line
- an added store line that no reconcile record names, even if main holds it
- a line under a named id whose bytes are not main's

Each of these is a test case.

**Departure from git-range-diff(1).** range-diff pairs two series by a cost (the creation factor), and it reports the
pairs whose diffs differ. That is the published way to judge "the same change but for these hunks". It is not used as
the rule here, for two reasons:

- Its pairing is a heuristic that tolerates arbitrary differences below a threshold.
- The gate must admit exactly one named difference and nothing else.

The exact-match test after a stated normalisation is git-cherry's own semantics, narrowed by one rule.

**Fail closed.** The commits stay as `git cherry` read them, and `why` names the failure, when:

- a git read fails
- the event store block does not load
- a hunk header is not one git writes

A store outside the tree (`event_store.placement: common_dir`) is never in a diff, so nothing changes there.

**Configuration.** No new tunable. The store's path comes from `seldon.yaml`'s `event_store` block, as every reader of
the tracked store gets it (`events.store_relpath`). Which lines count is fixed by the record (AD-038-R25), not by a
threshold.

**Cost.** The extra reads run only when `git cherry` lists a `+` commit whose patch touches the store, and only when
main's store has reconciled lines. Otherwise the result is the same single `git cherry` call as before.

## Callers

There is one function, and both of its readers inherit the change (SEL-135: one definition):

- R41's `blocked_completion`
- the merge finish's `parts_reading.contained` (SEL-233)

## Evidence

- Red before the change: `red.txt`. 3 failed (the three on-main cases), 5 passed (the guard cases, which already held).
- After the change: 13 passed, made up of the new file (8) and SEL-233's file (5). The test files that import the
  completion gate, `parts_reading` or `kept_events` (sel034, sel046, sel058, sel062 part C, sel070 A and B, sel111,
  sel125, sel135) gave 146 passed.
