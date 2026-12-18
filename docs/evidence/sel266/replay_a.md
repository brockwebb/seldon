# SEL-266 Part A: replay of seldon's last 14 days of merges through the new top-level rule

**Question.** How many of seldon's merge-round plans does Part A's rule change (a changed path whose first segment
main's root lacks, or a deleted path whose first segment the branch's root no longer has, makes the plan full with
`coverage_forced: new top-level entry <name>`)?

**Predicted (task file, before the change):** none or nearly none. Squiddy's record: none of its 110 merges from
2026-11-26 to 2026-12-16 added a top-level entry (filing 12f7057b).

**Actual: 0 of 154.** Every landed `dispatch_finished` (`stations.finish_landed`) in seldon's event store from
2026-12-04T00:08Z to 2026-12-18T08:07Z, 154 merges, none skipped. The rule fired on none, so no plan changed.

## Method

`docs/evidence/sel266/replay_a.py` (run from `/tmp` with this branch first on `PYTHONPATH`, against the primary
checkout's store and git):

    PYTHONPATH=<this worktree> python docs/evidence/sel266/replay_a.py /Users/brock/GitHub/seldon 2026-12-04T00:00:00 replay_a.json

For each landed finish it takes `merge.commit` (the tip main took) and `base` (main when the task launched) and asks
`gate_plan.new_top_level_entries(changed, main_top, branch_top)` with `changed` the paths that differ between `base`
and the tip, `main_top` the root listing at `base`, `branch_top` the root listing at the tip. Per-merge rows:
`replay_a.json`.

The rule is a pure function of those three inputs, and it only adds a reason, so "the plan changed" is exactly "the
rule fired and the plan was not already full". Because it never fired, the before plans are not needed to count the
changed ones: 0.

**Bound of the method.** `base..tip` includes main's commits between the launch and the merge as well as the
branch's own, so `changed` is an upper bound of what the merge round's planner saw (it plans against main's head after
the rebase). The rule could only fire more often on the upper bound than on the planner's own input, apart from an
entry main removed between launch and merge, which no commit in the window did (it would have shown as fired). Zero
on the upper bound is zero on the planner's input.

Evidence the 154 merges landed on: 93 `gate_run` records, 43 merge-round gates, 14 Stop gates, 4 re-gates. Mean 20.6
paths changed per merge (upper bound).

## Monitoring

The number that shows the rule did what it claimed: the count of `gate_run` records whose `reasons` hold
`coverage_forced: new top-level entry` (the event store, `seldon_events.jsonl`). Predicted for seldon: about 0 per
two weeks; each one is a merge whose root listing changed and whose whole suite ran.
