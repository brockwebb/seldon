# SEL-174R ADDENDUM 01: the parameter's range comes from the long-run statistics, and the change is a stated hypothesis that is monitored after it lands

**Date:** 2026-12-06 20:25 EST (re-filed unchanged under SEL-174R by FCT-18, 2026-12-06 22:10 EST). **Authored by:** factory coordinator, Desktop thread FCT-17, on the operator's words of 2026-12-06 20:19 EST: "Budget is a parameter, but we need to use statistics to find what the best range is for defining any parameter. It's not a replay. It's looking at the overall long term, and then it could look at a shorter one because we do have to pay attention to any drift. ... we should be paying attention to the delta between the estimate and the actual. And over time, those should approach, but never equal, 0. ... Whether or not that error is within bounds, that we know whether or not we are in control."

This addendum overrides the task file where they differ. The task file's Part A step 2 said the starting value comes from a replay table. That was the coordinator's wording and it is replaced.

## 1. How the parameter's range is found (replaces Part A step 2 and the "starting value" clause of step 3)

1. **Read what is held on statistical process control first.** Factory's FAC-280 and FAC-153 evidence name Shewhart 1931 and others; factory FAC-324 specifies the control display's per-event table. Use the chart and the limits those held sources give for this kind of data. Do not pick a chart from memory; if no held copy settles it, say so and mark it "requires verification".
2. **The long run.** From every recorded gate run seldon holds (`logs/dispatch/*.junit.xml`, the gate events in the store, as far back as they go): per test file, its run time and its failure history; per merge, the selected test-seconds. State the distribution of selected test-seconds per merge (centre, spread, shape), not one number.
3. **The range.** The budget's range is stated from that distribution with its limits computed the way the held source computes them, and the reason for the chosen point inside the range. It is a range with bounds, not a point picked from a table.
4. **The short run, for drift.** The same statistics over a recent window (state the window and why), set beside the long run. Say whether the recent window is inside the long run's limits. The suite grows, so the parameter is re-read against the short window on a stated period, by code, and a move outside the limits is an event in the record. It is not an alarm and it stops nothing.
5. The seeds and the week's merges stay in the task as the **experiment** in section 2. They test the hypothesis. They do not set the parameter.

## 2. The change as a hypothesis, tested before it is switched on

Write in the addendum to AD-034, before any code:

- **Observed:** what was measured and where (SEL-169: the median code change selects 78% of test-seconds after safe selection).
- **Cause:** as established, with the record.
- **Hypothesis:** what the budget will do, as numbers with bounds: gate minutes per merge (centre and limits), and the share of failures found before merge against after.
- **Experiment:** the 22 seeds and the recorded merges, run through the built planner. State beforehand what result would refute the hypothesis.
- **Result:** the experiment's numbers beside the predicted ones. If it refutes the hypothesis, stop and do not switch it on.

## 3. Monitoring after it lands (adds to Part B step 3)

- For each merge after switch-on, one row: predicted gate seconds, actual gate seconds, the difference; tests left out; later, whether any of them failed on main.
- The difference between predicted and actual is the series to watch. It should get smaller over time and never reach zero. Compute its limits from its own history by the held source's method. In-limits or out-of-limits is recorded per row.
- State in the RESULT the check that says the fix did what it claimed: after a stated number of merges, the actual centre and spread against the hypothesis's. The scheduled run writes the comparison as an event; no session is launched to look at it.
- No stop, hold, alert or check-in is added.

## 4. Not changed

Everything else in the task file stands, including: follow the sources for what happens when main's scheduled run is red, and add no method of our own where they give one.
