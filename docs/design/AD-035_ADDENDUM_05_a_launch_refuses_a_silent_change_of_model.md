# AD-035 ADDENDUM 05: a launch refuses a silent change of model

**Date:** 2026-12-29. **Status:** Accepted. Decided in the task that builds it, SEL-361
(`cc_tasks/2026-12-28_SEL-361_filing_44f81a01_is_answered_four_launch_settings_the_vendor_s_pages_na.md`), from factory's filing
`44f81a01`. The operator may override it afterwards.
**Amends:** AD-035-R6 (Amendment 05.1). No new ruling.
**Code:** `seldon/models.py` (`ACCESS_FALLBACK_OFF`, `model_refusal`); `seldon/commands/dispatch.py` (`_launch_cmd`,
`_model_receipt`); `seldon/commands/dispatch_worktree.py` (`_finish_unmerged`).
**Tests:** `tests/test_a_launch_names_the_four_settings.py`.
**Evidence:** `docs/evidence/launch_settings/readings.md`.

## 1. What was wrong

When the vendor refuses an account the model a session names, the CLI can pick another and go on. The receipt caught that only
after the other model had done the work. The operator has said a silent change of model is a stop and an alert.

## 2. Prior art

External, read 2026-12-29: code.claude.com/docs/en `model-config` ("When a model is not available to your account"), `env-vars`,
`headless` ("Turn off permission prompts in unattended runs"), `fast-mode`, `hooks` ("Stop input"). Internal: AD-035-R6 already
turns off the CLI's other switch, the classifier's (`switchModelsOnFlag: false`); LOOP-001 (AD-034 ADDENDUM 04) left the Stop
hook's cap to the CLI on purpose.

## 3. The ruling, as amended

<a id="AD-035-R6-SEL-361"></a>Amendment 05.1, of AD-035-R6: Every launched process, and every probe that writes the lock, shall carry `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` over any inherited value, so that a model the vendor refuses this account ends the request and is never replaced. When a dispatched session ends on that refusal, its receipt shall carry `refused` with the model and the status, and the block, the kept record and the notification shall name the model as `model_unavailable`. The comparison of the served model with the requested one stands unchanged.

## 4. What follows from it

- **A session whose model is refused does no work.** It exits 1, the task is blocked `session_failed: model_unavailable: ...`
  naming the model, and it waits for a person. It is not relaunched.
- **A refused probe leaves the lock as it was,** with the warning `ensure_fresh` already gives. Without the switch, a named model's
  probe or a family's could have been answered by another model.
- **Who carries it.** It is in `launch_spec`'s `env`, so every caller that lays that over its child's environment has it.

## 5. The other three settings

- **`--permission-prompts none`** is on the dispatcher's command line, for tasks and OODA sessions. No session was ever seen to
  wait; this states what was true by default. The permission mode still decides every other call.
- **Fast mode** is not named. A `-p` session takes it only from its own `--settings`, which seldon never gives it.
- **The Stop hook's cap** stays the CLI's. Four sessions ended at it and none was merged on a gate that had not passed.

## 6. What to watch

`dispatch_finished` records whose `model_receipt` has `refused`: each is a model this account lost. The switch's own effect has
not been seen, because no model the account is refused was at hand to ask for.
