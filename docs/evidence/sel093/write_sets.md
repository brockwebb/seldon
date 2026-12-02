# SEL-093 Part A: the write sets dispatched tasks actually had, measured

Written by `scripts/sel093_write_sets.py` (settings `scripts/sel093_write_sets.toml`), zero tokens, from each repository's `seldon_events.jsonl`, its dispatch branch's reflog and read-only `git diff --name-only`. Window 2026-11-18T04:00Z to 2026-12-02T04:00Z (14 days; rerun with `[window] end = "2026-12-02T04:00:00+00:00"` to reproduce). Command: `python scripts/sel093_write_sets.py`. The full rows are in `write_sets.json` beside this file.

**How a write set is read.** A merged finish: the paths changed by `old..new` of the fast-forward its merge round made (the reflog line `merge <branch>: Fast-forward` whose `new` is the finish's `merge.commit`), which is exactly the branch's own commits. A merge-blocked finish: the kept branch's diff from its fork with the launch base, while the branch exists; else only the files the block named. `merge=union` files (each repository's `.gitattributes`) are counted apart: git merges them by union and AD-034-R7 checks them, so they never conflict. A path is a task's **own** when no other task in the window wrote it, else **shared**.

## 1. What was measured

| repository | finishes | merged | merge_blocked | tasks | read from reflog | from kept branch | lower bound only | paths written (non-union) | own | shared | union-file writes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| seldon | 70 | 58 | 12 | 61 | 58 | 12 | 0 | 750 | 613 | 137 | 88 |
| factory | 331 | 318 | 13 | 327 | 318 | 13 | 0 | 3575 | 2543 | 1032 | 150 |
| squiddy | 38 | 38 | 0 | 38 | 38 | 0 | 0 | 494 | 420 | 74 | 56 |
| hazbrief-mcp | 69 | 61 | 8 | 63 | 61 | 8 | 0 | 1350 | 1107 | 243 | 40 |
| critical-thinking-ai | 82 | 76 | 6 | 80 | 76 | 6 | 0 | 5593 | 4825 | 768 | 29 |
| all | 590 | 551 | 39 | 569 | 551 | 39 | 0 | 11762 | 9508 | 2254 | 363 |

Declared: 496 of 590 finishes launched `Exclusive: yes` (or with no header, which means yes). Of the 94 that declared `Exclusive: no`, 55 (59%) wrote outside their `Touches` (`undeclared_writes` non-empty).

## 2. Shared paths, ranked by how many tasks wrote them

Directories at depth 2: a task counts once per directory if it wrote any shared path under it.

| repository | directory | tasks writing a shared path under it | of them merged | shared paths under it |
|---|---|---|---|---|
| factory | `scripts` | 113 | 106 | 89 |
| factory | `tests` | 96 | 90 | 64 |
| factory | `docs/se` | 46 | 44 | 3 |
| factory | `./decisions.md` | 43 | 41 | 1 |
| critical-thinking-ai | `graphs/critical-thinking-evidence` | 43 | 40 | 372 |
| seldon | `seldon/core` | 41 | 38 | 26 |
| seldon | `seldon/commands` | 41 | 38 | 17 |
| critical-thinking-ai | `docs/evidence` | 40 | 36 | 119 |
| squiddy | `kit/ledger` | 38 | 38 | 1 |
| seldon | `tests` | 37 | 34 | 33 |
| hazbrief-mcp | `tests` | 37 | 35 | 42 |
| factory | `graphs/factory-kg` | 36 | 34 | 680 |
| hazbrief-mcp | `docs/evidence` | 34 | 32 | 99 |
| squiddy | `squiddy` | 32 | 32 | 35 |
| critical-thinking-ai | `tests` | 32 | 30 | 21 |
| hazbrief-mcp | `docs/submission` | 31 | 29 | 10 |
| factory | `docs/evidence` | 31 | 28 | 40 |
| hazbrief-mcp | `scripts` | 27 | 25 | 17 |
| factory | `./CLAUDE.md` | 27 | 26 | 1 |
| factory | `./.gitignore` | 26 | 22 | 1 |
| factory | `docs/reviews` | 24 | 23 | 19 |
| factory | `docs` | 24 | 23 | 9 |
| squiddy | `docs` | 23 | 23 | 2 |
| factory | `./README.md` | 23 | 22 | 1 |
| critical-thinking-ai | `docs/reports` | 23 | 22 | 2 |
| critical-thinking-ai | `docs` | 23 | 21 | 1 |
| squiddy | `tests` | 22 | 22 | 16 |
| seldon | `./seldon.yaml` | 22 | 19 | 1 |
| factory | `corpus` | 21 | 20 | 2 |
| hazbrief-mcp | `docs` | 20 | 18 | 3 |

Single files:

