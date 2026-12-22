# SEL-272: main is red on the release rebuild test: its fixture library gets the generated JSON Schema a squiddy index build now reads

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-22. **Authored by:** factory OODA-524 (the coordinator's check-in), from seldon's Issue `8b5dd12e` (main_red, gate run `4e2e0c35`).
**Governing:** AD-034-R39 (a red scheduled gate closes merges until a fix passes); AD-036-R2, R3 and ADDENDUM 06 (a receipt verifies against the release it names); squiddy DN-074 R-425 to R-428 (SQ-247: a served item carries its document's status).
**Prior art:** internal: squiddy SQ-247 (commit `ae7cfa78`) and SQ-253 (task `8321899d`, commit `5ff69c62` on its branch); seldon SEL-050 (the fixture library, `docs/evidence/sel050/`) and SEL-063 (squiddy is the gate's premise). External: none sought; a test fixture lacks a file that the package it calls has begun to read.
**Failure class:** test:seldon:tests/test_pa002_release_resolve.py | seen before: first | cause: squiddy SQ-247 (`ae7cfa78`) made `index.build` read the graph's schema for a `Supersedes` edge, through `linkml_runtime`, which the interpreter seldon's gate runs in does not hold; squiddy SQ-253 removes that import by reading the graph's generated JSON Schema, a file this test's fixture library never writes (record: gate_run 4e2e0c35-30b8-449a-9bd6-54227baf2044; tests/test_pa002_release_resolve.py:337) | change: removes the cause | sfv: none (a test fixture lacks a file its dependency reads)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: seldon's own gate).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: SEL-270 (one bounded change, test first, an evidence note) was filed at 0.4M; this is one fixture in one test file, with the cause already reproduced.
**Parts:** A 1.0.
**Network:** none
**After:** squiddy:8321899d
**Exclusive:** no
**Touches:** tests/test_pa002_release_resolve.py, docs/evidence/pa002_fixture_schema/
**Premises:**
- premise: the test is on main | check: test -f tests/test_pa002_release_resolve.py

Glob and read every sibling ADDENDUM of this file's own stem first. Follow the fixing-a-fault skill.

## Why, in plain words

Seldon's scheduled full gate on main `17cbb85f` failed one test of 6,490 at 2026-12-22T11:59Z, so merges that can change a test are closed. No seldon commit caused it: the last full gate, at 2026-12-21T14:46Z, passed, and squiddy SQ-247 merged at 18:51Z the same day. Seldon's gate runs in `/opt/anaconda3/bin/python`, which reads squiddy from its primary checkout (an editable install), so a squiddy merge reaches this test at once.

Two things keep the test red, and each needs its own repository. OODA-524 ran all three cases on 2026-12-22 at about 12:10Z:

- squiddy main: `ModuleNotFoundError: No module named 'linkml_runtime'`, at squiddy `conformance.py` line 1414, from `index.supersedes_pairs`. SQ-253 fixes this in squiddy.
- squiddy at SQ-253's commit `5ff69c62`, this test unchanged: `SystemExit: FATAL: the graph's generated JSON Schema ... cannot be read (FileNotFoundError ...)`. The fixture renders the config and manifest only. Its docstring says the generated artifacts are ones "the index never reads", which is no longer true.
- squiddy at `5ff69c62`, with a schema file added to a scratch copy of the fixture: 10 passed, 1 skipped.

SQ-253's refusal of a missing schema is right: a real graph commits that file. The fixture is what is incomplete.

## Part A: complete the fixture

1. Confirm SQ-253 is on squiddy's main and read its RESULT and the function that `index.supersedes_pairs` now calls. It may have changed since `5ff69c62`; build to what merged. Run `tests/test_pa002_release_resolve.py` unchanged and keep the output in `docs/evidence/pa002_fixture_schema/before.txt`. If it is already green, change nothing, say why in the RESULT, and go to step 4.
2. In `_served_fixture_release`, before `ix.build`, write the graph's generated JSON Schema at the path the graph's own config names (`graph.generated_json_schema`), creating its directory. It holds a `$defs` entry for each class the fixture's `spec` declares (`Work`, `AuthoredBy`), derived from `spec` rather than listed a second time, and no `Supersedes`. The kit's own generator is not called, because it needs the schema toolchain this interpreter does not hold. It must be written before the fixture's `git add -A`, so it is committed with the release as a real graph's is.
3. Correct step 1 of that function's docstring: say that the index reads the generated JSON Schema for the `Supersedes` edge (squiddy SQ-247, SQ-253), and why the fixture writes it by hand.
4. Run the file again under the gate's own command form (`seldon.yaml` `dispatch.gate_command`, with this one file in place of `tests/`), and keep the output in `docs/evidence/pa002_fixture_schema/after.txt`.
5. RESULT at `cc_tasks/<this task's full stem>_RESULT.md`: the first screen in plain words, the state of Issue `8b5dd12e` as read then, and the **Failure class:** line restated, flush left and outside a fence, with the same key. `Recall used:` as registration asks.

Do not: install `linkml_runtime` or anything else into any environment; change squiddy; skip, deselect or excuse the test; close Issue `8b5dd12e` before a full gate has passed on main with this fix.

Acceptance:
- `check: test -f docs/evidence/pa002_fixture_schema/after.txt` passes.
- `check: python -m pytest tests/test_pa002_release_resolve.py -q -p no:cacheprovider` passes.
