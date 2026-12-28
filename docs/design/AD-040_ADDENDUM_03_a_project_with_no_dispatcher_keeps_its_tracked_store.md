# AD-040 ADDENDUM 03: a project with no dispatcher keeps its tracked store

**Date:** 2026-12-27. **Status:** Accepted. Decided in the task that builds it, SEL-345
(`cc_tasks/2026-12-27_SEL-345_filings_315b0420_and_b25650cd_are_answered_a_main_red_issue_closes_whe.md`), from factory's filing
`b25650cd`. The operator may override it afterwards.
**Amends:** AD-040-R5. No new ruling.
**Code:** `seldon/core/event_ref.py` (`_dispatch_config`). **Tests:** `tests/test_the_cut_over_says_why_it_cannot_run.py`.

## 1. What was wrong

The cut-over takes its lease, stop file and branch from the `dispatch:` block. In a project without one, the dry run listed every
step and exited 0, and the real command died with a traceback. Nothing was moved.

## 2. What the record says

AD-040 moves the store because passes, merges and parallel sessions dirty a tracked one, and every cost it counts is one of theirs.
Its plan (section 7) lists seven repositories to move. It lists none of the projects that have no dispatcher, with one exception:
icsp_notebook, which had none then and has one now. So the record gives such a project no reason to move.

## 3. The ruling, as amended

<a id="AD-040-R5-SEL-345"></a>Amendment of AD-040-R5: The cut-over is for a project with a dispatcher. One whose seldon.yaml has no `dispatch:` block keeps its tracked store, and `seldon events cut-over`, with or without `--back` and `--dry-run`, refuses in one line that says so and changes nothing. If the project adopts a dispatcher it may then cut over. The tracked placement's code therefore stays for as long as a project without a dispatcher uses it, and not only until every listed repository has run a week clean.

## 4. What follows from it

- A block that is there and does not load is refused too, with the reason the loader gives.
- Read on 2026-12-27: seven projects have a tracked store and no dispatcher (TickBiteRisk, ai-workflow-design,
  book_responsible_ai, census-web-concept-inventory, federal-survey-concept-mapper, regs-comment-pipeline, usai-harness), and so do
  three extra checkouts of slosh-pipe. None has anything to do.
