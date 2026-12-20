# Filing from factory: every answered filing makes a return session, and two in five do nothing the receiving repository can use

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-20. **Author:** factory OODA-489 (the coordinator's check-in), from factory DIAG-033's RESULT, "Recommendations", items 1, 2, 3 and 6.
Governing: seldon AD-036-R16 (an answer files its own return) and R35; `seldon/core/returns.py` (`DEFAULT_HEADERS`, the `Nothing to build:` opt-out, `latest_open`, `_with_producer_wait`, `render`); `docs/conventions/dispatched_session_protocol.md` "The RESULT's section"; AD-029 and SEL-262 (a return's predecessor).

**Failure class:** none (looked up: `return_unfiled`, which is a different and fixed class, cause SEL-124; no class holds return volume) | seen before: first | cause: no step decides whether a filer needs a reply, and a return's `After:` is the receiving repository's latest open task (record: factory `cc_tasks/2026-12-20_DIAG-033_why_return_tasks_exist_what_each_one_did_and_what_keeps_producing_them_diagnosed_read_only_RESULT.md`, "Step 3" and "Step 7") | change: none in seldon from factory | sfv: none (a rule that makes a task for every answered filing, not a failure of state fidelity)

This reports what factory measured. It names the conditions and DIAG-033's recommendations; seldon decides and designs its own change.

## 1. What factory measured

DIAG-033 (read-only, script `docs/evidence/diag033/count_returns.py` in factory, table `returns.jsonl`) counted every return in every registered repository, 2026-11-03 to 2026-12-20:

- 175 returns, 14.2M tokens, median 82k a session.
- Of 150 finished: 53 changed code, configuration or a test; 27 reported a finding (15 of those findings were left in a RESULT and read by no one); 38 ran a check that found nothing (2.8M); 3 only acknowledged; 18 closed at filing with `Nothing to build:`; 11 changed only documents or ledgers.
- Wasted share by week: 21% in week 48, 57% in 49, 41% in 50, 50% in 51. Volume falls with filings; the rate does not.
- 136 returns waited behind a predecessor their body never names: 1,865 hours, 5 over 72 hours (squiddy SQ-203, 363 hours behind a held review).
- Check-ins that read a return's finish add about 25% on top of the returns' own tokens (week-50 sample).

## 2. The conditions (DIAG-033, step 7)

- **C1.** No code decides whether the filer wants a reply. The one opt-out, `**Nothing to build:**` (`returns.py:125-128`, `965-973`), is not named in the protocol a session reads (`dispatched_session_protocol.md:90-94`). It appears in no RESULT after 2026-12-09.
- **C2.** An answering session hands its own acceptance check to a model session in the filer's repository: 37 of the 41 (c) and (d) bodies ask for a check, and 22 of the 38 (c) checks are a command whose exit decides.
- **C3.** factory, the coordinator, filed 99 of the 175 filings answered, 71 into seldon, and 31 of 65 classified returns from those did nothing in factory.
- **C4.** `After:` names `latest_open` at filing and is never re-read, so a hold placed later, or a chain of returns, strands the return (SEL-258 and SEL-262 judge only at filing).

## 3. What factory recommends (DIAG-033 items 1, 2, 3 and 6)

1. For C1 and C3: let a filing say whether its filer wants a reply (in Hohpe and Woolf's Request-Reply, a message that wants no reply carries no Return Address). With no reply wanted, write the return closed at filing, as `Nothing to build:` does now. Name the `Nothing to build:` header in the protocol's "The RESULT's section".
2. For C2: let the answering task's section carry consumer-side `check:` lines that code runs against the consumer's tree at the merge, and make a return session only when a check fails or the section asks for an edit.
3. For C4: stop choosing a return's predecessor from the receiving repository's latest open task; use the producer wait (R35) alone, or re-read the predecessor at each pass.
4. For the findings left in RESULTs: when a return records a finding, it files or names the task that carries it, as `## Filed` does for a diagnosis (`render`, "Part A: apply it").

## 4. For factory

Factory wants no return session for this filing. The answering task's `## For factory` section should carry `**Nothing to build:**` with the task id that answered, which closes the return at filing; factory's check-in reads the answering RESULT from the record.
