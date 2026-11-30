# AD-036 ADDENDUM 19: one return answers every filing its task answers

**Date:** 2026-11-30. **Status:** Accepted. Implemented by SEL-074
(`cc_tasks/2026-11-29_SEL-074_five_open_filings_are_answered_a_return_that_answers_two_the_held_ring_the_dashboards_other_protected_paths_and_fc26.md`).
**Answers:** aacps-ai-policy `d1a92cfa` (a task that answers two filings can return and close only one), and the
second live case SEL-074 ADDENDUM 01 names, hazbrief-mcp HB-249 (`fcb996b5`).
**Amends:** AD-036-R16 (the header names one filing) and AD-036-R18 (`--answers` refuses a value that differs from
the header). **New:** AD-036-R36.
**Code:** `seldon/core/dispatch.py` (`parse_answers`, `ANSWERS_GRAMMAR`), `seldon/core/returns.py` (`resolve_all`,
`_close_each`, `write_return`, `render`), `seldon/commands/cc.py` (registration's `answers_external`; `cc return
--answers`, repeatable). **Tests:** `tests/test_sel074_four_filings.py`; `tests/test_sel013r_answers_files_its_return.py`
(the grammar's pins, updated).

## 1. Evidence

- aacps-ai-policy AP-10 (`b7efab08`) answered two factory filings registered in aacps-ai-policy, `380fd425` and
  `1625fd48`. factory FAC-85 asked for "one `seldon cc return` for both filings". The header took one ref, so AP-10
  returned `1625fd48` and left `380fd425` open with its work done.
- hazbrief-mcp HB-249 (`9adeca46`) answered `465665a4` and `fcb996b5`. Its return (factory FAC-117, `7d8deba6`)
  closed `465665a4`. The second run, `--answers hazbrief-mcp:fcb996b5`, was refused `answers_unresolved` because the
  task file's header named `465665a4` (`returns.py`, the R18 refusal). FAC-117's text already carries both filings'
  dispositions.
- The old rule's stated reason (`parse_answers`'s docstring) was "a task that answers two filings files two returns".
  It could not: `find_return` keys a return on the answering task's id, so a second return to the same consumer is
  found as the first and never written.

## 2. Prior art

### Internal

- AD-036 ADDENDUM 09 (R16) names the pattern: Request-Reply with a Return Address and a Correlation Identifier.
  - internal receipt: query "Correlation Identifier" | repo seldon@3fd1ec08afcd420c61edd3181a622249c3df5f92 | hits docs/design/AD-036_ADDENDUM_09_an_answer_files_its_own_return.md:45, docs/design/AD-036_ADDENDUM_09_an_answer_files_its_own_return.md:21, docs/decisions/REGISTER.md:535
- No repository holds a rule for one reply that answers several requests:
  - internal receipt: query "correlation identifier reply answers several requests" | repo seldon@3fd1ec08afcd420c61edd3181a622249c3df5f92 | hits none

### External

Cited from memory (this task's Network line is `none`).

- **Hohpe and Woolf, *Enterprise Integration Patterns* (2003), "Aggregator" and "Correlation Identifier".** A reply may
  carry the identifiers of every request it answers; the correlation set is what the requester matches on. Adopted: the
  `**Answers:**` header is the correlation set, and the return address is shared, so the filings must share one
  consumer.

## 3. Rulings

- **AD-036-R36. A task's `Answers:` header may name several filings, `<repo>:<ref>, <repo>:<ref>`, that return to one consumer; registration resolves each and records them all in `answers_external`, and refuses filings with two consumers (`answers_unresolved`); `seldon cc return --answers` is repeatable and each value adds to the header's filings, never replaces them; the one return names every filing it answers and closes each still-open filing in the producer's graph (AD-036-R17), and a filing named after the return was filed is closed by that same return, with no second return written.**
  This amends R16, whose header named one filing, and R18's last clause, which refused an `--answers` value that
  differed from the header: that refusal guarded against an override, and an addition overrides nothing. Two consumers
  stay two tasks, because a task has one return written from one `For <consumer>` section.
