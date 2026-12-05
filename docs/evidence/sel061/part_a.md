# SEL-061 Part A: recall's use re-counted a week after SEL-060's selection reached main

**Produced by:** `seldon qc recall-audit --out docs/evidence/sel061/part_a_tables.md` (all sessions, every
registered repository), then `python docs/evidence/sel061/split_by_selection.py --out docs/evidence/sel061/split.json`
and `python docs/evidence/sel061/summarize.py docs/evidence/sel061/split.json` (the split below). Run 2026-12-05 from
the task's worktree against each registered repository's primary checkout. Zero model calls.
**SEL-060 reached main** 2026-11-27 20:46 EST (`c1b6be38`, 2026-11-28T01:46Z). The first session launched with a
touch-selected list: seldon 2026-11-28T04:57Z, factory 06:56Z, critical-thinking-ai 07:43Z, hazbrief-mcp 2026-11-29
05:44Z, aacps-ai-policy 05:50Z.

## How the sessions were separated

The audit counts every session since recall was turned on in each repository, so its totals mix both selections.
A hit whose `recall_listed` record carries a non-empty `why` was chosen by the touch selection (AD-031-R5); a session
is the touch selection's when any of its hits has one. The script reuses the audit's own pass (`audit_repository`),
so "opened" and "used" are SEL-060's rules unchanged. 713 sessions were handed touch-selected lists, 357 lexical
ones, and 12 nothing.

## The answer

**Under the touch selection 761 of 5,143 handed hits (14.8%) were opened and 831 (16.2%) were named as used,
against SEL-060's baseline of 14.5% and 16.6% (n 2,264). The share of hits that were read did not rise.** The lists
are shorter, so lexical noise was taken out. But the hits that replaced it, the cited ones, were opened far less
often than SEL-060's cited rows predicted.

| hit | SEL-060 baseline (lexical lists) | this week, touch lists | this week, lexical lists |
|---|---|---|---|
| all | 14.5% opened, 16.6% used (n 2,264) | 14.8%, 16.2% (n 5,143) | 12.8%, 14.1% (n 2,856) |
| RESULT the task cites | 43.8%, 52.0% (n 354) | 16.5%, 19.3% (n 2,814) | 43.7%, 50.1% (n 389) |
| decision the task cites | 63.2%, 68.4% (n 38) | 22.8%, 21.5% (n 953) | 60.9%, 58.7% (n 46) |
| RESULT it does not cite | 2.2%, 3.8% (n 1,518) | 5.9%, 8.5% (n 341, all file history) | 2.4%, 3.3% (n 2,041) |
| decision it does not cite | 10.0%, 16.0% (n 150) | 5.6%, 3.7% (n 624) | 9.3%, 16.3% (n 172) |
| Issue | 53.8%, 44.6% (n 184) | 16.7% (n 6) | 53.5%, 44.3% (n 185) |

The lexical lists reproduce SEL-060's baseline closely (cited RESULTs 43.7% against 43.8%; uncited 2.4% against
2.2%). The instrument is stable, so the difference in the touch column comes from the lists.

### By stage (the `arms` table), touch lists

| stage | handed | opened | used | Wilson 95% on opened |
|---|---|---|---|---|
| cited | 3,810 | 677 (17.8%) | 772 (20.3%) | 16.6 to 19.0% |
| files | 398 | 20 (5.0%) | 29 (7.3%) | 3.3 to 7.6% |
| dead_end | 152 | 2 (1.3%) | 2 (1.3%) | |
| lexical (decisions 777, Issues 6) | 783 | 62 (7.9%) | 28 (3.6%) | 6.2 to 10.0% (decisions) |

### By repository and stage, touch lists (opened share)

| repository | sessions | all | cited | files | dead_end | lexical |
|---|---|---|---|---|---|---|
| factory | 486 | 12.9% (3,731) | 14.2% (2,997) | 4.8% (207) | 1.5% (65) | 9.5% (462) |
| seldon | 106 | 18.1% (805) | 26.8% (473) | 3.5% (85) | 10.0% (10) | 6.3% (237) |
| critical-thinking-ai | 98 | 26.1% (440) | 39.3% (275) | 6.8% (88) | 0.0% (55) | 4.5% (22) |
| hazbrief-mcp | 21 | 9.8% (164) | 21.9% (64) | 0.0% (16) | 0.0% (22) | 3.2% (62) |
| aacps-ai-policy | 2 | 66.7% (3) | 1 of 1 | 1 of 2 | | |

hazbrief-mcp has 21 touch sessions, from its adoption of the reference (HB-244), and 163 lexical ones. squiddy and
ai-readiness-kg were handed lexical lists all week: their blocks are still RECALL-002R's copies.

## Reading

- **The cited stage was diluted by volume.** factory's OODA check-ins cite about eight records each: the template's
  F-044 and the day's findings, all under the 0.30 citing share. They hand 1,789 cited hits, which were opened 11.1%
  of the time. factory's FAC tasks cited hits were opened 19.5%, seldon's SEL 28.2% and critical-thinking-ai's CTAI
  42.1%. SEL-060's 43.8% was measured on lists where a cited hit was rare (354 of 2,264). Where every slot is a
  citation, a session opens the few it needs.
- **Lexical decisions under the touch selection** (threshold 4 shared terms) were opened 7.9% and used 3.5% (n 777),
  against SEL-060's 10.0% and 16.0% for uncited decisions. This is below the bar SEL-060 used to keep them. The task
  does not ask for this to change, and it is not changed here (see the RESULT's open items).
- The file stage and the previous task of the same series are Part B's (`part_b.md`).

## Limits

- One week, uneven by repository: factory supplies 73% of the touch hits.
- Opening is a lower bound on looking (SEL-060 Part A's limits hold unchanged).
- A session is classed by its record's `why` lines. A task registered twice keeps the newest payload per hit.
