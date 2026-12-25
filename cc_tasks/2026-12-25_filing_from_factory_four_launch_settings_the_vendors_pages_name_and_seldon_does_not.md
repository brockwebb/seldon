# Filing from factory: four launch settings the vendor's pages name and seldon does not

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** Desktop thread FCT-40, from factory `docs/evaluations/2026-12-25_opus-5-6-setup-guide.md`.
**Exclusive:** no
**Touches:** docs/evidence/launch_settings/

## What was read

Claude Code's documentation on 2026-12-25 (pages named in the evaluation). Seldon's code was searched for each name; four are absent from `seldon/`.

1. **The Stop hook's block cap.** After eight Stop-hook blocks in a row with no tool call, the CLI ends the turn anyway (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Seldon's Stop gate is a Stop hook. Squiddy's REVIEW-015-F1 was blocked ten rounds on 2026-12-25, so sessions do reach this region.
2. **The account fallback.** A session can be moved to another model when the account lacks the named one, with no chain configured. `CLAUDE_CODE_DISABLE_MODEL_ACCESS_FALLBACK=1` turns it off.
3. **Nothing may wait on a prompt.** In `bypassPermissions` some calls can still ask or be denied. `--permission-prompts none`, or `permissions.denyInsteadOfPrompting`, makes them a denial and the turn goes on.
4. **Fast mode.** With it on in user settings, new sessions can start on Opus 5.5.

## What factory asks

Say for each whether seldon's launch already covers it another way, from the code and one real session log. Where it does not, set it at the launch, with a test. For item 1, say what the gate records when the cap ends a turn, and whether a session has ever been let through that way.

The operator has said a silent change of model is a stop and an alert for him, not a notice.
