# RESULT: SEL-092, where the event store lives is decided: it leaves the working tree and stays in git, on a ref of its own (AD-040)

**The decision.** Each repository's event store moves out of the working tree into git's common directory, as one
file shared by the primary and every worktree, appended under the existing store lock. Its history is kept in git on
the ref `refs/seldon/events`, written by plumbing (no working tree, no index, no commit hook) and pushed with main.
This is option (b), recorded as AD-040-R1 to R5 (`docs/design/AD-040_the_event_store_leaves_the_working_tree_and_stays_in_git_on_its_own_ref.md`).
**The two numbers that carried it.**
- **Sixteen fixes of this class in eleven weeks** (fourteen up to AD-034-R43, so the count is confirmed), and the
  class is still open: factory recorded five `dirty_tree` stuck entries on its store on 2026-12-01, the day after R43
  merged.
- **Nothing reads the store at a past commit of main.** So moving it off main's tree loses nothing any reader uses.
  Git's history, push and compare-and-swap stay, on the ref.
**What it costs.** About three tasks.
- SEL-096 (filed, `6d9b9d37`): the seal and a placement switch, default unchanged.
- Seldon's own cut-over.
- One cut-over per consumer, routed through factory (filed, `000205ed`).
- In return it removes the store's part of ten of the sixteen fixes: the union merge and its check, the kept-events
  reconcile and dedupe, the round's store commit and window, the reconcile's store class, and the hooked record
  commits.
**How to undo it.** Per repository: set `event_store.placement: working_tree` and commit the ref's blob back as
`seldon_events.jsonl` with its union line. That is one commit, and the ref stays as history. AD-040-R5 keeps that
path selectable until every repository has run seven days with no store finding.

**Task:** `cc_tasks/2026-12-01_SEL-092_where_the_event_store_lives_is_decided_from_sel079s_table_the_record_of_fourteen_fixes_and_held_prior_art_and_the_change_is_planned.md`
(`85065453`). **Branch:** `worktree-frolicking-bouncing-snowflake`, base `ad22fbaf` (main). It is not merged, pushed
or completed here; the dispatcher does that.
**Addenda read:** one, `..._ADDENDUM_01_where_the_verify_output_goes.md`. It is followed: the passing verify output is
`docs/evidence/sel091/verify.txt`.

Recall used: seldon:2026-11-30_SEL-079_a_second_parallel_dispatch_test_fails_the_merge_gate_under_load_and_the_files_other_timed_waits_are_read_RESULT, seldon:AD-038-R1

How each hit was used:
- **SEL-079's RESULT** gave Part A its timing rows and the tracked-against-untracked comparison. Its A5 note, that
  in the untracked runs "nothing is merged by union", is what showed git as the store's transport. That shaped
  option (b): keep git, lose the working tree.
- **AD-038-R1's** append-only proof against HEAD's blob is what AD-040-R2 moves to the ref's blob.
- AD-034-R19, R43 and AD-038-R1 were also read as the fixes counted in Part A.
- REVIEW-005 and REVIEW-006 were read for their lock findings (below).
- SEL-075's and SEL-078's RESULTs repeat what SEL-079's addendum already holds.

## Commits

- `0913666a` Part A: `docs/evidence/sel091/data.py`, `data_out.txt`, `data.md`.
- `9770233e` Part B: `fetch.yaml`, `fetch_units.jsonl`, `fetch_progress.txt`, `openalex_search.{py,txt}`,
  `receipts_searches.txt`, `prior_art.md`.
- `bf9b9e11` Part C: AD-040, its five pending register records, `verify.txt`.
- `f72ab04e` SEL-096, filed and registered by `seldon cc file`.
- The `record:` commits are the prior-art query log and verdict ledger lines, made by the searches and verifies
  themselves (AD-036-R11).
- The last commit holds this RESULT and the Issue trace's store lines.

## Part A: the data (`docs/evidence/sel091/data.md`)

A read-only script covered the nine repositories in factory's `portfolio.repositories`; arnold has no tracked store.
- **Commits on main since each store entered git.** `record:` commits are 45% at seldon (1,072 of 2,389), 52% at
  factory, 40% at hazbrief-mcp, 32% at squiddy, 50% at critical-thinking-ai, 35% at ai-readiness-kg, 29% at
  aacps-ai-policy and 0% at icsp_notebook. Journal-only commits are 40 to 60% wherever a dispatcher runs.
- **SEL-079's "298 of 661 since 2026-11-23"** is 448 of 899 at `ad22fbaf`.
- **Hooked commit time is not recorded in any store.** No payload key times a commit. The measured values are
  HOOK-001's 0.90 s median and SEL-079's 9.5 to 12.8 s, 1.4 to 1.7 s after its fix, and 0.3 to 0.4 s untracked.
- **Blocks, stuck entries and refusals naming the store or a sibling journal:**
  - six merges blocked in production: hazbrief-mcp `ff_refused` ×2 (HB-155, HB-189) and `uncommitted_changes` ×1,
    seldon `union_invalid`, squiddy `rebase_conflict`, and factory `union_invalid` on a fixture;
  - four seldon tasks blocked `regate_red` (7 records) by the store's race tests;
  - nineteen passes stuck on journal dirt.
  - Seldon's own store holds no production `ff_refused`, which matches the counter-evidence.
- **The fixes.** Sixteen, dated and each with its record (data.md section 3). The coordinator's fourteen is confirmed
  in size, but the span is corrected: the fourteen run from 2026-09-15 (not 09-16) to R43, and there are sixteen as of
  today.
- **Readers.**
  - Every reader opens the file on disk (data.md 2.1).
  - What depends on git (2.2): how a worktree's lines get to main (union merge), the append-only proof against
    HEAD's blob, the writers that commit their own lines, the merge round's window, and history and push.
  - Nothing needs the store at a past commit, and no receipt cites it.

