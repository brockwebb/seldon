# RESULT: SEL-194, the open fix work in factory and squiddy is read and staged so their lines can reopen without collisions

**Date:** 2026-12-08. **Branch:** `worktree-cheerful-swinging-teapot`. Read-only in factory and squiddy. Nothing was
lifted, withdrawn or filed. Addenda: none (`ls cc_tasks | grep SEL-194` lists the base task only).

Recall used: none. The SEL-189 hit gave a fact (squiddy has no per-test gate record) but did not change the approach.
The hits that did change it were memories, not recall ids: sibling repositories are read through a `/tmp` subprocess
wrapper, which the worktree guard allows.

**Evidence:** `docs/evidence/sel194/reopen_plan.md` (the one-page plan), `docs/evidence/sel194/inventory.md` (every
open item, classed, with its sources) and `docs/evidence/sel194/tools/` (the read scripts, run from `/tmp/sel194/`).

## Findings first

1. **The task's premise is wrong for most items.** A lift does not start "all of them". Filings and tasks with no
   source file are never candidates, and blocked tasks do not launch.
   - factory: a lift today runs 10 of 20 open items, one at a time, with FAC-306 first. FAC-306 is a backlog item.
   - squiddy: a lift runs nothing. Its one candidate, SQ-203, waits on the held REVIEW-012, and its tree is dirty
     (`seldon_events.jsonl`, criterion c7).
2. **Neither head fix exists as a task.** The parse failure (squiddy 2f8d6ab1) and the stale union catalog
   (factory 75816bbe) are filings with no answering task. Every live squiddy fix is the same. They run only once the
   coordinator files tasks for them.
3. **The record shows a costlier squiddy fault than the parse failure: dbc8e80b.** `assess` reads an entry's
   `archive:` path as a file under the graph directory. It then finds the file "gone", retires the entry and retracts
   its claims.
   - Counted in the book's manifest: 225 of 900 entries hold such a path; 160 are in the graph.
   - Each of the 160 is retired the next time assess decides on it, for example on a second admission.
   - One was retired today, `c92_wang_fan_retraction_note`.
   - I put it ahead of the parse failure, which the task allows when the record shows something costlier.
4. **Every squiddy fix changes the book's running extraction.** The book runs squiddy through an editable install
   that points at squiddy's main checkout (`/Users/brock/GitHub/squiddy/squiddy`). So any merge under `squiddy/`
   changes the next admission in mid-batch. None of these fixes can be shown not to change behaviour, because changing
   it is what each one is for. All of them wait for a gap between batches.
5. **factory's stale catalog is a recurrence.** squiddy filing 600dc5d0 (12-05) reported the same Klein case. The
   Library's door is set `catalog.rebuild_when_stale: false` (`scripts/library.yaml`). Nothing in the book's recipe
   built the catalog before writing the want list.
6. **A fix that was stopped has no task now.** SQ-204 (a byte revision re-parses and re-extracts) was withdrawn
   mid-run when the lines stopped on 12-06. The book's `cand_cheng_sycophancy` correction waits on it.

## Counts by class

| Repository | Fix of a fault costing work now | Backlog | Moot | Superseded (in part) | Done, completion held | Total |
|---|---|---|---|---|---|---|
| factory | 7 | 12 | 0 | 1 (FAC-326) | 0 | 20 |
| squiddy | 6 | 22 | 5 | 3 (38b28e55, SQ-121, SQ-137) | 2 (SQ-180, SQ-183) | 38 |

- factory's 7 fixes: 75816bbe, 9ef34f9f, FAC-308, FAC-325, FAC-316, FAC-309, FAC-315.
- squiddy's 6 fixes: dbc8e80b, 2f8d6ab1, 4ebd73ac, 31275b98, 2ee5e466, 600dc5d0 (it recurred as factory's 75816bbe).
- squiddy's 5 moot items are filings already answered by landed work:
  - 1fd5bf30 (SQ-180) and 5a9496cb (SQ-183);
  - 534e60fc (SQ-185);
  - 2d76ab69 (SQ-186R2);
  - 9e9e9178 (SQ-177, and REVIEW-006-F1R2 and F2R2).
- bf5e1241 is moot for the book, whose own `conformance.yaml` declares both keys. It is counted as backlog because
  the kit's seed for other graphs still lacks them.

## The first three fixes

- **squiddy:**
  1. dbc8e80b: assess handles archive paths (`squiddy/assess.py`).
  2. 2f8d6ab1: admit's docling parse failures and the timeout that blocks the next admission (`squiddy/parse.py`,
     stage 03).
  3. 4ebd73ac: admit stays inside the task's host list (`squiddy/acquire.py`, `squiddy/egress.py`).

  All three merge between extraction batches. Until item 1 lands, the book must not admit an entry a second time.
- **factory:**
  1. 75816bbe: the Library asks a current catalog before `find` or a want list (`scripts/library.py`,
     `scripts/library.yaml`).
  2. FAC-308: a block is not lost with a check-in that died.
  3. FAC-325: verify-ooda agrees with its own template.

## What must be withdrawn or held before a stop is lifted

- **factory:**
  - Hold FAC-326 (`b0a7c133`). It applies seldon SEL-158, which SEL-170 (held) replaces under DN-024 decision 3.
  - File 75816bbe's answering task, then chain the order (lines in the plan). Otherwise FAC-306 runs first.
  - Nothing needs withdrawing.
- **squiddy:**
  - Nothing has to be withdrawn to stop a launch, since nothing launches.
  - Before any fix can run: the tree must be clean (c7), and the three answering tasks must be filed.
  - To clear the list, the plan gives `withdraw` lines for three answered filings: 534e60fc, 2d76ab69 and 9e9e9178.
- **Also expect at factory's lift:** one false "queue not moving" check-in. Until FAC-316 lands, about two stopped
  days are read as queue waiting. No task order prevents it.

## The Part gate's red (stop gate round 1)

- **Result:** the scoped gate (documents, task_records) ran 629 tests: 1 failed, 628 passed, 1 skipped, in 8 min
  45 s. The failure was `tests/test_sel175_the_scheduled_run_re_records_the_reach_table.py::test_a_unit_that_errors_is_a_row_retried_in_the_same_call_a_bounded_number_of_times_and_blocks_the_table`.
- **Re-run alone:** the whole file, run alone in this worktree with the `.env` loaded and `-p no:randomly`, passed
  18 of 18 in 209 s.
- **Why it is not this change's:** this branch changes no code. It adds three Markdown files and five read-only
  scripts under `docs/evidence/sel194/tools/` that no test imports.
- **Why the test can fail under load:** it gives each recorder unit a 15 s timeout (`SLOW_S = 15`, line 41). It then
  asserts that exactly 2 failures occur (`failures == 2`, line 212). Under the gate's parallel load, a unit meant to
  pass can also pass 15 s, and the count changes.
- **Pattern on record:** the SEL-154 timer-race finding is the same class: sleep or timer slack decides the test,
  which passes alone. I did not change the test. It is outside this task's Touches, and the cause belongs to SEL-175's
  recorder test, not this work.

## What was not done

- No stop lifted, no task withdrawn or held, nothing filed (step 5).
- No test suite run. This task changes no code. Its Touches are `docs/evidence/sel194/` and this RESULT.
- Costs per item are the ones the filings and RESULTs state. Only the dbc8e80b exposure count is measured here.
- The squiddy filings name no Touches lines. The file lists given for them are the files their text names.
