# SEL-351: filing 59574dfc is answered: the spec check knows whether recall reaches a session, and its test counts the sessions it waits for

**Status:** proposed
**Author:** `seldon cc return`, 2026-12-27, for factory FAC-707 (79cc9d8c), which answered factory:59574dfc (AD-036-R16).
**Returns:** factory:79cc9d8c-c7be-43b5-960f-052c09bd3fb9 (FAC-707)
**After:** factory:79cc9d8c
**Spend:** est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own. No qc.spend_points is stored in this project's seldon.yaml, so this constant stands for the class `return` (SEL-225).
**Network:** none beyond git.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Parts:** A 1.00.
**Exclusive:** no
**Touches:** docs/evidence/sel351/

factory:59574dfc (59574dfc) was filed into factory; factory task FAC-707 (79cc9d8c) answered it. This task is that answer's return, filed by the answering task rather than pasted by hand (AD-036-R16).

## What landed, and where

- The answering task: `factory/cc_tasks/2026-12-27_FAC-707_filing_59574dfc_is_answered_the_spec_check_knows_whether_recall_reache.md`.
- Its RESULT: `factory/cc_tasks/2026-12-27_FAC-707_filing_59574dfc_is_answered_the_spec_check_knows_whether_recall_reache_RESULT.md`. Read it in full before starting.
- The commit: factory@4f2a0cb3252d8ca160e83083f14300dec68feff2 (on main).

## What seldon does with it

**(a) What factory carries, by the filing's items**

1. **Spec check: carried,** in `spec/factory_spec.yaml` (component `context_manager`) and `scripts/spec_probe.py` (`context-key`, `context-called`). It reads `dispatch_launched.context`. It does not check `recall.top_n`, `record_include` or `recall_listed`: those are seldon's own recall, which moves to the context manager later in DN-029's order.
2. **Flowsheet: carried,** by FAC-430: the block "The context manager" and `site/context_manager.html`, from `scripts/context_manager.py readings`. Not shown there: questions put to the operator whose answer was on record, and failure-class repeats per 100 launches.
3. **Lessons and dispositions stay two things.** A lesson is text given to a session. A disposition in `scripts/lessons.yaml` says how a kind of failure was closed: 24 of the 44 by a rule, 12 accepted as they are, 7 by a filing and 1 by a template. Most hold nothing a session could act on at the moment it fails. Lessons are on `site/context_manager.html`, dispositions on `site/lessons.html`. One that would help a session becomes a lesson through `seldon decision lesson`, as LESSON-002 and LESSON-003 did.
4. **The failure-repeat rate: not carried.** The failure classes page shows repeats by class, not the rate per 100 launches. No later reading depends on that rate now.

**(b) How a coordinator thread gets its guidance**

- **Any thread can call the `context-manager` tool,** which gives the guidance for the moment it names. It is installed for the desktop app and Claude Code.
- **In Claude Code, hooks call it without being asked (FAC-525),** but only one of the three is in place on this machine: at start and resume. The hooks for each message and after a compaction are not in his settings.
- **What is left of your plan item 7:** the hook gives guidance and lessons, not the handoff briefing (`seldon go --brief`) or a search of the record. A thread still runs those itself.

**Three things only seldon can change**

1. **LESSON-004's scope.** It names seldon only, and 91 of the 93 refused sessions were elsewhere. Its text also describes the old refusal, "too complex to verify", which no session met in these 14 days.
2. **The two-minute limit.** Consider setting `BASH_DEFAULT_TIMEOUT_MS` in the launch environment. I did not test it, and a command that hangs would hang longer.
3. **The 30-second limit on the call.** Most of the time goes on registers that hold no lesson: 30 of 39 seconds in one reading on a loaded machine. Reading only registers with a lesson in them is factory's to fix, and better than a longer limit.

## Part A: apply it

The RESULT says what was applied, and what was not. The merge's evidence is this project's own gate (AD-034-R26), not a check of the RESULT's presence.

If applying it shows something wrong, missing or not as the answer says, file the task or issue that carries the finding, or name the one that already does, under a `## Filed` heading in the RESULT. A finding left only in a RESULT is read by no one (SEL-284).
