# SEL-309: seldon opens a second lane, on his word

**Written:** 2026-12-25, by the SEL-309 session. **Record:** `seldon:SEL-309-OPT-IN`, accepted, anchored at AD-037-R9,
scope `[seldon]`. **Form:** factory F-083 (FAC-616) and critical-thinking-ai CTAI-179-OPT-IN. It follows
`seldon:SEL-181-OPT-IN` (two lanes, 2026-12-08) and `seldon:SEL-265-RETURN` (back to one, 2026-12-18); neither is edited.

## The baseline, at one lane

`dispatch_status_2026-12-25T1920Z.txt` line 10:
last 7 days: 40 launch(es), wait median 2.3 h, p80 10.1 h, 0 over 24 h; 38 merged, 9 merge-blocked (19% of finishes).
The merge-blocked share is 9 of 47, 0.1915. One lane ran for the whole window (SEL-265 landed on 2026-12-18, before it).

**This bar is high.** All 9 blocks were red whole-suite merge gates (`blocks_2026-12-18_to_2026-12-25.txt`): 4 did not
repeat when the file ran alone, 3 were the branch's own fault, 2 were main's. After the last whole-suite merge gate
(2026-12-24T22:29Z) seldon merged 11 tasks to 19:03Z the next day and blocked none. A week at two can be worse than that and
still pass 0.1915, so the reading of 2027-01-01 also gives the cause of each block.

## Did whole-suite gates cause the blocks that ended two lanes last time?

Partly. The 12 blocks of 2026-12-09 to 12-16 (SEL-263's table, `docs/evidence/filing_rulings_2026_12_18/rulings.md`):

| Cause | Blocks | At a whole-suite gate |
|---|---|---|
| a test that failed once and passed alone | 5 | 5 |
| the branch's own fault | 2 | 2 |
| main was already red | 2 | 1 |
| the decision register refused by an older release | 2 | no gate |
| rebase conflict | 1 | no gate |

So 8 of 12 came at a whole-suite gate, but only 5 are of the kind a smaller gate avoids. None was shown to come from the
second lane. Without those 5 the share was 7 of 87 (0.080), still above that record's bar of 0.0748.

## What keeps two code tasks apart

- **In the code today: `Touches` only.** `plan_launches` compares paths. Two tasks naming different files under `seldon/`
  do not overlap, and it would launch both.
- **SEL-181's rule was never in the code.** It was a sentence in its record. In its week 26 of 52 overlapping pairs both
  changed code (SEL-263).
- **So the open tasks are held by `writes` edges** (AD-034-R48: never run at once, either may go first), one for each pair
  of open tasks that both change `seldon/` and share no path. The list is in `writes_edges.txt`.
- **A task filed later has no edge** until someone adds one or SEL-310 lands. SEL-310 puts the rule in the planner.

## The source

His words, kept by factory as his ideas and not as a transcript:

- 2026-12-24 18:55 EST: about three workers; a task with no dependency uses the other stream
  (`docs/2026-12-24_operator_note_more_than_one_worker_the_research_is_extracted_and_seldon_is_not_a_bottleneck.md`, item 1).
- 2026-12-25 14:03 EST: work that can run side by side is run side by side
  (`docs/2026-12-25_operator_note_maximum_pace_until_the_reset_and_a_restart_after_it.md`, item 5).

## The decision

Seldon opts into parallel dispatch again under seldon AD-037-R9 as amended (ADDENDUM 10) and sets dispatch.max_parallel: 2, on his word of 2026-12-24 18:55 EST (about three workers; a task with no dependency uses the other stream) and 2026-12-25 14:03 EST (work that can run side by side is run side by side). Its baseline, from seldon dispatch status at 2026-12-25T19:20Z, at one lane: last 7 days: 40 launch(es), wait median 2.3 h, p80 10.1 h, 0 over 24 h; 38 merged, 9 merge-blocked (19% of finishes). The second slot is for work that changes no code under seldon/ (a diagnosis, a review's reading, a release move, a record); two tasks that both change code under seldon/ run one after the other. The dispatcher holds two tasks apart by the paths their Touches share (AD-034-R1); two code tasks that share no path are held apart by a writes edge (AD-034-R48), which has to be added for each pair until SEL-310 puts the rule in the planner. On 2027-01-01 the same reading is recorded beside the baseline with the cause of each block. A merge-blocked share above 9 of 47 (0.1915) is reported to him and filed; the count does not go back to one without his word, which departs from AD-037-R9's return to one because his word set the count. SEL-181-OPT-IN and SEL-265-RETURN are not edited. Seldon only is named.
