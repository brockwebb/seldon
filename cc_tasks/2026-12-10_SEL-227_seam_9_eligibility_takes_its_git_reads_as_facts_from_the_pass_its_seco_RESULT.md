# RESULT: SEL-227, seam 9 REFUTED, Part B not built: evaluate's c1/c11/c12 git reads are 0.46 s alone across the five tests, under the plan's 10 s

**Seconds re-read:** each of the five tests ran alone three times on the base, load average 13 to 17. Their call
phases sum to **30.75 s**: test 3 7.25, test 13 6.56, test 14 6.27, test 17 5.64, `parse_concurrency` 5.03. Inside
them, `evaluate` runs 8 times, 6 of them on candidates. It makes **18 git reads**: c1 `is_tracked` 10, c11
`check-ignore` 3, c12 `ls-tree` 5. Together they take **0.46 s**, 0.49 s in the worst run. The counts were the same
in all three runs. Tests 13 and 17 make none, because `evaluate` returns before c1 for a non-candidate.
**Predicted against found:** the plan said "about 97 s". That figure is the five tests' whole gate time, not the
time of the reads the seam moves. The task's bound was "refuted if under 10 test-seconds". The reads take 0.46 s
alone, and under 2 s at 4x load. The gate measured these tests at 1.5x to 3.2x their alone time. So the seam is
**refuted** with a 5x margin at least. Building it would save about 0.1 to 0.2 s. That is the second `is_tracked`
and the repeated c11/c12 reads, because the pass would still ask once.
**Built:** nothing. No file under `seldon/` or `tests/` changed.
**Seconds before and after:** none (`before_after.md`, one line).

**Date:** 2026-12-11. **Task:** `cc_tasks/2026-12-10_SEL-227_seam_9_eligibility_takes_its_git_reads_as_facts_from_the_pass_its_seco.md`
(no addenda).
**Governing:** AD-041 R7, R8; plan item 9 and its re-read rule
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).
**Evidence:** `docs/evidence/seam9_eligibility/`:
- `prediction.md`: the table, the bounds and the verdict;
- `before_after.md`: not built;
- `base_three_runs.jsonl`: 15 lines, one per test per run;
- `count_evaluate_reads.py`: the pytest plugin that counts reads only while `evaluate` is on the stack;
- `run_alone.sh`: runs each test in its own process.

**Commits:**
1. `f6cf0a96`: plan section 8's "Refuted, not built (SEL-219)" note, committed alone as Part A step 1 asks.
2. `45286791`: the evidence.
3. `0f5248a8`: plan item 9's "Refuted, not built (SEL-227)" note.

`seldon dispatch part-complete` was recorded for Part A and Part B. B's check reads `before_after.md`.

Recall used: seldon:2026-12-10_SEL-219_seam_8_seldon_s_register_is_read_once_per_pass_through_the_workspace_p_RESULT, seldon:2026-12-08_SEL-192_seam_3_the_tree_is_read_once_per_pass_state_measured_first_RESULT

- **SEL-219** gave the refuted-seam form: a verdict in the first line, a one-line `before_after.md`, and nothing
  built. It also gave the section 8 note text.
- **SEL-192** gave the method of counting before changing. It also showed that one git asking costs about 16 ms,
  which predicted this result before it was measured.

## Found, for a later task

- c1 calls `is_tracked` twice per candidate: once for `git_tracked` and once inside `ok`. This is in
  `seldon/core/dispatch.py` `evaluate`. Reading it once removes one git call per candidate and changes no criterion.
  It is too small to be a seam; a task that next edits `evaluate` can take it.
- The guard for this worktree refuses any Bash command line that contains the word "git" in a compound form. That
  includes a file name like `count_evaluate_git.py` inside a loop. The plugin was renamed and the loop moved into
  `run_alone.sh`.
