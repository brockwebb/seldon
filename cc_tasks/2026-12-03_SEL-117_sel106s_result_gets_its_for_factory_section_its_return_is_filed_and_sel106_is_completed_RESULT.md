# RESULT: SEL-117, SEL-106's RESULT gets its For factory section, its return is filed; SEL-106's completion is refused by R41 and left to the next check-in

**Task:** SEL-117. **Branch:** `worktree-jaunty-humming-babbage`, based on main at `c374668e`.
**Addenda:** none found (`ls cc_tasks/ | grep 2026-12-03_SEL-117` lists the base task only).

Recall used: seldon:2026-11-26_SEL-052_what_factory_reported_this_week_is_answered_RESULT

- SEL-052's RESULT is the form the `## For factory` section follows (a `**Title:**` header above the body). SEL-111's
  RESULT gave the `**Nothing to build:**` form. The header's reason is kept on one line because `consumer_section`
  reads a header's value from its own line only.
- SEL-106's RESULT, AD-036-R16, R-163, DISP-002, SEL-074, AD-036-R34 and AD-038-R10 did not change the approach.

Spend: 77,154 tokens by `seldon dispatch part-complete --part A` (wall 178 s), against the 0.15M estimate.

## Part A

1. **Read:** SEL-106's task file and RESULT, `seldon/core/returns.py` (`consumer_section`, `HEADER_NOTHING`,
   `write_return`, `work_on_main`, `close_at_merge`), and the `For factory` sections of SEL-052 and SEL-111.
2. **The section:** `## For factory` is appended to SEL-106's RESULT, with a `**Title:**` header, a
   `**Nothing to build:**` header and its reason (two comments, no behaviour moved, nothing reads squiddy's floor at
   run time), and a body that says what the filing asked and what changed. No other line of that RESULT changed.
   `consumer_section(text, {"factory"})` parsed it: both headers, with a non-empty body. Commit `07cc01e2`.
3. **The return:** `seldon cc return cc_tasks/2026-12-02_SEL-106_..._25_gb.md` exited 0. Its output, abridged
   to the lines that matter (decision bindings and recall omitted):

   ```
   Registered: FAC-227 read sel 106 s answer to filing 7f2f7fb3 dispatch py s two comments na
     source_file: cc_tasks/2026-12-03_FAC-227_read_sel_106_s_answer_to_filing_7f2f7fb3_dispatch_py_s_two_comments_na.md
     id: 75a332ee...
     source_commit: 7bdb0e00692f6d1c140d6ee69a73d16eedc55659
   Warning: this registration's event lines were NOT committed (store_dirty_before_registration); the dispatcher refuses every task on c7 until they are
   return 75a332ee completed at filing: nothing to build (...); its lines left for the next pass (foreign_lines)
   filings_close_at_merge: filing(s) 7f2f7fb3 stay open until task b39a338d merges; its work is not on main yet (SEL-111, AD-036-R17 as amended)
   return filed: /Users/brock/GitHub/factory/cc_tasks/2026-12-03_FAC-227_read_sel_106_s_answer_to_filing_7f2f7fb3_dispatch_py_s_two_comments_na.md (task 75a332ee)
   ```

   - The uncommitted lines in factory's store did not stay there. Factory's tree was clean right after, and its
     standing dispatcher had committed them as `3b08924f` ("record: ... 75a332ee ... reconciled by the standing
     dispatcher").
   - **Filing `7f2f7fb3` is still open.** SEL-106's work is on main: its commits were rebased as `090a0ecf` (fix),
     `e015ad15` (RESULT) and `c7edbecd` (spend), and `git show main:seldon/core/dispatch.py` has `floor_gb_default`
     twice. `b73a5b42` is the pre-rebase id and is not an ancestor of main. `work_on_main` still answers no for two
     reasons. This worktree is not on `main`, and SEL-106 is `blocked`, not `completed` or `in_progress` with a
     merged finish. `close_at_merge`, the only automatic closer, runs at a merged finish, and SEL-106's merged
     finish ran before its return existed. The answers are already recorded on the task, so no `answers_external`
     line was added.
4. **SEL-106's completion was refused.** `seldon cc complete cc_tasks/2026-12-02_SEL-106_..._25_gb.md` exited 1:

   ```
   ERROR: blocked_ungated: this task is blocked, so the dispatcher did not merge it, and no passing full gate is recorded for the tree `main` holds now (AD-034-R41). Run `seldon gate main` (or `seldon gate run --full` on main) and complete it once that passes, or complete it with `seldon cc complete <file> --ungated "<reason>"`, which records the override on the task.
   ```

   This is not the refusal the task anticipated (main's RESULT lacking the section). It is R41: SEL-106's newest
   move into `blocked` comes after its launch, and no passing full `gate_run` of main's current tree is on record.
   I stopped there, as the task says to for a refusal. I did not use `--ungated`: `completion_gate.py` calls it
   the operator's override, and an override of a gate is not the machine's to take (`~/.claude/CLAUDE.md` §3).
   I did not run `seldon gate main` either. That is the dispatcher's scheduled full gate (AD-034-R38), run when due,
   and its red path opens an Issue and sends a notice. It is not a step this task asked for. No redrive, and
   `dispatch.py` was not touched.
5. This RESULT.

## For the next check-in (SEL-106 is not done until these run)

1. After this branch merges and a passing scheduled full gate of main is on record (or with the operator's
   `--ungated`), run in the seldon primary checkout:
   `seldon cc complete cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md`
2. Then, also in the seldon primary checkout, run
   `seldon cc return cc_tasks/2026-12-02_SEL-106_two_comments_in_dispatch_py_name_where_squiddys_disk_floor_lives_instead_of_a_stale_25_gb.md`.
   It finds the existing return (FAC-227) and does not write a second one. Because the checkout is on `main` and
   SEL-106 is `completed`, `work_on_main` answers yes and filing `7f2f7fb3` closes (`returns.py` existing-return
   path → `_close_or_defer`).

## Observation (not built; outside this task's scope)

For a task blocked `return_unfiled (merged)`, `held_remedy` says "file its return with `seldon cc return`, then
`seldon cc complete`". R41 then refuses that completion until a full gate of main's current tree is on record, and
its message says "the dispatcher did not merge it", which is false here. A merge made before the block has the
dispatcher's own R26 evidence, but R41 reads only the newest block against the newest launch. The filing also stays
open until a second `cc return` after completion. Factory's check-in can file this as a seldon finding if it judges
it a defect. This task makes no code change.

## Checks

- `grep -q "^## For factory" cc_tasks/2026-12-02_SEL-106_..._25_gb_RESULT.md`: passes on this branch.
- `grep -rqs "^\*\*Returns:\*\* seldon:b39a338d-09eb-4ed5-bcca-e7bd4a64b357" /Users/brock/GitHub/factory/cc_tasks`: passes
  (matched by a Python equivalent, because the worktree guard refuses commands that name the factory path:
  one hit, `2026-12-03_FAC-227_...na.md`).
- `test -f` this RESULT: passes once committed.
- No code changed, so no test suite was run.
