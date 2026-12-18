# RESULT: SEL-265, seldon returns to one lane by SEL-181-OPT-IN's return rule (12 merge-blocked of 92 is above 8 of 107)

**The decision.** `seldon.yaml` `dispatch.max_parallel` is now 1. The comment above it names record 00554's return
rule, SEL-263's rulings file ("Filing 2") and the reading (12 of 92). No other key changed. The return is recorded
as `seldon:SEL-265-RETURN`: accepted, anchored at AD-037-R9 like 00554, scope `[seldon]`. Its source is
`docs/evidence/filing_rulings_2026_12_18/rulings.md` lines 93 to 94 (the ruling) and its rationale is
`docs/evidence/sel265/return.md`. The record states the reading, names the rule applied, and says that a new opt-in is
a new record with a new baseline. AD-037-R9 is not withdrawn and 00554 is not edited. This applies a pre-registered
stopping rule as written (Nosek et al., PNAS 2018), as SEL-263 ruled.

Recall used: seldon:AD-037-R9, seldon:2026-12-07_SEL-181_the_parallel_opt_in_reader_names_seldon_from_a_worktree_then_seldon_opts_into_two_lanes_as_sel179_prepared_RESULT, seldon:LESSON-004

## What changed

- `seldon.yaml`: `max_parallel: 2` became `max_parallel: 1`, and the comment above it was rewritten.
- `docs/decisions/register/pending/00001_d70f7522ae878e60_seldon-sel-265-return_accept.yaml`: the record. It is
  numbered at merge. It was written with `seldon decision accept --from` and `--decided-by cc:2463a808`.
  `seldon decision check` prints `register: clean`.
- `docs/evidence/sel265/return.md`: the reading, the rule, and why the record is written the way it is.
- `docs/evidence/sel265/dispatch_status_after.txt`: `seldon dispatch status` after the change. It shows
  `max_parallel : 1`.

**Why the record is a new accepted record and not `decision amend`.** Amending 00554 would edit 00554's clause, and
the task forbids that. Amending AD-037-R9 would change R9, but the return applies a project rule and leaves R9 as it
is. There is no verb for "met condition", so the record is a new one at R9's anchor.

**Why its statement carries the reading in `seldon dispatch status` form.** `qc.parallel_findings` names any accepted
record that is anchored at AD-037-R9, names seldon and states no such baseline. It does this whatever seldon's
`max_parallel` is, so a record without the reading would turn `test_every_dispatch_block_in_the_portfolio_is_held_at_one`
red. Stating the reading also makes the record the comparison that ADDENDUM 10 asks for ("after 7 days at two the same
reading is recorded beside the baseline").

## Verification

- `grep -q "max_parallel: 1" seldon.yaml` passes.
- `tests/test_dispatch_parallel_held.py` (the acceptance check) passed, along with every test that `grep -l
  max_parallel tests/` names and that reads seldon's own `seldon.yaml` (`test_sel083_held_reservation_remedy.py`,
  `test_sel113_held_to_one_lane.py`, `test_sel073_part_b.py`), plus `test_sel075_parallel_ruling.py`: **65 passed** in
  92 s, with Neo4j through `.env`. No test asserted that seldon's own value is 2; the `== 2` asserts that do exist are
  on scratch projects. So no test needed changing.
- R9's readers on this branch: seldon has two readings that count, 00554 (2026-12-08, 0.0748) and SEL-265-RETURN
  (2026-12-18, 0.1304). `parallel_findings` for seldon is `[]`.
- Premises: `max_parallel: 2` was present at launch.

## Open: R9's reader does not apply the return rule

With the comparison record in place, `qc.parallel_cap` gives seldon None (no cap from R9), and `dispatch status` still
prints `parallel : opted in (AD-037-R9); max_parallel above 1 takes effect`. That is R9's reader as designed: its
docstring says the return rule "is the project's to apply by its own record ... it is not read here". The effect is
that a later edit setting seldon back to 2 **without** a new opt-in record would raise no finding. SEL-265-RETURN says
a new opt-in needs a new record, but no machine reads that yet. The task forbids changing lane machinery here, so this
is left open. A follow-up should have `parallel_readings` treat a comparison whose merge-blocked share is above its
opt-in's as a return, so the cap becomes 1 until a later opt-in record exists. This is not filed; it is the next
SEL author's call.

## For factory

- Seldon runs one lane from this task's merge (`dispatch.max_parallel: 1`). Every seldon task launches alone again,
  as before 2026-12-08. Expect seldon's wait median to rise back toward the one-lane baseline (7.5 h over 2026-12-01
  to 12-08). Factory's tick should not read that rise as a fault.
- FAC-349's reading is recorded in seldon's register as `seldon:SEL-265-RETURN`, quoting your status line. Filing
  `b612fe82` is answered by this task.
- A new opt-in for seldon would be a new record with a new baseline on the scoped-gate regime (SEL-263's rulings,
  "For a new opt-in"). Nothing has been filed for it.
- Factory needs no change.

## Spend

`seldon dispatch part-complete --part A`: 95,599 tokens and 299 s wall at the Part boundary, against an estimate of
0.2M. Network: none.
