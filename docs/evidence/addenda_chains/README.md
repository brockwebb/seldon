# Has a chain of addenda ever been missed or misread? (SEL-362 Part B, filing e8cb6fd1)

**None found, and the record could have shown it. No session missed or misread an addendum that was there when it started.**
**No open task carries three or more addenda.** The most is two, on one task (factory FAC-620).
So nothing is built, and the filing is closed with this count.

## The counts

| What | Count |
|---|---|
| Tasks that ever had an addendum | 526 |
| Tasks that ever had three or more | 46 (24 of them hazbrief-mcp's) |
| Open tasks with any addendum | 18 |
| **Open tasks with three or more** | **0** |
| Sentences near "addendum" and a word such as missed, misread, contradicts | 191, all read |
| **Of those, an addendum in time that was missed or misread** | **0** |

**What the 191 sentences are:** addenda that came after the session started; addenda of design notes, not of tasks; and four addenda that were themselves wrong in a premise (squiddy SQ-021M2 A02 and SQ-214 A01, hazbrief HB-110 A03 and HB-196 A02). In those four the session noticed and said so.
One hit is a fault of the dispatcher and not of a reader: it did not read the Spend line in HB-115's addendum. SEL-027 fixed that.

**Late addenda, a different fault, counted apart:** 11 by SEL-287's replay, 17 by factory FAC-546's wider reading, and 4 since. Since SEL-287 a finish names them; it named all 4.

## Does the length of the chain matter?

**No.** Factory FAC-546 (`docs/evidence/fac546/diagnosis.md`, up to 2026-12-22) had already measured this:

- 426 of 430 addenda in time reached the session whole. On tasks with three or more: 135 of 135.
- Items of a first addendum were done 89.7% of the time, items of a later one 90.0%, items of the task file itself 89.7%.

**One correction to it.** It lists ai-readiness-kg tasks whose addenda were never opened. Their RESULTs say that each addendum was read or applied, so I do not count them as missed.

**Since then** (`since_fac546.txt`): 107 finishes of tasks with an addendum. Four merged with a RESULT that never mentions theirs: factory FAC-579, arnold ARN-019, ARN-024 and the briefing task of 2026-12-25. I read the four pairs. The three arnold RESULTs report what their addendum asks for. FAC-579's only corrects a task number and asks for no work.

## What this cannot show

- An addendum misread in a way that nobody noticed or wrote down. FAC-546's item by item reading is the best evidence against that, and it stops at 2026-12-22.
- An addendum with another file name (`.addendum-02.md` in arnold, `_addendum.md` in icsp_notebook) is found by the word search and not in the counts of chains.

## Checked by hand

- **Counted:** all 191 sentences were read, not five.
- **Not counted:** five RESULTs of tasks with addenda that the search did not flag (HB-198, HB-196, CTAI-011, SQ-214, FAC-418). Each says its addenda were read and followed. The search had missed nothing in them.
- **What the script gets wrong:** it finds words and decides nothing. None of its 191 hits was a case.

## Run it again

`PYTHONPATH=. python docs/evidence/addenda_chains/count.py <GitHub folder>` (9 s) writes `chains.csv` and `hits.csv`; `since_fac546.py <GitHub folder>` does the finishes since FAC-546. Arnold's sentences are left out of `hits.csv`: that repository is private.
