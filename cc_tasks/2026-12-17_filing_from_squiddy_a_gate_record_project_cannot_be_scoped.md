# Filing from squiddy: a project whose merge gate is a declared pass record cannot have a scoped merge gate or a scheduled pass

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-17. **Authored by:** Claude Code, squiddy SQ-230 Part A step 3 (factory DN-028 section 4.1 item 4). A
report, not a fix: nothing in seldon was changed.

## What squiddy found

Factory DN-028 section 4.1 asked whether seldon's planner scopes a project whose gate is `dispatch.gate_record` and not
`dispatch.gate_command`. Read at seldon `b44dbc6a` (2026-12-17), the answer is no, at three places:

1. **The merge round runs the declared pass for every tip, before the planner is consulted.** In
   `seldon/commands/dispatch_worktree.py`, `_merge`, lines 2580 to 2590: when `cfg.get(GR.CONFIG_KEY)` is set,
   `_ensure_record` (line 2865) runs `gate_record.command` whenever the ledger does not cover the tip
   (`gate_record_rule.must_run`), and blocks the merge when it cannot. The scoped planner (`_gate`, line 2618) is
   reached only when no evidence exists, and only with `dispatch.gate_command` (line 2615 blocks `ungated` otherwise).
   So a squiddy merge that touches any `gate_record.tree_paths` path costs one whole kit pass, whatever it changed.
2. **Slices, a reach table and a budget need `dispatch.gate_command`.** `seldon/core/gate_plan.py`
   `load_gate_config`, lines 239 to 241: "dispatch.gate.slices needs dispatch.gate_command: it is the full tier".
3. **The scheduled run on main needs `dispatch.gate_command`.** `seldon/commands/dispatch_gate.py` lines 318 to 319
   raise "the scheduled run needs dispatch.gate_command, the full tier". Its record is a `gate_run`, not a line in the
   project's declared ledger. squiddy's consumers (DN-043 R-185: a pin moves only to a commit with a recorded pass;
   R-188: an admission whose pinned kit commit has no pass is refused) read `kit/ledger/passes.jsonl` on main, so a
   scheduled run that leaves no ledger line on main is not the pass those rulings need.

A fourth thing, which the planner's forced set cannot express (DN-028 section 4.1 item 2, squiddy SQ-141 Part C.2):
squiddy's one recorded failure that a narrower run would have met was caused by seldon moving under the kit
(`squiddy/kit.yaml` `environment_packages: [seldon]`; each pass line records `environment_pins.seldon.commit`).
`dispatch.gate.coverage_map.forced` is a list of repository paths (`gate_reach.load_map_config`), and a moved
environment package is not one.

What squiddy has decided on its side is in its DN-071 (filed at
`docs/design/2026-12-17_DN-069_what_a_merge_runs_and_when_the_whole_suite_runs.md`): the kit pass becomes the scheduled
run on main and the run before a pin moves; a merge runs the scoped gate. Its replay of 110 merges through
`gate_plan.plan` and its seed check are in `docs/evidence/sq230/`. squiddy's switch task waits on this filing.

## What squiddy asks for

One of these, seldon's choice; squiddy's part stays data in its `seldon.yaml`:

1. **A declared pass record can be the full tier and the scheduled run, not every merge's gate.** For example a key
   `dispatch.gate_record.at: scheduled` (default `merge`, today's behaviour). With `scheduled`: the merge round takes
   the scoped gate from `dispatch.gate` (slices, table, budget) as for a `gate_command` project; a change selection
   cannot vouch for runs the full tier, which is the record command in the task's worktree (its line committed on the
   branch, as `branch_line: commit` does now); and R38's scheduled run on main runs the record command and commits its
   ledger line on main as its own record commit (as SEL-175 commits the reach table), with the red/green closure of
   R39 read from that line's pass field.
2. **Or** `gate_command` may name the record command, and the scheduled run commits on main the line the command
   appended to `gate_record.ledger` (SEL-175's record commit, applied to a declared ledger), so R-185 and R-188 find
   it there.
3. **For the environment package:** a forced condition the planner can read that is not a path, for example
   `coverage_map.forced_environment: [seldon]`, making a plan full when the installed commit of a named package
   differs from the one the newest pass line on main records (`environment_pins.<name>.commit`). Until then squiddy's
   scheduled pass and the pass before a pin moves are what covers it, and DN-071 says so.

None of this asks seldon to change its own gate.
