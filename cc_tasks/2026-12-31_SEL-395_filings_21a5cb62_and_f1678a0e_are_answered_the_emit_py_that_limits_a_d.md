# SEL-395: filings 21a5cb62 and f1678a0e are answered: the emit.py that limits a document's id, and a search that also reads factory

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-31, for arnold ARN-047 (3d8d09c1), which answered arnold:21a5cb62 and arnold:f1678a0e (AD-036-R16).
**Returns:** arnold:3d8d09c1-b355-4663-b014-c59490811210 (ARN-047)
**After:** arnold:3d8d09c1
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel395/

arnold:21a5cb62 (21a5cb62) and arnold:f1678a0e (f1678a0e) were filed into arnold; arnold task ARN-047 (3d8d09c1) answered them. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `arnold/cc_tasks/2026-12-31_ARN-047_filings_21a5cb62_and_f1678a0e_are_answered_the_emit_py_that_limits_an_id_and_a_search_that_reads_factory.md`.
- Its RESULT: `arnold/cc_tasks/2026-12-31_ARN-047_filings_21a5cb62_and_f1678a0e_are_answered_the_emit_py_that_limits_an_id_and_a_search_that_reads_factory_RESULT.md`. Read it in full before starting.
- The commit: arnold@19de75e11462ba799158cef24a2042a77d850618 (on main).

## What seldon does with it

**21a5cb62, the emitter: taken.** Commit `b643bf3c` on the task branch (the merge may give it another sha).
- `governed/emit.py` is sha256 `7839049e...3de4`, mode unchanged, and `governed/TEMPLATE` says so. `SELDON_TEMPLATE_COMMIT` is as it was, with a comment that `emit.py` is newer. No program reads that file.
- Governed files: **625. Ids over 208 bytes: 0. Longest: 202.** All 644 manifest ids are what the new function makes (`count.txt`).

**f1678a0e, the search: taken by reference, with one override.** Commit `28365996`.
- `recall:` is now `ref: ../seldon/seldon.yaml#recall` plus `selection: {mode: lexical}`. No other value of the copy differed from yours.
- **Factory is read and its records appear:** 77 of the 232 hits in a replay of 29 Arnold tasks. In the three registration searches, 2, 2 and 4 of 8 hits are factory's. Several are check-in RESULTs, which say little to an Arnold task.
- **Why not `touch`:** of 43 records Arnold's sessions said they used, `touch` hands over 15 and `lexical` 35. The measure favours `lexical`, because a session could mostly name only what it had been handed. But the losses are plain: ARN-044, on exercise videos, loses "every exercise you use says how it is done". SEL-060's evidence for `touch` held no Arnold task.
- **`seldon recall --query` already read factory here,** through its record tier. The gap was in registration only.
- **`--json` of that command does not list the repositories read,** as the task expected. They were read with `seldon.core.recall.repositories`: arnold, seldon, squiddy, factory.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

If applying it shows something wrong, missing or not as the answer says, file the task or issue that carries the finding, or name the one that already does, under a `## Filed` heading in the RESULT. A finding left only in a RESULT is read by no one (SEL-284).
