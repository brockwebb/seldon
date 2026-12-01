# Filing from factory: two comments in dispatch.py name a 25 GB machine-wide disk floor; the default is now 15 GB

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-01
**Reporter:** factory OODA-142, from squiddy SQ-165 (task `8e02d7ca`), RESULT section 5. Evidence: squiddy
`squiddy/disk.yaml` `floor_gb_default: 15` (was 25), amended `squiddy:R-163` (pending, numbered at merge) and
`docs/design/2026-12-01_DN-035_ADDENDUM_02_the_kits_default_floor_is_15_gb_on_the_operators_word.md`.

## What was experienced

- squiddy's machine-wide default disk floor moved from 25 GB to 15 GB on the operator's word (SQ-165). Graphs
  that pin their own floor keep it (arnold `arnold-evidence` at 25 GB; three others at 10 GB).
- Two comments in `seldon/core/dispatch.py` still give the old number as the machine-wide floor:
  - line 2525: `"times 2", not the machine-wide 25 GB floor.` (above `DISK_NEED_FACTOR_DEFAULT`). The quotation
    marks cover only "times 2"; the 25 GB is stated as current.
  - line 2628: `the machine-wide 25 GB floor would refuse a 2 MB repository's launch` (the c12 rationale).
- No behaviour depends on either: c12 is the measured need times `dispatch.disk_need_factor`, with no fixed floor
  of its own. The text is stale only, and it will go stale again whenever squiddy's default moves.

## The question

Should these comments name where the floor lives (`squiddy/disk.yaml` `floor_gb_default`, squiddy R-163) instead
of a number, as SQ-165 did for squiddy's own texts, so they do not go stale when the default changes again?

This report records what was seen. It proposes no fix beyond the question.
