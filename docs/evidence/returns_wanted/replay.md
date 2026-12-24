# Replay of AD-036-R65 over the 175 returns of factory's DIAG-033

Made by `docs/evidence/returns_wanted/replay.py` from factory's `docs/evidence/diag033/returns.jsonl`, read only.

| | returns |
|---|---|
| in the table | 175 |
| written `After:` a task of the consumer's | 142 |
| of those, the return's text never names that task (the filing's 136) | 136 |
| **waits of those that would not have been written** | **136** |
| **waits of those that would still have been written** | **0** |
| waits on a task the text does name | 6 |

Of the 136, 121 stood ready while the named task was open: 1,865 hours in all, median 3.6, 9 over 24 hours and 5 over 72.

The hours are an upper bound on what the rule saves. A consumer runs one build task at a time, oldest first, so a return with no `After:` still stands in line behind older work that can run. What it no longer waits behind is a task that cannot.

The 6 whose text names the task would carry no wait either, unless the answering session writes it as `**After:**`. Read by hand, one needed the order:

| repository | return | names | held, hours | what the text says of it |
|---|---|---|---|---|
| hazbrief-mcp | HB-92 | HB-91 | 3.3 | builds on what HB-91 left, so the order was real; written by hand, not by `seldon cc return` |
| hazbrief-mcp | HB-218 | HB-217 | 81.0 | corrects advice HB-217 gave; can run without it |
| icsp_notebook | ICSP-037 | ICSP-019 | 126.6 | names ICSP-019 as an example of a session |
| critical-thinking-ai | CTAI-017 | CTAI-016 | 13.5 | says CTAI-016 already answered another filing |
| critical-thinking-ai | CTAI-033 | CTAI-032 | 8.1 | answers filings CTAI-032 left open; both squiddy tasks had landed |
| factory | FAC-433 | FAC-415 | 10.0 | names FAC-415 as an example of a premise; this wait is the fault SEL-258 fixed |

## The longest that would not have waited

| repository | return | behind | hours |
|---|---|---|---|
| squiddy | SQ-203 | REVIEW-012 | 363.1 |
| critical-thinking-ai | CTAI-087 | REVIEW-014 | 350.0 |
| critical-thinking-ai | CTAI-105 | CTAI-087 | 181.7 |
| critical-thinking-ai | CTAI-107 | CTAI-105 | 178.1 |
| seldon | SEL-164 | SEL-163 | 80.0 |
| factory | FAC-326 | FAC-325 | 56.3 |
| factory | FAC-375 | DIAG-023 | 43.1 |
| factory | FAC-378 | FAC-377 | 42.5 |
| squiddy | SQ-143 | 2026-11-12_consumer_filing_from_seldon_t | 29.4 |
| hazbrief-mcp | HB-191 | HB-190 | 23.9 |

## The reply header

No filing in the table carries `**Reply wanted:**`, which is new, so its effect cannot be replayed. 18 of the 175 returns were closed at filing by `**Nothing to build:**` (2 of them are among the 136).
