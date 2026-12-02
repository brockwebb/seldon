# RESULT: SEL-095, c14 judges a governing addendum by its family's verdict, base note and sibling addenda together

c14 now judges an addendum or erratum named on a Governing line by its family's verdict. The family is the base note
read with every addendum and erratum, recorded under the base, and the verdict counts only for every member's current
bytes. 23 of the 44 notes SEL-089 failed for a missing section are cleared by that verdict. The other 21 fail as whole
families: their base notes carry no complete section either, or a receipt in the family fails. That remains AR-003's
and SQ-169's work. No verdict was waived, and no note's text was edited.

Recall used: seldon:AD-036-R7, seldon:AD-036-R37, seldon:2026-12-01_SEL-089_the_design_notes_with_no_passing_verdict_get_one_recorded_and_the_failing_ones_are_listed_RESULT, seldon:2026-12-01_SEL-088_a_task_held_on_a_recorded_fail_gets_its_prior_art_work_started_without_a_person_RESULT, seldon:2026-12-01_SEL-084_a_third_task_is_refused_for_a_governing_note_with_no_prior_art_verdict_so_the_note_gets_its_verdict_and_the_cause_filed_as_1e0c0dea_is_found_and_fixed_RESULT.
- R7 is the ruling the fix implements. R37's parenthetical ("an addendum named by path is verified as itself") is the
  clause this task amends.
- SEL-089's checkpoint is the input list. Read by its own definition, it holds 44 notes, not the 42 its RESULT says.
- SEL-088's "For later" item set the family key. It found that a verdict keyed by the base's sha256 describes a
  different set from the one it read, so a member's verdict here counts only when it read every member's current bytes.
- SEL-084's RESULT gives the intent: "an addendum is meant to be verified as part of its base note".

Spend: 264,920 tokens by `seldon dispatch part-complete --part A` (wall 3,610 s), against the 1.2M estimate.

## Did R7 and the code support the coordinator's reading?

Yes. This was a defect, not a change of rule:
- R7 says a committed note's section "is completed, never edited, by an addendum".
- `verify_note(base)` already read the base with its addenda.
- The gate's configuration (`seldon.yaml prior_art.gate`) says addenda and errata "are verified WITH it".

Only c14's path, and an addendum's verify, read the family without its base. R37's text described that behaviour, so
AD-036 ADDENDUM 22 records the ruling as AD-036-R40 and amends R37's clause. Both are pending register records,
committed with the note.

## Part A

