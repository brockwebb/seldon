# SEL-353: a dispatched session's shell calls get a default time limit chosen from what they need

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-27. **Authored by:** SEL-351, from factory FAC-707's answer to filing 59574dfc.
**Governing:** AD-036-R16 (the return this came from); factory DN-029, amendment of 2026-12-27.
**Prior art:** internal: `docs/evidence/sel351/readings.md`; factory `docs/evidence/recall_at_the_point_of_use/h1.md`. External: Claude Code's headless page, held at `factory/corpus/inbox/claudecode_headless_docs.md:130`: `BASH_DEFAULT_TIMEOUT_MS` raises the default limit.
**Failure class:** none (no class holds a session's shell call that stops at the CLI's default limit) | seen before: recurring, 186 sessions in the two weeks to 2026-12-07 and 229 in the two to 2026-12-27 | cause: a call that sets no limit stops at the CLI's default of two minutes, and seldon's launch sets none (record: docs/evidence/sel351/readings.md) | change: removes the cause if step 2 shows the calls would have finished | sfv: none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. A reading, not a stop. Basis: judgment: one environment name, its configuration key and a reading of logs already on disk.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/core/dispatch.py, seldon.yaml, tests/test_a_session_is_given_its_default_shell_limit.py, docs/evidence/shell_limit/
**Premises:**
- premise: seldon's launch does not set the limit | check: sh -c "! grep -rq BASH_DEFAULT_TIMEOUT_MS seldon/" | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the tdd and fixing-a-fault skills.

## Why, in plain words

In 14 days, 229 of 964 dispatched sessions had a shell call run out of time, and 71 of them had it happen again. 277 of the 346 calls had set no limit and stopped at the default of two minutes. Claude Code has a setting that raises it. Nobody has tested whether that helps: a call that hangs would only hang longer.

## Part A

1. **Confirm the setting works** on the CLI version the launches run. Start one short `claude -p` session with the limit set to a few seconds and a command that outlasts it, and one without the setting. Two calls at most, on the cheapest model in the registry. If it has no effect, record that and stop at step 5.
2. **Find what the calls needed.** For each call in the last 14 days that stopped at the default, find whether the same session ran the same command again with a longer limit or detached, and how long it then took. `docs/evidence/sel351/reread.py` finds the calls. Report how many finished, in what time, and how many never did. Say how many cannot be told.
3. **Choose the value from step 2,** before writing code, and state what it costs: the extra minutes a hung call would hold a session, by the share that never finished. Leave the default alone if most would not have finished; record why, and stop at step 5.
4. **Red first, then set it.** A key in the `dispatch` block of `seldon.yaml`, validated at load, laid into the session's environment where `HEADLESS_ENV` is. An unset key changes nothing. A value in the operator's own environment is overridden only when the key is set.
5. **Write the decision** in `docs/evidence/shell_limit/decision.md`, with the number to watch: the share of sessions with a second timed-out call, 71 of 229 (31%) now. The change is refuted if that share, or the median length of a session, is not better in the 14 days after the release. The count moved from 2% to 35% of sessions across CLI versions, so compare sessions on one version only.

Factory's DN-029 waits on this answer, set or not. Put it under `## For factory` in the RESULT.

Acceptance:
- `check: test -s docs/evidence/shell_limit/decision.md` passes.

## What not to do

- Do not raise the CLI's maximum limit; only the default.
- Do not change another repository's `seldon.yaml`.
- Do not run the whole suite; the merge gate selects.
