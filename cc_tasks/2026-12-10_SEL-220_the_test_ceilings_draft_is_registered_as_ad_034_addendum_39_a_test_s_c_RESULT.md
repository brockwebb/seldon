# RESULT: SEL-220, AD-034 ADDENDUM 39 registered from SEL-215's draft, with its rulings D1 to D7 written to the register as AD-034-R60 to R66 (seven pending `accept` records)

**Done.** ADDENDUM 39 was free when this ran: the design directory held ADDENDUM 38 and 40, and ADDENDUM 40 (SEL-214)
states "ADDENDUM 39 is SEL-220's". No `AD-034-R6x` label existed on `main`, and the highest registered AD-034 rule
was R59.

**Date:** 2026-12-10. **Task:** `cc_tasks/2026-12-10_SEL-220_the_test_ceilings_draft_is_registered_as_ad_034_addendum_39_a_test_s_c.md`
(task `fedb9995`). No addenda (globbed).
**Recall used:** seldon:2026-12-10_SEL-215_the_ceilings_in_seconds_inside_seldon_s_tests_that_drive_real_processe_RESULT.
It is the draft's evidence, and its status line now names it. The other hits (SEL-079, SEL-154, DIAG-006, SEL-183,
SEL-175, SEL-004 and squiddy R-351) are cited by the draft itself. They were not needed to register it.
**Spend:** 90,690 tokens at `part_complete` Part A (est. 0.15M), wall 335.1 s.

## Part A

### The file

`docs/design/AD-034_ADDENDUM_39_a_tests_ceiling_in_seconds_is_not_computed_from_the_gate_record.md` is the draft
word for word, except for four changes (`diff` against the draft):

1. **Title.** "DRAFT" and "(unnumbered; the next free number is 39 as of 2026-12-10)" are replaced with "39".
2. **Status line.** It now reads: accepted; registered by SEL-220 (`fedb9995`, filed by factory OODA-370); the
   evidence is SEL-215's RESULT; the operator may override it. It keeps the draft's quote of ADDENDUM 23 section 4.
   One sentence was added: "The task" in sections 1 and 4 is SEL-215. This is needed because the addendum's author
   is now SEL-220.
3. **Section heading.** "## 3. Rulings (draft)" becomes "## 3. Rulings".
4. **Ruling labels.** Each `- **Dn.` becomes `- **AD-034-R(59+n) (Dn).`. This is a deliberate departure from "word
   for word". The register only reads ruling labels that match the `decisions.design_notes` patterns in
   `seldon.yaml` (`**AD-NNN-RN`, `**RN`). A bare `**D1.` is invisible to it, so step 3's registration could not have
   pointed at a label, and the missing-record check (AD-033-R2) could never have caught an unregistered ruling. The
   `(Dn)` stays in each label, so sections 4 and 5's references ("the per-wait recording of D2") still resolve.

The draft stays at `docs/evidence/test_ceilings/decision_draft.md`. Its new first line names the registered file and
the R60 to R66 mapping.

### Register records

There is no `decision` verb for an addendum that adds new rulings to an existing AD. `amend` changes the clause of an
existing record, which is what ADDENDUM 38 and 40 did to R42. So each ruling was registered as a new record with
`seldon decision accept --from <yaml> --decided-by cc:fedb9995`. Each record's `source` is the addendum's own lines,
checked against the file's digest. Its `rationale` is the anchor `AD-034-Rnn`. Its `review_only` is `none`, because no
code, test or conformance item cites these rules yet; the rulings say no code moves. Every `--reason` cites SEL-215's
1 of 3 and Berndt 2024 section 6.

| id | draft | source lines | pending file |
|---|---|---|---|
| seldon:AD-034-R60 | D1 | 43-48 | `docs/decisions/register/pending/00001_28245bb501e868f3_seldon-ad-034-r60_accept.yaml` |
| seldon:AD-034-R61 | D2 | 49-54 | `.../00002_ebdb6ea28bbd42bd_seldon-ad-034-r61_accept.yaml` |
| seldon:AD-034-R62 | D3 | 55-58 | `.../00003_4d582b3ddde5e8ca_seldon-ad-034-r62_accept.yaml` |
| seldon:AD-034-R63 | D4 | 59-61 | `.../00004_5860941b91ea53cf_seldon-ad-034-r63_accept.yaml` |
| seldon:AD-034-R64 | D5 | 62-67 | `.../00005_f50990c80d795364_seldon-ad-034-r64_accept.yaml` |
| seldon:AD-034-R65 | D6 | 68-73 | `.../00006_5d468ac7acf15b86_seldon-ad-034-r65_accept.yaml` |
| seldon:AD-034-R66 | D7 | 74-77 | `.../00007_10bcf9241021d155_seldon-ad-034-r66_accept.yaml` |

The pending records are numbered when the merge lands. They are writes outside the task's `Touches` line, which the
register's one write path makes unavoidable (SEL-133's RESULT records the same).

### `seldon decision check`

```
register: clean
```

## Checks

- `test -f docs/design/AD-034_ADDENDUM_39_a_tests_ceiling_in_seconds_is_not_computed_from_the_gate_record.md`: exit 0.

No test, ceiling or code was changed. AD-034 ADDENDUM 23 was not edited. No suite was run.

## What happens next

- If an in-flight branch also claims AD-034-R60 to R66 before this one merges, the merge's register numbering will
  show the collision. The later branch renumbers.
- The per-test fixes the rulings name are their own tasks: the SEL-175 filing from factory of 2026-12-09 (R62), and
  SEL-214 (R66's alone runs).