`check: test -f docs/evidence/sel091/data.md`: passes.

## Part B: prior art (`docs/evidence/sel091/prior_art.md`)

- **External, held.** Fourteen of fifteen targets are held. They were fetched by seldon-biblio's own fetcher
  (SEL-037's `fetch.py`, with this task's Network line verbatim) into the archive root, and each was checked against
  its title or first page:
  - Fowler, "Event Sourcing";
  - Helland, "Immutability Changes Everything" (CIDR 2015, CC BY 3.0);
  - CORFU (NSDI 2012);
  - SQLite's WAL and locking pages;
  - git's gitattributes, git-merge-file, git-notes, git-worktree, gitrepository-layout, git-update-ref,
    git-commit-tree, githooks and git-clone.
  - The run took 21 requests and had 0 failures.
- **Not held:**
  - Kreps, "The Log": its LinkedIn URL answers 404. From recall, not held; not relied on.
  - Tango: its only open copy is on dl.acm.org, which is not asked.
  - CI run journals inside or outside the repository: four OpenAlex queries found no work that states it.
- **Not yet admitted** to a seldon-biblio release. Admission is a squiddy build plus an install in the primary,
  outside this task's Touches (Open, item 1).
- **Internal and library arms.** Seventeen queries, one at a time, with receipts in `receipts_searches.txt`.
  - The record commit came from ai-readiness-kg DN-006 ADDENDUM 03 and 04, which ruled how to commit the tracked
    store but never whether it should be tracked.
  - AD-034-R8 already rules "one file across worktrees", and AD-040-R1 applies it to the store.
  - Neither library graph held a source on these subjects.

`check: test -f docs/evidence/sel091/prior_art.md`: passes.

## Part C: the decision and the plan

- **Options (a) to (d)** are compared in AD-040 section 4: what each removes, breaks, costs and adds, how it fails,
  and what parallel dispatch changes. Notes and orphan branches were considered and rejected there.
- **Recorded:** AD-040-R1 to R5 as pending register records (`docs/decisions/register/pending/00001` to `00005`),
  numbered at merge.
- **`seldon prior-art verify`:** PASS (note sha256 `221a8ac324a8`, ledger event `c2c116dc`). The output is in
  `docs/evidence/sel091/verify.txt`.
  - The first commit of the note was refused by the commit gate (`ruling_label_unparsed`: a bold `AD-034-R8` in the
    Internal section).
  - The label was unbolded, the five records were re-made, and the verify was re-run.
- **Step 4, filed:**
  - **SEL-096** (`6d9b9d37`) is the first build. It is the smallest reversible step: the seal and the placement
    switch, default `working_tree`. Its test fails first on main: two parallel tasks merge with no store in any
    merge attempt and no `record:` commit.
  - **Factory filing `000205ed`** covers the consumers' cut-overs. It is routed to factory because factory keeps the
    portfolio's list, and no consumer has anything to do until SEL-096 is on main.
  - No filing went into each consumer directly. A consumer task now would name a command that does not exist yet.
- **REVIEW-005 F-12** (Issue `9b94ca28`) said "the root cause is an append-only log that is a git-tracked
  working-tree file". It was `wont_fix` pending exactly this decision. It is now traced: `REMEDIATED_BY` SEL-096,
  `CHANGES` `seldon:AD-034-R43`. `--changes AD-040` was refused because AD-040's records are pending until merge.
- **The other lock findings:**
  - REVIEW-005 F-03, F-04 and F-05 were answered by SEL-081 (AD-034-R44).
  - F-07 (the desktop_write registration appending after the store's commit in the same pass) is mooted for a
    repository once it cuts over.
  - REVIEW-006 holds no finding on the lock.
- No `for_operator` item was written.

`check: sh -c "grep -q PASS docs/evidence/sel091/verify.txt"`: passes. `check: sh -c "grep -q '^Recall used' cc_tasks/*where_the_event_store_lives_is_decided*_RESULT.md"`: passes (this file).

## Verification

- **`seldon verify` on this branch:**
  - Decision register: ✓, with 5 pending records.
  - Prior art: ✓, with every note outside the baseline passing.
  - Two ✗ findings do not touch this branch's files: File hashes (three unrelated notes) and Governed docs (21
    never-cataloged task files). SEL-029 recorded both on main.
- **Tests:** no code changed.
- **Gate:** `seldon gate run` at `3429773b` (scoped: documents, event_store, ledgers, task_records; 30 of 261 test
  files) passed: 697 tests in 224 s, `EXIT=0`, `gate_run` record `298e70c0`. The full suite was not run here; the
  dispatcher's gate runs it before the merge.

## Spend

- **Part boundaries:** A 209,994 tokens, B 295,822 and C 357,365 cumulative, against the 1.2M estimate (wall
  2,858 s at C). The final figure is the dispatcher's.
- **Model calls:** none outside this session.
- **Network:** 21 requests by the fetcher and 4 to OpenAlex, all on the allowlist.

## Open

1. **Admit the fourteen held sources to a seldon-biblio release.** That needs a squiddy build and an install in the
   primary (SEL-037's route). After that, AD-040's web receipts can gain library receipts that name them.
2. **SEL-096's seal measurement decides AD-040's cost test.** If a seal is slower than SEL-079's hooked commit, AD-040
   section 8 says the decision was wrong in cost.
3. **The query log and verdict ledger stay tracked** (AD-040 section 6). Their five stuck entries and HB-155 are the
   evidence to weigh them on if they keep costing after the store moves.
4. **Factory's ten `dirty_tree` stuck entries on its store were not diagnosed here.** The reconciler did not commit
   those lines before c7 read the tree; why is not known, and SEL-096 does not depend on it.
