# RESULT: SEL-234, filing 016af7fe is answered: seldon's two plans are written in the form factory's plan reader takes

**Both plans parse.** Factory's `scripts/plans.py check` refused both as `no_goal` before
(`docs/evidence/sel234/before.txt`) and reads both after (`after.txt`): SEL-183's plan, 12 items; SEL-185's, 9 items.

**What the reader will raise once this merges:** SEL-183's **W10** (seam 10, reconcile) and nothing from SEL-185's
plan. Both are what the plans mean (below).

## The filing's two questions

1. **Yes:** seldon's plans are written in DN-017's form; both are converted, with P1, P2 and SEL-183's filed seams as items carrying `Filed as`.
2. **No new field for the re-read rule;** the field the reader lacks is an item's **home or end** (built in another repository, or superseded), which `Origin` cannot hold, so SEL-234 wrote it as a quoted condition naming DN-029.

## What changed

- **`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`.** Added `**Goal:**`,
  `**Serves:**` and one table, under a short section. The prose, order, sizes and readings are unchanged.
  - One row per seam, `W1` to `W12`. Seams 9 to 12 have no size in the plan, so their cell is `-`.
  - **Filed seams, confirmed in `seldon task list --all`:**
    - seam 1: SEL-184 `7e14f1ca`
    - seam 2: SEL-187 `114bca88`
    - seam 3: SEL-192 `b7573157`
    - seam 4: SEL-193 `ddf292f2`
    - seam 5: SEL-195 `a596a8b8`
    - seam 6: SEL-196 `eaf02d89`
    - seam 7: SEL-205 `44fbc98e`
    - seam 8: SEL-219 `75a3ab67`, refuted, not built
    - seam 9: SEL-227 `0c1eb71b`, refuted, not built

    All are `completed`. Beyond the task's list, SEL-184, SEL-205 and SEL-219 were found.
  - **No task holds seams 10 to 12.** A grep of `cc_tasks/` for seams 10, 11 and 12 finds nothing.
  - **Waits.** W1 waits on SEL-183. Every later seam waits on the one before it. The re-read rule needs no quoted
    condition here: the reader settles the wait when the prior seam's task is done, and the check-in that files the
    next seam re-reads its numbers. The plan's prose says that already.
  - **`Filed as` holds the task code.** The reader takes one task per cell (`bad_filed_as` otherwise), so the 8-hex
    id goes in the line.
- **`cc_tasks/plans/2026-12-08_SEL-185_the_record_reaches_a_session_at_the_point_of_use.md`.** Added the same header
  lines and a table, under a section that states how DN-029 is marked. `W1` to `W7` are items 1 to 7, `W8` is P1,
  `W9` is P2. Each row comes from DN-029 section 5, and its order from section 6.
  - **W9 (P2):** filed as SEL-203 (`b0f4f53c`, completed). SEL-203 set `record_include`.
  - **W1 (item 1):** filed as **SEL-223R** (`b74b357b`, in progress).
    - The task said "item 1 as SEL-223". SEL-223 (`285562a4`) is `superseded` by SEL-223R (DN-029 section 6, task 1).
    - A cell holds one task. A superseded filing would hold every dependant for good: `ended_undone`, since
      superseded is not in `done_states`. So the cell holds the live task, and the line and the prose name SEL-223.
  - **W2, W4, W7** are homed to factory (DN-029 tasks 2, 10 and 11). **W6** is superseded by factory's readings page
    (DN-029 task 5). **W3** and **W5** are seldon's after factory's work: W3's callers are DN-029 task 4, after the
    unit's first build (task 3); W5 is DN-029 task 9, after task 8.
    - Each of these waits on a quoted condition that names DN-029, so code never raises it.
    - A factory task filed for one of them marks it filed by carrying
      `**Plan:** seldon:cc_tasks/plans/2026-12-08_...md#W<n>`, the header the reader already reads.
  - **W5 waits on W3, not W4.** DN-029 section 6 moved item 4 last, after item 5. This is the one wait not taken
    from the plan's sequence. It is the record's reordering, not SEL-234's.
  - **W8 (P1), the MCP forms of R49 and R50:** no task holds it. OODA-371 found it unfiled; item 7 needs it, item 1
    does not. DN-029 section 2 moves R49 and R50 (`record_recall.py`) to factory's unit with its task 8, and "`seldon
    go` and `seldon recall` become callers". So P1 waits on a quoted condition naming that, rather than being raised now
    and built over code that is due to move.
- **`docs/evidence/sel234/`:** `before.txt`, `after.txt`, and `tools/ready_here.py`. That script runs factory's own
  `parse`, `ready`, `filed_states` and `ended_undone` over this branch's two plans, with each task's state read from
  `seldon task list --all`. `plans.py ready seldon` reads the primary checkout, so this is how the post-merge ready
  set was read before the merge.

## Ready once this merges, and whether each is what the plan means next

| Plan | Ready | Meant next? |
|---|---|---|
| SEL-183 | **W10**, seam 10 (reconcile) | **Yes.** Seams 1 to 9 are done, and the plan's order puts seam 10 next. Its "about 61 s" is the tests' whole gate time. SEL-227 found that seam 9's equivalent figure (97 s) was the tests' whole gate time while the reads were 0.46 s alone, so the check-in that files W10 re-reads it first, as the plan's Use line says. |
| SEL-185 | none | **Yes.** W1 is in progress (SEL-223R). Every later item is held by DN-029: factory's tasks 2 and 3 come before seldon's next part (DN-029 task 4, item 3's callers). |

No row needed correcting after the ready read. `ended_undone` finds nothing in either plan.

## Departures, decided and recorded

- **Origin column.** The task said an item that DN-029 superseded or re-homed "carries that in `Origin`". The reader
  refuses any origin other than `plan` or `added by <who> from <task>'s RESULT` (`bad_origin`). So each such row
  keeps `plan`, and its home goes in the line and a quoted wait. The task foresaw this ("If the reader has no way to
  mark an item superseded or homed elsewhere, write it as a quoted condition").
- **Touches** names `docs/evidence/sel234/` only. The task's own steps edit the two plan files under `cc_tasks/plans/`,
  and this task made no other edits.

## For factory (question 2 in full)

The reader cannot say that an item is built in another repository or has ended by supersession; it can only hold the
item with a quoted condition. Today a check-in reads that condition each time the plan stalls on it. Two fields would
let code settle these cases:

- **a home, as a project name:** a row whose `Line` belongs to another registered repository, raised as ready in that
  repository's check-in rather than this one;
- **an ended state:** for example, `superseded by <ref>`, which dependants treat as done or as a stop.

Factory decides whether to build either. Nothing here needs one: the quoted conditions hold the items correctly.

## Tests

No code changed, so no test was run. The acceptance checks:

- `plans.py check --repo-path . --root /Users/brock/GitHub/factory` exits 0.
- `test -s docs/evidence/sel234/after.txt` passes.
- No seldon test reads these two plans. `tests/test_plan_item_filed_once.py` uses its own fixture plan, and
  `seldon/core/filing.py` reads only `**Plan:**` headers.

Recall used: none

## Not done

- No plan item was filed, as the task says: the tick raises W10, and a check-in files it.
- Factory's reader was not changed.