| repository | path | tasks that wrote it |
|---|---|---|
| factory | `docs/se/strs.md` | 46 |
| factory | `decisions.md` | 43 |
| squiddy | `kit/ledger/passes.jsonl` | 38 |
| factory | `scripts/coordinator_tick.py` | 36 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/corpus/manifest.yaml` | 31 |
| hazbrief-mcp | `docs/submission/PACKAGE.md` | 27 |
| factory | `CLAUDE.md` | 27 |
| seldon | `seldon/commands/dispatch_worktree.py` | 26 |
| factory | `graphs/factory-kg/corpus/manifest.yaml` | 26 |
| factory | `.gitignore` | 26 |
| seldon | `seldon/core/dispatch.py` | 24 |
| seldon | `seldon/commands/dispatch.py` | 24 |
| factory | `scripts/coordinator_tick.yaml` | 24 |
| factory | `scripts/factory_pages.py` | 23 |
| factory | `README.md` | 23 |
| critical-thinking-ai | `docs/data_dictionary.md` | 23 |
| seldon | `seldon.yaml` | 22 |
| factory | `corpus/receipts.jsonl` | 21 |
| factory | `seldon.yaml` | 20 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/ledger/index.json` | 20 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/exports/EXPORT_VERSIONS.md` | 20 |
| squiddy | `docs/EXTRACTION_DESIGN_SPEC.md` | 19 |
| factory | `graphs/factory-kg/graph.yaml` | 19 |
| factory | `friction-log.md` | 18 |
| critical-thinking-ai | `docs/reports/chapter_1_evidence.html` | 18 |
| factory | `graphs/factory-kg/.squiddy_init.json` | 17 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/cost_ledger.jsonl` | 17 |
| critical-thinking-ai | `docs/evidence/ctai015/evidence.md` | 17 |
| critical-thinking-ai | `docs/evidence/ctai015/evidence.json` | 17 |
| squiddy | `squiddy/factory.py` | 16 |

## 3. Pairs pending together: what the declarations say and what the writes say

A pair is two attempts of different tasks in one repository whose pending windows (ready to finish; ready is the task's creation or its previous attempt's finish) overlapped, so a scheduler with a free slot could have run them together. **Declared conflict** is the planner's rule over the launch's recorded c10 (either side exclusive, or `Touches` that may overlap; AD-034-R2). **Measured overlap** is a non-union path both wrote. Pairs joined by a `precedes` edge are counted apart.

| repository | pairs | ordered by an edge | unordered | declared conflict | measured overlap | declared conflict, writes disjoint | declared free, writes overlap | ran together | ran together and overlapped |
|---|---|---|---|---|---|---|---|---|---|
| seldon | 161 | 41 | 120 | 113 (94%) | 42 (35%) | 71 | 0 | 0 | 0 |
| factory | 1569 | 115 | 1454 | 1409 (97%) | 160 (11%) | 1253 | 4 | 92 | 5 |
| squiddy | 53 | 21 | 32 | 32 (100%) | 32 (100%) | 0 | 0 | 0 | 0 |
| hazbrief-mcp | 89 | 28 | 61 | 55 (90%) | 21 (34%) | 36 | 2 | 0 | 0 |
| critical-thinking-ai | 267 | 46 | 221 | 212 (96%) | 60 (27%) | 154 | 2 | 0 | 0 |
| all | 2139 | 251 | 1888 | 1821 (96%) | 315 (17%) | 1514 | 8 | 92 | 5 |

So of 1888 unordered pairs pending together, the declarations serialized 1821 and the measured writes overlap in 315: 1514 pairs were held apart that wrote no common path, and 8 pairs the declarations let run together did write a common path.

What the overlapping pairs shared (pairs per directory, first 20 shared paths of each pair):

| repository | directory | overlapping pairs |
|---|---|---|
| factory | `scripts` | 97 |
| critical-thinking-ai | `graphs/critical-thinking-evidence` | 68 |
| factory | `docs/se` | 56 |
| critical-thinking-ai | `docs/evidence` | 53 |
| seldon | `seldon/commands` | 52 |
| hazbrief-mcp | `docs/briefs` | 39 |
| squiddy | `kit/ledger` | 32 |
| seldon | `seldon/core` | 31 |
| factory | `graphs/factory-kg` | 30 |
| factory | `tests` | 27 |
| hazbrief-mcp | `docs/submission` | 27 |
| factory | `./decisions.md` | 23 |
| factory | `docs/reviews` | 20 |
| critical-thinking-ai | `docs/reports` | 19 |
| factory | `./README.md` | 17 |
| critical-thinking-ai | `docs` | 17 |
| squiddy | `squiddy` | 14 |
| squiddy | `docs/reviews` | 14 |
| critical-thinking-ai | `docs/reviews` | 14 |
| hazbrief-mcp | `docs/evidence` | 13 |

## 4. What a proposal made before launch would have covered, and what it would have serialized

Each proposal is what a task could carry before it runs. **touches**: its declared `Touches` alone, ignoring `Exclusive` (factory DN-012's option D). **kind_dirs**: `Touches` plus the depth-2 directories that earlier finished tasks of the same kind (the label's letters: SEL, FAC, CTAI, OODA) wrote in the window. **kind_files**: `Touches` plus the files those tasks wrote. **mentioned**: `Touches` plus every path the task file and its addenda name (a directory covers what is under it; a bare file name matches it in any directory). **hot_mentioned** and **hot_kind** predict only the repository's hot files, those written by at least `hot_min_tasks` distinct earlier tasks in the window: the hot files the task file names, or the hot files earlier tasks of its kind wrote; everything else is left to the merge round. Paths carrying the task's own name (`docs/evidence/<id>/`, `scripts/<id>...`, `cc_tasks/<stem>...`) count as covered in both kind variants and never take part in a conflict: no other task proposes them. Coverage is the share of written non-union paths the proposal names; **shared** coverage is the share of paths another task in the window also wrote, which is the part that can conflict.

