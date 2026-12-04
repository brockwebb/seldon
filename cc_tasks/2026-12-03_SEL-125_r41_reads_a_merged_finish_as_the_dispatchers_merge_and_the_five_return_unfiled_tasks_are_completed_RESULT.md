# RESULT: SEL-125, R41 reads a merged finish as the dispatcher's merge; SEL-106 is completed, and the other four are refused with the reason named

**Task:** SEL-125 (`cb51b0ad`). **Branch:** `worktree-memoized-finding-patterson`.
**Commits:** `6b4ff43b` (Part A), then the Part B evidence and this RESULT.
**Addenda:** none (no `*SEL-125*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-03_SEL-117_sel106s_result_gets_its_for_factory_section_its_return_is_filed_and_sel106_is_completed, seldon:AD-034-R41

- SEL-117's RESULT showed the refusal I had to remove, the order of SEL-106's records (the block comes before its
  `dispatch_finished`), and that a second `seldon cc return` after completion closes the filing. I followed that
  order in Part B.
- AD-034-R41 and its addenda (15, 17, 18 and 25) set the limits. The guard stays on the transition. F-03's "only a
  full gate" stays. ADDENDUM 25's Parts rule must not be bypassed, so a `parts_not_in_merge` finish is still refused.
- The SEL-106, SEL-112, SEL-113, SEL-115 and SEL-116 RESULTs, SEL-124's RESULT and AD-034-R26 were the inputs the
  task names. I read them, and they did not change the approach.

Spend: 163,132 tokens at the Part B boundary (`seldon dispatch part-complete --part B`, wall 4,107 s), against the 0.5M estimate. It was 145,251 at Part A (wall 780 s).

## Part A: R41 reads a merged finish

**What changed** (`seldon/core/completion_gate.py`):
- `newest_finish` reads a task's newest `dispatch_finished` after its newest `dispatch_launched`. A redrive is read
  only by its own finish.
- `merged_finish` passes a held task when all of the following hold:
  - that finish's outcome is `merged` or `return_unfiled` (`MERGED_FINISH_OUTCOMES`);
  - it records `merge.commit`;
  - its `merge.gate_evidence` is a passing full gate of the tip;
  - any `gate_run` the evidence names is in the store as a passing, clean, full run;
  - the commit is an ancestor of the dispatch branch.

  When it passes, the completion records `completion_evidence`, `completion_gate`, `completion_gate_kind` and
  `completion_merge`.
- `blocked_completion` asks `merged_finish` first. If that finish records a merge that does not count, the
  `blocked_ungated` refusal now names the merge and the reason. It no longer says "the dispatcher did not merge it".
  A finish with no merge gets the old wording.

**No second definition of "full gate".** `seldon/core/gate_plan.py` already defines it for R39
(`_merged_on_full_pass`, narrowed by SEL-062 F-19). I moved its evidence test into `full_pass_evidence` and both rules
call it. R39's behaviour is unchanged. **`gate_plan.py` is not listed in the task's Touches.** I edited it anyway
rather than copy the predicate (CLAUDE.md section 1). The merge round reports it as an undeclared write; it is a
warning only (`dispatch_worktree.py:2649`).

**Departure from the task text: the task assumed all five merged on a full gate. It is true only of SEL-106.** The
task's acceptance tests ask that a merge whose gate evidence is not ok or not full is still refused. I kept that
rule. Read from the store, the evidence is:

| Task | Merge evidence | Full gate? |
|---|---|---|
| SEL-106 | `merge_gate` (gate_run `c01bbfc0`, full) | yes |
| SEL-112, SEL-113, SEL-115, SEL-116 | `stop_gate` | no |
| squiddy SQ-180 | `gate_record` scoped by `tree_paths` | no |

R26 accepted a merge on that evidence, but R41 has required a full gate since F-03. So ADDENDUM 27 does not admit
those five.

**Tests:** `tests/test_sel125_r41_reads_a_merged_finish.py`, 16 tests. All the cases the task lists are covered, plus:
- a `gate_run`-source merge;
- a pass record covering the whole tree (admitted) and one scoped by `tree_paths` (refused);
- a `gate_run` recorded dirty;
- a gate_run id that is not in the store;
- a `parts_not_in_merge` finish;
- a Stop-gate merge;
- a redrive that has not finished yet.

**Red first:** before the change, 9 failed and 4 passed. The 4 were the "still refused" cases, which already held
(`docs/evidence/sel125/red_before_fix.txt`). After the change all 16 pass. The neighbouring R41 suites also pass:
sel058, sel062 part C, sel070 part A, sel072 part B and sel076 part A, 250 tests with the new file.

**Decision:** `docs/design/AD-034_ADDENDUM_27_r41_reads_a_merged_finish_as_the_dispatchers_merge.md`, amendment 27.1.
- Prior art: guard conditions on transitions (kept); Gray and Reuter on restart reading the commit record; R39's own
  definition.
- Registered as an amend of `seldon:AD-034-R41`:
  `docs/decisions/register/pending/00001_8adab7e5ff88dc2f_seldon-ad-034-r41_amend.yaml`, decided by `cc:cb51b0ad`.
- `seldon decision check`: `register: clean`. The first check refused a bold "R39's" label, which I unbolded.

**Full suite:** `python -m dotenv -f .env run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`, with
`PYTHONPATH=<worktree>`: **5,115 passed, 8 skipped in 2,298 s (38 min), exit 0.** The first attempt's pytest
controller died at 43% with no failure recorded and no exit line, and its workers logged `OSError: cannot send
(already closed?)`. Load was about 20 from other sessions. I re-ran it under a detached supervisor that records the
exit code, and that run is the one reported here.

## Part B: the five completions

The output of every command is in `docs/evidence/sel125/completions.md`, run with this branch's code
(`seldon.__file__` = the worktree's `seldon/__init__.py`).

| Task | `seldon cc complete` | Why |
|---|---|---|
| SEL-106 `b39a338d` | **completed** | The merged finish was admitted. Recorded: `completion_merge c7edbecd`, `completion_gate c01bbfc0` (`gate_run`). |
| SEL-113 `a0f91444` | refused `blocked_ungated` | Merged on `stop_gate` evidence, which is not a full gate. |
| SEL-116 `6852ac41` | refused `blocked_ungated` | Same as SEL-113. |
| SEL-112 `d0cedd1b` | refused `return_unfiled` | "2 files return this task": FAC-241 and FAC-241R. |
| SEL-115 `c22be401` | refused `return_unfiled` | "2 files return this task": FAC-243 and FAC-243R. |

For SEL-112 and SEL-115, the return check refuses before R41 is read. With that check cleared, R41 would still refuse
them on Stop-gate evidence.

Step 2: `seldon cc return` on SEL-106 found FAC-227, wrote no second return, and closed filing `7f2f7fb3`
("proposed -> completed; AD-036-R17"). No other task completed, so no other return was re-run.

Step 3: I did not use `--ungated`, did not redrive anything, and did not run `seldon gate main`.

Step 4 (squiddy SQ-180): **R41 as amended does not admit SQ-180.** The task expected it would. Its finish records
merge `114c977c` on a `gate_record` scoped by 18 `tree_paths`, and R39 and R41 both read that as not a full gate.
squiddy's next step still needs a full gate of squiddy's main, or the operator's override.

## Limits and observations

- **Observation (not built): SEL-112's Stop gate planned a full gate and deferred it to the merge round, but the
  merge happened on the Stop gate's checks.** Its `stop_gate` event (`1d46f5d1`) records
  `gate: {tier: full, deferred: merge_round}`, but no `gate_run` exists for SEL-112, SEL-113, SEL-115 or SEL-116, and
  each finish's merge evidence is `stop_gate`. `gate_evidence` (`dispatch_worktree.py:1677`) accepts a passing Stop
  gate with an evidential check as R26 evidence, even when that Stop gate deferred a full tier to the round. A full
  gate was planned and never ran. This is why four of the five cannot complete under R41. It is `dispatch_worktree.py`
  territory, outside this task's Touches, and SEL-124 owns the Stop-gate side, so I left it for a ruling.
- **Observation (not built): a re-filed return (an `R` task with the same `**Returns:**` header) makes the return
  ambiguous.** `seldon cc complete` then refuses `return_unfiled: 2 files return this task`. Either factory marks
  FAC-241 and FAC-243 superseded, or seldon's return lookup reads an `R` re-filing as replacing its base. `returns.py`
  is outside this task's scope.
- The suite ran while the load average was about 20 (other sessions were active).

## For the next check-in

1. SEL-113 and SEL-116: once a scheduled full gate of `main` passes, run in Claude Code in the seldon checkout:
   `seldon cc complete cc_tasks/2026-12-02_SEL-113_a_pass_whose_parallel_opt_in_does_not_count_runs_at_one_lane_and_says_so.md`,
   then `seldon cc complete cc_tasks/2026-12-03_SEL-116_a_spend_that_reads_as_zero_gets_the_floors_ceiling_and_a_launch_with_no_ceiling_records_why.md`,
   then `seldon cc return` on each, so their filings close.
2. SEL-112 and SEL-115: first resolve the duplicate returns (FAC-241/241R, FAC-243/243R) on factory's side or by a
   seldon task on the return lookup, then do step 1 for each.
3. Rule on the deferred-full-gate observation above. Should a Stop gate whose own plan deferred a full tier to the
   merge round count as R26 evidence?
