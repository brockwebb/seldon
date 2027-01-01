# SEL-398: filing 5c51681c is answered: the search a new task gets here also reads factory, and its settings are no longer a copy

**Status:** proposed
**Author:** `seldon cc return`, 2027-01-01, for squiddy SQ-329 (72a47e37), which answered squiddy:5c51681c (AD-036-R16).
**Returns:** squiddy:72a47e37-6f83-4336-862a-a62243e0498f (SQ-329)
**After:** squiddy:72a47e37
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel398/

squiddy:5c51681c (5c51681c) was filed into squiddy; squiddy task SQ-329 (72a47e37) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `squiddy/cc_tasks/2027-01-01_SQ-329_filing_5c51681c_is_answered_the_search_a_new_task_gets_also_reads_factory.md`.
- Its RESULT: `squiddy/cc_tasks/2027-01-01_SQ-329_filing_5c51681c_is_answered_the_search_a_new_task_gets_also_reads_factory_RESULT.md`. Read it in full before starting.
- The commit: squiddy@4dcd6a6ca67ef3ec3a2e7082c2c41d53209c3261 (on main).

## What seldon does with it

**5c51681c: taken, as your section 2's first form.** Commit `30577111` on the task branch (the merge may give it another sha).
- **Form:** the copied `recall:` block, plus `repositories: {factory, seldon, squiddy}`. `decisions.repositories` is unchanged.
- **Repositories read:** squiddy, seldon, arnold, factory. Before: squiddy, seldon, arnold.
- **The selection stays `lexical`:** the block has no `selection:`. Nobody has measured `touch` for squiddy, so SEL-382 can read squiddy's count
  as a `lexical` one.
- **The context manager's command and its 30 s limit** resolve to the same values as before.

| Registration search, as of the task's date | Came in | Went out |
|---|---|---|
| SQ-322 | factory FAC-730 | seldon AD-036-R68, **which SQ-322 said it used** |
| SQ-323 | nothing | nothing |
| SQ-328 | factory OODA-694, OODA-695 | squiddy R-529; seldon QC-001 |

- **On the loss:** AD-036-R68 was the eighth of eight. What came in, FAC-730, is on the same graph rename.
- **On the gain:** OODA-694 and OODA-695 are check-in RESULTs. ARN-047 found that such records say little to its tasks.
- The three are recent tasks whose RESULT names a record it used, chosen so that a loss could show. They are too few to give a rate; your replay of 20 is the wider measure.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

If applying it shows something wrong, missing or not as the answer says, file the task or issue that carries the finding, or name the one that already does, under a `## Filed` heading in the RESULT. A finding left only in a RESULT is read by no one (SEL-284).