**Step 1, tests first.** `tests/test_sel095_addendum_family_verdict.py`, 14 tests. Against HEAD's code (a `git
archive` copy), 13 fail and 1 passes (`docs/evidence/sel095/red_proof.txt`). The one that passes pins the unchanged
scope: a base note is still judged by its own bytes. The tests cover:
- base resolution, including the dated squiddy/hazbrief form, ai-readiness-kg's `<stem>_ADDENDUM_NN.md` form, and an
  id-less erratum;
- a member with no single base, which is judged as itself;
- an erratum as a family member;
- verifying a member verifies its family;
- an addendum with no section whose base passes is not held, by registration's holds and by the dispatcher's c14;
- a family that does not pass still holds;
- a bad receipt in any member fails the family;
- a base verdict that did not read the member's current bytes clears nothing;
- registration verifies a family once for two named members;
- the dispatcher's verdict work reads the family verdict.

**Step 2, the change.**
- `seldon/core/prior_art.py`:
  - `FAMILY_MARKERS`, `is_family_member`, `base_of`, `family_root` are new.
  - `addenda_of` now also lists errata.
  - `verify_note` on a member verifies the member's family root.
  - `judge_path` and `judge_family` are new: a member's row carries `family`, `family_sha256` and `members`. Every
    gate row now carries `recorded`.
  - `gate_status` routes each row through `judge_path`.
- `seldon/core/governing_commit.py::verify_missing` re-judges each hold, verifies each family once, and returns the
  base's verdict.
- `seldon/core/verdict_work.py::held_notes` reads the same rule as c14.
- Base resolution:
  - first, the member's name up to its first marker;
  - then, the one non-member note beside it with the same AD-/DN- identifier;
  - with two candidates, or none, the member is judged as itself.
- The family key: a base verdict counts for a member only when its `addenda` list equals the current members (paths
  and sha256), no more and no fewer.

**The erratum decision.** An erratum is a family member. It corrects a committed note without editing it, which is
R7's discipline. The gate exempts `_erratum_` for the same reason it exempts `_ADDENDUM_`: both are verified with
their note. Before this change no erratum was read with its base at all. The ruling is in AD-036 ADDENDUM 22 section 3.

**Four existing tests changed with the rule, not the behaviour they guard:**
- `tests/test_sel084_registration_records_a_missing_verdict.py`: a member's verdict is now read under its base, and
  the verified line names the base.
- `tests/test_sel088_held_fail_gets_verdict_work.py`: the same lookup.
- `tests/test_prior_art_ref.py`: the gate row gains `recorded`.

The failing family's HOLD text still says "prior-art verdict is fail", and adds "for its family (base X)".

**Step 3, the re-verify.**
- `scripts/sel095/families.py ../../../..` resolved the 44 structural FAILs in SEL-089's checkpoint to 25 family roots
  (`docs/evidence/sel095/families.json`).
- `scripts/sel089/verify_all.py` was reused under its checkpoint plan, with `scripts/sel095/reverify.yaml`. The one
  addition is a `{root}` placeholder, so each repository's verify runs this branch's code via
  `env PYTHONPATH={root} python -P`. `-P` keeps seldon's primary checkout from shadowing it.
- Pilot: 3 units, 3.0 s each. The whole run took 9 min (09:16 to 09:25 UTC), with 0 errors and 0 model calls.
- Outcome: 25 families, 14 PASS and 11 FAIL. 23 of the 44 notes are cleared:

  | repository | notes | cleared | families | family pass |
  |---|---|---|---|---|
  | ai-readiness-kg | 13 | 0 | 4 | 0 |
  | factory | 1 | 1 | 1 | 1 |
  | hazbrief-mcp | 22 | 21 | 13 | 12 |
  | seldon | 2 | 0 | 2 | 0 |
  | squiddy | 6 | 1 | 5 | 1 |

- Each still-failing family's problems are in `docs/evidence/sel095/family_reverify.md`:
  - The base notes carry no section, or no External or Internal subsection: ai-readiness-kg DN-005, DN-006, DN-011 and
    DN-013; squiddy DN-034, DN-041 and DN-035; seldon's `seldon_architectural_decisions.md` and
    `cc5_sleep_function_architecture.md`.
  - hazbrief-mcp DN-017's base has a `release_unavailable` receipt.
  - squiddy DN-027 ADDENDUM 01 has no base under `docs/design/`, so it is judged as itself.
- Ledger lines: the verify committed seldon's, ai-readiness-kg's and factory's lines, and 10 of hazbrief-mcp's 13. It
  did not commit 3 of hazbrief-mcp's or all 5 of squiddy's (`lease_held` or `dirty_before_this_run`, listed per
  family). Those lines are on disk in each primary checkout's ledger, and the standing dispatcher's reconcile commits
  them (AD-038-R1), as in SEL-089.

**Step 4, the five filed tasks.**
- SEL-094 (`7fcf79f7`) is `accepted`, not proposed, so nothing was filed for it. Its two erratum notes still fail as
  families, because their bases have no section. Under R40, the `<erratum stem>_ADDENDUM_01` files SEL-094 wrote join
  the base's family (the id-less glob `<stem>_erratum_*` matches them), so they complete that family once merged.
- SQ-169 (`52d6771f`, proposed): ADDENDUM 01 was filed in squiddy (commit `c0273a58b73f`). It names DN-062 ADDENDUM 01
  as cleared (family PASS, event `7c70fb6a`), and Part A does no work on it. The 4 structural notes that are still
  failing, DN-027's, and the 7 receipt failures remain its work.
- HB-262 (`9e9a562e`) was already `withdrawn` by Desktop on 2026-12-02 01:06Z, under factory F-062's hazbrief-mcp
  scope. Nothing was filed. 21 of its 22 notes are cleared anyway.
- AR-003 (`022d8a1c`, proposed): ADDENDUM 01 was filed in ai-readiness-kg (commit `ec40602d8855`). No note is cleared.
  The four family verdicts are FAIL, with their events. Four new addenda, one per family, now complete the base and
  every member at once. Its wait on SEL-095 was left for completion to satisfy.
- FAC-168 (`4b8d16c6`) is `completed`. Nothing was filed. Its note DN-010 now passes as a family (event `074702f7`).
- No task was withdrawn. The only one that would have been left with no note, HB-262, was already withdrawn.

**Step 5, the decision note.**
- `docs/design/AD-036_ADDENDUM_22_c14_judges_a_governing_addendum_or_erratum_by_its_familys_verdict.md` records R40,
  the erratum decision, the R37 amendment, and what stays open.
- External prior art, held in seldon-biblio with library receipts:
  - PREMIS 3.0's Representation: "the set of files ... needed for a complete rendition".
  - RFC 8493 section 3, BagIt's complete and valid bag: every listed file present, every file listed, every checksum
    verified. This is the family key.
  - W3C PROV-O revisions.
- Internal receipts: seldon's register (R7, R37) and seldon's two errata.
- The family's verdict is PASS: base plus 22 addenda, ledger event `2d21420a`. The verify output is in
  `docs/evidence/sel095/verify_ad036_addendum_22.json`.
- Register: `seldon:AD-036-R40` is accepted and `seldon:AD-036-R37` amended, both pending. `seldon decision check`
  prints `register: clean`.

## Checks

- `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel095"`: passes, 49
  tests with `sel089`. `-k sel095` also selects the other SEL-095's check-limit tests (a numbering collision on main).
- `test -f docs/evidence/sel095/family_reverify.md`: passes.
- Full suite at `-n 6`: `python -m dotenv run -- env PYTHONPATH=<worktree> python -m pytest tests/ -q -p no:cacheprovider -n 6`: 4605 passed, 8 skipped, EXIT=0, 19 min 27 s, on commit `99d4abd4`.
- pyflakes on the changed modules shows no new messages. The test's `proj` import warnings are the shared fixture
  pattern, as in `tests/test_sel036_library_graphs.py`.

## What is left open

- **For the decision owner:** a base note named directly is still judged by its own bytes. A base verdict recorded
  before an addendum joined still governs the base, though it now clears no member. Holding a base the same way would
  re-hold every non-baseline base whose addenda joined after its verdict, and R37 would re-verify each at its next
  registration with zero model calls. AD-036 ADDENDUM 22 section 4 lists it.
- **Until this merges:** consumers' dispatchers run main's c14, which still judges a member by its own path. The family
  verdicts recorded in step 3 take effect at the merge.
- **The SEL-095 number is used twice on main:** the check-limit task
  (`cc_tasks/2026-12-01_sel_095_the_check_limit_is_computed_per_check_command_from_the_recorde.md`, AD-034 ADDENDUM 23)
  is also SEL-095. Its tests (`tests/test_sel095_check_limit.py`) carry `sel095` in their names, and this task's
  acceptance `-k` selects both.
