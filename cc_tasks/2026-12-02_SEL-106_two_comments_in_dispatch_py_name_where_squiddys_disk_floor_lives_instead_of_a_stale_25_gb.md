# SEL-106: two comments in dispatch.py name where squiddy's disk floor lives instead of a stale 25 GB

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-02. **Authored by:** factory OODA-199 (the coordinator), on the `filing_unanswered` episode the factory's age watch raised for filing `7f2f7fb3` (factory FAC-186).
**Answers:** seldon:2026-12-01_filing_from_factory_two_dispatch_comments_name_a_25_gb_machine_wide_disk_floor_now_15
**Filing answered:** `7f2f7fb3`, `cc_tasks/2026-12-01_filing_from_factory_two_dispatch_comments_name_a_25_gb_machine_wide_disk_floor_now_15.md`.
**Governing:** AD-036 (a filing is a report: R6; a return closes answered filings: R17); squiddy R-163 and DN-035 ADDENDUM 02 (the kit's default floor is 15 GB, in `squiddy/disk.yaml` `floor_gb_default`); `~/GitHub/CLAUDE.md` section 3 ("stale comments that describe code that no longer exists" are not documentation). The ruling on the filing's question is **yes**: a comment names where the value lives, not the value, as squiddy SQ-165 did for its own texts, so it does not go stale when the default moves again.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.15M tokens. Basis: a two-comment edit in one file, read in context, and the test suite run once; no behaviour changes (c12 is the measured need times `dispatch.disk_need_factor`, with no fixed floor of its own).
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py

## Part A: the comments name the floor's home

1. Read `seldon/core/dispatch.py` around the two comments that give "the machine-wide 25 GB floor" (on main at
   2026-12-02 they are near lines 2751, above `DISK_NEED_FACTOR_DEFAULT`, and 2854, in the c12 rationale; find them
   with `grep -n "25 GB" seldon/core/dispatch.py`).
2. Rewrite each so it names the floor by where it lives (`squiddy/disk.yaml` `floor_gb_default`, squiddy R-163) and
   states no number. Keep each comment's reasoning: c12 is not that floor, and a fixed machine-wide floor would refuse
   a small repository's launch for a reason unrelated to its need.
3. Change no code. Run `python -m pytest tests/ -v` once to confirm nothing moved.

Acceptance:
- `check: grep -q floor_gb_default seldon/core/dispatch.py` passes.
- `check: /opt/anaconda3/bin/python -c "import sys; sys.exit(int('25 GB' in open('seldon/core/dispatch.py').read()))"` passes.

## What NOT to do

- Change no behaviour: `DISK_NEED_FACTOR_DEFAULT`, c12 and every value stay as they are.
- Do not read squiddy's floor at run time from seldon; the filing asks for a comment, not a dependency.
- Write no `for_operator` item.
