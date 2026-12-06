# SEL-158 ADDENDUM 01: the look and the investigate points are parameters computed from the measured spread of actual over estimate, not a fixed 20 per cent

**Date:** 2026-12-06. **Authored by:** factory coordinator, Desktop thread FCT-16, on the operator's words of 2026-12-06 10:55 EST: "We're supposed to be parameter driven ... I think we should be in a monitoring posture, not artificially capping things at 20%. I mean, that should be based on statistical quality control, on looking at standard deviations and deciding, 1 deviation out may be okay, but 2 could be questionable. 3, well, that could be the real hard thing to say, hey, we need to investigate what's happening here. I don't know what that distribution looks like." He also said a stopped session that then cannot merge "lets things silently fail and then sit there": a session that reaches a point below stays mergeable.

Use the word parameter for these values in code, configuration and prose. He does not want them called rules.

## What the distribution looks like (measured by FCT-16, re-measure before using)

From factory `state/lessons.json` `estimates.tasks`, 1,133 tasks with an estimate and an actual, all repositories:

- actual over estimate: median 0.41; 84th percentile 0.76; 97.7th percentile 1.50; 99.87th percentile 5.19; largest 11.82;
- 4.7 per cent of tasks pass 1.2 times their estimate, so the present stop point fires on about one task in twenty;
- the ratio is skewed, so the spread is taken on its logarithm: one standard deviation above the mean is 0.80 times the estimate, two is 1.55 times, three is 2.99 times.

## What changes in Part A

1. Replace the single factor with two parameters, both in `seldon.yaml` with the date and the count of tasks they were computed from, and a command that recomputes them from the record (`seldon qc spend-limits` or a subcommand of an existing one; it prints the values and writes nothing unless asked):
   - **look**: two standard deviations of the logarithm of actual over estimate above its mean (1.55 times on today's record). Passing it writes the `spend_estimate_passed` record and nothing else. The session is not touched.
   - **investigate**: three standard deviations (2.99 times on today's record). Passing it writes a second record and raises it to the check-in as a question with the task, the estimate, the tokens and what the session last did. The session is still not stopped by this.
2. Compute the spread per task class where a class has at least 30 finished tasks, and for all tasks otherwise; say in the record which was used.
3. The only stop stays the runaway bound of the task as filed: the machine's band, or no progress.
4. Add to the tests: the two parameters are read from configuration and are not literals in code; a task between look and investigate gets one record; a task past investigate gets the second record and the check-in question, and still merges on a green gate; the recompute command gives the same values for the same records.
5. In the RESULT give the values the command printed on the day, per class and overall, and how many of the last 30 days' tasks would have passed each.
