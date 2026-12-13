# RESULT: SEL-240, seam 12 REFUTED, Part B not built: the whole-pass test it would retire is 5.73 s alone, under the plan's 10 s

**Seconds re-read:** each of the two tests ran alone three times on the base, at a load average of 9.1 to 11.0. Row 3,
`test_an_allowlist_task_is_launched_with_its_hosts`: 6.37, 6.22, 6.51 s (mean **6.37 s**). Row 4,
`test_a_none_task_never_inherits_an_allowlist`: 5.60, 5.76, 5.90 s (mean **5.75 s**). The plan said about 33 s, which was
row 4's SEL-172 gate time (33.4 s; 21.2 s alone then). Seams 1 to 3 removed most of what every launch test cost.
**Where the rule lives:** `seldon/commands/dispatch.py:3783-3792`, inside `_run` (the plan's `:3209-3214` has moved).
`_session_env` there is already `seldon.release.session_env`, a function of the environment alone. The plan's
`session_env(environ, allowlist, child_id, extra)` would wrap the seven lines and call it. The two names would collide.
**Retired and kept:** row 4 would be retired to in-process tests, because its claim (an inherited allowlist is stripped
from a `none` task) is the rule itself. Row 3 would stay whole as the one wiring test. Its second half (the child sees
exactly the task's hosts) is the only proof that `_run` hands the dict to the child, and its first half (c5, and the
launch record) needs the same pass. So retiring "half of row 3" saves 0 s.
**Predicted against found:** the bound was "refuted if the retired whole-pass seconds, net of their in-process
replacements, are under 10 test-seconds alone". Row 4's 5.75 s minus under 0.02 s of in-process tests is **5.73 s**.
For scale, seam 7's 42 in-process tests in `tests/test_finish_rule.py` take 1.41 s wall, 41 of them under 0.005 s
each. At the widest reading, with row 3 retired instead, the net is 6.35 s (6.51 s worst run). Scaled by SEL-172's
gate ratios it is about 9.1 s (row 4). Either way the seam is **refuted**. Unlike seams 9 to 11, the plan's seconds
measured the right thing here (a rule seam retires whole tests), but they were stale.
**Built:** nothing. No file under `seldon/` or `tests/` changed.
**Seconds before and after:** none (`before_after.md`, one paragraph). No SEL-169 seeds were re-run, because no file
they cover changed.

**Date:** 2026-12-13. **Task:** `cc_tasks/2026-12-13_SEL-240_seam_12_the_launch_environment_becomes_session_env_environ_allowlist_c.md`
(task cec24359, no addenda).
**Governing:** AD-041 R7, R8; plan item 12 and its re-read rule
(`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md`).
**Evidence:** `docs/evidence/seam12_launch_environment/`:
- `prediction.md`: where the rule lives, what would be retired and kept, the table, the bounds, the verdict, and why
  the 33 s did not hold;
- `before_after.md`: not built;
- `base_three_runs.txt`: pytest's call-phase lines for the six runs, each with its time and load average;
- `run_alone.sh`: runs each test in its own pytest process.

**Commits:**
1. `bd75ac34`: the plan's W12 `Filed as` cell, committed alone as Part A step 1 asks.
2. `6a0fe4ce`: the evidence.
3. `c0372fcd`: plan item 12's "Refuted, not built (SEL-240)" note, and the W12 row's line.
4. This RESULT.

`seldon dispatch part-complete` was recorded for Part A, and is recorded for Part B after this RESULT's commit. B's
check reads `before_after.md`.

Prior art used: the RESULTs of SEL-239 and SEL-238 (the form for a refuted seam) and of SEL-205 (the in-process rule
tests' cost, measured here on `tests/test_finish_rule.py`). Also `docs/evidence/sel183/classification_launch.md` rows 3
and 4, which give the gate ratios and the rule's name.

## The plan's numbered items are all done; what it leaves to be ordered next

Items 1 to 12 of `cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` are all closed:
- seams 1 to 7 landed (SEL-184, SEL-187, SEL-192, SEL-193, SEL-195, SEL-196, SEL-205);
- seam 8 was refuted by a read count (SEL-219);
- seams 9 to 12 were refuted by measured seconds (SEL-227, SEL-238, SEL-239, SEL-240).

The plan leaves these unordered, for the next check-in to amend it with:
- **Release and promotion**, which SEL-183 did not measure.
- **The check-in** (`core/stations.py`), which SEL-183 did not measure.
- **SEL-239's `hooks.ensure_installed`**, about 0.25 s a pass (about eight git calls asked on every pass before the
  lease, 51 % of a held-lease pass in SEL-239's tests). This is a port's question, not a rule seam: it could go with
  release and promotion, or into the workspace port's pass scope (SEL-192).

## Found, for a later task

- If anyone builds seam 12 later for clarity rather than seconds, `session_env` is already the name of
  `seldon.release.session_env`, which the new function would call. It needs a different name (for example
  `launch_env`) or a qualified import.
- What is left of a launch test is one pass that launches a stub session: about 5.7 to 6.4 s alone on this machine at
  load 9 to 11. Any further saving on the launch tests now has to come from the pass itself, not from moving rules out
  of it.
