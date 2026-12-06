# SEL-157 ADDENDUM 01: whether the measurements are organized enough to show improvement over time, and the few numbers that would

**Date:** 2026-12-06. **Authored by:** factory coordinator, Desktop thread FCT-16, on the operator's words of 2026-12-06 06:37 EST: "Is it just ending up scattershot mess across everything that we can't use, or is it actually organized? ... I don't want things to end up in unorganized piles distributed all over the place, and we can't actually use them to improve because all the improvements become invisible. We can't track the lineage of anything." He says he is uncertain and wants it checked; he supposes someone has solved this already and wants the published work consulted before anything is designed.

Add one step to Part A, after step 7 and before step 8. It is read-only like the rest and its output is one section of the same report, at most 60 lines.

## Step 7a: the measurement inventory

What FCT-16 saw in ten minutes on 2026-12-06 (leads, re-read them):

- every repository's event store holds dated, task-keyed events; seldon's holds 112 `gate_run` records from 2026-11-21 on;
- factory `state/lessons.json` holds 59 kinds of signal with counts by ISO week (for example review findings: 99, 140, 1, 578, 1,238 for weeks 45 to 49) and an estimates table over 1,165 tasks (median actual over estimate 0.399);
- factory `state/failure_classes.json`, `state/age_watch.json`, `state/tick_log.jsonl`, the cost records behind `state/week_latest.json`, the baseline `docs/baselines/FB-1.md` (FAC-219), the pages under `site/`;
- 486 per-task evidence folders under `docs/evidence/` across the four repositories (factory 202, seldon 93, squiddy 88, critical-thinking-ai 103);
- factory FAC-83 (2026-11-29) measured why every hazbrief change reached the whole test suite; a week later factory had the same fault and the earlier measurement did not prevent it.

Do this:

1. List every standing measurement (a number computed again each day or each build, not a one-time reading in a task's evidence folder): its name, what computes it, where it is stored, whether its history is kept or overwritten, and what reads it (a page, the session start, a check-in, nothing).
2. For each fix that landed in the window and named a failure class or a number it would change: is there a before and an after on record, computed the same way? Count how many fixes have both, how many have a before only, how many have neither. `scripts/lessons.yaml` dispositions and the lessons page already do this for some classes ("did not lower it: 3 before, 4 after"); say how many.
3. Lineage: pick five numbers the Desktop threads reported to him in FCT-12 to FCT-16 handoffs and trace each to the script and the records it came from. Say for each whether a later session could recompute it from what is on disk, and how long the trace took.
4. Say plainly which of his two readings the record supports: organized, or scattered piles. Name what is organized (the stores) and what is not (what sits only in a task's evidence folder or a handoff's prose).
5. Propose at most eight numbers that together would show whether the factory is improving week over week, each computable from a store that already exists, each with its definition in one line: for example hours from a fault's first occurrence to its fix landing, whole-suite gate hours per merged change, red gates not caused by the change, the share of tokens that changed a product, tasks filed per task landed. Give each one's value for each week it can be computed for, back to the first week the stores allow. Do not build anything; the table goes in the report.
6. Published work: ask factory's Library what is held on software process measurement and on run charts or control charts for a process (`python ../factory/scripts/library.py find ...`; seldon's QC-002 evidence cites a control chart reading). Name the fields a search should start from, marked "requires verification" where no held copy supports the statement: the goal-question-metric approach, the four delivery metrics from the DevOps research programme, statistical process control (the run chart and the control chart, which he used in semiconductor defect inspection), provenance records for computed results, and the fishbone diagram for cause analysis, which he named. Fetch nothing. List what should be fetched in `docs/reviews/2026-12-06_after_action/wanted.md`.
