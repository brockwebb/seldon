# RESULT: SEL-129, the factory filing SEL-110 answered is closed by its return

**Task:** SEL-129. **Answers:** seldon:2026-11-30_filing_from_factory_a_check_that_names_an_environment_variable_never_runs
(filing `8f17ed37`, with its ADDENDA 01 and 02). **Date:** 2026-12-04. **Part:** A. No addenda existed
(`ls cc_tasks/ | grep SEL-129` lists the base task only).

Recall used: seldon:2026-12-02_SEL-110_registration_refuses_a_check_that_holds_shell_syntax_it_runs_without_a_shell_RESULT, seldon:2026-12-03_SEL-122_sel110s_finished_work_lands_from_its_kept_branch_after_the_network_cut_its_session_off_before_the_result_was_committed

- SEL-110's RESULT gave what landed and its two exempt forms; SEL-122's gave the replay commits and that SEL-110's
  suite was not re-run on the rebased tree.

Spend: est. 0.3M tokens; actual not read by this session (the dispatcher records it).

## What was done

1. Read SEL-110's and SEL-122's RESULTs, and factory's DIAG-010 RESULT (read only), which diagnosed the same class.
2. SEL-110's RESULT: `Spend: SPEND_LINE` (line 16) now reads its task file's estimate, 0.6M tokens, and says the actual
   was not recorded because the network cut the session off.
3. This RESULT, with its `## For factory` section.
4. `seldon cc return` on this task file, exit 0; its output is in `docs/evidence/sel129/return.txt`. It filed factory
   FAC-258 (`cc_tasks/2026-12-04_FAC-258_the_factory_filing_sel_110_answered_is_closed_by_its_return_since_sel.md`,
   task `185e84ca`, registered by factory commit `fa6a6079`), sequenced after this task (`seldon:d1615917`). It
   printed `filings_close_at_merge`: the filing `8f17ed37` stays open until this task merges, and the dispatcher's
   finish closes it then (SEL-111). This session did not close it.

Acceptance (run in this worktree before the commit):
- `check: test -f docs/evidence/sel129/return.txt`: exit 0.
- `check: grep -q "^## For factory" <this RESULT>`: exit 0.
- `check: grep -q check_needs_shell seldon/core/stations.py`: exit 0.

No code changed, so the suite was not run; the merge gate decides.

## What landed on seldon's main for the filing

- **Commits:** `8a7a6b79` (SEL-110's code, replayed by SEL-122 from `1a462158`) and `b134b610` (SEL-110's and SEL-122's
  RESULTs). SEL-110's code reached main at 2026-12-04T00:17:37Z (2026-12-03 19:17 local).
- **The refusal:** `check_needs_shell` (`seldon/core/stations.py`: `CHECK_NEEDS_SHELL`, `shell_syntax`,
  `check_shell_refusal`). Registration refuses a `check:` (Part, Acceptance or bare) or a `premise: ... | check:`
  whose meaning needs a shell, since a check runs by exec with no shell (`stations.check_argv`). The reader names, per
  POSIX Shell Command Language §2.3: an unquoted operator (`& | ; < > ( )`), a parameter, command or arithmetic
  expansion or a backtick (unquoted or inside double quotes), and an unquoted glob (`*`, `?`, a closed `[...]`). The
  filing's `$SELDON_PRIMARY_CHECKOUT` (base), its bare list operator (ADDENDUM 01) and its glob (ADDENDUM 02) are each
  refused. Registration only: the dispatcher does not re-read a registered task (`static_checks(registration=False)`).
- **Its two exempt forms:** a quoted character is never named, and the `-c` script of a shell (`sh`, `bash`, `dash`,
  `zsh`, `ksh`) is never named, so `sh -c "..."` with the whole command quoted is the form that runs.
- **The decision:** AD-037-R24 amended (`docs/decisions/register/00510_seldon-ad-037-r24_amend.yaml`).
- **Known gaps** (SEL-110's RESULT): tilde, an assignment prefix, an unquoted `#`, and a leading `!`. DIAG-010 found
  the `!` form at factory FAC-228's Stop gate and filed it to seldon
  (`cc_tasks/2026-12-04_filing_from_factory_a_stop_gate_whose_part_had_no_check_that_ran_says_pass_and_nothing_announces_it_and_a_leading_bang_still_registers.md`).
  That filing is not answered here.

## One departure from the task text

The task asks factory to move both dispositions "from `filing` to `fix`". factory's `scripts/lessons.yaml` has no
`fix` type: its types are `rule` (code lands it or refuses it), `template`, `filing` and `accepted`
(`lessons.yaml:74-76`), and DIAG-010 says the same. Registration now refuses the line by code, so the section below
asks for `rule`. DIAG-010 did not edit the configuration, so the move is still factory's to do.

## For factory

**Model:** primary
**Spend:** est. 0.15M tokens. Basis: two entries in one YAML file, one recount, one RESULT.
**Network:** none

0. Check that the code is on seldon's main: `grep -q 'def check_shell_refusal' ../seldon/seldon/core/stations.py`.
   If it fails, stop and say so in the RESULT.
1. In `scripts/lessons.yaml`, change the two dispositions `check_unrunnable:bad_option` and
   `check_unrunnable:missing_file` from `type: filing` to `type: rule` (the file has no `fix` type; `rule` is "code
   lands it or refuses it"). Their ref cites seldon SEL-110 (`8a7a6b79`, on seldon's main 2026-12-04T00:17:37Z):
   registration refuses `check_needs_shell` for a check that names a `$NAME`, an operator or an unquoted glob. Set
   `since: "2026-12-04"`, the first whole day it held. Drop `reopen`, which a rule does not carry. Keep the old ref's
   text in a comment, as the file does for replaced entries.
2. `check_unrunnable:missing_file`'s ref also names causes SEL-110 does not refuse: CTAI-033R/R2's true absence after
   a stopped rebase, and SEL-045R's missing `.env` in a worktree (not recurred since 2026-11-24). Say so in the new
   ref, so a recurrence from those causes is not read as SEL-110 failing.
3. Recount (F-047 item 3): run the lessons build and record, for each of the two kinds, the events in the window
   before `since` and after it, as a rule is recounted. Write the counts into the RESULT.
4. Nothing else. Registration now refuses such a check, so no factory template change is asked. FAC-237 (DIAG-010's
   boundary finding) is factory's own and is not part of this return.
