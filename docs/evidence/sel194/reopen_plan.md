# Reopen plan for factory and squiddy (SEL-194, 2026-12-08)

Every row and number here is backed in `inventory.md` beside this file. This plan lifts nothing and files nothing.
The coordinator acts on it. When to lift is still set by factory DN-025 decision 8: no other repository is reopened
until seldon's gate work is through.

## What a lift does today

- **factory**: 10 tasks become eligible and run one at a time, oldest first. FAC-306 (a backlog fix to a driver no
  extraction is using) would go first. Neither head fix exists as a task yet.
- **squiddy**: nothing runs. Its one runnable task, SQ-203, waits on the held review REVIEW-012. Its tree is dirty
  (`seldon_events.jsonl`), and that alone blocks every launch. Every live squiddy fix is still only a filing.
- Filings and no-file BACKLOG items never launch. Each needs an answering task first.

## A rule for squiddy while the book extracts

The book runs squiddy's code straight from squiddy's main checkout (an editable install). So any merge under
`squiddy/` changes the book's next admission in the middle of a batch. Every squiddy fix below changes behaviour by
design. So each one merges **only in a gap between extraction batches**. Changes only to tests, docs or tools can
merge at any time. Each squiddy merge also runs the kit pass (63 to 78 minutes).

## squiddy: order (one lane)

1. **dbc8e80b, assess retires an entry whose copy is under the archive.** This comes ahead of the parse failure
   because the record shows it costs more. `assess` reads an `archive:` path as a missing file, so it retires the
   entry and retracts its claims. 160 of the book's in-graph entries hold such a path. One was retired today. One
   function, `squiddy/assess.py` `_resolve`. Until it lands, the book must not admit an entry a second time.
2. **2f8d6ab1, admit's parse fails in docling under load.** It lost 5 to 8 minutes per failure, and one timed-out
   admission blocked the next entry. The fix needs three decisions: a timeout ends its own admission, image-only PDFs
   go to `full_page` OCR first, and the timeout scales with page count. Touches `squiddy/parse.py` and the
   admission's stage 03.
3. **4ebd73ac, admit asks hosts outside the task's network list.** The book's loop fails those units. One such
   failure caused the second admission in item 1. Touches `squiddy/acquire.py` and `squiddy/egress.py`.
4. Then: **31275b98** (a `held_in_library` decline cannot be reopened; three chapters wait on Bastani), after item 1
   because it also touches `assess.py`. **2ee5e466** with idea SQ-121 (a release finished by hand is cut again and
   refused). **a82ebb57** (short-title copies of other works pass the identity check). **b5c4a5f6** (no disposition
   for a retracted work), after a ruling on the vocabulary. **d60df014** and **2de71764** (parse-plan leftovers),
   after item 2.
5. After the extraction, never during it: **04bf662b** (hypotheses typed as findings; it moves every extraction
   unit key) and idea **SQ-126** (key extraction to the PDF reader's version).
6. **Beside each other:** items 1, 2 and 3 share no files, but squiddy has one lane and the batch gaps limit them
   anyway. Put two in one gap if a gap is long enough for two kit passes.
7. **Close first.** Nothing has to be withdrawn to stop a launch. To clear the list, close these as answered with
   `seldon task withdraw`: **534e60fc** (SQ-185), **2d76ab69** (SQ-186R2) and **9e9e9178** (SQ-177 and
   REVIEW-006-F1R2/F2R2). **1fd5bf30** and **5a9496cb** close when SQ-180's and SQ-183's returns are filed. Those
   two are done and wait on seldon filing e05db53f or the operator override that SQ-195's RESULT gives.
8. **Owed, with no task:** SQ-204 (a byte revision re-parses and re-extracts) was withdrawn mid-run at the
   12-06 stop. The book's `cand_cheng_sycophancy` correction waits on it. Re-file it after item 2, since it touches
   `parse.py`.

## factory: order (one lane)

1. **75816bbe, the stale union catalog put held works on the operator's list.** File a task for it: the Library
   builds or asks a current catalog before it answers `find` or writes a want list. Today
   `scripts/library.yaml` has `catalog.rebuild_when_stale: false`. The book's want-list recipe should also go through
   `library want`. This is the second time: squiddy filing 600dc5d0 reported the same Klein case on 12-05.
2. **FAC-308**, a block is not lost with a check-in that died. It cost 17.5 hours on CTAI-078.
3. **FAC-325**, verify-ooda stops refusing what its own template says to write. It shares `coordinator_tick.py`
   with item 2, so it runs after it.
4. **FAC-309 → FAC-315 → FAC-316**, three readings of who ended a wait. They are already chained, because all three
   change `age_watch.py`. FAC-316 is the one that stops a stop counting as waiting. Until it lands, the first tick
   after this lift will raise one false "queue not moving" for the roughly two stopped days. Answer that check-in
   with this line; no order can prevent it.
5. **9ef34f9f inside 5ff8069e step 1.** The router that missed 9 wanted works moves into the Library, with the four
   missed cases as its tests. File it after item 1, since both touch `scripts/library.py`.
6. **FAC-324** (read-only: the control display's table and charts). Then FAC-323, FAC-322 and FAC-306. One check-in
   judges the two quiet-window filings, 2ef9a49b and e4d50fbc, together.
7. **Beside each other**, if a second lane is opened by the AD-037-R9 record: items 1, 2, 4 and FAC-324 share no
   files.
8. **Before the lift:** hold **FAC-326** (it applies SEL-158, which seldon SEL-170 replaces under DN-024 decision 3).
   File item 1. Chain the order, or FAC-306 runs first.

## The first three

- **squiddy**: dbc8e80b (assess and archive paths), 2f8d6ab1 (parse failures), 4ebd73ac (admit's host scope).
- **factory**: 75816bbe (stale catalog), FAC-308 (lost blocks), FAC-325 (verify-ooda against its template).

## Lines for the coordinator (after the two new tasks are filed; `<75816bbe-fix>` is the new task's id)

```
# shell, in /Users/brock/GitHub/factory (1, then 2, then 3)
seldon task update b0a7c133 --state blocked --reason "SEL-194: applies SEL-158, which SEL-170 (held) replaces under DN-024 decision 3; apply both once SEL-170 lands"
seldon task chain <75816bbe-fix> 70cd83c3 31374e1f 3f13100a 6f3fb598 37064867 0e8045f6 8393c1a4 --reason "SEL-194 reopen plan: live fixes first"
seldon dispatch status

# shell, in /Users/brock/GitHub/squiddy (any order)
seldon task withdraw 534e60fc --reason "answered by SQ-185 (completed); return filed to critical-thinking-ai as CTAI-071"
seldon task withdraw 2d76ab69 --reason "answered by SQ-186R2 (completed); return CTAI-077"
seldon task withdraw 9e9e9178 --reason "answered by SQ-177 (R-352); REVIEW-006-F1R2 and F2R2 landed F1 and F2"
```
