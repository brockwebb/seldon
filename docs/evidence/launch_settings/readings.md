# Four launch settings: what covered each before this task (SEL-361, Part A)

Read 2026-12-29 on CLI 2.1.358, the version the lock names. The vendor's pages were fetched that day from
code.claude.com/docs/en. Counts are in `counts.txt`, from `capped.py` (the stores, 3 s) and `logs.py` (every kept log, 17 s)
over the 12 repositories that keep dispatch logs.

| Setting | Covered before? | Now |
|---|---|---|
| The Stop hook's cap | Yes. A capped ending is not merged as it stands | Left alone |
| The account fallback | Only after the session had run | Switched off at the launch |
| A prompt nobody answers | Yes, in every kept log | Named at the launch as well |
| Fast mode | Yes. A `-p` session ignores a saved setting | Left alone |

## 1. The Stop hook's cap

**Four sessions ended at the cap, of 2,838 with a Stop gate. None was merged on a gate that had not passed.**

The page (hooks, "Stop input"): after eight blocks in a row with no tool call, "Claude Code overrides the next block and ends
the turn". The CLI then exits 0 with an ordinary `success` result.

What seldon holds then: the last `stop_gate` record says `block`. `_gate_reading` reads that as not passed, and the finish is
`stop_gate_unpassed`: blocked, worktree kept, no merge.

| Session | Refusals | Finish | Later |
|---|---:|---|---|
| seldon PA-002, 2026-10-20 (`175ab9d7`) | 22 | `stop_gate_unpassed` | Merged the same day, after a pass ran the failing check again and it passed |
| icsp_notebook ICSP-019, 2026-12-14 (`a8db62a1`) | 27 | `session_stopped`, it had pulled the andon | Not merged |
| factory DIAG-028, 2026-12-14 (`20519714`) | 12 | `stop_gate_unpassed` | The failing check was the project's gate, red on main. Merged after main was repaired and the merge gate passed |
| squiddy REVIEW-015-F1, 2026-12-25 (`6b67c507`) | 10 | `stop_gate_unpassed` | Run again three times, failed each time, not merged |

**Telling a capped ending from the gate's own.** The gate's own ends on verdict `no_progress`; a capped one ends on `block`.
The store alone cannot tell the cap from a kill or a lost network after a refusal, which also leaves `block` last. The session's
log can: the CLI writes a `notification` whose `key` is `stop-hook-block-cap`. All four logs hold it, and no other kept log does.

**One gap, not seen.** The gate refuses once over a passing verdict to ask for an unrecorded Part. A cap at that moment would
leave `pass` last. `capped.py` counts those refusals too and found none. The merge would still block the task for its missing Part.

## 2. The account fallback

The page (model-config, "When a model is not available to your account"): the CLI can move to another model with no chain
configured, when the vendor refuses the one named.

- **Did the receipt catch it?** Yes, once the session had ended. One own turn on another model makes the finish `model_substituted`:
  blocked, not merged, and the operator is notified with that word.
- **What it did not do.** It did not stop the swap. The other model did the whole task first.
- **Seen in the logs?** No. SEL-346 found no kept launch with a swap.

## 3. A prompt nobody answers

**No kept log shows a session that asked or waited**, in 3,230 launches.

- `AskUserQuestion`, `EnterPlanMode` and `ExitPlanMode` were offered in none of 3,170 `init` records, and none was called.
- There is no `control_request`, the record by which the CLI asks a host.
- Calls that would have asked were refused and the turn went on: 312 in the results' `permission_denials`. Many are the CLI's
  own check on `rm`, which holds in `bypassPermissions` too.

This holds because the launch names no permission host. `--permission-prompts none` says the same thing outright, and keeps it so
if a host is ever added.

## 4. Fast mode

**A dispatched session does not take fast mode from a saved setting.** The page (fast-mode): in `-p`, start the session "with
fast mode in its `--settings` value". Seldon's `--settings` never names it.

- All 3,155 kept results say `fast_mode_state: off`, reason `sdk_opt_in_required`.
- The operator's own settings do not turn fast mode on, so those logs alone do not show what a saved `true` does. Call 1 below does.
- A second guard: the page says new sessions start on Opus 5.5 only when the default or the `opus` alias would pick the model.
  Every launch names its model by id.
- The receipt would catch a change of model. It would not catch the same model billed at fast mode's price.

## The three calls (CLI 2.1.358, 2026-12-29)

| Call | Result |
|---|---|
| 1. Haiku 5.5, `"fastMode": true` saved in the project's settings, `--permission-prompts none`, the fallback switch on | Answered by Haiku 5.5. Fast mode `off`, `sdk_opt_in_required`. The flag was accepted, mode still `bypassPermissions` |
| 2. A model id that does not exist, fallback switch unset | 404, `model_not_found`, exit 1, no model used |
| 3. The same, switch set to 1 | The same as call 2 |

**What the calls do not show.** Calls 2 and 3 ended alike, so an id that does not exist does not start the fallback, and the
switch's effect was not seen. That needs a real model this account is refused, and there was none to name. The switch
is set on the page's word (CLI 2.1.285 or later) and because its name is in the 2.1.358 binary. Call 1 used Haiku, which has no
fast mode; the reason given was the missing opt-in, not the model.