| repository | finishes | touches + own | touches | mentioned | kind_dirs | kind_files | hot_mentioned | hot_kind | shared paths written | touches: shared | mentioned: shared | kind_dirs: shared | kind_files: shared | hot_mentioned: shared | hot_kind: shared |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| seldon | 70 | 44% | 11% | 99% | 94% | 72% | 51% | 50% | 709 | 18% | 100% | 94% | 81% | 42% | 39% |
| factory | 331 | 60% | 35% | 98% | 97% | 85% | 43% | 43% | 2951 | 30% | 97% | 98% | 87% | 36% | 37% |
| squiddy | 38 | 35% | 6% | 100% | 92% | 59% | 51% | 49% | 323 | 1% | 100% | 96% | 70% | 55% | 50% |
| hazbrief-mcp | 69 | 94% | 91% | 100% | 99% | 97% | 58% | 58% | 1036 | 90% | 100% | 99% | 98% | 45% | 45% |
| critical-thinking-ai | 82 | 61% | 19% | 97% | 98% | 69% | 58% | 58% | 2107 | 5% | 90% | 96% | 73% | 57% | 56% |
| all | 590 | 62% | 32% | 98% | 97% | 77% | 52% | 52% | 7126 | 29% | 96% | 97% | 83% | 45% | 44% |

The same unordered pairs as section 3, each rule's verdict against the measured writes. **held apart** is the pairs the rule would serialize; **wrote nothing in common** is how many of those wrote no common path; **missed** is pairs that wrote a common path and the rule would have run together.

| repository | pairs | measured overlap | planner as declared: held apart / wrote nothing in common / missed | touches | mentioned | kind_dirs | kind_files | hot_mentioned | hot_kind |
|---|---|---|---|---|---|---|---|---|---|
| seldon | 120 | 42 | 113 / 71 / 0 | 14 / 8 / 36 | 120 / 78 / 0 | 119 / 77 / 0 | 118 / 76 / 0 | 112 / 72 / 2 | 114 / 74 / 2 |
| factory | 1454 | 160 | 1409 / 1253 / 4 | 38 / 13 / 135 | 1442 / 1282 / 0 | 1432 / 1275 / 3 | 1431 / 1275 / 4 | 1414 / 1257 / 3 | 1428 / 1273 / 5 |
| squiddy | 32 | 32 | 32 / 0 / 0 | 1 / 0 / 31 | 32 / 0 / 0 | 31 / 0 / 1 | 31 / 0 / 1 | 32 / 0 / 0 | 31 / 0 / 1 |
| hazbrief-mcp | 61 | 21 | 55 / 36 / 2 | 25 / 14 / 10 | 61 / 40 / 0 | 61 / 40 / 0 | 56 / 35 / 0 | 40 / 24 / 5 | 40 / 24 / 5 |
| critical-thinking-ai | 221 | 60 | 212 / 154 / 2 | 8 / 0 / 52 | 221 / 161 / 0 | 208 / 151 / 3 | 208 / 151 / 3 | 206 / 151 / 5 | 206 / 150 / 4 |
| all | 1888 | 315 | 1821 / 1514 / 8 | 86 / 35 / 264 | 1876 / 1561 / 0 | 1851 / 1543 / 7 | 1844 / 1537 / 8 | 1804 / 1504 / 15 | 1819 / 1521 / 17 |

- `hot_mentioned` missed 15 overlapping pairs; in 0 of them every common path was written by fewer than 3 tasks in the whole window. Most frequent common paths among the misses: `graphs/critical-thinking-evidence/exports/EXPORT_VERSIONS.md` 4, `graphs/critical-thinking-evidence/ledger/index.json` 4, `docs/briefs/csx-point-of-rocks-crossing/tevv.html` 3, `docs/briefs/csx-point-of-rocks-day/tevv.html` 3, `docs/briefs/csx-point-of-rocks-night/tevv.html` 3.
- `hot_kind` missed 17 overlapping pairs; in 0 of them every common path was written by fewer than 3 tasks in the whole window. Most frequent common paths among the misses: `scripts/coordinator_tick.py` 3, `docs/briefs/csx-point-of-rocks-crossing/tevv.html` 3, `docs/briefs/csx-point-of-rocks-day/tevv.html` 3, `docs/briefs/csx-point-of-rocks-night/tevv.html` 3, `docs/briefs/i495-wilson-bridge-address/tevv.html` 3.

### Which overlaps would have been textual conflicts

For each overlapping pair and each common path: would the two changes have merged had the tasks run side by side? Read from the blobs at each attempt's fork and tip (`git ls-tree`, `git diff -U0`): two changes from one before-image, or one task's after-image being the other's before-image, conflict when their changed line ranges overlap or abut (git's three-way rule, read conservatively), and merge otherwise. **unknown**: a third writer changed the file between them, so no common line numbering exists.

