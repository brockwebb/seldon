# SEL-089: the 142 design notes and addenda on the nine mains with no passing verdict get one recorded, and the ones that fail are listed with their problems

**Status:** proposed
**Author:** SEL-084 (a dispatched session), 2026-12-01, SEL-084 Part B step 4 ("otherwise file one task that does, sized from the count").
**Repo:** seldon, recording verdicts in each repository's own ledger through `seldon prior-art verify` (AD-036-R10, R11: the run commits in the note's repository). L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-01_SEL-084_a_third_task_is_refused_for_a_governing_note_with_no_prior_art_verdict_so_the_note_gets_its_verdict_and_the_cause_filed_as_1e0c0dea_is_found_and_fixed
**Governing:** AD-036-R37 (`docs/design/AD-036_ADDENDUM_20_registration_produces_a_governing_notes_missing_verdict.md`): a note with no verdict for its bytes is verified and its verdict recorded; a FAIL is recorded and never waived.
**Spend:** est. 0.6M tokens. Basis: no model call inside the loop (`prior-art verify` is deterministic); the session reads the census, runs one script, and writes a list. SEL-084 measured 60 to 120 s per seldon verify (the library arm loads a release), so 142 units are about 3 to 5 h of wall clock.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Exclusive:** no
**Touches:** docs/evidence/sel089/, scripts/sel089/
**Parts:** A 1.

The list is section 3 of `docs/evidence/sel084/unverified_notes.md` (142 files: 140 addenda, 2 factory base notes). Re-read it at launch with `python scripts/sel084/census.py ..`, because AD-036-R37 verifies a note when a task names it and the count falls on its own.

## Part A

1. Write `scripts/sel089/verify_all.py`: one recorded `seldon prior-art verify` per note, in the note's own repository.
2. Run it under the checkpoint plan below, pilot first.
3. Write `docs/evidence/sel089/verdicts.md`: per repository, the notes that now pass, and for each that fails, its problems as verify printed them.
4. For the failing notes: if five or fewer, give each its prior art in the SEL-082 shape here (internal and library arms, one query at a time, recalled items marked "from recall, not held; not relied on"); otherwise file one task per repository that holds failures, sized from its count, in that repository (`seldon cc file --project`).

**Checkpoint plan (CLAUDE.md section 15).**
- Unit of work: one note, keyed by `(repository, note path, sha256 of its bytes)`.
- Checkpoint file: `docs/evidence/sel089/verify_checkpoint.jsonl`, appended, flushed and fsynced after each unit with its verdict, problem count, seconds and the ledger event id.
- Resume: re-running the script skips every key in the checkpoint. A changed note has a new sha256, so it is verified again.
- Pilot: the first 5 units. Print seconds per unit and the projected wall clock before going on.
- Ceilings: 5 h wall clock and 0 model calls. Crossing the wall clock stops new units, lets the running one land, and exits non-zero naming the ceiling.
- Progress: every 60 s, to stdout and `docs/evidence/sel089/verify_progress.log`: done/total, rate, ETA and failures so far.
- A unit that errors (a release unavailable, a repository unreadable) is a row with its error. It is retried once, never as a crash.
- Tested: `tests/test_sel089_verify_all_resumes.py` SIGKILLs the script mid-loop over a scratch project with stubbed verify, restarts it, and asserts the final checkpoint equals an uninterrupted run's and no completed unit ran twice.

Acceptance:
- `check: python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel089"` passes.
- `check: test -f docs/evidence/sel089/verdicts.md` passes.
- `check: test -f docs/evidence/sel089/verify_checkpoint.jsonl` passes.

**This task may not:** edit a note's text except to give a failing one its prior art under step 4, edit a refused task's file, or waive a verdict.
