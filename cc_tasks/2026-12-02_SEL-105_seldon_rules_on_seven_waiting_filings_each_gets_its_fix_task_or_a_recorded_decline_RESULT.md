# RESULT: SEL-105, seldon rules on seven waiting filings: four get fix tasks, three are ruled fix and stay open

- `8f17ed37`: fix (refuse a check that holds shell syntax at registration; no expansion). SEL-110 `a11a308e`.
- `3cbec494`: fix (completion needs the merged launch's Parts; a return closes its filings at the merge). SEL-111 `835dbacc`.
- `dd54e2e6`: fix (the sweep removes a finished task's directory and keeps its branch; ancestry tests only the branch). SEL-112 `d0cedd1b`.
- `2aa30e8a`: fix, not yet filed (four-task limit; no harm while squiddy keeps its absolute path). Open.
- `56b7439a`: fix, not yet filed (four-task limit; last case 2026-11-04). Open.
- `0ce7f383`: fix, not yet filed (four-task limit; the Bash half needs a documentation read that `Network: none` forbids). Open.
- `a16f4a24`: fix (a pass whose opt-in does not count runs at one lane and records it, rather than refusing). SEL-113 `a0f91444`.

**Task:** SEL-105 (`2913a3ed`). **From:** factory OODA-198, on seven `filing_unanswered` episodes (factory FAC-186).
**Branch:** `worktree-cozy-spinning-ember`.

Recall used: seldon:2026-11-29_REVIEW-003_review_879_changed_lines_of_seldon_code_merged_since_fe88fb5c_RESULT, seldon:2026-11-29_SEL-072_merge_evidence_is_judged_on_the_argv_the_runner_executes_and_the_stations_smaller_review_003_findings_RESULT, seldon:AD-036-R17

- REVIEW-003 F-01 and SEL-072 judge merge evidence on the executed argv. That set filing 1's ruling: a refusal, not
  an allowlist expansion that would give a check a second meaning.
- AD-036-R17 is the rule SEL-111 Part B amends: a return closes the filings it answers.
- MODEL-002's RESULT did not change the approach.

Spend: 169,146 tokens by `seldon dispatch part-complete --part A` (wall 864 s), against the 0.9M estimate.

## Part A

- **Rulings:** `docs/evidence/sel105/rulings.md`. It has one section per filing with its id8 in the heading, what was
  read on main at `1c017448`, the ruling and its reason, and the prior art named.
- **Search for work already answering each filing:** every id8 and stem searched in `cc_tasks/` and `docs/`, `git
  log` since 2026-11-29, and the code each filing names. None of the seven is fixed on main. Partial work is named in
  the rulings:
  - SEL-086's `parallel_findings` readings, for filing 7;
  - SEL-065's `_with_producer_wait`, which makes a return wait but still closes the filings, for filing 2;
  - QC-002's strict count, for filing 5;
  - SEL-072, SEL-076 and SEL-107's evidence readers, and `ooda._SHELL_SYNTAX_RE`, for filing 1.
- **Fix tasks:** four registered, each committed by its registration. Each carries `**Answers:** seldon:<filing
  stem>` and the filing's id8, as SEL-106 does:
  - SEL-110 0.6M;
  - SEL-111 0.6M;
  - SEL-112 0.45M;
  - SEL-113 0.5M.

  All are under the 1.8M bound. The basis is `stations.session_tokens` on seldon's own dispatch logs, plus the
  reference class registration printed: 377 build tasks, actual median 226k, 80th percentile 351k. SEL-110 was
  registered before that class was printed. Its 0.6M is 2.65 times the class median, and a registered spec cannot be
  corrected (AD-038-R48), so it stands. The other three were trimmed toward the class before they were registered.
- **Why these four:** by harm measured in the filings:
  - filing 7 stopped all of factory's dispatch for 57 minutes;
  - filing 2 recorded work as done that is not on main;
  - filing 3's 37 GB is what stops work at the disk floor;
  - filing 1 cost six sessions.

  The three left open each carry their design in their ruling, so the next check-in can file them without
  re-reading. Expected Spend: filing 4 0.3M or less, filing 5 0.3M or less, filing 6 0.8M or less.
- **Declined, closed:** none. No `seldon task close` was run, because no filing was fixed already or declined.

Acceptance: `test -f docs/evidence/sel105/rulings.md` and `grep -q <id8>` for all seven id8s each passed in this
worktree.

## Not done, and for later

- Filings `2aa30e8a`, `56b7439a` and `0ce7f383` stay open, ruled fix, for the next check-in to file.
- The overlapping filing `2026-12-02_filing_from_factory_a_pass_that_cannot_read_its_opt_in_...` is not answered.
  SEL-113 does half of its item 1. Its items 2 to 4 need their own ruling.
- Filing 3's local re-measurement (`git cherry` over seldon's 21 worktrees) timed out at 120 s. The ruling uses
  factory's FAC-122R table instead. SEL-112 step 4 measures seldon's own trees with a dry run.
- No code changed. No worktree was removed, no file was deleted, and no `for_operator` item was written.
