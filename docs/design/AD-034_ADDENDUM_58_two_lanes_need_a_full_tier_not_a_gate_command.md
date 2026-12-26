# AD-034 ADDENDUM 58: two lanes need a full tier, not a gate command

**Date:** 2026-12-26. **Status:** Accepted. Decided in the task that builds it, SEL-319
(`cc_tasks/2026-12-26_SEL-319_filing_247702c1_is_answered_a_project_whose_full_gate_is_its_scheduled.md`). The operator may
override it afterwards.
**Adds:** AD-034-R77, AD-034-R78.
**Amends:** the `gate_command` row of the settings table in AD-034 section 5 ("required above 1: the re-gate has nothing to run
otherwise"), by R77; AD-034-R5 ("never resolved by the dispatcher"), by R78, for one file.
**Reads, does not amend:** AD-034-R16 and R38 as amended by SEL-266 (the record, and `at: scheduled`); AD-037-R9 (the opt-in).
**Code:** `seldon/core/dispatch.py` (`_load_parallel_config`, `lanes_refusal`); `seldon/commands/dispatch.py` (`parallel_hold`);
`seldon/commands/dispatch_worktree.py` (`_merge`, `_superseded_lines`); `seldon/core/worktree.py` (`rebase`);
`seldon/core/gate_record.py`.
**Tests:** `tests/test_two_lanes_on_a_scheduled_record.py`.
**Evidence:** `docs/evidence/two_lanes_on_a_record/` (`replay.md`, `red_loader.txt`, `red_ledger.txt`, `every_block_loads.txt`).

## 1. Why

The loader refused two lanes to any project with no `gate_command`, so that a branch rebased over an overlapping change always
has a gate to run. Since SEL-266 a project's scheduled record can be its full gate, and such a project may not declare a
`gate_command`. So squiddy could write no block with two lanes (filing `247702c1`).

Two lanes then met a second stop, which one lane seldom shows. Squiddy's sessions commit a line to the record's ledger. The
later of two such branches conflicts with main at the ledger's end, and the round blocked it `rebase_conflict`.

## 2. Prior art

### External

- **RFC 6962, one sequencer**, as squiddy DN-052 section 2 (d) reads it: one party extends an append-only log, and a fork is
  refused and never merged. *Followed:* a line written after anything but main's last line does not reach main. The RFC was
  not read again; its successor, RFC 9162, is held in seldon's biblio graph and the search below returned it.
- **Kung and Robinson 1981, optimistic concurrency**, as SEL-315 cites it: work is validated at the end and done again when
  it lost. *Followed:* the later branch gates again. From SEL-315's citation; requires verification against a held copy.
- saved receipt: e56831d95dfe44bc

  By the lines the search printed, only RFC 9162 is about an append-only log.

### Internal

- SEL-266 Part B: `gate_record_rule.full_tier` is the one reading of what runs a full plan. *Followed:* the loader asks it.
- squiddy DN-057 R-252: "A branch line chained onto any other line is never merged; the tip that would carry it is recorded
  again" (as `squiddy/kitpass.py` states it). *Followed*, by the round and no longer by hand.
- AD-034-R27: the round already drops event lines main holds. *Followed* for the form: what is dropped is on record.
- AD-034-R7: append-only files merge by union. *Followed where it can be:* a ledger declared `merge=union` keeps both lines.
  A hash chain cannot be merged so.
- saved receipt: a90147aa908e42aa

## 3. Rulings

- <a id="AD-034-R77"></a>**AD-034-R77. Above one lane a project needs a full tier, not a gate command.** The loader refuses `dispatch.max_parallel` above 1 only where nothing runs a full plan: no `gate_command`, and no `gate_record` with `at: scheduled` (`gate_record_rule.full_tier`). A record with `at: merge` and no gate command is not a full tier. Two full tiers are refused as before. At one lane, `seldon dispatch status` asks the loader whether the project's own block would load at two, and names the refusal beside whatever else holds the project.
- <a id="AD-034-R78"></a>**AD-034-R78. A branch's line in the gate record's ledger gives way to main's, and its tip is recorded again.** Where the record is the full tier, and a rebase conflicts in the ledger and in no other file, and the branch only appended to it, the merge round keeps main's ledger. It writes the branch's lines whole, with the tip they stood on, to a `gate_record_lines_superseded` event, and it re-gates the rebased tip in full, so the tip gets a line of its own after main's last. A conflict in any other file, or a branch that changed older lines, blocks as AD-034-R5 says. The ledger is what the gate wrote and not the task's work, so nothing of the task's is resolved.

## 4. What follows from it

- **The cost is one more full gate** for the later of two branches that both carry a line: about 35 to 90 minutes for squiddy's
  kit pass, by its runs of 2026-12-18 to 12-26. Such a gate is not a scoped one, because the line it replaces was a full pass.
- **It is bounded** by `merge_attempts`, as every other round is.
- **It holds at one lane too,** where main's scheduled run records while a session with its own line works.
- **No project's count changes.** Each project still opts in under AD-037-R9.

## 5. What to watch

`gate_record_lines_superseded` events in squiddy's store, and finishes blocked `rebase_conflict` whose only file is
`kit/ledger/passes.jsonl`. Predicted for squiddy's first week at two lanes: 0 of the second.
