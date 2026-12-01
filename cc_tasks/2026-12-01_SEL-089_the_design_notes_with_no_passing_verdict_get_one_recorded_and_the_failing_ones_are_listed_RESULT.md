# RESULT: SEL-089, the design notes with no passing verdict get one recorded, and the failing ones are listed

All 139 notes the launch census listed now have a recorded verdict for their current bytes: 87 PASS and 52 FAIL, with
0 errors and none waived. Each verdict was recorded in the note's own repository's ledger. The 52 failures are more
than five, so step 4 filed one verdict task in each of the five repositories that hold failures: SEL-094, SQ-169,
HB-262, AR-003 and FAC-168.

Recall used: seldon:AD-036-R37, seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT.
- R37 governs the task: a missing verdict is produced by running the receipts the note already carries, and a FAIL is
  recorded, never waived.
- SEL-082 is the shape of the filed tasks, through `seldon/core/verdict_work.py::render` (SEL-088), widened to a list.
- AD-036-R10 and R4 were read and followed as the task states them (the verify commits in the note's repository). They
  did not change the approach.

Spend: 162,404 tokens by `seldon dispatch part-complete --part A` (wall 6,182 s), against the 0.6M estimate.

## Census at launch (ADDENDUM 01)

`PYTHONPATH=. python scripts/sel084/census.py ../../../..` was saved as `docs/evidence/sel089/census.json`. Its
`no_gate` list was empty, so the path was right. It listed **139** notes: seldon 57, squiddy 32, hazbrief-mcp 26,
ai-readiness-kg 13, critical-thinking-ai 6 and factory 5. That is one fewer than the addendum's 140, because a factory
note was verified in between.

## Part A

**Step 1.** `scripts/sel089/verify_all.py <checkouts dir> --census <json>` runs one `python -m seldon prior-art verify
--json <note>` per unit, with the note's repository as the working directory. All tunables are in
`scripts/sel089/verify_all.yaml`. The script refuses to run in three cases, exits 2 and names the cause:
- a listed repository has no checkout at `<dir>/<name>` (ADDENDUM 01 item 3);
- the census found no gated repository (item 2);
- a listed note is missing.

**Step 2, the run under the checkpoint plan.**
- The unit key is `repo \x1f note \x1f sha256`. Rows are appended to `verify_checkpoint.jsonl` and fsynced. A unit
  whose verify returned different bytes is recorded as an error, never as that key's verdict.
- Pilot (5 units): 51.5 s per unit. Projected 115 min at 1 lane, against a 300-min ceiling.
- After 24 units the rate fell to 0.77 units/min, because each AD-036 addendum re-verifies its 20 siblings. The run was
  then switched to 3 lanes, with one repository per lane and notes kept in order within each repository:
  - Only the runner was SIGKILLed. The verify it had in flight (AD-036 ADDENDUM 08) was allowed to finish before the
    restart.
  - The restart skipped the 24 units already checkpointed.
  - That one note therefore has two PASS events in seldon's ledger. Both are for the same bytes, so this does no harm.
- Total wall clock: about 91 min (22:17 to 23:48 UTC), 0 model calls and 0 errors.
- The stdout of both runs is in `docs/evidence/sel089/run_stdout.txt`. `verify_progress.log` is gitignored (`*.log`),
  and its lines are the same as that file's.
- Limit: the wall-clock ceiling is measured per invocation, not summed across resumes. The two runs totalled about
  1.5 h against 5 h, so the ceiling was never close.

**Step 3.** `docs/evidence/sel089/verdicts.md` is rendered by `scripts/sel089/render_verdicts.py`. It lists each
repository's passes with their ledger event ids, and each failure with its problems exactly as verify printed them.

| repository | listed | pass | fail |
|---|---|---|---|
| seldon | 57 | 54 | 3 |
| squiddy | 32 | 19 | 13 |
| hazbrief-mcp | 26 | 4 | 22 |
| ai-readiness-kg | 13 | 0 | 13 |
| critical-thinking-ai | 6 | 6 | 0 |
| factory | 5 | 4 | 1 |

What the failures are:
- **There is no `## Prior art` section, or no External or Internal subsection,** in 42 of the 52: all 22 in
  hazbrief-mcp, all 13 in ai-readiness-kg, 2 in squiddy, 2 in seldon (errata) and factory's DN-010. The cause is
  structural:
  - c14 judges an addendum by its own path.
  - `verify_note` reads an addendum together with its sibling addenda (`addenda_of`), but not with its base note.
  - So a base note's section never counts for its own addenda.
- **Squiddy's other 11 fail on malformed or unrebuildable library receipts.** Examples are `rows off-topic (...)`, and
  release `99984ba3…`, which "cannot be rebuilt" because its `index:` block changed. In 5 of the 11, the bad receipt
  is in a *sibling* addendum (DN-043 ADDENDUM 03, DN-042 ADDENDUM 04). One bad receipt in a committed addendum fails
  every sibling's verify.
- **Seldon's AD-032 ADDENDUM 01** has an `### External` subsection with no receipt in it.

**Step 4, filed with `seldon cc file`.** Each task is in the SEL-082 shape, with one part per 5 notes or fewer, and its
spend is 0.55M per note, the `verdict_work` basis:
- seldon **SEL-094**, `7fcf79f7`: 3 notes, 1.65M.
- squiddy **SQ-169**, `52d6771f`: 13 notes, 7.15M. It says that a receipt failing in a sibling addendum cannot be
  cleared by a new addendum, and that the session stops and names the ruling it needs if the repository has no erratum
  mechanism.
- hazbrief-mcp **HB-262**, `9e9a562e`: 22 notes, 12.1M.
- ai-readiness-kg **AR-003**, `022d8a1c`: 13 notes, 7.15M.
- factory **FAC-168**, `4b8d16c6`: 1 note, 0.55M.

Every filed task tells its session two things:
- Committed addenda are immutable (AD-036-R7), so prior art is completed through a NEW addendum.
- Because an addendum's verify reads its siblings, one new addendum per family can complete every member of that
  family.

The filings went wrong once. hazbrief-mcp first registered **HB-261** (`cc55ca85`) with `**Parts:** A 5, B 5, …`,
which is note counts rather than shares. Seldon's registration refused the same header as `parts_undeclared`, and
hazbrief-mcp's did not. AD-038-R11 does not let an addendum supply a header, so I re-filed the task as HB-262, which
carries a `Supersedes:` line, and ran `seldon task supersede cc55ca85 --superseded-by 9e9a562e`.

## What is left open

- **Ledger lines that are not committed yet.**
  - Some verifies could not commit their lines in squiddy and factory (`lease_held`, then `dirty_before_this_run`) or
    in hazbrief-mcp (`git_commit_failed`).
  - At 23:5x UTC, squiddy still had `governed/ledger/events.jsonl` modified. Hazbrief-mcp's and factory's lines had
    been committed by the dispatcher's reconcile pass.
  - The verdicts are on disk in each primary checkout's ledger, which c14 reads. The standing dispatcher commits the
    leftovers (AD-038-R1), as it did for the others.
  - The registrations of SQ-169, AR-003 and SEL-094 also warned `store_dirty_before_registration`, and that same
    reconciler settles those.
- **For the decision owner (not decided here).** 42 of the 52 failures come from the rule that an addendum is verified
  without its base note. When an addendum only amends its base's rulings, this rule asks it for prior art it was
  never written to carry. The filed tasks work within the rule by writing new addenda. Changing the rule would be an
  AD-036 amendment, and this task may not make one.
- **Red proof.** The kill-and-resume test was written together with the script, not before it. It does assert both
  properties: each completed unit's stub call count is 1, and the checkpoint equals the one from an uninterrupted run.

## Acceptance

- `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel089"`: 5 passed.
- `test -f docs/evidence/sel089/verdicts.md`: passes.
- `test -f docs/evidence/sel089/verify_checkpoint.jsonl`: passes.
- pyflakes is clean on `scripts/sel089` and the test.

No note's text was edited, no refused task's file was edited, and no verdict was waived.