| repository | overlapping pairs | conflict | clean | unknown | common paths: conflict / clean / unknown |
|---|---|---|---|---|---|
| seldon | 42 | 4 | 24 | 14 | 14 / 65 / 29 |
| factory | 160 | 68 | 40 | 52 | 117 / 110 / 111 |
| squiddy | 32 | 17 | 0 | 15 | 30 / 14 / 27 |
| hazbrief-mcp | 21 | 11 | 4 | 6 | 52 / 18 / 34 |
| critical-thinking-ai | 60 | 23 | 10 | 27 | 78 / 67 / 74 |
| all | 315 | 123 | 78 | 114 | 291 / 274 / 275 |

The paths that conflicted, by pairs (the measured candidates for each repository's named shared resources):

| repository | path | pairs in conflict on it | pairs that wrote it and merged clean on it | tasks that wrote it |
|---|---|---|---|---|
| factory | `docs/se/strs.md` | 17 | 35 | 46 |
| squiddy | `kit/ledger/passes.jsonl` | 16 | 16 | 38 |
| factory | `graphs/factory-kg/corpus/manifest.yaml` | 8 | 9 | 26 |
| factory | `decisions.md` | 6 | 17 | 43 |
| factory | `corpus/receipts.jsonl` | 6 | 2 | 21 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/exports/EXPORT_VERSIONS.md` | 6 | 9 | 20 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/ledger/index.json` | 6 | 9 | 20 |
| critical-thinking-ai | `docs/data_dictionary.md` | 6 | 11 | 23 |
| squiddy | `docs/EXTRACTION_DESIGN_SPEC.md` | 5 | 5 | 19 |
| critical-thinking-ai | `docs/evidence/ctai015/evidence.md` | 5 | 7 | 17 |
| seldon | `seldon/core/gate_plan.py` | 4 | 0 | 8 |
| seldon | `tests/fixtures/dispatch_serial_transcript.txt` | 4 | 1 | 8 |
| seldon | `tests/test_dispatch_serial_transcript.py` | 4 | 1 | 6 |
| critical-thinking-ai | `docs/reports/graph_quality.html` | 4 | 1 | 12 |
| critical-thinking-ai | `docs/evidence/ctai038/verdicts.md` | 4 | 5 | 8 |
| factory | `spec/factory_spec.yaml` | 3 | 2 | 12 |
| factory | `.gitignore` | 3 | 6 | 26 |
| factory | `scripts/coordinator_tick.py` | 3 | 17 | 36 |
| hazbrief-mcp | `docs/submission/deck.html` | 3 | 1 | 16 |
| hazbrief-mcp | `docs/submission/PACKAGE.md` | 3 | 8 | 27 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/cost_ledger.jsonl` | 3 | 4 | 17 |
| critical-thinking-ai | `docs/evidence/ctai015/candidates.json` | 3 | 4 | 11 |
| critical-thinking-ai | `docs/evidence/ctai015/candidates_sheet.md` | 3 | 4 | 11 |
| critical-thinking-ai | `docs/evidence/ctai015/evidence.json` | 3 | 9 | 17 |
| critical-thinking-ai | `docs/evidence/ctai015/targeted_read.txt` | 3 | 1 | 9 |
| critical-thinking-ai | `docs/reports/chapter_1_evidence.html` | 3 | 11 | 18 |
| seldon | `seldon/commands/dispatch_worktree.py` | 2 | 16 | 26 |
| factory | `graphs/factory-kg/graph.yaml` | 2 | 1 | 19 |
| factory | `friction-log.md` | 2 | 0 | 18 |
| factory | `docs/se/syrs.md` | 2 | 2 | 11 |

Each `.jsonl` file a pair conflicted on, and whether main's history in the window only appended to it (`git log --numstat` on the dispatch branch: lines added and deleted). `merge=union` is sound only for a file whose writers append; the rule table below counts only the append-only ones as merging by union.

| repository | path | conflicting pairs | commits | lines added | lines deleted |
|---|---|---|---|---|---|
| squiddy | `kit/ledger/passes.jsonl` | 16 | 64 | 70 | 0 |
| factory | `corpus/receipts.jsonl` | 6 | 20 | 368 | 0 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/cost_ledger.jsonl` | 3 | 16 | 169 | 0 |
| factory | `docs/reviews/2026-11-28_REVIEW-001_review_9191_changed_lines_of_factory_code_merged_since_2f3e45bf/issues.jsonl` | 2 | 4 | 147 | 0 |
| critical-thinking-ai | `docs/reviews/2026-11-29_REVIEW-001_review_2717_changed_lines_of_critical-thinking-ai_code_merged_since_ac7e8349/issues.jsonl` | 1 | 3 | 56 | 0 |
| critical-thinking-ai | `docs/reviews/2026-11-29_REVIEW-002_review_5995_changed_lines_of_critical-thinking-ai_code_merged_since_d1dc31ca/issues.jsonl` | 1 | 4 | 54 | 0 |
| critical-thinking-ai | `docs/reviews/2026-11-30_REVIEW-003_review_4441_changed_lines_of_critical-thinking-ai_code_merged_since_29c147cc/issues.jsonl` | 1 | 3 | 51 | 0 |
| critical-thinking-ai | `docs/reviews/2026-11-30_REVIEW-004_review_4291_changed_lines_of_critical-thinking-ai_code_merged_since_6a73ea58/issues.jsonl` | 1 | 3 | 81 | 0 |
| critical-thinking-ai | `docs/reviews/2026-12-01_REVIEW-005_review_5487_changed_lines_of_critical-thinking-ai_code_merged_since_f7c58e5f/issues.jsonl` | 1 | 3 | 79 | 0 |
| critical-thinking-ai | `docs/reviews/2026-12-01_REVIEW-006_review_11463_changed_lines_of_critical-thinking-ai_code_merged_since_f942d7d4/issues.jsonl` | 1 | 4 | 129 | 0 |
| critical-thinking-ai | `graphs/critical-thinking-evidence/catalog_basis.jsonl` | 1 | 8 | 1493 | 0 |
| factory | `docs/reviews/2026-11-28_REVIEW-002_review_987_changed_lines_of_factory_code_merged_since_70c330fc/issues.jsonl` | 1 | 4 | 38 | 0 |
| factory | `docs/reviews/2026-11-29_REVIEW-003_review_7052_changed_lines_of_factory_code_merged_since_bbe44909/issues.jsonl` | 1 | 3 | 80 | 0 |
| factory | `docs/reviews/2026-11-30_REVIEW-005_review_5869_changed_lines_of_factory_code_merged_since_962db5a8/issues.jsonl` | 1 | 3 | 74 | 0 |
| factory | `docs/reviews/2026-11-30_REVIEW-006_review_1658_changed_lines_of_factory_code_merged_since_c9bc2f33/issues.jsonl` | 1 | 3 | 25 | 0 |
| factory | `docs/reviews/2026-12-01_REVIEW-007_review_4297_changed_lines_of_factory_code_merged_since_42ff5c01/issues.jsonl` | 1 | 3 | 88 | 0 |
| factory | `graphs/factory-kg/catalog_basis.jsonl` | 1 | 14 | 12241 | 4 |
| factory | `graphs/factory-kg/ledger/open.jsonl` | 1 | 12 | 6494 | 6495 |
| squiddy | `docs/reviews/2026-11-28_REVIEW-001_review_4798_changed_lines_of_squiddy_code_merged_since_90b3761d/issues.jsonl` | 1 | 3 | 45 | 0 |
| squiddy | `docs/reviews/2026-11-29_REVIEW-002_review_468_changed_lines_of_squiddy_code_merged_since_0d4e4587/issues.jsonl` | 1 | 3 | 28 | 0 |
| squiddy | `docs/reviews/2026-11-29_REVIEW-003_review_1949_changed_lines_of_squiddy_code_merged_since_3fd5dedd/issues.jsonl` | 1 | 3 | 25 | 0 |
| squiddy | `docs/reviews/2026-11-30_REVIEW-004_review_530_changed_lines_of_squiddy_code_merged_since_c38903df/issues.jsonl` | 1 | 3 | 26 | 0 |
| squiddy | `docs/reviews/2026-11-30_REVIEW-005_review_548_changed_lines_of_squiddy_code_merged_since_b599825e/issues.jsonl` | 1 | 3 | 31 | 0 |

Of the 123 conflicting pairs, 17 conflict only on `.jsonl` files that are not `merge=union` in their repository (23 files; most pairs: squiddy `kit/ledger/passes.jsonl` 16, factory `corpus/receipts.jsonl` 6, critical-thinking-ai `graphs/critical-thinking-evidence/cost_ledger.jsonl` 3, factory `docs/reviews/2026-11-28_REVIEW-001_review_9191_changed_lines_of_factory_code_merged_since_2f3e45bf/issues.jsonl` 2, factory `graphs/factory-kg/catalog_basis.jsonl` 1): two appends at one end of a file conflict in git's line merge and merge by union. Over all 1888 unordered co-pending pairs, the conflicting share is 7% known, at most 13% with every unknown counted as a conflict.

### Each launch rule, judged by the conflicts it would let run together

Once every append-only `.jsonl` ledger (the table above, no line deleted) merges by union, 123 known textual conflicts among the unordered pairs become 106. Each rule below is judged on that basis: how many pairs it holds apart, how many of those wrote nothing in common, and how many pairs it lets run together that would conflict (known) or might (unknown). A conflict let through costs a `rebase_conflict` block and a redrive (factory DN-012 section 5: a repeat attempt costs 50k to 80k tokens); a pair held apart costs waiting. **named resources**: the non-ledger files at least 2 conflicting pairs conflicted on, held only between two tasks predicted to write the same one (by kind history or by the task file's text).

**Whole window (resources named in-sample).**

| rule | pairs | held apart | held, wrote nothing in common | run together, conflict | run together, unknown |
|---|---|---|---|---|---|
| planner as declared (Exclusive, Touches) | 1888 | 1821 (96%) | 1514 | 2 | 2 |
| touches only | 1888 | 86 (5%) | 35 | 83 | 87 |
| kind_files | 1888 | 1844 (98%) | 1537 | 1 | 2 |
| hot_kind | 1888 | 1819 (96%) | 1521 | 6 | 3 |
| none (every pair runs; the merge round decides) | 1888 | 0 (0%) | 0 | 106 | 105 |
| named resources (in-sample), predicted by kind or text | 1888 | 1888 (100%) | 1573 | 0 | 0 |

**Holdout: resources named from pairs that finished before 2026-11-25T04:00Z (44 pairs), judged on pairs both launched after it.**

| rule | pairs | held apart | held, wrote nothing in common | run together, conflict | run together, unknown |
|---|---|---|---|---|---|
| planner as declared (Exclusive, Touches) | 1831 | 1765 (96%) | 1487 | 2 | 2 |
| touches only | 1831 | 63 (3%) | 22 | 78 | 79 |
| kind_files | 1831 | 1787 (98%) | 1510 | 1 | 2 |
| hot_kind | 1831 | 1784 (97%) | 1508 | 1 | 2 |
| none (every pair runs; the merge round decides) | 1831 | 0 (0%) | 0 | 93 | 97 |
| named resources (from the first half), predicted by kind or text | 1831 | 127 (7%) | 93 | 91 | 85 |

Resources named from the first half: hazbrief-mcp: `docs/briefs/csx-point-of-rocks-crossing/tevv.html`, `docs/briefs/csx-point-of-rocks-day/tevv.html`, `docs/briefs/csx-point-of-rocks-night/tevv.html`, `docs/briefs/i495-wilson-bridge-address/tevv.html`, `docs/briefs/i495-wilson-bridge-cross-streets/tevv.html`, `docs/briefs/i495-wilson-bridge-day/tevv.html`, `docs/briefs/i495-wilson-bridge-night/tevv.html`, `docs/briefs/i81-md-pa-line-day/tevv.html`, `docs/briefs/i81-md-pa-line-milepost/tevv.html`, `docs/briefs/i81-md-pa-line-night/tevv.html`, `docs/briefs/i83-md-pa-line-day/tevv.html`, `docs/briefs/i83-md-pa-line-night/tevv.html`, `docs/briefs/un1005-i81/tevv.html`, `docs/evidence/hb178/material_keyed_audit.tsv`, `docs/submission/EVALUATION.md`, `docs/submission/PACKAGE.md`, `docs/submission/deck.html`, `docs/submission/deck.yaml`; seldon: `seldon/commands/dispatch_worktree.py`, `seldon/core/gate_plan.py`, `tests/fixtures/dispatch_serial_transcript.txt`, `tests/test_dispatch_serial_transcript.py`.

Resources named from the whole window: critical-thinking-ai: `docs/data_dictionary.md`, `docs/evidence/ctai015/candidates.json`, `docs/evidence/ctai015/candidates_sheet.md`, `docs/evidence/ctai015/evidence.json`, `docs/evidence/ctai015/evidence.md`, `docs/evidence/ctai015/targeted_read.txt`, `docs/evidence/ctai038/verdicts.md`, `docs/reports/chapter_1_evidence.html`, `docs/reports/graph_quality.html`, `graphs/critical-thinking-evidence/corpus/manifest.yaml`, `graphs/critical-thinking-evidence/exports/EXPORT_VERSIONS.md`, `graphs/critical-thinking-evidence/factory/control.yaml`, `graphs/critical-thinking-evidence/ledger/index.json`; factory: `.gitignore`, `README.md`, `decisions.md`, `docs/se/strs.md`, `docs/se/syrs.md`, `friction-log.md`, `graphs/factory-kg/.env.example`, `graphs/factory-kg/.squiddy_init.json`, `graphs/factory-kg/config.yaml`, `graphs/factory-kg/corpus/manifest.yaml`, `graphs/factory-kg/graph.yaml`, `scripts/coordinator_tick.py`, `scripts/coordinator_tick.yaml`, `scripts/fac88_open_copies.py`, `scripts/hive.py`, `seldon.yaml`, `spec/factory_spec.yaml`, `tests/test_fac46_pages_and_jobs.py`; hazbrief-mcp: `docs/briefs/csx-point-of-rocks-crossing/tevv.html`, `docs/briefs/csx-point-of-rocks-day/tevv.html`, `docs/briefs/csx-point-of-rocks-night/tevv.html`, `docs/briefs/i495-wilson-bridge-address/tevv.html`, `docs/briefs/i495-wilson-bridge-cross-streets/tevv.html`, `docs/briefs/i495-wilson-bridge-day/tevv.html`, `docs/briefs/i495-wilson-bridge-night/tevv.html`, `docs/briefs/i81-md-pa-line-day/tevv.html`, `docs/briefs/i81-md-pa-line-milepost/tevv.html`, `docs/briefs/i81-md-pa-line-night/tevv.html`, `docs/briefs/i83-md-pa-line-day/tevv.html`, `docs/briefs/i83-md-pa-line-night/tevv.html`, `docs/briefs/un1005-i81/tevv.html`, `docs/evidence/hb178/material_keyed_audit.tsv`, `docs/submission/EVALUATION.md`, `docs/submission/PACKAGE.md`, `docs/submission/deck.html`, `docs/submission/deck.yaml`; seldon: `seldon/commands/dispatch_worktree.py`, `seldon/core/gate_plan.py`, `tests/fixtures/dispatch_serial_transcript.txt`, `tests/test_dispatch_serial_transcript.py`; squiddy: `docs/EXTRACTION_DESIGN_SPEC.md`.

## 5. Merge blocks, and who wrote the files they named

For each merge-blocked finish: its reason, the files the block named, and who changed those files on main between the branch's fork and the block (read from main's reflog, each move diffed): another task's merge (named by its label) or another writer class (section 6). The last column names tasks merged while it ran whose writes overlap the branch's.

Reasons: `regate_red` 18, `rebase_conflict` 5, `ungated` 5, `lane_wrote_outside` 4, `spec_modified` 3, `union_invalid` 2, `uncommitted_changes` 2.

| repository | task | reason | files named | who changed a named file on main after the fork | tasks merged meanwhile with overlapping writes |
|---|---|---|---|---|---|
| critical-thinking-ai | CTAI-006R | `uncommitted_changes` | 1 | - | - |
| critical-thinking-ai | CTAI-008 | `ungated` | 0 | - | - |
| critical-thinking-ai | CTAI-012 | `ungated` | 0 | - | - |
| critical-thinking-ai | CTAI-023 | `ungated` | 0 | - | - |
| critical-thinking-ai | CTAI-026 | `spec_modified` | 1 | - | - |
| critical-thinking-ai | CTAI-032 | `regate_red` | 0 | - | - |
| factory | FAC-06 | `ungated` | 0 | - | - |
| factory | FAC-08 | `ungated` | 0 | - | - |
| factory | FAC-11R | `union_invalid` | 1 | - | - |
| factory | FAC-140 | `rebase_conflict` | 30 | - | - |
| factory | FAC-55 | `spec_modified` | 1 | OODA-025 (task_merge): `cc_tasks/2026-11-27_FAC-55_the_17_planned_needs_whose_task_has_closed_get_a_disposition_that_is_true_today.md` | OODA-024, OODA-025 |
| factory | FAC-60 | `rebase_conflict` | 1 | commit: desktop: bank: 2026-11-28.yaml (desktop): `bank/grants/2026-11-28.yaml` | - |
| factory | FAC-73 | `regate_red` | 0 | - | - |
| factory | FAC-76 | `rebase_conflict` | 1 | commit: desktop: file: friction-log.md (desktop): `friction-log.md` | - |
| factory | FAC-89 | `rebase_conflict` | 1 | - | - |
| factory | OODA-030 | `lane_wrote_outside` | 1 | - | - |
| factory | OODA-039 | `lane_wrote_outside` | 1 | - | REVIEW-001 |
| factory | OODA-049 | `lane_wrote_outside` | 1 | - | - |
| factory | OODA-051 | `lane_wrote_outside` | 2 | - | - |
| hazbrief-mcp | HB-203 | `uncommitted_changes` | 1 | - | - |
| hazbrief-mcp | HB-217 | `regate_red` | 0 | - | - |
| hazbrief-mcp | HB-221 | `regate_red` | 0 | - | - |
| hazbrief-mcp | HB-223 | `regate_red` | 0 | - | - |
| hazbrief-mcp | HB-232 | `spec_modified` | 1 | - | - |
| hazbrief-mcp | HB-246 | `regate_red` | 0 | - | - |
| hazbrief-mcp | HB-246 | `regate_red` | 0 | - | - |
| hazbrief-mcp | HB-247 | `regate_red` | 0 | - | - |
| seldon | REVIEW-003 | `regate_red` | 0 | - | - |
| seldon | SEL-041 | `regate_red` | 0 | - | - |
| seldon | SEL-043 | `regate_red` | 0 | - | - |
| seldon | SEL-045 | `regate_red` | 0 | - | - |
| seldon | SEL-045R | `union_invalid` | 1 | commit: record: dispatch_worktree_named, part_complete, stop_gate 8315 (dispatcher_journal): `seldon_events.jsonl` | - |
| seldon | SEL-045R | `rebase_conflict` | 1 | - | - |
| seldon | SEL-051 | `regate_red` | 0 | - | - |
| seldon | SEL-051 | `regate_red` | 0 | - | - |
| seldon | SEL-074 | `regate_red` | 0 | - | - |
| seldon | SEL-074 | `regate_red` | 0 | - | - |
| seldon | SEL-076 | `regate_red` | 0 | - | - |
| seldon | SEL-076 | `regate_red` | 0 | - | - |

Of 39 blocks, 5 name paths main changed under the branch (rebase conflicts, re-gate reds on overlap). Blocks whose named files main's reflog shows changed after the fork, by writer class: desktop 2; blocks with no such change on the reflog (the conflict was with the branch's own history or with an untracked file): 3. The other 34 are not conflicts between write sets (gate reds with no path, `ungated`, a modified spec, a lane writing outside its declaration, an invalid union file, uncommitted changes).

