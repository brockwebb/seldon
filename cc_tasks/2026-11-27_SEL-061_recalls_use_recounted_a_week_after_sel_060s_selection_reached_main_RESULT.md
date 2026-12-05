# RESULT: SEL-061, recall's use re-counted a week after SEL-060's selection reached main

**Date:** 2026-12-05. **Session:** Claude Code (headless), worktree `worktree-compiled-discovering-shore`, task
2098b773. **Addenda:** none (globbed `*SEL-061*ADDENDUM*`: no match). **Premises:** the date is 2026-12-05, and
seldon.yaml has `mode: touch`.
**Tokens** (`part_complete`, cumulative): A 182,545; B in its record. Estimate 0.3M. **Model calls:** none in the
code or the measurement. **Network:** none.
**Not merged, not completed:** the dispatcher's.

Recall used: seldon:AD-031-R7, seldon:AD-031-R5

R7 required a replay before the selection changed, and both stage placements were replayed. R5 is the ruling this
task amends. I read both in AD-031 ADDENDUM 01, not as register files. The SQ-014, SQ-017, SQ-141, SEL-045R and
SEL-055 RESULTs and R4 were not opened: they came in on shared words. I read R4's text in the same addendum, and the
audit carries it out as written.

## Part A: the same count, on hits sessions were handed under the new selection

`seldon qc recall-audit --out docs/evidence/sel061/part_a_tables.md` counts all 1,082 sessions since recall was turned
on in each repository. `docs/evidence/sel061/split_by_selection.py` separates them by the `why` lines on their
`recall_listed` records, reusing the audit's own pass. Write-up: `docs/evidence/sel061/part_a.md`.

**The touch selection's 713 sessions opened 761 of 5,143 handed hits (14.8%) and named 831 (16.2%) as used. SEL-060's
baseline was 14.5% and 16.6% (n 2,264). The share read did not rise.** The same week's lexical lists (357 sessions,
squiddy, ai-readiness-kg and most of hazbrief) give 12.8% and 14.1%. Their cited RESULT (43.7%) and uncited RESULT
(2.4%) match SEL-060's 43.8% and 2.2%, so the instrument is stable.

| stage (`arms`) | handed | opened | used |
|---|---|---|---|
| cited | 3,810 | 17.8% | 20.3% |
| files | 398 | 5.0% | 7.3% |
| dead_end | 152 | 1.3% | 1.3% |
| lexical (777 decisions, 6 Issues) | 783 | 7.9% | 3.6% |

| repository (touch sessions) | all | cited | files | dead_end | lexical |
|---|---|---|---|---|---|
| factory (486) | 12.9% | 14.2% | 4.8% | 1.5% | 9.5% |
| seldon (106) | 18.1% | 26.8% | 3.5% | 10.0% | 6.3% |
| critical-thinking-ai (98) | 26.1% | 39.3% | 6.8% | 0.0% | 4.5% |
| hazbrief-mcp (21) | 9.8% | 21.9% | 0 of 16 | 0 of 22 | 3.2% |
| aacps-ai-policy (2) | 2 of 3 | 1 of 1 | 1 of 2 | | |

**The cited stage did not hold SEL-060's 43.8%.** factory's OODA check-ins cite about eight records each, all under
the 0.30 citing share. That gives 1,789 cited hits, opened 11.1%. factory's FAC tasks opened 19.5% of their cited hits,
seldon's SEL tasks 28.2% and critical-thinking-ai's CTAI tasks 42.1%. SEL-060's figure came from lists where a citation
was rare. Factory supplies 73% of the touch hits, so it sets the totals.

## Part B: the decisions SEL-060 left to this count

Write-up: `docs/evidence/sel061/part_b.md`.

1. **The file-history stage is kept (`max_file_hits: 1`).** It was opened 20 times in 398 (5.0%, Wilson 95% 3.3 to
   7.6%), above SEL-060's bar of 2.2%. Its comment in seldon.yaml now carries this number.
