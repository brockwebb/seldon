# SEL-240 Part A: seam 12 (the launch environment) re-read before building it. REFUTED, Part B not built.

**Date:** 2026-12-13. **By:** the SEL-240 session, on the base (`d7fb1fe5`, plus only this task's `Filed as` cell,
`bd75ac34`), before any code change. **Governing:** plan
`cc_tasks/plans/2026-12-07_SEL-183_dispatcher_seams_in_order_of_measured_seconds.md` item 12 and its rule that a
landed seam changes the costs of the ones after it, so this item's numbers are re-read first; AD-041-R7; the rule-seam
form of SEL-193, SEL-195, SEL-196 and SEL-205 (rule claims move to in-process tests, one whole-pass test is kept for
the wiring); SEL-227's, SEL-238's and SEL-239's lesson that the plan's seconds for items 9 to 12 are the tests' whole
gate time.

## Where the rule lives now

The plan's `commands/dispatch.py:3209-3214` has moved to `seldon/commands/dispatch.py:3783-3792`, inside `_run`:

```python
env = {k: v for k, v in _session_env(os.environ).items()
       if k not in D.API_KEY_VARS and k != D.NETWORK_ALLOWLIST_ENV and k not in HV.INHERITED_STRIP}
env.update(HEADLESS_ENV)
env["SELDON_SESSION_ID"] = child_session_id
if network_allowlist:
    env[D.NETWORK_ALLOWLIST_ENV] = ",".join(network_allowlist)
env.update(extra_env or {})
```

`_session_env` (`:3664`) is `seldon.release.session_env` (`release.py:506`), already a function of the environment
alone (it strips `PYTHONPATH` and the pin markers and names the pass's release). The seam would wrap the seven lines
above as `session_env(environ, allowlist, child_id, extra) -> dict`. Note for whoever builds it later: the plan's name
collides with `release.session_env`, which it would call.

## What the seam would retire, and what it would keep

This is a rule seam (seams 4 to 7), so the saving is the whole-pass test seconds it retires, net of the in-process
tests that replace them; the seconds spent building the environment (microseconds) are not the question.

- **Row 4, `test_a_none_task_never_inherits_an_allowlist`: retired.** Its claim (an inherited
  `SELDON_NETWORK_ALLOWLIST` is stripped when the task declared no hosts) is wholly the rule, and becomes in-process
  tests of `session_env(environ, [], ...)`. Its other assertion (`dispatch_launched.network_allowlist == []`) is c5's
  R1 half, covered by trial test 1 (`classification_launch.md` row 3's note).
- **Row 3, `test_an_allowlist_task_is_launched_with_its_hosts`: kept whole, as the one wiring test.** Its second half
  (the child sees exactly `github.com,archive.org`) is the only assertion that `_run` hands `session_env`'s dict to the
  child; its first half (c5 passes, the launch record carries the parsed list) needs the same pass. Retiring "half" of
  it saves nothing, because the half that stays still runs the whole pass and launches the stub. So row 3 contributes
  **0 s** to the saving.

## Seconds, each test alone, three runs on the base

`run_alone.sh` runs each test in its own pytest process; raw lines in `base_three_runs.txt` (pytest's call phase).
Serial, load average 9.1 to 11.0.

| test (row) | run 1 s | run 2 s | run 3 s | mean call s | fate |
|---|---:|---:|---:|---:|---|
| `test_an_allowlist_task_is_launched_with_its_hosts` (3) | 6.37 | 6.22 | 6.51 | **6.37** | kept (wiring) |
| `test_a_none_task_never_inherits_an_allowlist` (4) | 5.60 | 5.76 | 5.90 | **5.75** | retired |

In-process replacements, by the measured cost of the last rule seam's in-process tests: `tests/test_finish_rule.py`
(seam 7, SEL-205) runs 42 tests in 1.41 s wall, 41 of them under 0.005 s of call phase. The three or four tests
seam 12 would add (none-task strips an inherited list; a list task gets exactly its hosts, comma-separated; API keys
and the hive's inherited tokens stripped; `extra` and `SELDON_SESSION_ID` win over the inherited environment) cost
**under 0.02 s** together.

## The prediction, with bounds

- **Saving if built:** row 4's call phase, net of the replacements: **5.73 s** alone (5.58 to 5.88 over the three
  runs). Row 3 retires nothing.
- **Widest reading:** if the wiring test kept were row 4 and row 3 were retired instead, **6.35 s** alone (6.51 s worst
  run). Both rows cannot go: the seam keeps one whole-pass test for the wiring (AD-041 R2, the rule-seam form).
- **In gate terms:** SEL-172's gate ran these tests at 1.77x (row 3: 24.8 → 43.9) and 1.58x (row 4: 21.2 → 33.4)
  their alone seconds. Applied, the saving is about **9.1 s** (row 4 retired) and at most about 11.3 s (row 3 retired,
  the reading not taken, since row 3 is the wiring test). The task's bound is on seconds alone.
- **Refuted if** the whole-pass test-seconds the seam retires, net of the in-process tests that replace them, come to
  under 10 test-seconds alone. **They come to 5.73 s alone (6.35 s at the widest reading): refuted.**

## Why the plan's 33 s did not hold

The plan's "about 33 s" is row 4's gate time in SEL-172's JUnit (33.4 s); row 4 took 21.2 s alone then. It takes 5.75 s
now: seams 1 to 3 removed the controls' planted probe (SEL-184), the per-test scaffold build (SEL-187) and the
repeated tree reads (SEL-192), which were most of every launch test. What is left of the test is one whole pass that
launches a stub session; the environment rule inside it was never what cost the seconds. Unlike seams 9 to 11, the
plan's seconds here were the right kind (a rule seam retires a whole test), but they were stale.

## What stays true without building it

The rule is still checked in a whole pass by row 4 at 5.75 s alone. Nothing in this re-read found the rule wrong or
untested; the seam was a cost seam, and its cost is now under the bound.