**The other side: overlaps that merged.** A merged finish whose launch base is not the commit it fast-forwarded from was rebased over main's moves; where main changed a path the branch also wrote, the rebase met a real file overlap and resolved it with no conflict (it merged).

| repository | merged finishes rebased over a moved main | of them over a change to their own paths | paths | changed by (writer class: paths) |
|---|---|---|---|---|
| seldon | 58 | 0 | 0 | - |
| factory | 318 | 2 | 2 | desktop: 1, task_merge: 1 |
| squiddy | 38 | 0 | 0 | - |
| hazbrief-mcp | 61 | 0 | 0 | - |
| critical-thinking-ai | 76 | 0 | 0 | - |
| all | 551 | 2 | 2 | desktop: 1, task_merge: 1 |

So in the window 2 merges rebased cleanly over another writer's change to a file they also wrote, against 5 rebase conflicts. With dispatch serial in four repositories and factory's second slot mostly held by exclusive tasks, the record holds too few real concurrent overlaps to estimate how often a common file becomes a textual conflict; it says only that, as dispatched, conflicts were rare and mostly not between tasks.

## 6. Who else writes main

Every move of the dispatch branch in the window, by writer class read from the reflog message (`[writers]` in the settings): a task's merge round (`task_merge`), the dispatcher's journal and register commits, Desktop commits, task-file registrations, and anything else. Paths are non-union.