2. **The same-title predecessor is built, as stage 0 (AD-031 ADDENDUM 02, AD-031-R8, `max_previous_hits: 1`).**
   - **Measured the same way:** 637 touch sessions had an earlier task of their code prefix whose RESULT had reached
     main before they launched, and recall did not hand them that RESULT. 131 opened it anyway (20.6%, Wilson 17.6 to
     23.9%). By series: OODA 15.6%, FAC 10.9%, SEL 31.0%, CTAI 28.9%.
   - On digit-less titles alone (factory's OODA series), the rate is 41 of 263 (15.6%).
   - That is four times what the handed file stage got, and above the handed cited stage. The 32 predecessors recall
     did hand, mostly because the task cited them, were opened 87.5% of the time.
   - **Replayed per R7** on the last 30 tasks of seldon, factory and critical-thinking-ai. Sessions opened 31, 22 and
     28 hits from the lists they were handed. With the stage after the cited stage: 44, 25 and 36. With it first: 47,
     27 and 36.
   - After the cited stage, factory's OODA lists fill all 8 slots with citations, which left the stage 3 slots in 30
     tasks. So it goes first. A predecessor the task also cites keeps the `cited` label.
   - Prior art, cited in the addendum: next-item Markov chains (Rendle et al. 2010), the working set (Denning 1968)
     and Mylyn's task context (Kersten and Murphy 2006). All are named, not fetched. The library and internal
     searches found nothing on point. `seldon prior-art verify` passes for AD-031 and both addenda.
3. **Rulings:**
   - AD-031-R8 is accepted (`docs/decisions/register/pending/00001_*`).
   - AD-031-R5 is amended: R8's stage precedes its order (`pending/00002_*`, `--by seldon:AD-031-R8`).
   - `max_file_hits` changed nothing, so no ruling was changed for it.
   - The pending records are numbered by the dispatcher at the merge.

**Tests:** `tests/test_sel061_previous_task_stage.py` (11). Written first: 7 failed before the stage existed and
4 passed. Those 4 assert absence, cited labelling or `as_of`, so they hold on main too. With SEL-060's two files,
40 passed.

### Decisions taken on the grounding (L4), for the operator to override

1. **The stage was built and adopted in this task**, as Part B.2 allows when the counts support it. Its code
   (`seldon/core/recall.py`, the test file, the addendum and the register records) lies outside the task's
   `**Touches:**` line, which named only `docs/evidence/sel061/`, `seldon.yaml` and the task files. That line was
   written before anyone knew whether a stage would be built.
2. **The stage is placed first, not after the cited stage.** That position replayed better in two repositories and
   the same in the third.
3. **The stage uses the "prefix" definition (the latest earlier task of the series), not "same title".** The title
   rule only ever matched factory's OODA series, which the prefix rule includes. The prefix rule is also opened in
   series with varied titles: SEL 31%, CTAI 29%.

### Open, not done here

- **Lexical decisions under the touch selection were opened 7.9% and used 3.5% (n 777).** SEL-060 set their
  threshold of 4 shared terms when uncited decisions were used 15 to 33%. This task does not ask for that to change,
  and it is not changed. The next recount should read `lexical_min_shared_terms.decision` by shared-term band.
- **The cited stage's dilution in factory's OODA lists** (11.1% opened) is not addressed. A lower
  `max_citing_share` for factory, or a per-series cap on citations, is a candidate for factory's own task. The values
  reach factory by reference.
- **Issue 7edad67b** (filed): `recall-replay`'s checkpoint key hashes the recall block and the selection values, not
  the selection code. A changed stage with unchanged values would have reused stale rows silently. This run used a
  fresh checkpoint, and the first placement's rows are kept as `replay_rows_after_cited.jsonl`.
- squiddy and ai-readiness-kg still run lexical lists from copied blocks. So does most of hazbrief's week, before
  HB-244. They get R8 only when they adopt R6's reference.
- `split.json` (2.7 MB) is committed as the count's row-level evidence, like SEL-060's `replay_rows.jsonl`.

### The suite

Full suite at `5a13caf9` (`python -m dotenv -f .env run -- python -m pytest tests/ -n 6`, with
`PYTHONPATH` set to the worktree): **5,317 passed, 8 skipped, 0 failed in 43 minutes, EXIT=0.**
