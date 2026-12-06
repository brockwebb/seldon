# SEL-165: filing dc4c5ad8 is answered: the classifier breaker is read only from the CLI's own record, and a session the network cut off is `interrupted` ahead of it

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-06. **Authored by:** SEL-152 (seldon's rulings on ten waiting filings), ruling on filing `dc4c5ad8`.
**Answers:** seldon:2026-12-03_filing_from_factory_the_breaker_reading_matches_its_own_text_inside_a_tool_result_so_a_session_the_network_cut_off_is_recorded_classifier_breaker_and_not_resumed
**Filing answered:** `dc4c5ad8`, `cc_tasks/2026-12-03_filing_from_factory_the_breaker_reading_matches_its_own_text_inside_a_tool_result_so_a_session_the_network_cut_off_is_recorded_classifier_breaker_and_not_resumed.md`.
**Governing:** FRICTION-002 Part D (`_classifier_reading`); AD-034 ADDENDUM 02 (the breaker does not veto green work); AD-034-R21 to R23 (SEL-040: a session its transport cut off is `interrupted` and resumed). The ruling is in `docs/evidence/filing_rulings_2026_12_05/rulings.md`, filing 4.
**Prior art:** the CLI's stream-json output distinguishes records the CLI writes (`system` records and the final `result` record) from conversation content (`user` tool results, `assistant` text). Reading a status from the producer's own status channel and never from payload is the in-band signalling defect's standard cure: control information is carried out of band. SEL-040's `interruption.classify` is the existing reader of the transport class.
**Failure class:** kind:finish:classifier_breaker | seen before: 5 (seldon `dispatch_finished` outcome `classifier_breaker`: eadf9e03, 881f8fce, 729a80ba, 8315cc7a, a11a308e) | cause: `_classifier_reading` tests the breaker string over every byte of the log, and in seldon's 66 logs that hold the string, it sits only in `user` and `assistant` records, never in one the CLI writes (record: seldon/commands/dispatch.py:2272; docs/evidence/filing_rulings_2026_12_05/breaker_reading.txt) | change: removes the cause
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.3M tokens. Basis: fourteen SEL RESULTs of 2026-12-04 and 05 record 75k to 306k actual; the build reference class has median 226k and 80th percentile 351k. This is one reader function, its order against `interruption.classify` at the finish, and a test on a real log tail.
**Parts:** A 1.
**Network:** allowlist: code.claude.com, docs.claude.com
**Exclusive:** no
**Touches:** seldon/commands/dispatch.py, seldon/core/stations.py, tests/test_sel165_breaker_from_the_clis_record.py, docs/evidence/sel165/

## Why

SEL-110's session read `seldon/core/stations.py`, which defines the breaker string. The network then cut it off
(`api_error: connection_failed`), and its finish was recorded `classifier_breaker` with zero `classifier_block` events.
It was therefore not resumed, and SEL-122 had to land its work by replay.

SEL-152 measured the reading over seldon's own logs:
- the breaker text sits in a `user` record in 63 logs and in an `assistant` record in 3;
- it sits in a `result` or `system` record in none;
- it sits in a plain line in none.

Any seldon task that reads the breaker code trips the false reading again.

## Part A: the breaker from the CLI's record, and the transport first

1. Find the CLI's own breaker record. Search every registered repository's `logs/dispatch/` for the string in a record
   that is not `user` or `assistant`, and for a finish with three or more `classifier_block` events.
   - If none is found, read the CLI's documentation for headless mode and stream-json (network as declared: the
     allowlist's two documentation hosts, read-only, and only in this case).
   - Record what was found, and where, in `docs/evidence/sel165/record.md`. Do not guess the shape. If neither source
     gives it, the reader takes the breaker from the recorded `classifier_block` count (FRICTION-002's 3 consecutive
     or 20 total) alone, and says so.
2. Write the test first (`tests/test_sel165_breaker_from_the_clis_record.py`) and see it fail:
   - SEL-110's real log tail (from `logs/dispatch/`, trimmed to the records needed) is classed `interrupted`, not
     `classifier_breaker`;
   - a log whose only breaker text is in a `user` tool result is not a breaker;
   - the CLI's record found in step 1 is still a breaker.
   - Keep `tests/test_friction002_auto_mode.py` and `tests/test_disp002_breaker.py` green. If their fake CLI prints the
     breaker in a form step 1 shows the real CLI never writes, change the fake to the real form, and say so in the
     RESULT.
3. Change `_classifier_reading` to parse the log from the offset line by line and read the breaker only from the
   records step 1 names. At the finish, run `interruption.classify`'s transport reading before the breaker. A finish
   with transport evidence is `interrupted`.
4. Re-read the five recorded `classifier_breaker` finishes with the new reader, read-only. Record in
   `docs/evidence/sel165/` which of them were false. Change no past record.

Acceptance:
- `check: pytest tests/test_sel165_breaker_from_the_clis_record.py tests/test_friction002_auto_mode.py tests/test_disp002_breaker.py -q` passes.
- `check: test -f docs/evidence/sel165/record.md` passes.

## What NOT to do

- Do not rewrite or re-emit any past `dispatch_finished` record. The re-reading is evidence only.
- Do not change the breaker's thresholds or the AD-034 ADDENDUM 02 rule that it does not veto green work.
- Write no `for_operator` item.