| repository | desktop: moves / paths | dispatcher_journal: moves / paths | other: moves / paths | task_file: moves / paths | task_merge: moves / paths |
|---|---|---|---|---|---|
| seldon | 27 / 4 | 526 / 358 | 1 / 1 | 20 / 17 | 58 / 743 |
| factory | 119 / 59 | 1631 / 519 | 3 / 39 | 22 / 21 | 318 / 3559 |
| squiddy | 7 / 2 | 300 / 302 | - | 4 / 4 | 38 / 494 |
| hazbrief-mcp | 77 / 29 | 463 / 151 | 2 / 38 | 23 / 18 | 62 / 1338 |
| critical-thinking-ai | 9 / 4 | 419 / 94 | 6 / 9 | 13 / 13 | 76 / 5589 |

Paths a dispatched task wrote that a writer other than a task merge also changed in the window (the ones a task-only write-set graph would not see), most-written first:

| repository | path | tasks that wrote it | non-task moves that changed it (by class) |
|---|---|---|---|
| factory | `docs/decisions/REGISTER.md` | 1 | dispatcher_journal 38, desktop 1 |
| factory | `bank/grants/2026-12-05.yaml` | 1 | desktop 34 |
| factory | `decisions.md` | 43 | desktop 11 |
| factory | `friction-log.md` | 18 | desktop 9 |
| critical-thinking-ai | `docs/decisions/REGISTER.md` | 1 | dispatcher_journal 6 |
| factory | `docs/gaps.md` | 12 | desktop 3 |
| factory | `bank/grants/2026-11-28.yaml` | 4 | desktop 3 |
| factory | `docs/evaluations/README.md` | 8 | desktop 2 |
| critical-thinking-ai | `seldon.yaml` | 6 | other 1, dispatcher_journal 1 |
| hazbrief-mcp | `docs/submission/PACKAGE.md` | 27 | other 1 |
| hazbrief-mcp | `docs/submission/deck.pptx` | 16 | other 1 |
| hazbrief-mcp | `docs/submission/deck.html` | 16 | other 1 |
| hazbrief-mcp | `docs/submission/deck.yaml` | 15 | other 1 |
| hazbrief-mcp | `docs/FUTURE_WORK.md` | 15 | other 1 |
| hazbrief-mcp | `src/hazbrief/brief/orchestrator.yaml` | 14 | other 1 |
| hazbrief-mcp | `scripts/future_work.yaml` | 14 | other 1 |
| hazbrief-mcp | `docs/evidence/hb178/material_keyed_audit.tsv` | 13 | other 1 |
| hazbrief-mcp | `docs/submission/EVALUATION.md` | 12 | other 1 |
| hazbrief-mcp | `docs/submission/demo/outline.yaml` | 9 | other 1 |
| factory | `graphs/factory-kg/ledger/index.json` | 9 | other 1 |
| factory | `graphs/factory-kg/ledger/open.jsonl` | 7 | other 1 |
| hazbrief-mcp | `src/hazbrief/brief/tevv.py` | 6 | other 1 |
| hazbrief-mcp | `AGENTS.md` | 6 | other 1 |
| hazbrief-mcp | `src/hazbrief/brief/layers.py` | 5 | other 1 |
| hazbrief-mcp | `docs/submission/demo/PREFLIGHT.md` | 5 | other 1 |

