# SEL-270: factory's two FCT-28 handoffs of 2026-12-17, ordered before and after

Read 2026-12-21 in a fresh `git worktree --detach` of factory's primary at `2d8fe38b234f0d021e4fbbb14a0b3bbd30c3590e`,
created under `/tmp` (`/tmp/sel270_factory_wt.b2ZCCK`) and removed after (`git worktree remove --force`; the path no
longer exists). Nothing was written into factory. Script: `/tmp/sel270_factory.sh` (one-off; its full output is below).

## The record

| handoff | commit that added it | mtime in the fresh worktree |
|---|---|---|
| `2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_with_additions_waits_on_three_edits.md` | 1797520157 = 2026-12-17T10:09:17-05:00 | 1797835786 = 2026-12-21T01:49:46 (local) |
| `2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_v2_waits_on_his_review.md` | 1797520265 = 2026-12-17T10:11:05-05:00 | 1797835786 = 2026-12-21T01:49:46 (local) |

The later handoff (`..._draft_v2_waits_on_his_review.md`) says the earlier one's three edits are done (filing
f6ec1393, section 1). Both mtimes are the checkout's own second; the old key fell to the sub-second order in which
the checkout wrote the two files.

## Order

| reader | first of the two |
|---|---|
| before (`(date, st_mtime)`, seldon main `c580a6e0`) | `..._with_additions_waits_on_three_edits.md` (the superseded one, as FAC-484 saw on 2026-12-19) |
| after (`handoff_order`, this branch) | `..._draft_v2_waits_on_his_review.md` (the later commit) |

`handoff_order(...).problem` was `None` (git read). The overall newest handoff in factory is now
`2026-12-20_FCT-31_...`, so, as the filing says, the case is moot for factory today; it recurs whenever a thread writes
two handoffs on one date and the brief is built in another checkout.

## Raw output

```
factory HEAD: 2d8fe38b234f0d021e4fbbb14a0b3bbd30c3590e
worktree: /tmp/sel270_factory_wt.b2ZCCK
--- mtimes in the fresh worktree
1797835786 2026-12-21T01:49:46 .../handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_v2_waits_on_his_review.md
1797835786 2026-12-21T01:49:46 .../handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_with_additions_waits_on_three_edits.md
--- commits that added them
1797520265 2026-12-17T10:11:05-05:00
handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_v2_waits_on_his_review.md
1797520157 2026-12-17T10:09:17-05:00
handoffs/2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_with_additions_waits_on_three_edits.md
--- before (seldon main, mtime tie-break) and after (this branch)
before, first: 2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_with_additions_waits_on_three_edits.md
after, first:  2026-12-17_FCT-28_v7_35_is_live_and_the_fcsm_paper_draft_v2_waits_on_his_review.md
after, problem: None
after, overall newest handoff: 2026-12-20_FCT-31_the_nutrition_tracker_runs_the_memory_manager_is_one_mcp_tool_ready_to_install_and_the_knowledge_graph_research_is_read.md
removed: /tmp/sel270_factory_wt.b2ZCCK exists=no
```
