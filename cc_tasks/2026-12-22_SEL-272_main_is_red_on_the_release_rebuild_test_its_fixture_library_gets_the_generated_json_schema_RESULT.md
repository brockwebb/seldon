# RESULT: SEL-272, the release rebuild test passes again: its fixture library now holds the JSON Schema squiddy reads

**The test that made main red passes on this branch.** `tests/test_pa002_release_resolve.py` went from 1 failed,
9 passed, 1 skipped to 10 passed, 1 skipped, under the gate's own command form. The skip is the live-library comparison,
which is off by default (SEL-050).

**What was wrong.** The test builds a small library and asks squiddy to index it. Since SQ-247, squiddy's index build
asks whether the graph declares a `Supersedes` edge, and since SQ-253 it reads the answer from the graph's generated
JSON Schema. A real graph commits that file. This fixture never wrote it, so squiddy refused the graph, correctly.

**What changed.** The fixture writes that file. Nothing outside this one test file and its evidence changed.

**Main is still red until this merges.** Issue `8b5dd12e` was `open` when read on 2026-12-22 at about 13:30Z, and it
was left open: it closes only after a full gate passes on main with this fix. No full gate was run in this session.

Recall used: none

**Failure class:** test:seldon:tests/test_pa002_release_resolve.py | seen before: first | cause: squiddy SQ-247 (`ae7cfa78`) made `index.build` read the graph's schema for a `Supersedes` edge, and SQ-253 (`5c1602c2`) reads it from the graph's generated JSON Schema, a file this test's fixture library never wrote (record: gate_run 4e2e0c35-30b8-449a-9bd6-54227baf2044; docs/evidence/pa002_fixture_schema/before.txt) | change: removes the cause | sfv: none (a test fixture lacks a file its dependency reads)

**Addenda read:** none exist. **Model calls from code:** zero. **Network:** none.
**Not done, per the launch instructions:** merge, push, `seldon cc complete`.

## What was done

1. **SQ-253 is on squiddy's main** (`5c1602c2`; main was at `9caae4df`). Its RESULT was read, and so was
   `conformance.generated_class_description`, which `index.supersedes_pairs` calls. It needs a readable file with a
   `$defs` object and refuses anything else; a class absent from `$defs` means "not declared".
2. **Red first.** The unchanged test failed with that refusal, `FATAL: the graph's generated JSON Schema ... cannot be
   read (FileNotFoundError ...)`: `docs/evidence/pa002_fixture_schema/before.txt`.
3. **The fixture.** `_served_fixture_release` writes the schema at `graph.generated_json_schema`, the path its config
   names. The classes come from squiddy's `init.declared_classes(spec)`, so `Work` and `AuthoredBy` are not listed a
   second time, and there is no `Supersedes`. It is written before `git add -A`, so it is committed with the release.
   The docstring's step 1 now says the index reads this file and why it is written by hand.
4. **Green.** `docs/evidence/pa002_fixture_schema/after.txt`. Its `seldon:` line is the branch's base commit, because
   the run was made on the change before it was committed. The two `pa002` cases in `tests/test_sel063_part_b.py`, which
   concern this test file, also pass.

No separate regression test was added: the failing test is the regression test.

## Noticed, not changed

- This test runs against whatever is on squiddy's main, so a squiddy merge can turn seldon's main red with no seldon
  commit. SEL-063 chose squiddy as the gate's premise; this is the cost of it.
- An older `main_red` Issue, `76e27795` (2026-12-14), is also still open. The filing already registered as `315b0420`
  is about such Issues staying open after main goes green.
