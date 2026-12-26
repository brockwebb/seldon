# Two lanes in a project whose full gate is its scheduled record: what the merge round does

**Written:** 2026-12-26, SEL-319. **Read by:** `tests/test_two_lanes_on_a_scheduled_record.py`, which is the replay: each row is one of its tests.

The scratch project has `gate_record.at: scheduled`, no `gate_command`, `max_parallel: 2`, one slice, and a record command that
keeps a hash chain as squiddy's ledger does. One pass launches two stub sessions. Each waits until the other has started. Passes,
supervisors, git and the merge round are real; no model is called. The loader's check was changed first, or nothing would launch.

| Case | What gated each tip | Merge round as it was | Now |
|---|---|---|---|
| no shared file | a scoped gate each; the record never ran | both merged | both merged |
| main changed a file the second task changed | the second tip was gated again after its rebase (`regate`) | both merged | both merged |
| both gates full, both lines written before either merged | the record, once for each tip | **the second blocked** `rebase_conflict` on the ledger | both merged; the second tip was recorded again |
| each session committed its own line, as squiddy's do | a scoped gate each | **the second blocked** the same way | both merged; the second tip was recorded once |
| the same with a ledger declared `merge=union` | a scoped gate each | both merged, both lines kept | the same |

## Was the hypothesis refuted?

No. It would be if a rebased tip reached main with no gate run, or blocked for want of one. Neither happened: the re-gate had
something to run in every case.

The two blocks were not for want of a gate. Git could not merge two lines added at the end of one file (`red_ledger.txt`).
The task asks that such lines are neither lost nor a block, so the round was changed (AD-034-R78). After it main's chain is
whole, and the line that gave way is in a `gate_record_lines_superseded` event.

## How often this would come up in squiddy

- In its log since 2026-12-18, 45 commits changed `kit/ledger/passes.jsonl`; 5 were main's scheduled run, the rest came from task branches.
- In the same days, 8 merge gates were full. Six took 0 s, because the session's own line already covered the tip.
- So a line on the branch is squiddy's habit (its DN-062 R-267), and two tasks that both change its kit would have met this.

## What it does not show

- No real kit pass was run, and no squiddy checkout was used, as the task asks.
- The load of two kit passes at once on this machine was not measured.
