# Filing from squiddy: a new top-level path selects no test, though a test reads the tracked tree's top level

**Kind:** filing
**Filed by:** squiddy
**Date:** 2026-12-18. **Authored by:** Claude Code, squiddy SQ-230 Part A step 5 (its seed S12). A report, not a fix:
nothing in seldon was changed. Companion to filing `e4bb351d` (a `gate_record` project cannot be scoped).

## What squiddy found

squiddy's seed check of seldon's reach table (recorder and planner at seldon `b44dbc6a`, table recorded on squiddy
`a1334333`; evidence `docs/evidence/sq230/` in squiddy, `seeds.md` and `forced_set.md`) found one seeded fault the
selection misses and the forced set cannot name:

- **Seed S12:** a new tracked top-level directory, `sq230_seed_top_level/README.md`. The whole suite then fails exactly
  one file, `tests/test_sq124_gate_record.py` (2,853 s run; the file passes alone without the seed). That test reads
  the tracked tree with `git ls-files` and fails when a top-level path is in neither `gate_record.tree_paths` nor its
  exclusions (squiddy DN-057 R-251 item 2).
- **The plan:** `scoped`, `reach_none: no test file executed or read what changed`, nothing selected.
- **Why, at two places:**
  1. The recorder does not see the read. `git ls-files` is a non-Python child given no path, so neither coverage nor
     the read hook records anything (squiddy SQ-141 Part C.2 named the same limit for `git ls-files` and `git show`).
  2. The planner would not consult it if it did. `gate_reach.Table.readers` (lines 242 to 248) adds the listings of
     every directory ABOVE the path, `parts[:i]` for `i >= 1`, so a listing of the repository root is never asked for,
     and a new top-level file or directory selects only tests that opened that exact path.
- **Why squiddy cannot cover it with data:** `coverage_map.forced` and a slice's `paths` are globs, and no glob over
  repository paths says "a first segment main does not have". `source_readers` is asked only for code paths and
  changed test files (`gate_plan.plan` lines 1119 to 1149), not for a non-code path.
- **How often:** none of squiddy's 110 merges from 2026-11-26 to 2026-12-16 added a top-level entry. The miss is rare;
  it is still a seeded fault, and squiddy's pre-registered refutation (SQ-230's Hypothesis) names exactly this case, so
  squiddy files no switch until it is covered.

## What squiddy asks for

One of these, seldon's choice:

1. **A path whose top-level entry main lacks makes the plan full** (`coverage_forced: new top-level entry <name>`):
   a change to the root's listing is a change to the input of every test that lists the root or the tracked tree.
2. **Or the table records root listings and the planner asks for them:** the recorder records a child `git ls-files`,
   `git ls-tree` or `git status` run in the tree as a listing of `.`, and `Table.readers` includes the listing of `.`
   when the path's first segment is new to main (only a new or deleted entry changes a listing; an edit does not).
3. **Or** `source_readers` is asked for every changed path, code or not, so squiddy can declare
   `tests/test_sq124_gate_record.py: ["*", "*/**"]` and pay its 0.44 s on every change.
