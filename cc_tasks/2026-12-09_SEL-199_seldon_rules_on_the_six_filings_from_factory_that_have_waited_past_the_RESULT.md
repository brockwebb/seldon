# RESULT: SEL-199, seldon rules on six waiting factory filings: two get fix tasks, two are fixed already and closed, one's fix is already filed, one is ruled fix and stays open

- `4f82a76a`: fix (line 66 quotes Sugimori et al. 1977 p. 555 in its own words; section 3.2 points at factory's verdict file). SEL-200 `1fdc95bb`.
- `3131b993`: fix, not yet filed (two-task limit; a display gap, the pass decides correctly). Open; design in the rulings file.
- `4da8d355`: fixed already for questions 1, 3 and 4 (SEL-181 `dd9173cf`, SEL-186 `380b8f43`, AD-041 seams SEL-184 to SEL-196, SEL-163 `c6a5772e` held); question 2 declined (AD-036-R6). Closed.
- `6471562e`: fixed already. SEL-149 `535afb34`, SEL-153 `306407d5`. Closed.
- `d5747148`: fix, filed already as SEL-161 `b7498272` (held by the operator). Open until its return.
- `f8637fd8`: fix (the arm is renamed `--graphs`, `prior_art.graphs`, `graph receipt:`; old receipts verify for all time). SEL-201 `f577432d`.

**Task:** SEL-199 (`ca3f1870`). **From:** factory OODA-339 change 5, on the `filing_unanswered` episode for `4f82a76a`.
**Spend:** 159,535 tokens at the Part A boundary (`part_complete`, wall 820 s), against an estimate of 0.5M.
**Branch:** `worktree-compressed-jingling-pudding`, based on main at `cebf56a3`. **Addenda:** none (no
`*SEL-199*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-05_SEL-152_seldon_rules_on_ten_filings_that_have_waited_each_gets_its_fix_task_or_a_recorded_decline_RESULT, seldon:2026-12-05_SEL-149_a_filing_whose_commit_did_not_happen_leaves_no_registered_uncommitted_file_and_the_cause_of_factorys_dirty_tree_of_2026_12_05_is_confirmed_first_RESULT

- SEL-152's RESULT and rulings file gave the form.
- SEL-149's RESULT, with SEL-153, is what filing 4 is closed on.

## What was done

- Ruled on all six filings in `docs/evidence/filing_rulings_2026_12_09/rulings.md`. There is one section per filing,
  with its id8 in the heading, what was read, the ruling and its reason, and what would reopen it.
- Registered two fix tasks, filing 1's first:
  - SEL-200 (`1fdc95bb`, 0.1M), commit `95a733fa`;
  - SEL-201 (`f577432d`, 0.8M), commit `b848351c`.
  Each names its filing's id8 and stem and carries `**Answers:**`, the cost-manager premise, `**Exclusive:** no`, a
  `**Touches:**` with no `cc_tasks/`, and a `**Failure class:**` line. The factory lookup found no class for either
  filing.
- Closed `6471562e` and `4da8d355` with `seldon task close`, each note naming the commits and tasks. Both walked
  proposed to completed.
- Changed no code and no decision record. Edited no factory file. Lifted no hold.

The second fix-task slot went to filing 6 and not to filing 2:
- filing 6 carries the operator's own ruling, and factory's DN-021 step R6 waits on it;
- filing 2 is a silent record of a correct decision.

Filing 2's design and Spend (0.3M or less) are in its section, so the next check-in can file it without re-reading.

## Acceptance

All seven checks pass: the rulings file exists, and `grep -q` finds each of the six id8s in it (run in this worktree
before the commit `23aa3859`).

## For factory

- **Filing 5 (`d5747148`).** SEL-161 is its fix, but names it only in prose, so the age watch keeps holding it. When
  the coordinator lifts SEL-161's hold, an ADDENDUM to SEL-161 that carries `Answers:` with the filing's stem lets the
  age watch read it as answered.
- SEL-161 answers the filing only if factory's `gate_command` stops importing seldon's editable main.
  `pip show seldon` on 2026-12-09 still gives `Editable project location: /Users/brock/GitHub/seldon`.
- `cc_tasks/2026-12-06_SEL-160_...` is an unregistered earlier copy of SEL-161 that names the filing's stem. It is not
  a task in the graph. Factory may want its reader to ignore it.
- **Filing 6 (`f8637fd8`).** `scripts/fac75_library_search.py` is renamed after SEL-201 lands (DN-021 step R6).
  Squiddy's `library` graph rename does not wait on SEL-201, and SEL-201 does not wait on it.
- **Filing 3 (`4da8d355`).** It is closed on SEL-181's second lane, SEL-186's budgeted gate and the AD-041 seams. It
  reopens if SEL-181's seven-day reading (due about 2026-12-15) is not below the 7.5 h wait-median baseline.
- **Filing 2 (`3131b993`).** It stays open for the next check-in, with its design in the rulings file.
