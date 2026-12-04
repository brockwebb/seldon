# SEL-139: a full gate of main completes SEL-112, SEL-113, SEL-115 and SEL-116 and closes their filings, and AD-034 records R26's narrowing

**Status:** proposed
**Author:** factory OODA-268 (the coordinator's check-in), 2026-12-04, from SEL-132's RESULT, "For the next check-in" items 1 and 2 and "Limits and observations" first item.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Governing:** AD-034-R41 as amended by ADDENDUM 27 (only a full gate completes a held task); AD-034-R26 (merge evidence) as narrowed in code by SEL-132; AD-034-R38 (the scheduled full gate on main, `seldon gate main`); AD-036-R17 (a return closes its filing).
**Prior art:** SEL-132's RESULT ("What would admit them": `gate_plan.completion_evidence` needs a passing, clean, full `gate_run` of the tree main's tip holds, and the branch on main); guard conditions on transitions (Harel 1987, statecharts); Gray and Reuter, Transaction Processing (restart reads the commit record).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: SEL-132 measured 176k for code, tests, a full suite and four completion attempts; this is one full gate of main (about 1,700 to 2,100 s of wall, no model tokens), four completions, four returns and one addendum file.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: merge evidence and completion).
**Exclusive:** no
**Touches:** docs/design/AD-034_ADDENDUM_28_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence.md, docs/evidence/sel_full_gate_completions/
**Parts:** A 0.8, B 0.2.

**Failure class:** blocked_ungated | seen before: 1 (seldon:SEL-125) | cause: SEL-112, SEL-113, SEL-115 and SEL-116 merged on Stop-gate evidence whose plan deferred the full tier to the merge round, so R41 refuses their completion `blocked_ungated` until a full gate of main's tip passes; SEL-132 removed the cause for new merges, not for these four recorded ones (record: seldon/cc_tasks/2026-12-04_SEL-132_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence_and_four_held_tasks_complete_on_a_full_gate_RESULT.md "Part A, 5: the four completions") | change: catches its effects | sfv: T5

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
Read first: SEL-132's RESULT in full, especially "5: the four completions", "What would admit them" and "For the next
check-in"; `docs/evidence/sel132/completions.md`; `completion_evidence` and `full_pass_evidence` in
`seldon/core/gate_plan.py`; `seldon gate main --help`.

Why this matters outside seldon: factory's FAC-241R and FAC-243R (the returns of SEL-112 and SEL-115) have waited
`refused:waits_on_unsatisfied` since 2026-12-04T02:28Z on these completions, and factory's coordinator check-in
OODA-268 raised them as aged. Nothing else releases them. The nightly full gate (`full_every_s` 86400 after the
newest, `28638bed` at 11:06Z) would not run before about 11:06Z on 2026-12-05, and only on an idle pass.

## Part A: a full gate of main, four completions, four returns

1. Run the full gate on main's current head now: `seldon gate main` (it runs at once, in a fresh detached checkout,
   whatever `full_every_s` says, and exits 0 on a pass, 1 on a red or timed-out gate). Run it detached with its output to
   `docs/evidence/sel_full_gate_completions/gate_main.txt` and poll it to its exit line in this turn. Record the
   `gate_run` id, its tier (must be `full`), its tree and its verdict.
2. If it is red: do not complete anything. Name the failed test files and whether each is red on main alone (a
   pre-existing failure) in `docs/evidence/sel_full_gate_completions/completions.md`, file the failing tests' fix with
   `seldon cc file` as its own task, and stop after Part B. Do not use `--ungated`.
3. If it is green: immediately run, one after another, from this worktree (the commands read the primary's graph and
   store, as SEL-132's did):
   1. `seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md`
   2. `seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md`
   3. `seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`
   4. `seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md`

   then `seldon cc return <same file>` on each one that completed. A return that would write a new return file where
   one is already live (factory's FAC-241R `9a06e548` for SEL-112 and FAC-243R `35912534` for SEL-115) must not file a
   duplicate: read what `seldon cc return` says it would do and, if the live return already exists, record that and do
   not create another.
4. If a completion is refused because main's tip moved between the gate and the completion (its tree no longer the
   gated tree), re-run step 1 once and step 3 for those still open. A second miss is recorded, not retried: name the
   race in the RESULT as a defect of `completion_evidence` (a gate of a tree that contains the merge and is an
   ancestor of the tip is the question to answer) and file it with `seldon cc file`.
5. Write every command and its output to `docs/evidence/sel_full_gate_completions/completions.md`, with a table of
   the four tasks, the refusal or completion, and the return's effect.

Acceptance:
- `check: test -f docs/evidence/sel_full_gate_completions/completions.md` passes.
- `check: test -f docs/evidence/sel_full_gate_completions/gate_main.txt` passes.

## Part B: R26's narrowing on the decision record

SEL-132 narrowed R26 in code (`gate_evidence`, `seldon/commands/dispatch_worktree.py`) and recorded it only in the
task file and a docstring, because its Touches did not include `docs/design/`. The coordinator's ruling, recorded
here (the operator overrides afterwards): **yes, it gets an addendum.** A rule that changes what merges is a decision,
and a decision is never changed silently (constitution section 3). Write
`docs/design/AD-034_ADDENDUM_28_a_stop_gate_that_deferred_its_full_tier_is_not_merge_evidence.md` (if 28 is taken,
the next free number, and say so) in the form of ADDENDUM 27: R26 is amended so that when the Stop gate's own plan
recorded `tier: full, deferred: merge_round`, only what `gate_plan.full_pass_evidence` admits is merge evidence, and
the merge round runs its re-gate and evidence gate with `full=True`. Cite SEL-132 (commit `06196850`), its tests, and
the prior art SEL-132 named (Harel 1987; Gray and Reuter).

Acceptance:
- `check: sh -c "ls docs/design/ | grep -q AD-034_ADDENDUM_.*deferred_its_full_tier"` passes.

## What NOT to do

- No `--ungated`, no redrive of any task, no rewrite of a recorded finish, and no change to R41's "only a full gate".
- No code change. If one is needed, file it.
- Do not edit factory's FAC-241R or FAC-243R; their wait releases on these completions by itself.
