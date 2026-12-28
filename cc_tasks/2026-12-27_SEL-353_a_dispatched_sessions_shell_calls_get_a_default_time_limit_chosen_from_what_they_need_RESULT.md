# RESULT: SEL-353, seldon's sessions get five minutes for a shell call that names no limit, up from two

**Date:** 2026-12-28. **Outcome:** done, Part A.

**The limit is set to five minutes, for seldon's own sessions only.** Of the 277 calls that stopped at two minutes in 14 days, 142 later ended by themselves or were waits with a fixed length. Five minutes would have covered 124 of those. One was run again and never finished. The other 134 cannot be told, because the session moved on.

**Whether it helps is not known yet.** The logs show that the calls would have ended, not that sessions will go better. That is read 14 days after the release, and seldon alone has too few sessions to settle it.

Recall used: none

**Failure class:** none (no class holds a shell call that stops at the CLI's default limit)

## What was done

1. **The setting works.** On CLI 2.1.358, a 20-second command was stopped at 5 seconds with `BASH_DEFAULT_TIMEOUT_MS=5000` and finished without it. Two calls on Haiku 5.5, about $0.002 in all.
2. **What the calls needed** was read from the logs already on disk. I checked 37 of the 277 readings by hand: the counts hold up, but single times are rough.
3. **Five minutes, not ten.** Ten would cover 15 more calls, but a call that never ends would hold its session eight more minutes instead of three.
4. **The key** is `dispatch.session_shell_timeout_s` in `seldon.yaml`, from 1 to 600 seconds. It is checked when the file is loaded. Without it nothing changes, and the operator's own setting stands. The ten-minute maximum is not raised.

The reasoning, the costs and the commands to repeat the count are in `docs/evidence/shell_limit/decision.md`.

## For factory

**DN-029 can go on: the limit is set, in seldon only.** The answer to "does it help" is still open.

- **To set it in factory:** add `session_shell_timeout_s: 300` to the `dispatch` block of its `seldon.yaml`, once a release carrying SEL-353 is running. Before that release the key does nothing. I changed no other repository.
- **It would make the reading worth more.** On CLI 2.1.358 seldon had 26 sessions with a timed-out call, 4 of them with a second. The other repositories had 107, 35 of them with a second.
- **The number to watch** is that share, 71 of 229 (31%) over all versions. The change is refuted if it, or the median length of a session, is not better 14 days after the release. Run your `count.py` for the new window, then `docs/evidence/shell_limit/baseline.py` on its output.
- **One risk to look for:** 37 of the stopped calls were waits written to last just under two minutes. Sessions may start writing waits of just under five.

## Checked

- The new tests failed first (10 of 14), then all 14 passed.
- Ten neighbouring test files on the launch, its environment, the configuration and the release step passed, 173 tests. The whole suite was not run.
- The first stop gate was red, 1 of 220: the new test reads the launchers' source as text and was not declared in `gate.coverage_map.source_readers`. It is declared now, as SEL-254's test of the same launchers is.
- The release now running (`3a026776`) loads `seldon.yaml` with the new key, so merging it does not stop the dispatcher.

## Files outside Touches

None.
