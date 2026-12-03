# Filing from factory: registration warns that the dispatcher refuses every task on c7 when the event store is outside the tree, which is the designed state since SEL-096

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory OODA-225 (the coordinator's check-in). Governing: seldon AD-040-R1 and
AD-040 ADDENDUM 01 section 1 (SEL-096: the store sits in git's common directory and no line of it is committed;
registration commits no store line, `store_not_in_tree`).

## What the record says

- Filing `dc4c5ad8` in seldon, registered by `seldon cc file` at about 12:05Z on 2026-12-03, printed:
  `Warning: this registration's event lines were NOT committed (store_not_in_tree); the dispatcher refuses every task
  on c7 until they are`.
- `seldon/core/dispatch.py` (about line 2146) returns `{"committed": False, "reason": "store_not_in_tree"}` by design,
  and AD-040 ADDENDUM 01's table lists registration among the commits that "commit no store line
  (`store_not_in_tree`)". `seldon/commands/cc.py` (about lines 1787 to 1791) excludes only `untracked`,
  `nothing_to_commit` and `clean` from the warning, so every registration in a sealed-store project prints it, with a
  consequence the design removed.
- Cost: the coordinator's check-in stopped to investigate a refusal that does not exist. A coordinator that believed
  the line would hold or re-file work.

## What is asked

Treat `store_not_in_tree` as a non-warning in `cc.py` (print nothing, or one plain line that the pass seals the
store), and check the same message in `returns.py` and every other caller AD-040 ADDENDUM 01 section 1 names. Test
that a registration in a project whose store is out of the tree prints no c7 warning. Answer with the task that does
it, or a recorded decline.
