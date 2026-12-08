# RESULT: SEL-190, SEL-188R's classification and sizing land from their kept branch

**Done.** SEL-188R's three commits were replayed onto this branch by cherry-pick, without conflict. They carry only
`docs/evidence/sel188/` and SEL-188R's own RESULT. **SEL-188R (`76140824`) is landed by this task.** Nothing was
re-run, re-measured, extended or edited, and no seam task was filed.

**Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-08_SEL-190_sel188rs_classification_and_sizing_land_from_their_kept_branch.md`.
It has no addenda. SEL-188R's task file was read.

**Spend:** 70,123 tokens at `part_complete` Part A (`3273cea3`; est. 0.15M), wall 133.9 s.

Recall used: none

- The task file named the branch and the record to confirm it from. SEL-157R's RESULT is the precedent the task
  already cites, and its shape was followed. The SEL-186, SEL-183 and SEL-181 hits are about the content this task
  carries without touching, so they did not change the approach.

## The replay

- **Branch confirmed from the record.** SEL-188R's only `worktree_kept` event in `.git/seldon/events.jsonl`
  (`68420fab`, 2026-12-08T10:07:03Z, outcome `hard_stopped`, reason `hard_stopped: band`) names branch
  `worktree-iridescent-dreaming-umbrella` and worktree `.claude/worktrees/iridescent-dreaming-umbrella`. That matches
  the task file.
- **Tip before the replay:** `d5fa0452` (`register: numbered 6 record(s) merged from worktree-glowing-prancing-mccarthy`).
- **Kept branch's commits past this tip** (`git log HEAD..worktree-iridescent-dreaming-umbrella`): exactly three,
  `e532de15` (all evidence, Parts A and B), `4689ac37` (the RESULT) and `ac6ce81c` (the spend line).
- **Replayed as** `32ac4a58` (from `e532de15`), `0f1ab423` (from `4689ac37`) and `8eab9e0f` (from `ac6ce81c`).
  `git cherry-pick` ran cleanly, with no conflict and no merge commit.
- **Scope (step 2).** The 78 paths the three commits change, all additions, are 77 under `docs/evidence/sel188/` plus
  SEL-188R's RESULT in `cc_tasks/`. Nothing else, so every file was carried. That includes
  `docs/evidence/sel188/.gitignore`, which ignores three rebuildable intermediates inside that directory only. After
  the replay, `git diff worktree-iridescent-dreaming-umbrella HEAD` shows no difference under `docs/evidence/sel188/`
  or in SEL-188R's RESULT.
- **Pytest collection (step 4).** No carried path matches `test_*.py` or `*_test.py`. The tools are named
  `build_all.py`, `cite_check.py` and so on, so nothing was renamed.
- **Acceptance checks.** `test -f` on `docs/evidence/sel188/classification_all.md`, `plan_extension.md` and
  `end_state.md`: all three exist (the combined command exits 0).
- **One discrepancy, recorded and not resolved.** The task file quotes the supervisor log's band reading as 2,733,931
  tokens. SEL-188R's RESULT records 4,195,940 at Part A's `part_complete` and 4,201,427 at Part B's. Both numbers are
  carried as they stand. This task did not check which reading counts the subagents.

## For factory

SEL-188R (`76140824`) is landed by this task once the dispatcher merges this branch. The plan extension the coordinator
appends is `seldon:docs/evidence/sel188/plan_extension.md`. The forecast is in `end_state.md` and the seven unfiled side
findings are in `side_findings.md`. SEL-188R's summary is quoted below unchanged.

## SEL-188R's RESULT, carried forward

SEL-188R's RESULT is carried unchanged in its own file,
`cc_tasks/2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence_RESULT.md`.
Its body appears verbatim below its title line. It is quoted so that its header lines (including its own `Recall used:`
line) are not read as this task's.

> - **Tests.** 1,084 of the 1,579 scaffold tests move down to rule tests and 495 stay as whole-pass or adapter tests.
>   The tests that move hold only 18 % of the scaffold's seconds.
> - **Whole suite at the end.** Between 15 and 25 minutes, from 29.5 today. It ends near 24.5 if every two-claim test
>   keeps its pass, and near 15 only if each gives it up under AD-041-R5. The earlier "12 to 15" is the best case, not
>   the forecast.
> - **Gate for a typical rule change** (one rule function). A median of 367 to 734 test-seconds, about 1 to 2 minutes,
>   against 976 s today. Functions that every pass runs still select 1,900 to 4,500 s.
> - **Seam tasks.** The migration is 20 tasks: 17 rule seams (8 already in the plan, 9 new) and the 3 port seams that
>   remain (2, which is in flight, then 3 and 8).
>
> **Date:** 2026-12-08. **Task:** `cc_tasks/2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence.md`
> (task `76140824`). No addenda of its own stem exist. I read the addendum of the task it replaces, SEL-188 ADDENDUM 01,
> and followed its method. **Evidence:** `docs/evidence/sel188/` (`README.md` indexes it). **Commits:** `e532de15` (all
> evidence), then this RESULT.
>
> Recall used: seldon:2026-12-07_SEL-186_the_merge_gate_is_switched_to_a_short_run_of_1000_unit_seconds_for_the_migration_from_the_replays_own_numbers_RESULT
>
> - **Why SEL-186.** Its merge gate is the newest whole-suite JUnit, run after seam 1 landed, so it is this task's source
>   of seconds. Its 1,000-unit-second budget is also how the "typical gate" figure is read.
> - **The other recall hits** (SEL-181, SEL-178R, AD-041-R2, SEL-183, SEL-184, SEL-070, SEL-076). I read the documents
>   they point to directly (AD-041, `docs/evidence/sel183/`, the plan), not through the hits, so none of the hits changed
>   the approach.
>
> ## Part A: the first pass checked, and every test classed
>
> - **The sample check found the first pass below the bar in every chunk.** A seeded, blind 20 % sample of the first
>   pass (389 tests; at least 3 a file) agreed with it on class in 78.9 % of tests. By chunk the agreement was 65.0 % to
>   89.5 %, so **no chunk reached 90 %**.
>   - Every disagreement is listed in `first_pass_check.md` section 7.
>   - Against the final classes, the first pass was right on class for 82.0 % of its 1,466 tests. It was right on whether
>     a test can leave the scaffold for 86.8 %.
> - **So every chunk was classed here.** No first-pass row is adopted. The classing ran in two steps:
>   - Eight subagents classed the 654 functions not in the sample, blind.
>   - Where the blind reading and the first pass differed (339 functions), six adjudicators decided from the code. The
>     first pass was right in 99 rows, the blind reading in 166, and neither in 79.
>   - Each row of `classification_all.md` says which basis it rests on.
> - **Citations were checked by `ast`** (`tools/cite_check.py`). 1,467 rows cite a function at the line given, or a file
>   outside `seldon/` that exists. 28 near misses are corrected in place. 84 cite no function, such as a whole pass, a
>   pin, or SEL-183's "same" as the row above. No row names a function that does not exist, so none is struck.
> - **Four doubt rules** were settled, in `first_pass_check.md` section 4:
>   - A two-claim test stays if any claim needs a pass. Its rule half is counted separately: 340 such tests.
>   - A "whole command" test is W.
>   - A real hook run as a child: its decision is R1 or R2, and only a claim about the process itself is W-adapter.
>   - SEL-183's secondary claims, which it kept in notes, are counted under the same rule.
> - **What the first pass missed:**
>   - `test_sel184_*`, 5 tests, added after it.
>   - One new test in `test_dispatch_parallel_held.py`, added by SEL-181.
>   - `test_sel176_*` showed 0 tests because the first pass's lists came from SEL-175's JUnit. That gate ran at 00:33 EST
>     on 2026-12-07, and SEL-176 added the file at 03:00.
> - **Files:** `first_pass_check.md`, `classification_all.md` (1,579 rows), `by_stage.md`.
>
> ## Part B: the migration, sized
>
> The sizing script is `tools/size.py`. Every figure in `end_state.md` is labelled either computed or assumed.
>
> - **Today**, computed from SEL-186's gate: 10,194 test-seconds and 29.5 minutes. The scaffold tests take 7,181 s of
>   that.
> - **At the end**, assumed:
>   - **8,448 to 8,497 test-seconds (24.5 min) if two-claim tests keep their pass.** Moved tests cost the trial's
>     measured 0.05 s each. Seam 2 (SEL-187) is not landed, so its prediction of 1.09 to 1.22 s a test is used.
>   - **5,127 to 5,142 test-seconds (14.9 min) if they give it up.**
>   - Seam 2 alone gives 27.1 to 27.3 minutes.
> - **Selection share for a stage's whole rule module: 41 % to 81 %, even at the best end.** Functions that every pass
>   runs select every whole-pass test. That is structural, and no rule seam removes it. The per-stage table is in
>   `end_state.md`.
> - **The plan extension** (`plan_extension.md`) covers 17 rule seams, ordered by measured seconds, in the plan's item
>   form. Each item has an R1-only part a, which changes no production code, and an R2 part b. Each also lists its
>   functions, files, staying tests, seeds, a low-to-high saving with what refutes it, and a size. Together the 17 save
>   919 to 4,288 test-seconds. It also proposes one added step for every seam: decide each two-claim test as kept or
>   retired under AD-041-R5.
>   - **Plan item 4's prediction does not hold as written.** Its four tests are all two-claim, so moving their rule
>     claims saves about 4 s. The 99 to 180 s it predicted comes only from retiring the whole-pass tests.
> - **Side findings:** seven, in `side_findings.md`, with file and line. Nothing is filed. They include:
>   - the portfolio test that reads the operator's sibling repositories (`tests/test_dispatch_parallel_held.py:67`);
>   - the four-case andon test whose cases cannot differ (`tests/test_sel070_part_b.py:262`);
>   - the source-text pins that a seam will break with no change of behaviour (`tests/test_sel040_addendum_files_and_launch_premises.py:230-233`).
>
> ## Deviations and limits
>
> - **Spend.** The estimate was 1.2M tokens; Part A alone had used 4.2M at its `part_complete`. The task assumed a sample
>   check would be enough. No chunk passed it, so the task's own rule required re-classing all six chunks, plus an
>   adjudication wave (22 subagents in all). No stop was taken for spend, per the task's stop condition 2.
> - **One commit holds both Parts' evidence** (`e532de15`). Its message names Part A only, but `plan_extension.md`,
>   `end_state.md` and `side_findings.md` are in it too.
> - **A boundary the adjudicators drew unevenly:** whether "nothing was written" after a refusal is a wiring claim.
>   `first_pass_check.md` §2 names it. A stricter reading moves tests the good way.
> - **The reach table is dated.** It predates `test_sel176_*` and `test_sel184_*` (143 s), which are left out of the
>   selection shares.
> - **The plan file is not edited.** `cc_tasks/plans/` is untouched, per the task; the coordinator appends
>   `plan_extension.md`.
> - **Three intermediates are not committed.** `compare.json`, `blind_merged.json` and `cite_check.json` (2 MB) are
>   ignored by `docs/evidence/sel188/.gitignore`. `tools/rebuild.sh` regenerates them.
>
> ## Checks
>
> - `test -f docs/evidence/sel188/first_pass_check.md`: exists.
> - `test -f docs/evidence/sel188/classification_all.md`: exists.
> - `test -f docs/evidence/sel188/by_stage.md`: exists.
> - `test -f docs/evidence/sel188/plan_extension.md`: exists.
> - `test -f docs/evidence/sel188/end_state.md`: exists.
>
> **What was run.** No test was run, per the task. The only pytest invocation was `--collect-only`, over the 103 scaffold
> files, to list their tests (`data/collect.txt`). The evidence files were secret-scanned with
> `python -m squiddy.secret_scan`: 73 files, exit 0.
>
> ## Spend
>
> From `seldon dispatch part-complete`: Part A was recorded at 4,195,940 tokens and 3,007 s of wall time. Part B was
> recorded at 4,201,427 tokens and 3,074 s. Most of the spend is the 22 subagents' reading. The estimate was 1.2M.
