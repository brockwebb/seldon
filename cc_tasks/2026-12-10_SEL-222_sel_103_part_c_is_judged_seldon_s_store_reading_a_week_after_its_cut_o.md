# SEL-222: SEL-103 Part C is judged: seldon's store reading a week after its cut-over, with its replay-check disagreement, is read against the reading before it by AD-040 section 8

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**Date:** 2026-12-10. **Authored by:** factory coordinator, check-in OODA-371 (change 8: factory's plan item W1 ready). Factory's quiet window ran Part C's two lines at 2026-12-10T04:56Z to 04:59Z (job `sel103-part-c`) and committed the reading as `3dcdc508`, `docs/evidence/sel103/week_after_cut_over.txt`. What is left is the judgment, which code does not make.
**Plan:** factory:cc_tasks/plans/2026-12-03_seldons_event_store_cut_over_is_read_after_its_week_and_then_reaches_every_repository.md#W1
**Governing:** AD-040 section 8 (what reading reverses the cut-over) and AD-040-R5 (the tracked placement stays selectable until every repository has run seven days with no store finding); factory's filing of 2026-12-01 from seldon (`000205ed`), which W2 of the plan carries out only on a right reading.
**Prior art:** internal: SEL-103's RESULT and `docs/evidence/sel103/` (`cut_over_output.txt`, `data_before_cut_over.txt`, `week_after_cut_over.txt`); SEL-091's `docs/evidence/sel091/data.py`; the replay-check's own notes on what it compares.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's event store).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: the plan sizes W1 at 0.4M including the two runs; the runs are done and committed, so this is a read of two committed files, one replay-check on the base before the cut-over if the record lacks one, and a judgment.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** docs/evidence/sel103_part_c/

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
**Do not run the whole suite in this session.**

## Observed

- `week_after_cut_over.txt` ends with `seldon events replay-check` at exit 2: "1 project(s) did not reproduce
  cleanly", with five MISMATCH lines (relationship count live 7092 against replayed 7008; 2 live artifacts replay
  does not produce; 2 replayed artifacts absent from the live graph; 18 artifacts whose replayed state differs; 84
  live relationships "written outside the event path").
- AD-040 section 8 names "a replay-check disagreement" among the readings that reverse the cut-over. It does not by
  itself say whether a disagreement caused by graph writes outside the event path, present before the cut-over,
  counts.

## Part A: judge the reading

1. Read the three files under `docs/evidence/sel103/` and AD-040 section 8 in full.
2. **Before and after.** Find a replay-check result from before the cut-over (2026-12-03T04:53:22Z) in seldon's
   record (`git log -S "did not reproduce" --all -- docs/evidence`, the RESULTs of SEL-091, SEL-096 and SEL-103, the
   store's events). If none is held, run `seldon events replay-check` against a store copy cut at the cut-over's
   first sealed event, read-only, in a temporary directory, and say how. Write both in
   `docs/evidence/sel103_part_c/judgment.md`.
3. **Each AD-040 section 8 reading, one row each:** a new store-related row dated after the cut-over (from
   `data.py`'s table, against the 8 store-related blocks before it); a seal compare-and-swap refusal; retries on more
   than one day; a replay-check disagreement. For the disagreement, name for each MISMATCH line whether it follows the
   cut-over (absent before, or traced to an event the common store lost, reordered or duplicated) or not (present
   before, or traced to a write outside the event path). Cite the artifact ids or events.
4. **The verdict,** as the RESULT's first line: `right` (no reading follows the cut-over) or `wrong` (name which). On
   `wrong`, name the reversal `seldon events cut-over --back` as a new job for factory's
   `scripts/quiet_window.yaml` in the RESULT, written out as the job entry, for the next check-in to add; do not run
   it. On `right`, say so plainly: the plan's W2 waits on exactly that sentence.
5. A disagreement that does not follow the cut-over is still a finding about the graph: name it in the RESULT under
   "For the coordinator" with its count, as a candidate filing; do not fix it here.
6. Commit, then `seldon dispatch part-complete --part A`; the RESULT is the last commit.

Acceptance:
- `check: test -f docs/evidence/sel103_part_c/judgment.md` passes.

## What NOT to do

- Do not run `seldon events cut-over` in either direction, and do not write to the live graph or the store.
- Do not re-run `data.py` on main as the reading; the committed reading is the one judged.

## RESULT

`cc_tasks/<this file's stem>_RESULT.md`: first line the verdict; then each reading's row, the before-and-after of the
replay-check, and the reversal job entry if wrong.
