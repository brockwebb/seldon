# RESULT: SEL-388, the test's fake task rows now follow the query, and the red test passes

**The red test passes.** `tests/test_moving.py` went from 1 failed, 20 passed to 21 passed.
**A new list column will not break this fake again.** The fake now reads the names the query collects into lists from the query's own text,
and gives each row an empty list for any it lacks. The hand-written `predecessors` and `writes_with` are gone from the test.

Recall used: seldon:2026-12-30_SEL-386_filing_436c8ed4_is_answered_a_part_a_session_leaves_undone_on_purpose_RESULT
**Failure class:** test:seldon:tests/test_moving.py | seen before: first | cause: as filed; the fake's rows were written by hand, and SEL-386 added `carries` | change: removes the cause | sfv: none (a test fake behind the query it stands for)
**Addenda to the task:** none. **Date:** 2026-12-30.

## Checks

- **Reproduced first:** `KeyError: 'carries'` at `seldon/commands/dispatch.py:198`, the only failure in the file.
- **After the change:** the acceptance command gives 21 passed.
- **The next new column:** I ran the real `_tasks` over the fake with a made-up column, `brand_new`, added to the query text. The rows
  carried it. This was a one-off script, not a test in the repository.
- **The whole suite was not run,** as the task says.

## Other fakes of this query

None found. I searched `tests/` for every hand-written `session` or `run` and every replaced `_tasks`. The other fakes stand in for other
queries, or fail on purpose. `tests/test_sel273_re_merges_holds_and_release_links_keep_their_bounds.py` replaces `_tasks` itself with a
finished row, so it never reads the query's columns.

## Limits

- **It covers list columns only.** A new plain column that the code reads from every row would still have to be added to the fake's rows.
- **It reads the form `collect(...) AS name` with no brackets inside.** A list written another way would fail with the same `KeyError`.

`seldon/commands/dispatch.py` is unchanged. The open main-red Issue and SEL-374 are left to the dispatcher.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