## 7. `precedes` edges filed in the window, against their endpoints' measured writes

| repository | edges | reason is only the **After:** header | both endpoints measured | of those, endpoints wrote a common path |
|---|---|---|---|---|
| seldon | 38 | 31 | 35 | 15 |
| factory | 149 | 78 | 125 | 57 |
| squiddy | 28 | 24 | 21 | 21 |
| hazbrief-mcp | 50 | 33 | 33 | 15 |
| critical-thinking-ai | 58 | 49 | 49 | 33 |
| all | 323 | 215 | 263 | 141 |

An edge whose endpoints wrote a common path is at least a same-paths edge; one whose endpoints wrote nothing in common is a reads-its-output or an order-only edge, which the record cannot tell apart: reads are not recorded.

## 8. What the record does not hold

- 0 finishes have only a lower bound (none): a merged finish with no matching reflog line, or a blocked branch already removed.
- Reads are not recorded anywhere, so a reads-its-output dependency is invisible here; only writes are measured.
- The merge's own journal and record commits are main's, not the branch's, and are not in any write set.
- Attempts that ended before a merge round (hard stops, stop-gate refusals, interruptions) have no write set here; their kept branches are not read.
- A semantic conflict with no common path (factory DN-012 section 5, CTAI-033's retired Work) is outside any file graph.
