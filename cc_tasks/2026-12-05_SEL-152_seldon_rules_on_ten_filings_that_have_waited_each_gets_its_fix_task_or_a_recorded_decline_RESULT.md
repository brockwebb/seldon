# RESULT: SEL-152, seldon rules on ten waiting filings: four get fix tasks, two are fixed already and closed, four are ruled fix and stay open

- `7e62621f`: fix (refuse `foreign_spec_modified` at the editing branch's merge; the Prior art advice names the addendum route). SEL-168 `40ce083c`.
- `4a5a4b5f`: fix, not yet filed (four-task limit; recall already reaches cited ids, but not paths, test files or reason codes). Open.
- `46a80497`: fixed already. SEL-134 `67bf01a4`, commit `166c7a02`. Closed.
- `dc4c5ad8`: fix (the breaker is read only from the CLI's own record; transport is classed `interrupted` first). SEL-165 `774ce354`.
- `6414b62a`: fix, not yet filed (four-task limit; the cost is a false warning, and no work was lost). Open.
- `cdeb2ec7`: fix (a private `mkdtemp` basetemp is removed whole; nothing under `pytest-of-<user>` is removed). SEL-166 `21c38a01`.
- `c5d8f1b8`: fix, not yet filed (four-task limit; one instance, closed by hand in SEL-129). Open.
- `61723744`: fix (the finish records unrunnable checks and opens their huddle; a leading `!` is refused). SEL-167 `befda1af`.
- `56845f7b`: fixed already. SEL-130 `67bfa8c1`, commit `5f157984` (AD-036-R44, R45). Closed.
- `c9b931e4`: fix, not yet filed (four-task limit; factory FAC-240 names the state; neither repository in it is launching). Open.

**Task:** SEL-152 (`631290e7`). **From:** factory OODA-303, on two `filing_unanswered` episodes.
**Branch:** `worktree-velvety-tumbling-haven`, based on main at `6703611f`. **Addenda:** none (no
`*SEL-152*ADDENDUM*.md` exists).

Recall used: seldon:2026-12-02_SEL-105_seldon_rules_on_seven_waiting_filings_each_gets_its_fix_task_or_a_recorded_decline_RESULT

- SEL-105's RESULT gave the form: rulings with the id8 in each heading, and a "fix, not yet filed" ruling that carries
  its design and expected Spend. Registration's `--allow-untracked` commit is also from there.
- SEL-131's, SEL-137's and SEL-140's RESULTs, and the four DEAD END branches (SEL-144, 145, 146, 147), were read for
  the filings they might answer. None changed the approach. SEL-146's every-project shell refusal is named in filing
  8's ruling as the path a leading `!` will take.

Spend: 160,289 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 778.7 s), against the 1.3M estimate.

## Part A

- **Rulings:** `docs/evidence/filing_rulings_2026_12_05/rulings.md`. It has one section per filing, with its id8 in
  the heading, what was read on main at `6703611f`, the ruling and its reason, the prior art, and for a decline or a
  closed filing what would reopen it.
- **Evidence for filing 4:** `docs/evidence/filing_rulings_2026_12_05/breaker_reading.py`, with its output in
  `breaker_reading.txt`:
  - in seldon's logs, the breaker string sits in 63 `user` records and 3 `assistant` records;
  - it sits in no `result` or `system` record, and in no plain line;
  - five `dispatch_finished` records are `classifier_breaker`.
- **Search for work that already answers each filing:**
  - every id8 and stem was searched in `cc_tasks/`, in this worktree and in the primary checkout;
  - `git log` was read for each function a filing names;
  - the named code was read on main.

  Two filings were already answered:
  - SEL-134 closes filing 3, by the filing's own second form;
  - SEL-130 removes filing 9's hold and verdict work.

  None of the other eight was answered. The partial work found is named in the rulings: SEL-072 and AD-034-R26 for
  filing 8, SEL-138 and SEL-129 for filing 7, and SEL-040's `interruption.classify` for filing 4.
- **Fix tasks:** four, each registered and committed by its registration:
  - SEL-168: 0.35M;
  - SEL-165: 0.3M;
  - SEL-166: 0.25M;
  - SEL-167: 0.35M.

  Each carries `**Answers:**` and its filing's id8 and stem. All are under the 1.8M bound. They were sized from the
  actuals in fourteen SEL RESULTs of 2026-12-04 and 05 (75k to 306k). Registration printed the class: 499 build
  tasks, actual median 196k, 80th percentile 318k. The estimates are 1.28 to 1.79 times that median.
  - SEL-168 was written as SEL-164. `seldon task number SEL` gave 164 at the start, and another checkout took it
    before registration. Registration renumbered it under AD-038-R18, and the rulings name SEL-168.
  - SEL-165's first registration was refused `network_undeclared`: a prose Network header does not parse. It now
    declares `allowlist: code.claude.com, docs.claude.com`. That allowlist is used only if no log holds the CLI's own
    breaker record.
- **Why these four:** by harm measured in the filings.
  - Filing 1: 11 merges were blocked, two of them after 1.8 h and 1.97 h of work.
  - Filing 6: one gate lost 802 tests, and every pytest session on the machine is exposed.
  - Filing 4: a finished session was not resumed. In seldon's own logs, no `classifier_breaker` reading is shown to
    have come from the CLI's record.
  - Filing 8: ten gates passed on unrunnable checks with no signal, and there are 6 shell-form records.
- **Ruling questions answered in the fix tasks:**
  - Filing 1 takes item 3, widened, and declines items 1 and 2: Touches is the agreed write set, and supersede and
    re-file is the amend path.
  - Filing 6: a private basetemp, removed whole.
  - Filing 8: no new merge stop, because R26 already blocks the no-gate case.
- **Closed:** `seldon task close 46a80497` and `seldon task close 56845f7b`. Each note names the fixing task and its
  commit, and what reopens the filing. Both walked proposed → completed.

Acceptance: `test -f docs/evidence/filing_rulings_2026_12_05/rulings.md` and `grep -q <id8>` for all ten id8s each
passed in this worktree.

## Not done, and for later

- Filings `4a5a4b5f`, `6414b62a`, `c5d8f1b8` and `c9b931e4` stay open, ruled fix. Each ruling carries its design and an
  expected Spend (0.3M, 0.15M, 0.25M and 0.25M or less), so the next check-in can file them without re-reading. Filing
  5 (`6414b62a`) is the cheapest. Filing 7 (`c5d8f1b8`) is the one whose recurrence silently leaves a filing open.
- No code changed. Nothing was deleted, no process was signalled, and no `for_operator` item was written.
