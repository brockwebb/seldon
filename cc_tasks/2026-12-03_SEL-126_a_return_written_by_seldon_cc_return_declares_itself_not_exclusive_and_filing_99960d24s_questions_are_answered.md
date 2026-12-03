# SEL-126: a return written by `seldon cc return` declares itself not exclusive, and filing 99960d24's three questions are answered

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-03. **Authored by:** factory OODA-235 (the coordinator's check-in), answering filing `99960d24`, which had waited 48.8 h with no answering task.
**Answers:** seldon:2026-12-01_filing_from_factory_a_return_task_written_by_seldon_cc_return_carries
**Filing answered:** `99960d24`, `cc_tasks/2026-12-01_filing_from_factory_a_return_task_written_by_seldon_cc_return_carries.md` and its ADDENDA 01 and 02.
**Governing:** AD-034-R1 (a task with neither concurrency header runs alone) and AD-034-R45 (`optimistic`, SEL-098); AD-036-R12 (the return writer applies the consumer's registration gates); factory CLAUDE.md "The coordinator" section 3 and FAC-200 (a task is filed `Exclusive: no` with a `Touches` naming the files it changes and its own evidence directory). Prior art: least privilege / declare-what-you-hold (Saltzer and Schroeder 1975), as AD-034 already applies it per task; this changes only the writer's default, not the scheduler.
**Failure class:** 99960d24 | seen before: first (no class holds it; the filing records 4 instances in factory: FAC-158, FAC-206, FAC-210, FAC-223) | cause: `DEFAULT_HEADERS` in seldon/core/returns.py writes no `Exclusive` or `Touches`, and `parse_concurrency` reads absent as exclusive under `declared` (record: seldon/core/returns.py:67, seldon/core/dispatch.py:566) | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: one constant and its render path in `returns.py`, one test file, and three questions answered from the dispatch log and the registered repositories' task files; the build reference class SEL-116 cites (actual median 226k, 80th percentile 351k), plus the count across repositories.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/returns.py, tests/test_sel126_return_declares_its_concurrency.py, docs/evidence/sel126/

Read first: the filing and both its addenda, `seldon/core/returns.py` (`DEFAULT_HEADERS`, `write_return`, the render
that writes the headers), `seldon/core/dispatch.py` `parse_concurrency` and the AD-034-R1/R45 comment above it, and
`tests/test_sel052_returns.py`. Glob and read every sibling `*SEL-126*ADDENDUM*.md`.

## Part A: a return declares what it holds, and the filing's questions get answers

1. Write the test first (`tests/test_sel126_return_declares_its_concurrency.py`) and see it fail: a return written
   with no section headers and no `returns.headers` carries `**Exclusive:** no` and a `**Touches:**` that parses under
   `parse_concurrency` with no error and names the return's own evidence directory (`docs/evidence/<its token, lower
   case>/`, the form factory files by, FAC-200); a `For <consumer>` section or `returns.headers` that sets either
   header still overrides it; a `Nothing to build` return is unchanged in what it does.
2. Make the writer emit the two headers. If the return's token is not known when the headers are built, compute the
   Touches value where the token is, and say in the RESULT where that is. Do not change `parse_concurrency` or the
   `declared` default for any other task.
3. Answer the filing's three questions in the RESULT, each from the record, not from memory:
   (1) whether a return was meant to be exclusive (this task's answer: no, unless its section says so; cite what you
   find in AD-036 that says otherwise, if anything);
   (2) where a task deferred on concurrency pass after pass is visible to a tool today (last-pass record, stuck
   record, portfolio brief, the ready mark), named by file and line; if only the log, say so and file it as a seldon
   finding in `docs/evidence/sel126/` with the fix it would take, not built here;
   (3) the count, across every registered repository's `cc_tasks/`, of return files with neither header, written to
   `docs/evidence/sel126/returns_without_concurrency.md` with the command that produced it.
4. The RESULT has a `## For factory` section with a body (an answering session cannot stop without it, SEL-124):
   what factory does with what landed. If nothing, its first line is `**Nothing to build:** <reason>`.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_sel126_return_declares_its_concurrency.py tests/test_sel052_returns.py -q -p no:cacheprovider` passes.
- `check: test -f docs/evidence/sel126/returns_without_concurrency.md` passes.

## What NOT to do

- Do not edit any registered return's header in place (its merge blocks `spec_modified`, AD-038-R48).
- Do not change `dispatch.concurrency` in any project's `seldon.yaml`.
- Do not build the visibility fix for question 2 here.
- Nothing is asked of the operator; write no `for_operator` item.
