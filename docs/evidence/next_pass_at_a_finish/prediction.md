# What the change should do, written before it was built (SEL-296, 2026-12-25)

**Cause.** launchd starts the job every 300 s and skips a firing that falls while the job runs (`man launchd.plist`,
StartInterval). So after a task's finish the next pass starts a whole interval later, whether or not work waits.
`before.txt` cuts each gap in two at the wrapper's `fire` line: the wait for the pass is a median of 4.9 to 5.3 minutes in
all four repositories, and the work a pass does before it launches is 0.7 to 2.9.

**Change.** The process that finished a task asks launchd to run the job as soon as the job is not running.

**Prediction, from the same command over the first seven days after the release:**

| Repository | Median now | Wait for the pass | Work before the launch | Median predicted |
|---|---:|---:|---:|---:|
| factory | 6.4 min | 4.9 | 1.4 | 1.5 to 2.0 |
| critical-thinking-ai | 5.9 min | 5.2 | 0.7 | 0.8 to 1.5 |
| seldon | 8.1 min | 5.3 | 2.9 | 3.0 to 4.0 |
| squiddy | 6.5 min | 5.3 | 1.9 | 2.0 to 3.0 |

**Refuted if** the median wait for the pass (`median wait for the pass` in the command's output) is above 1 minute in any of
the four with ten gaps or more, or if any one pass launches a second build in place.

**Not touched by it:** the work before the launch. In seldon that is mostly the release built and smoked after its own
merge, and the OODA read of the task that finished.
