# Open filings with no `**Filed by:**` line, and how each one's answer is returned

SEL-285 Part B, step 4. Nothing was written to another repository.

Read at 2026-12-24T05:59Z by `open_without.py`, live from each graph.

| Repository | Filings | Without the line | Open | Open without the line |
|---|---|---|---|---|
| seldon | 161 | 0 | 24 | 0 |
| squiddy | 147 | 34 | 31 | 15 |
| hazbrief-mcp | 7 | 0 | 1 | 0 |
| ai-readiness-kg | 3 | 0 | 1 | 0 |
| icsp_notebook | 4 | 0 | 2 | 0 |
| arnold | 4 | 0 | 4 | 0 |
| aacps-ai-policy | 7 | 0 | 0 | 0 |
| critical-thinking-ai | 14 | 0 | 2 | 0 |
| factory | 11 | 0 | 2 | 0 |

## squiddy

| Filing | From, by its own text | Tasks naming it | File |
|---|---|---|---|
| `6f119b2e` | critical-thinking-ai | SQ-222 (finished) | `cc_tasks/2026-12-13_critical_thinking_ai_ctai110_readable_pdf_cannot_replace_unreadable_folded_copy.md` |
| `da311759` | critical-thinking-ai | SQ-226 (finished), SQ-227 (finished) | `cc_tasks/2026-12-14_critical_thinking_ai_ctai111_stale_verification_detail_after_copy_replaced.md` |
| `d3f25346` | critical-thinking-ai | SQ-226 (finished), SQ-227 (finished) | `cc_tasks/2026-12-14_critical_thinking_ai_ctai111_segment_text_of_a_held_book_in_tracked_evidence.md` |
| `2043e5ae` | critical-thinking-ai | SQ-228 (finished) | `cc_tasks/2026-12-14_critical_thinking_ai_ctai112_unchanged_row_reverts_entry_by_descriptive_revision.md` |
| `2d9e9b20` | critical-thinking-ai | SQ-258 (finished) | `cc_tasks/2026-12-22_filing_from_critical_thinking_ai_a_work_with_no_identifier_and_no_copy.md` |
| `fa37b750` | critical-thinking-ai | SQ-258 (finished) | `cc_tasks/2026-12-22_filing_from_critical_thinking_ai_the_kit_s_acquire_writes_metadata_onl.md` |
| `5bf15f40` | critical-thinking-ai | SQ-259 (queued) | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_an_entry_that_starts_active_and_ends.md` |
| `8ec30340` | critical-thinking-ai | SQ-259 (queued) | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_the_emitter_squiddy_init_seeds_gives.md` |
| `0032c654` | critical-thinking-ai | SQ-259 (queued) | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_attaching_a_held_text_m_11_withdraws.md` |
| `4a5cec7d` | critical-thinking-ai | SQ-259 (queued) | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_acquire_puts_back_an_abstract_the_gra.md` |
| `64fb59c9` | critical-thinking-ai | none | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_ctai_141_a_resumed_extraction_calls_s.md` |
| `8a3ba563` | critical-thinking-ai | none | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_ctai_141_an_extractor_s_answer_that_c.md` |
| `2597f62e` | critical-thinking-ai | none | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_ctai_141_a_402_page_book_s_parse_ende.md` |
| `c8098981` | critical-thinking-ai | none | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_ctai_142_a_passage_that_writes_as_two.md` |
| `f4264d8e` | critical-thinking-ai | SQ-260 (queued) | `cc_tasks/2026-12-23_filing_from_critical_thinking_ai_a_parse_replaces_a_work_s_text_for_ev.md` |

## The commands, run in squiddy's checkout

Every one of the 15 came from critical-thinking-ai. Each command below was resolved against the live graphs on 2026-12-24 with
the reader `seldon cc return` uses, and nothing was filed.

**Answered and finished, and critical-thinking-ai was never told (4).** No RESULT has a `## For critical-thinking-ai` section, which the
return is written from, so the command is refused until one is added to it.

```
seldon cc return cc_tasks/2026-12-14_SQ-222_filing_6f119b2e_is_answered_the_operators_choice_of_a_held_copy_is_recorded.md --answers squiddy:6f119b2e --to critical-thinking-ai
seldon cc return cc_tasks/2026-12-15_SQ-226_filing_da311759_is_answered_a_passing_acquire_on_a_replaced_copy_rewrites_verification_detail.md --answers squiddy:da311759 --to critical-thinking-ai
seldon cc return cc_tasks/2026-12-15_SQ-227_filing_d3f25346_is_answered_an_extractions_record_of_a_held_text_is_held_not_tracked.md --answers squiddy:d3f25346 --to critical-thinking-ai
seldon cc return cc_tasks/2026-12-15_SQ-228_filing_2043e5ae_is_answered_a_stated_row_that_has_not_moved_since_the_catalog_carried_it_does_not_revise_an_in_graph_entry.md --answers squiddy:2043e5ae --to critical-thinking-ai
```

**In a queued task with no `**Answers:**` header (4).** Run it once SQ-259 is merged. Run earlier, from its branch, it files the return and
leaves the filings open, and it has to be run again afterwards.

```
seldon cc return cc_tasks/2026-12-24_SQ-259_filings_5bf15f40_8ec30340_0032c654_and_4a5cec7d_are_answered_an_admission_ends_right_and_keeps_what_it_wrote.md --answers squiddy:5bf15f40 --answers squiddy:8ec30340 --answers squiddy:0032c654 --answers squiddy:4a5cec7d --to critical-thinking-ai
```

**In a task that already answers another repository (3).** SQ-258 answers factory (`fe937e21`), and SQ-260 answers seldon (`fb2498b3`).
The commands both files give are refused, because a task has one return and so one consumer (AD-036 ADDENDUM 19). A small task of its own
in squiddy returns these answers, with this header and the `## For critical-thinking-ai` section the first task's RESULT holds:

```
**Answers:** squiddy:2d9e9b20, squiddy:fa37b750
**Return to:** critical-thinking-ai
```

For SQ-260 the first line is `**Answers:** squiddy:f4264d8e`. Then `seldon cc return <that task's file>`, or its merge, files the return.

**Named by no task yet (4):** `64fb59c9`, `8a3ba563`, `2597f62e`, `c8098981`. The task that answers one carries both lines above with its
id, and its merge files the return. No command is needed.

The `**Return to:**` line needs the seldon release that holds SEL-285. The `--to` commands work today.
