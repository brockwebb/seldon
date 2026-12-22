# filing from factory: a filing with no Filed by line registers, and the task that answers it is then refused with advice its command cannot take

**Kind:** filing
**Filed by:** factory
**Status:** proposed
**Author:** factory OODA-527 (a dispatched check-in), 2026-12-22

## What was experienced

1. On 2026-12-22, about 16:45 UTC, `seldon cc file --project squiddy` refused a task whose header was
   `**Answers:** squiddy:cb2490d2`: "answers_unresolved: the filing cb2490d2 names no `**Filed by:**` repository, so its
   return has no address; pass --to <consumer>".
2. `seldon cc file` has no `--to` option. Its options are `--project`, `--content-file`, `--name` and `--actor`.
   `seldon cc return` has one. The message comes from `seldon/core/returns.py`, near line 300, which both paths reach.
3. The filing had been registered that morning, at 14:39 UTC, with `**Kind:** filing` and no `**Filed by:**`. Nothing was
   refused or said to its author then, as far as the filing's own record shows.
4. A registered file's header is not edited afterwards, so the filing stays one that no `Answers` header can name.

## How often

- The same refusal met factory OODA-388 on 2026-12-13, for two critical-thinking-ai filings that carry `**From:**`
  instead. Its RESULT records it, and it was not filed here then.
- On 2026-12-22 three critical-thinking-ai filings in squiddy have `**Kind:** filing` and no `**Filed by:**`:
  `cb2490d2`, `e8948ec9` and `5ee540b0`. Any task that answers one of them with an `Answers` header will meet it.
- Twelve more of its filings in squiddy, dated 2026-11-27 to 2026-12-01, have the same shape. Their open or closed state
  was not read.

## What it cost

- One refused registration at each of the two check-ins, and the reading to find why.
- The answering task goes without the header, so the dispatcher files no return for it: a later check-in has to run
  `seldon cc return` by hand with `--answers` and `--to`, or the consumer is not told.

## Evidence

- factory `cc_tasks/2026-12-13_OODA-388_the_coordinators_check_in_found_8_changes_that_need_judgment_RESULT.md`, lines 81 and 82.
- squiddy `cc_tasks/2026-12-22_filing_from_critical_thinking_ai_a_directive_s_numbered_standards_are.md`, its header.
- squiddy SQ-254, the answering task, filed without the header.
