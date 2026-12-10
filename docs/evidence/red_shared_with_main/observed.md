# SEL-163 step 1: what a red at the merge gate records, and what AD-034-R42 reads (before this change)

Read on main at `9f748bb4` (2026-12-09), files `seldon/core/gate_plan.py` and `seldon/commands/dispatch_worktree.py`.
Line numbers are main's.

## What a red records

The merge round (`dispatch_worktree._merge`) blocks `regate_red` in two places:

- `dispatch_worktree.py:2309`, the re-gate after a rebase over main's change to a file the branch changed:
  `blocked("regate_red", overlap, gate=gate, attempt=attempt)`.
- `dispatch_worktree.py:2372`, the round's own evidence gate when no evidence stood:
  `blocked("regate_red", [], gate=gate, attempt=attempt, evidence_gate=True)`.

`gate` is `_gate`'s return (`dispatch_worktree.py:2051-2056`): `{ok, exit_code, timed_out, log_path, tier, reason,
seconds, gate_run}`, plus `main_red` (the closure the plan applied) when one held. The `dispatch_finished` record's
`merge` is `{reason, files, gate, attempt[, evidence_gate]}`. CTAI-078's block (critical-thinking-ai, event
`6c73c57b`, 2026-12-05T01:03:51Z) is exactly that:

```
"merge": {"reason": "regate_red", "files": [], "gate": {"ok": false, "exit_code": 1, "timed_out": false,
          "log_path": "logs/dispatch/2026-12-05_CTAI-078_....gate.log", "tier": "full", "reason": "no_slices",
          "seconds": 1473.441, "gate_run": "ea2ec96d-..."}, "attempt": 1, "evidence_gate": true}
```

So a block records:
- **not** the failed test files: they are only in the `gate_run` record the block names (`failed_files`, parsed from
  pytest's short summary by `gate_plan.parse_output`);
- **not** the base it ran on (main's tip at the rebase): only the `gate_run` record holds `base`;
- **not** what the branch changed: `merge.writes` is written only on a merged finish (`dispatch_worktree.py:2437`);
- **not** `main_red`: `merge["main_red"]` is set only on the merged path (`dispatch_worktree.py:2446`), never on a
  block;
- **no class** of the red: main's, the branch's, or neither (filing `a3998de4` ask 1).

## What R42 reads

AD-034-R42 (ADDENDUM 16, register record 00438): "A task blocked `regate_red` whose merge recorded `main_red` (main's
newest scheduled run was red at the base it rebased onto) is redriven by the pass once a later scheduled run on main is
green; ... never redriven by this rule a second time." Its addendum: "**Accepted, not built** ... A follow-up task
builds it". SEL-065's RESULT records it as "Ruling, no code". No code in `seldon/` reads it: `grep -rn "R42"` names only
AD-038-R42 and AD-036-R42 sites, and `seldon/core/redrive.py`'s `AUTO_REDRIVE_REASONS` holds
`check_unrunnable_wrong_tree, database_unavailable, interrupted, usage_limit`, not `regate_red`.

Had it been built as ruled, it could not have fired:
1. Its input, `merge.main_red`, is never written on a block (above).
2. The round's closure is read only where slices are declared: `red = GP.main_red(...) if GP.declared(...) else None`
   (`dispatch_worktree.py:2191`).
3. `main_red` needs a red **scheduled** run, and `scheduled_due` returns None unless slices are declared
   (`gate_plan.py:437`, "Only where slices are declared"). critical-thinking-ai, squiddy and factory declare none;
   filing `3d50239c` counted 0 scheduled runs in each.

## Consequence

Every `regate_red` waited for a hand: the after-action report's 215 hours of finished work waiting over an hour (N2),
and CTAI-078's 16.9 h on a main that was green again at 03:13Z. The replay (`replay.md`) counts what the change below
would have done over the same records.
