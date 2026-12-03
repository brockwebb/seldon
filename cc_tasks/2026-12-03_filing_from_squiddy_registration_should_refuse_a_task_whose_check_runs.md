# Filing from squiddy: registration should refuse a task whose `check:` runs the project's declared gate_record command, because the Stop gate runs it after the session's last turn and the line it appends blocks the merge

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-03. **Authored by:** Claude Code, squiddy SQ-177 Part C. A report, not a fix: nothing in seldon was changed.

## What squiddy found

- Three squiddy merges were refused on 2026-12-02 as `uncommitted_changes: kit/ledger/passes.jsonl`: REVIEW-006-F1
  (`28f6ff9e`), REVIEW-006-F2 (`eff2c4f9`) and SQ-172 (`2b86953b`). Each task named
  `python -m squiddy.kitpass record-pass --checkout .` as a Part check. That string is squiddy's declared
  `dispatch.gate_record.command` (`seldon.yaml`). The Stop gate ran it after the session's last turn; it appended a
  line to the tracked ledger `dispatch.gate_record.ledger` names, nobody was left to commit it, and the merge round
  refused the tree (factory filing `9e9e9178`, squiddy `cc_tasks/2026-12-02_filing_from_factory_record_pass_named_as_a_check_writes_a_second_ledger_line_after_the_session_ends_and_review_006_f1_and_f2_are_unlanded.md`).
- squiddy SQ-177 (DN-057 ADDENDUM 01) did what squiddy can:
  - **R-352**: `record-pass` on a commit a recorded pass already covers, read as your `gate_record.coverage` reads it
    (the ledger the commit carries, `tree_paths` as it declares them, the ledger left out, a newer fail differing only
    by housekeeping deciding), prints the pass and writes nothing. A session that committed its own pass is no longer
    blocked by a Stop-gate run of the command.
  - **R-353**: a task's `check:` lines only read; the check for the pass is `python -m squiddy.kitpass status
    --checkout .`. This is a rule authors follow. No mechanism enforces it.
- **What is still open.** A session that skipped its own pass, in a task that still names the command as a check:
  the tip is not covered, so the Stop gate's run is a real run, it appends a line after the session's last turn, and
  the merge is refused as before. Only seldon can close that.

## What squiddy asks for

- **Registration refuses a task whose `check:` command is, or contains, the project's declared
  `dispatch.gate_record.command`.** The refusal names the check line and the ledger the command appends to
  (`dispatch.gate_record.ledger`). squiddy's declared command today is `python -m squiddy.kitpass record-pass
  --checkout .`. `squiddy kit record-pass` and `squiddy.kitpass search-orders` also write (the pass ledger and the
  order readings), so a project-declared list of writing commands would serve better than one string, if seldon
  prefers that.
- Your own filing "the Stop gate judges the tree before its checks run" (2026-12-02, from factory,
  `cc_tasks/2026-12-02_filing_from_factory_the_stop_gate_judges_the_tree_before_its_checks_run.md`) still has no
  task. **Either of the two closes the case SQ-177 leaves open**: registration keeps the writing check out, or the
  Stop gate judges the tree after its checks have run and so sees the line they wrote.

## How squiddy will know it held

- No squiddy task registers with `kitpass record-pass` (or `search-orders`) in a `check:` line, or one that does
  is refused by name. Or the Stop gate reports the uncommitted line before the merge round does.
- No merge in squiddy is refused `uncommitted_changes: kit/ledger/passes.jsonl`.
