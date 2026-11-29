# AD-037 ADDENDUM 07: a declared Part whose checks no station would run is refused, the andon keeps a branch off main, and what holds parallel dispatch is said

**Date:** 2026-11-29. **Status:** Accepted. Implemented by SEL-065
(`cc_tasks/2026-11-29_SEL-065_seven_open_filings_about_the_dispatchers_launches_merges_and_stations_are_answered.md`).
**Answers:** factory `b251a249` (a Part heading with no separator is not found, and the Stop gate passes it with zero
checks), factory `294f6326` item 2 (a session that pulled the andon was merged and completed), factory `bd6d853d`
(the stations' positive-number check passes `.nan` and `.inf`), factory `5cf5bdaf` items 2 and 3 (nothing says
parallel dispatch is held by a station).
**Extends:** AD-037-R1 and R22 (the Part reading), AD-037-R6 (d) (the andon), AD-037-R9 (the parallel hold).
**New:** AD-037-R24, R25.
**Code:** `seldon/core/stations.py` (`_PART_HEADING_RE`, `unowned_checks`, `parts_section_refusal`,
`parts_registration_refusal`, `stop_gate`, `load_stations_config`); `seldon/commands/dispatch_worktree.py`
(`launch_andon_stops`, `SESSION_STOPPED`, `finish_session`); `seldon/commands/dispatch_stations.py` (`stop_command`);
`seldon/commands/dispatch.py` (`parallel_hold`, `dispatch status`, `_pass`).
**Tests:** `tests/test_sel065_seven_filings.py`.

## 1. Evidence

1. **CTAI-023's checks were run by nobody.** critical-thinking-ai CTAI-023 declares `**Parts:** A 1.00.` and heads
   its Part `## Part A`, with nothing after the name. `_PART_HEADING_RE` required one of `: . — -` after the name, so
   `part_section` returned None. Its Stop gate (`stop_gate` `6acce116`) recorded `section_found: false`, `checks: []`
   and `verdict: pass`, and the merge round blocked it as `ungated`. Registration had not refused it. A scan of every
   November task file in six repositories (seldon, factory, squiddy, hazbrief-mcp, critical-thinking-ai and
   aacps-ai-policy; `/tmp/sel065/parts_scan.py`, run 2026-11-29) found 456 with a valid Parts header. In 54 of them,
   `part_section` finds no section for some declared Part, and 11 of those 54 have the bare heading. Most of the other
   43 name their Parts in prose and carry no `check:` line at all. So refusing every missing section would refuse files
   that lose nothing. The defect is narrower: a check that no found Part section owns.
2. **AP-08's andon went to the wrong store.** aacps-ai-policy AP-08's session ran `seldon dispatch stop` from its
   worktree at 01:16:57Z ("SEL-060 not merged ... Redrive after the merge"). `stop_command` wrote to `Path.cwd()`, the
   worktree's own event store. The dispatcher's finish reads the primary's store, so it never saw the stop: it recorded
   the Stop gate's pass (no check), merged the branch and completed the task at 01:17:40Z. The stop reached the
   primary's store only through that merge (it sits after the `stop_gate` line in aacps' store, out of timestamp
   order). The task was then `completed`, and `seldon dispatch redrive` refused it. Station stops (`line`) never hit
   this, because their failing checks already fail the Stop gate.
3. **IEEE 754.** `float('nan') <= 0` is False, so `.nan` passed `v <= 0`; `.inf` passed too. A non-finite
   `spend_ceiling_factor` makes every ceiling non-finite, and the spend ceiling stops binding without an error.
4. **The parallel hold was readable only in code.** `stations_live()` reads `{"a": true, "b": true, "c": true, "d":
   true, "worktree": false, "all": false}`. `qc.parallel_opted_in` returns False before it reads any record, and
   neither `seldon dispatch status` nor the pass's refusal said why.

## 2. Prior art

### External

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory.

- **Fail-safe defaults** (Saltzer and Schroeder, 1975), as AD-034-R26 already reads them: an absent check denies. A
  check that no station runs is an absent check that looks present.
- **Jidoka and the andon cord** (Ohno, *Toyota Production System*, 1988), AD-037-R6 (d)'s source. When the line is
  stopped, what is on it does not ship, and the stop waits on nobody. A stop that a later station can skip past is not
  an andon.
- **IEEE 754-2019 §5.11.** NaN is unordered with every value, so a range check written with `<=` lets it through. The
  standard practice is to test finiteness first (`math.isfinite`, C's `isfinite`).
- **Robustness for the heading** (RFC 9413 on Postel's principle): R24 accepts one more unambiguous form, a Part name
  alone on its line. It does not guess at `## Part A and B`.

### Internal

- AD-037-R22 (SEL-058) added the second marked form to `part_criteria`. R24 covers the heading that form sits under.
- AD-034-R25 (SEL-042) already refuses a hard-stopped session: `launch_hard_stops`, outcome `hard_stopped`. R25 is
  the same treatment for the andon, read from both stores.
- AD-038-R4: `part-complete` from a linked worktree writes to the primary's store. `stop` now does the same, through
  the same `_session_tree`.

## 3. Rulings

- **AD-037-R24. A Part's heading is `#`-marked `Part <name>` followed by `:`, `.`, `—` or `-`, or by the end of its line; a task file whose declared Part has no section while the file carries `check:` criteria no found Part section owns is refused at registration (`parts_section_missing`), and a Stop gate whose declared-complete Part has no section while such checks exist fails on it, naming them.**
  A declared Part with no section and no orphaned check loses nothing, and is not refused (the 43 files of section 1).
  The refusal applies wherever the Parts gate applies (`qc.parts_baseline`). The Stop gate's failure is like any
  failing check, under the same ceiling and no-progress rules.
- **AD-037-R25. A launch on which an andon was pulled (`session_stop` of kind `andon`, by the session or the operator) is never merged or completed: its finish is `session_stopped`, the task is blocked with the stop's reason, and `seldon dispatch redrive` can run it again; the stop is read from the primary's store and from the branch's committed store, and `seldon dispatch stop` run from a linked worktree writes to the primary's.**
  Station stops (`line`) are left to the Stop gate, where their failing checks already refuse the end, so a kept
  branch blocked `stop_gate_unpassed` keeps its regate path.

Two smaller changes need no ruling. Each enforces a decision already held:

- `load_stations_config` refuses a non-finite value for the five positive-number keys, with the same
  `StationsConfigError`.
- AD-037-R9: `seldon dispatch status` prints a `parallel` line saying what holds parallel dispatch. It names the
  station(s) not live while one is not. While all are live and no record opts the project in, it says one written now
  takes effect. When opted in, it says so. The pass's `parallel_not_opted_in` refusal carries the same `held_by` and
  `stations_not_live`. The worktree station's own work is a task of its own (SEL-065's RESULT names it).
