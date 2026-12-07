# SEL-174R ADDENDUM 02: land the code with the parameter off; do not switch it on in seldon.yaml in this task

**Date:** 2026-12-06 22:10 EST. **Authored by:** factory coordinator, Desktop thread FCT-17 (filed on SEL-174 two minutes before FCT-18 re-filed that task as SEL-174R; carried here unchanged by FCT-18 so the session that runs SEL-174R reads it).

This addendum overrides Part B step 2's last sentence ("Switch it on for seldon at the starting value") and nothing else.

## What was observed

SEL-171 merged at 21:36 EST with the code that reads `dispatch.gate.coverage_map` and, in the same merge, a `seldon.yaml` that sets it. Seldon's dispatcher runs from a promoted release, not from the checkout. The running release (c73a75ec) read the new `seldon.yaml`, did not know the value, and raised `DispatchConfigError` in `load_dispatch_config` on every pass (02:42Z, 02:47Z, 02:52Z; `logs/seldon_dispatch.log`). The release step that would have promoted the new code runs after the configuration is loaded (`seldon/commands/dispatch.py`, `dispatch_once`), so the pass could never reach it. The line was dead for 20 minutes until the coordinator put the old value in the working file for one pass, uncommitted, and restored it from HEAD after the promotion to b576053e.

## What this task does instead

1. Build the budget as the task and ADDENDUM 01 say, **off unless the parameter is set**, and merge it with `seldon.yaml` unchanged for that key.
2. Do not add the parameter, or any other key or value the running release does not already accept, to `seldon.yaml` in this branch.
3. Put the switch-on in the RESULT as a ready step: the exact lines for `seldon.yaml` and the starting value with its range from ADDENDUM 01. The switch-on is its own small change, made after the dispatcher's log shows the release that contains this code was promoted. The hypothesis, the experiment and the monitoring of ADDENDUM 01 are still done here, with the parameter set only inside the tests and the experiment.

The cause itself (a configuration value can land before the release that understands it) is SEL-176's to remove.
