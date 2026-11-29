# AD-038 ADDENDUM 19: a renumbered task carries its own references to the new number, and a Desktop write left uncommitted is reconciled after a quiet period

**Date:** 2026-11-29. **Status:** Accepted. The R18 amendment is implemented by SEL-066
(`cc_tasks/2026-11-29_SEL-066_seven_open_filings_about_filing_governed_commits_the_reconciler_and_the_cost_dashboard_are_answered.md`).
R50 is accepted and **not built** in SEL-066: the task's governing line builds no fix that needs a decision none held.
SEL-066 also builds AD-038-R49 (ADDENDUM 18 §3) as its ADDENDUM 01 directs, with R49's statement unchanged.
**Answers:** factory `8a575457` (a task renumbered at filing keeps its old number inside its own acceptance check),
factory `b4951088` item 1 (the reconciler leaves a Desktop session's design note on c7).
**Amends:** AD-038-R18. **New:** AD-038-R50.
**Code (the R18 amendment):** `seldon/core/ooda.py` (`rereferenced`, called by `repair`).
**Tests:** `tests/test_sel066_part_a_filing_governed_commits_and_protected_paths.py`
(`test_a_renumbered_task_carries_its_new_number_into_its_own_checks_and_addendum_glob`, red on the base tree).

## 1. Evidence

1. **A renumbered task cannot pass its own check.** factory's coordinator filed `2026-11-27_SEL-059_recall_is_measured_...md`
   minutes after a squiddy return took SEL-059. Registration retried under R18 and registered it as SEL-060, changing
   the file name and the title line, which is all R18 says. Line 42 of the registered file still checked
   `cc_tasks/2026-11-27_SEL-059_recall_is_measured_..._RESULT.md`, a path no session would write, and line 21 told the
   session to read `*SEL-059*ADDENDUM*.md`, which matches the other task's addenda. SEL-060's session wrote its RESULT
   under the new name and was landed; the defect is in the rename, not that task.
2. **A Desktop write left uncommitted still stops every pass.** factory OODA-030 recounted the dispatcher's
   `stuck:dirty_tree` records whose first path is under `cc_tasks/`, `docs/`, `handoffs/` or `issues/`: three episodes
   of a session's governed write left uncommitted before 2026-11-04, when `seldon commit-governed` became the rule, and
   three after (hazbrief HB-91, HB-148, HB-230). A rule that depends on each session remembering a command did not
   change the rate.
3. **HB-230's `REGISTER.md` was a race, not a class gap.** Read from hazbrief-mcp's history: the reconciler committed
   register record `00580` at 14:03:29Z (`d25dfe75`); the Desktop session's `seldon decision` then wrote `00581`,
   `00582` and the render; c7 read the tree at 14:03:34Z and named `REGISTER.md` with no reason; the next pass
   committed all three (`1f1a20c7`, 14:08:42Z). The class admits the render; c7 now says a governed path was written
   after the reconcile ran, and `dispatch_stuck` carries each path's reason (SEL-066, no decision needed). The
   14:03 to 15:44 span factory read is c2's: HB-230 also waited on a predecessor.

## 2. Prior art

This task's Network line is `none`, so none of these was fetched for it. They are cited from memory and unverified.

### External

- **Rename refactoring.** Fowler, *Refactoring* (1999; 2nd ed. 2018), "Rename Method/Variable": a rename updates every
  reference that resolves to the renamed thing and nothing that merely shares its text. An IDE's rename does the same
  by symbol, not by string. The R18 amendment takes this split: the old stem (this file's own name) and the old number
  inside a glob word resolve only to this file; a bare `SEL-059` after `number_taken` names the task that holds it.
- **Reconciliation.** OpenGitOps principle 4 (the reconciler applies desired state rather than stopping for a person),
  R1's own prior art. R50 extends the classes R1 reconciles to one more writer, as R23 did for filings.
- **A quiet period before acting on a file.** Watchman's `settle` (the filesystem must be quiet for a configured time
  before a trigger fires) and lsyncd's `delay` (changes are aggregated until a file has been still that long). Both
  keep a tool from acting on a file still being written. R50's quiet period is the same guard.

### Internal

- AD-038-R1 (FRICTION-001): the classes are machine-written governed state. A Desktop session's note is not a machine
  write, so R1 does not admit it and a new rule is needed.
- AD-038-R23 (SEL-025): a consumer's untracked filing is committed by the pass, one commit per filing, because held as
  dirt it refused the queue that would answer it. R50 is the same shape for a Desktop write.
- DESK-001 and SEL-020 (`seldon/core/desktop_commit.py`): `commit_governed` already holds every check such a commit
  needs (the allowlist, the secret scan, the hooks, `draft:` for an unverified note, AD-036-R13).

## 3. Rulings

- **Amends AD-038-R18: `number_taken` renames the file to the allocator's next number (title line too, `git mv` when tracked) and carries the file's references to its own old name to the new one: its old stem wherever it appears (a RESULT path in a check, an addendum name) and the old number inside a glob word (`*SEL-059*ADDENDUM*.md`); a bare occurrence of the old number is left, because after `number_taken` it names the task that holds it.**
  Each carried line is one more `next_number` change in the `registration_retried` record, so the retry line names it.
  The other two rules and the one-retry limit are unchanged.
- **AD-038-R50. The lease holder commits an untracked file under the project's `desktop_commit` allowlist whose modification time is older than a declared quiet period, one commit per file, through `commit_governed` with its refusals unchanged (the secret scan, the hooks, `draft:` for an unverified note); a refusal stays on c7 with its reason.**
  Not built here (SEL-066's governing line). The quiet period is configuration (`reconcile.desktop_quiet_s`), sized
  from the record: a Desktop session writes a note and its register records within minutes (HB-230's three records
  and render landed within five). A tracked file edited in place stays c7's: an edit may be half a session's work,
  and the tool that wrote it can commit it. A follow-up task builds it, with a red test of HB-230's shape (an
  untracked design-note addendum under `docs/design/`) and of a refusal that stays on c7.
- *Erratum (2026-11-29, SEL-069, task bd13a536): AD-038-R50 built.* Statement unchanged. The reconciler's
  `desktop_write` class, last in `CLASSES`, in `seldon/core/reconcile.py` (`desktop_quiet_s`, `_desktop_allowlist`,
  `_commit_desktop_write`), reads the allowlist with `desktop_commit.settings` and `kind_of` (R49's one matcher) and
  commits through `commit_governed` unchanged; `seldon/commands/dispatch.py` (`_reconcile`) prints
  `desktop_write_committed:`. `reconcile.desktop_quiet_s` is in `seldon.yaml` at the code default, 600 s (twice
  HB-230's five-minute span). Tests: `tests/test_sel069_r50_desktop_write_reconciled.py`.

## 4. What this does not change

R18's premise rules and its one retry. R1's classes as built. `seldon commit-governed` stays the Desktop session's
own commit path; R50 is the backstop for a write that was not committed, not a replacement for committing it.
