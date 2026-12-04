# RESULT: SEL-123, an erratum can correct one receipt line of a committed note, and the verifier judges the correction in its place

**Task:** SEL-123 (`90c866e6`). **Answers:** seldon:2026-12-02_filing_from_squiddy_seven_design_notes_cannot_get_a_passing_prior_art (filing `d14aef34`).
**Branch:** `worktree-partitioned-cuddling-pixel`. **Commits:** `d3c3ea73` (Part A: the addendum, its recorded
verdict's ledger line and the two pending register records, in one commit), the Part B code and tests commit, and
this RESULT with its evidence.
**Addenda:** none were filed for this task.

Recall used: seldon:AD-036-R40, seldon:AD-036-R14, seldon:2026-12-02_SEL-111_a_task_completes_only_on_parts_its_merged_launch_recorded_and_a_return_closes_its_filings_at_the_merge_RESULT

- AD-036-R40: the family read (`verify_note` with `addenda_of`, the base resolution, and errata as members) is where
  the correction is applied. The family's sha256 key covers the erratum, so nothing in the gate changed.
- AD-036-R14: an internal receipt that cites only the AD-036 family reads `self_citation`. So this addendum carries
  internal receipts outside the family as well (seldon's two errata and REGISTER.md). The ADDENDUM 06 receipt stays,
  marked as a self-citation.
- SEL-111's RESULT: SEL-111 is the task that wrote `AD-036_ADDENDUM_24_a_return_closes_its_filings_when_its_task_merges.md`,
  so the number collision below is real. Its `filings_close_at_merge` also means the return filed here closes the
  filing only when this task merges.
- AD-036-R13, R37, AD-038-R16 and AD-034-R19 were read and did not change the approach.

Spend: 185,727 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 1,396 s), against the
0.9M estimate; 209,054 tokens at the Part B boundary (wall 4,035 s, most of it the 42-minute suite).

## What changed

### Part A: the ruling, as an addendum with a passing verdict

- `docs/design/AD-036_ADDENDUM_24_an_erratum_corrects_a_named_receipt_line_and_is_judged_in_its_place.md` makes two
  new rulings:
  - **AD-036-R41**: the correction grammar, and when a correction is honoured or refused.
  - **AD-036-R42**: every substitution is reported, and nothing committed is edited.
- It declines the filing's recommendation 2, as the task's ruling does. Reading a prose rows word as `none` would read
  intent from prose, which R1's grammar exists to prevent.
- Prior art cited from held passages (seldon-biblio release `seldon_biblio_graph_20261111_sel037`, read as
  `corpus/parsed/<doc>.json` `plain_text[S:E]`):
  - **WHO TRS 1033 Annex 4, row b1361**: "corrected provided that the reason for the error is documented, the original
    entry remains readable and the correction is signed and dated".
  - **WHO TRS 1033 Annex 4, row b1288**: "no use of correction fluid ... obscuring the original record".
  - **PROV-O revision, rows b1372 and b250** (the post9821v2 example).
  - **PROV-O invalidation, row b1049**: distinguished from a correction, not adopted.
  - **RFC 9162, row b192**: the append-only log.
- Internal receipts: seldon's two errata, REGISTER.md (R7), and ADDENDUM 06 line 94 (a self-citation).
- Every query and the passages it returned are in `docs/evidence/sel123/searches.txt`.
- The family's recorded verify **PASSES**: event `550c4c06b40646e0b7b77ecb32817a84`, output in
  `docs/evidence/sel123/verify_addendum.txt`. Every AD-036 member passes, and the new addendum's 7 receipts are 6
  pass and 1 self_citation. The ledger line went in the same commit as the addendum. To get that, the verify's own
  ledger-only commit was folded back with `git reset --soft HEAD~1`.
- Pending register records accept `seldon:AD-036-R41` and `seldon:AD-036-R42` (decided_by `cc:90c866e6`). They are
  numbered at the merge.

### Part B: the verifier honours a receipt correction (`seldon/core/prior_art.py`, `seldon/commands/prior_art.py`)

- **Grammar.** `_CORRECTION_START_RE` and `_CORRECTION_RE` read this line shape:
  `- receipt correction: <member path>:<line> sha256:<64 hex> | reason <text> | <library|internal|web> receipt: <R1 body>`.
  - `parse_note` matches it before any receipt pattern, anywhere outside a fence. So the receipt it carries is never
    read as a loose `unknown` receipt of the section it sits in (tested).
  - The carried receipt goes through `_parse_receipt`, the one receipt parser. No second parser was written.
- **Applying corrections.** `apply_corrections(parsed, files)` runs inside `verify_note`'s family read, before the
  sections are gathered.
  - A valid correction replaces the named `Receipt` in its own subsection, by identity. The replacement carries
    `corrects = "<member>:<line>"` and its `source`/`line` are the erratum's. It is then judged by the same arm as any
    receipt.
  - A correction is refused, with its own `AD-036-R41` problem, when it is malformed, stands outside an erratum
    (`ERRATUM_MARKERS`), names its own erratum, names a file outside the family, names a sha256 that is not the
    member's, or names a line that is not a parsed receipt. It is also refused when another correction names the same
    line (both are refused).
  - A refused correction substitutes nothing, so the line it named is judged as written.
- **Reporting.** `Verdict.substitutions` goes into the ledger payload (`substitutions`, authority now
  "AD-036-R2, R4, R14, R41, R42"). For each substitution it records the member, line, sha256, erratum, erratum line,
  reason, original text and corrected text. `seldon prior-art verify` prints `CORRECTED <member>:<line> by
  <erratum>:<line> (<reason>); was: <original>`.
- `FAMILY_MARKERS` is now `("_ADDENDUM_",) + ERRATUM_MARKERS`. Its value is unchanged.
- **Tests:** `tests/test_sel123_receipt_erratum.py`, 11 tests.
  - The four the task asked for: the family fails without an erratum; it passes with one and names the substitution;
    a wrong sha256 or a non-receipt line fails with that reason; a correction of the erratum's own line fails.
  - Also tested: the recorded family verdict clears a Governing line naming the addendum (c14's
    `registration_holds`); a correction in an addendum is refused; a non-member, a doubled line and a malformed line
    are each refused; a malformed corrected receipt fails as a receipt; a correction line inside an erratum's own
    `### External` is never a loose receipt; the CLI prints each substitution.
  - Red proof: `docs/evidence/sel123/red_proof.txt`. 10 of 10 failed on main's code (the CLI test was added after).
- **Squiddy's six corrections, simulated** on /tmp copies of the DN-043 and DN-042 families. The simulation runs
  parse and substitution only: no arm ran and nothing in squiddy was written. Output:
  `docs/evidence/sel123/squiddy_errata_simulation.txt`.
  - DN-043: 4 substitutions. DN-042: 2 substitutions.
  - Neither family has a correction problem, and no malformed receipt is left.
- **Suite:** `python -m dotenv -f .env run -- python -m pytest tests/ -n 6`: 5,090 passed, 8 skipped, 0 failed in
  2,518 s (42 min), on the branch with Part B committed (`docs/evidence/sel123/pytest.txt`).
- **Return:** filed as squiddy SQ-192 (`cb06d7f3`,
  `cc_tasks/2026-12-04_SQ-192_an_erratum_can_correct_one_receipt_line_of_a_committed_note_and_the_ve.md`, committed in
  squiddy by registration). It carries `**After:** seldon:90c866e6`, plus the step-0 check for merged code. The output
  said `filings_close_at_merge`: filing `d14aef34` stays open until this task merges.

## Deviations and open items

- **Two addenda numbered 24.** The task fixed this file's name, and its Part A check names the path, but SEL-111
  merged its own ADDENDUM 24 first. The station reads the check from the primary's task file, so a different name
  would fail it. The addendum's header says this, and the two are told apart by name and by ruling. A committed note
  is not renamed (R7). The next AD-036 addendum is 25.
- The `**Touches:**` line lists `state/`. Prior-art searches and verifies committed their own log lines there, as
  AD-036-R11 has them do.
- Not held, so not relied on, and listed for a later fetch: COPE and ICMJE correction guidance, Crossmark's update
  record, the PROV-DM document itself (section 5.2.2; the held copy is PROV-O), and the text of 21 CFR 11.10(e)
  (seldon-biblio holds its metadata only).
- The shared `library` release (`library_graph_20261203_sq178_relocate`) is NOT SEALED. Every library query here was
  run with `--graph seldon-biblio`, and no receipt names the shared graph.
- `seldon cc return` was run from this worktree before the merge. Under SEL-111 the filing closes at this task's
  merge, not now.

## For squiddy

Before anything else (step 0), check that seldon's merged code has the mechanism:
`grep -q 'def apply_corrections' ../seldon/seldon/core/prior_art.py`. If it does not, stop: SEL-123 has not merged
yet. seldon's dispatcher rebases before it merges, so a commit sha would not prove it.

seldon ruled on filing `d14aef34`, choosing your recommendation 1, as AD-036-R41 and R42 (seldon AD-036 ADDENDUM 24,
`an_erratum_corrects_a_named_receipt_line_and_is_judged_in_its_place`). Recommendation 2 is declined. Nothing in
squiddy was edited. The steps:

1. Write one erratum per family, beside the notes, named with the family's id and an erratum marker, for example
   `docs/design/2026-12-0X_DN-043_ERRATUM_01_receipt_corrections.md` and the DN-042 equivalent. An addendum cannot
   carry a correction: it is refused. Each erratum holds one line per corrected receipt:
   `- receipt correction: <member path>:<line> sha256:<member's sha256 now> | reason <text> | library receipt: <R1 body>`.
   `<member path>` is the path as the verdict prints it (`docs/design/<file>.md`).
2. **DN-043 ADDENDUM 03, lines 30 to 33.** Re-run each query on the served release (`seldon prior-art search
   --library "<query>"`), and correct the line to the receipt that run prints (`rows none` only if it found nothing
   on topic). Do not keep release `20261017_sq018_02` in the corrected receipt. A `rows none` receipt on a release
   that cannot be rebuilt is `release_unavailable` and is never resolved as superseded (AD-036-R19). The simulation
   kept that release, and only parse and substitution were checked.
3. **DN-042 ADDENDUM 04, lines 48 and 49.** Correct each line to the same receipt without its trailing parenthetical.
4. Re-verify the seven notes with a recorded verify of each family root: `seldon prior-art verify
   docs/design/2026-10-10_DN-043_governed_admission_in_seconds_tiered_tests_holder_leases.md` and `seldon prior-art
   verify docs/design/2026-10-04_DN-042_spend_governor_reserve_bands_measured_estimates.md`. Each output prints a
   `CORRECTED` line per substitution. A PASS on both families clears c14 for SQ-181, SQ-182, SQ-186 and REVIEW-008-F1.
   Do not edit those tasks.

seldon's simulation on copies of your two families applied all six substitutions with no problem:
`../seldon/docs/evidence/sel123/squiddy_errata_simulation.txt`. A correction pins the member's sha256, and your
committed addenda do not change, so the corrections stay valid.
