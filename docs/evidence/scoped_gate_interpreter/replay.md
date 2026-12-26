# SEL-324: predicted beside actual

**What was run.** The seven test files squiddy's merge gate chose for REVIEW-019 on 2026-12-26 (`gate_run` on line 19484
of squiddy's store), on the same commit `f1c1a88d` and the same tree `bbdd0e56`, through `gate_plan.run` as this task
leaves it. The checkout was a clone of squiddy, now removed. PATH led with `/opt/anaconda3/bin`, as
`scripts/jobs/squiddy_dispatch.sh` leads it. `TMPDIR` was a folder under the launchd job's own temp directory, so the
other difference the task names between the two call sites was held at the merge gate's side.

| Run | Predicted | Actual |
|---|---|---|
| squiddy's declared interpreter given to the runner | the five files that failed at 12:17Z pass | pass: 95 passed, 0 failed, 125.7 s; no failed file; anaconda's python named 0 times |
| control: none given, the runner as it was | the same five files fail, 46 tests | fail: 46 failed, 49 passed, 70.3 s; the same five files; anaconda's python named 23 times, `linkml_runtime` missing 23 times |
| the recorded merge gate, 12:16Z | | 46 failed, 49 passed; the same five files; anaconda's python named 23 times |

The hypothesis stands: the interpreter alone turns the red to green, and the merge gate's `TMPDIR` has no part in it.

**The rows.** `replay_declared.json`, `replay_undeclared.json`; how: `replay.sh` (arguments: the release root the
dispatcher runs, this checkout) and `replay.py`. The prediction was written first, in `prediction.md`.

**Not replayed.** SQ-282, SQ-283 and SQ-284 each failed a sixth file. Their logs show the same three errors (factory
`docs/evidence/diag044/README.md` section 2), so the same result is expected and was not run.
