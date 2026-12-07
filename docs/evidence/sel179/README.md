# SEL-179 evidence: seldon's two-lane opt-in, measured and stopped at condition 2

Everything here is read-only and cost no model calls. Times are UTC.

| file | what it is | how it was made |
|---|---|---|
| `dispatch_status_2026-12-07.txt` | `seldon dispatch status` from the SEL-179 worktree, about 16:05Z; line 7 is the R9 baseline line | `python -m seldon dispatch status` |
| `flow_7d.md` | the lane's busy and idle hours, per-task waits, shared reds, 2026-11-30T00:00Z to 2026-12-07T16:00Z | factory's `docs/evidence/fac296/seldon_flow_measure.py --since 2026-11-30 --now 2026-12-07T16:00:00+00:00` (FAC-296's instrument, run unchanged) |
| `sensors.py` | the three sensors of SEL-179 step 5, with ADDENDUM 01's load-sensitive list | written here |
| `sensors_baseline_7d.md` | `sensors.py` over 2026-11-30T16:00Z to 2026-12-07T16:00Z | `sensors.py --store <primary>/.git/seldon/events.jsonl --tasks <primary>/cc_tasks --since 2026-11-30T16:00:00Z --until 2026-12-07T16:00:00Z` |
| `prediction.md` | the hypothesis (step 6), written before any change | written here |
| `probe_repo_name.py`, `probe_repo_name_output.txt` | why the opt-in by a record alone fails the acceptance test from a worktree (stop condition 2) | `python docs/evidence/sel179/probe_repo_name.py <worktree>` |

## The stop, in one paragraph

`qc.parallel_findings` names the repository by the parent directory of the `seldon.yaml` it reads, and the portfolio
test `tests/test_dispatch_parallel_held.py::test_every_dispatch_block_in_the_portfolio_is_held_at_one` globs
`SELDON.parent/*/seldon.yaml`. Every seldon session and merge gate runs in `.claude/worktrees/<name>/`, where the
repository reads as `<name>` and the glob reads the sibling worktrees. The probe shows a record scoped `[seldon]`
clearing `max_parallel: 2` at a path named `seldon` and not at the worktree's path. So the test cannot pass where the
gate runs with seldon opted in by a record alone, and once main carried the value every later worktree gate would go
red. SEL-181 fixes the reader and then makes the opt-in.
