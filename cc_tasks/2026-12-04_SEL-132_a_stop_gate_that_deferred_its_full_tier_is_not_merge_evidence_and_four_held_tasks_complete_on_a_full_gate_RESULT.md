# RESULT: SEL-132, a Stop gate that deferred its full tier is not merge evidence; a superseded return is skipped; the four held tasks are still refused by R41, now for one reason only

**Task:** SEL-132. **Branch:** `worktree-sprightly-inventing-bumblebee`.
**Commits:** `06196850` (Part A code and tests), then the evidence and this RESULT.
**Addenda:** none (no `*SEL-132*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-03_SEL-125_r41_reads_a_merged_finish_as_the_dispatchers_merge_and_the_five_return_unfiled_tasks_are_completed_RESULT

- SEL-125's RESULT gave the four `stop_gate` events to read, the refusal texts to compare against, the completion
  recipe (`/tmp` wrapper, `seldon.__file__` check) and `full_pass_evidence`, which this task calls.
- The other hits (the SEL-112, SEL-113, SEL-115 and SEL-116 RESULTs; AD-034-R41, R26 and R39) were read. They set
  the limits (no `--ungated`, R41's "only a full gate" unchanged) but did not change the approach.

Spend: 176,222 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 2,588 s), against the 0.6M estimate.

## Part A

### 1 and 2: the deferred full gate is the merge round's to run (`seldon/commands/dispatch_worktree.py`)

**Before.** The Stop hook does not run a full plan. It records it on the `stop_gate` event as
`gate: {tier: full, deferred: merge_round}` (`dispatch_stations._stop_gate_plan`). The finish's Stop gate reading
copies only the verdict and the check counts. `gate_evidence` then accepted that same Stop gate's passing checks as
R26 evidence, so the round merged with no full gate. All four held tasks merged this way (table in
`docs/evidence/sel132/completions.md`).

**Now:**
- `stop_gate_record(events, finish)` reads the `stop_gate` event the finish's reading names (`stop_gate.event_id`,
  SEL-072). The plan is on that event and not in the reading.
- `deferred_full_tier(record)` asks whether that plan was full and deferred to the merge round.
  `DEFERRED_TO_MERGE_ROUND` names the word `_stop_gate_plan` writes.
- `gate_evidence(..., stop_gate_record=)`: when the Stop gate deferred a full tier, the only evidence is what
  `gate_plan.full_pass_evidence` admits. That is the one definition R39 and R41 already read, called here rather
  than copied. The Stop gate's checks are not evidence. A scoped re-gate and a kept regate are not either, because
  the plan said a full gate was required. The old body is unchanged, as `_r26_evidence`.
- `_merge` reads the record once. When the round owes the full gate (`owes_full`), it plans both its re-gate and its
  evidence gate with `full=True`: `_gate(full=)` calls `gate_plan.plan(full=True)`, reason `requested: --full`. The
  round merges on that gate's `gate_run`, or blocks `regate_red`. A green evidence gate that is still not full is
  blocked `ungated` before main moves. That cannot happen with `full=True`, but it is asserted rather than assumed.
- A Stop gate that deferred nothing is read as before. That covers no plan, a scoped plan, a full plan that was not
  deferred, and a reading with no `event_id`. R26 is not widened for any source.

### 3: the duplicate returns (`seldon/core/returns.py`)

The return lookup did count a superseded return. In factory's graph, FAC-241 (`625d5b1e`) and FAC-243 (`d5b9fd9e`)
are `superseded`, and FAC-241R and FAC-243R are `proposed`. `find_return` counted all four files.

It also picked the superseded one as "the" return, which was a second fault. It sorts the hits and takes the last,
and `FAC-241R_...` sorts before `FAC-241_...` because `R` comes before `_`.

`find_return` now reads every hit's state from the consumer's graph in one query and skips any that is `superseded`
(`SUPERSEDED_RETURN_STATE`). A superseded file's text cannot say so, because its registered spec is immutable, so
only the graph can. Two live returns are still refused. A task whose only return was superseded has no return.

Live check with this branch's code: `completion_refusal` is `None` for both SEL-112 and SEL-115. Before, it refused
both with "2 files return this task".

### Tests

`tests/test_sel132_deferred_full_tier_is_not_merge_evidence.py` has 14 tests: 8 `gate_evidence` unit cases, 3
merge-round passes and 3 return-lookup cases.
- The merge-round passes are real `dispatch once` passes in the scaffold, with `_gate_reading` patched to SEL-112's
  shape:
  - With a deferral and a green gate, the task merges on `merge_gate`, `full_pass_evidence` holds, its `gate_run` is
    in the store, and the planner was asked `full=True`.
  - With a deferral and a red gate, the task is blocked `regate_red`.
  - With no deferral, it merges on `stop_gate` and the round runs no gate. The gate command is `false`, so it would
    have failed had it run.
- The return cases: a superseded return plus its re-filing, two live returns, and only a superseded return.

**Red first** (`docs/evidence/sel132/red_before_fix.txt`): 12 failed and 2 passed.
- The 2 that passed are the unchanged rules.
- The two incident cases failed on the defect. One merged on `{'source': 'stop_gate', ...}`. The other returned
  FAC-241 with "2 files return this task".
- The remaining reds failed on the new keyword.

**After:** the acceptance command (this file plus `tests/test_sel125_r41_reads_a_merged_finish.py`) gives
**30 passed**.

### 4: the full suite

`python -m dotenv -f .env run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n 6`,
run detached from commit `06196850`: **5,223 passed, 8 skipped in 2,033 s (34 min), exit 0.**

The tail is in `docs/evidence/sel132/full_suite.txt`.

### 5: the four completions

Every command and its output is in `docs/evidence/sel132/completions.md`.

| Task | `seldon cc complete` | Why |
|---|---|---|
| SEL-113 `a0f91444` | refused `blocked_ungated` | merged `bcf5535e` on `stop_gate` `ebc273e0` |
| SEL-116 `6852ac41` | refused `blocked_ungated` | merged `98d674f6` on `stop_gate` `db7bab89` |
| SEL-112 `d0cedd1b` | refused `blocked_ungated` (no longer `return_unfiled`) | merged `779cb8ea` on `stop_gate` `1d46f5d1` |
| SEL-115 `c22be401` | refused `blocked_ungated` (no longer `return_unfiled`) | merged `a141d203` on `stop_gate` `c204ceb0` |

**None completed, as the task allowed.** The task's title expected all four to complete on a full gate. That cannot
happen through this change:
- Their merges are already recorded on Stop-gate evidence.
- R41 (ADDENDUM 27) reads the merge evidence the finish recorded. This task does not rewrite a recorded finish and
  does not change "only a full gate".
- This branch would have run the full gate at each of those merges. Replaying each recorded finish through the new
  `gate_evidence` gives `None` for all four.

No `seldon cc return` was run, because none completed. No `--ungated` was used, nothing was redriven, and no gate of
`main` was run.

**What would admit them.** `blocked_completion`'s second exit, `gate_plan.completion_evidence`, needs two things:
- a passing, clean, full `gate_run` of the tree `main`'s tip holds when `seldon cc complete` runs;
- the task's branch on `main` (`branch_on_main`).

All four merge commits are ancestors of `main` (`git merge-base --is-ancestor`, exit 0). So one full gate of `main`
at or after `779cb8ea` (the newest of the four merges), passing on `main`'s tip at completion time, admits all four.
That can be the scheduled run or `seldon gate main`. When this RESULT was written, the newest full `gate_run` was
`28638bed`, for tree `d9753280b8af`, and `main`'s tree was `e3f364b055f4`. None is recorded for `main`'s current
tree.

## Limits and observations

- **The ruling is recorded in the task file and in `gate_evidence`'s docstring, not in an AD-034 addendum.** The
  task's Touches do not include `docs/design/`, so I did not write one. If the coordinator wants R26's narrowing on
  the decision record, it is an AD-034 addendum amending R26: "when the Stop gate deferred a full tier, only
  `full_pass_evidence` is evidence". Prior art: guard conditions (Harel 1987); Gray and Reuter on reading the commit
  record.
- I ran the completions while the full suite was running. They read the primary's graph and store and wrote no file in
  the worktree.

## For the next check-in

1. Once a full gate of `main` passes on main's tip, run these in Claude Code in the seldon checkout
   (`/Users/brock/GitHub/seldon`), one after another:
   1. `seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md`
   2. `seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md`
   3. `seldon cc complete cc_tasks/2026-12-02_SEL-112_the_sweep_removes_a_finished_tasks_worktree_and_keeps_its_branch_whatever_main_s_history.md`
   4. `seldon cc complete cc_tasks/2026-12-03_SEL-115_a_tasks_network_header_is_held_at_the_tool_gate_and_bash_egress_is_held_or_read_against_it.md`

   Then run `seldon cc return <same file>` on each one that completed, so its filing closes (AD-036-R17). This needs
   this branch merged first, because SEL-112 and SEL-115 need the return-lookup fix.
2. Decide whether the R26 narrowing gets an AD-034 addendum (above).
