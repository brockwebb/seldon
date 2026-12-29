# RESULT: SEL-363, a finish names the tests its branch removed or newly skips when no text says them by name

**Date:** 2026-12-29. **Outcome:** done, Part A.

1. **Every finish now carries `tests_removed_unsaid`,** and one line of the pass's log gives the count and the first five names.
2. **The Stop gate tells the session once,** while it can still add a sentence to its RESULT. The gate's verdict stays `pass`.
3. **Nothing is refused or held.**

**The replay came out as expected: 59 of the 78 merges are named, with all 7 silent merges and all 13 of their tests.**
It names 411 tests, not 409. The 2 more are HB-175's: it marked a whole test file `xfail`, which the earlier count kept as one
row for the file. The rule names each old test such a mark reaches.

Recall used: seldon:2026-12-23_SEL-287_filing_0a2d2765_is_answered_a_late_addendum_is_said_to_be_late_and_a_finish_names_what_its_session_was_not_given_RESULT, seldon:LESSON-003

**Failure class:** test_removed_unsaid | seen before: 7 merges | cause: nothing compared a branch's test functions with its base's | change: adds a sensor

**Addenda read:** ADDENDUM 01, followed: a test is said by its own name, or by its file's name when the whole file went.

## What the field says

- `[]`: nothing to name. Otherwise a list of `{test, how}`, where `test` is pytest's id and `how` is `removed` or `skipped`.
- `null`, with `tests_removed_unsaid_error`: the branch could not be compared, and why (no branch, or a test file that does not parse).
- **It means "not said by name", not "said nowhere".** The log's line says so too.
- The merge record gains `merged_onto`, main as the branch was put onto it. Without it a landed branch has nothing to be compared with.
- The Stop gate's record has the same key: the list, and whether the session was asked.

## Beyond the 78

I ran the rule over the 1,238 other merges that touch a test file. It names 4:

- **ICSP-057:** marks that skip four old tests in whole files, the same kind as HB-175.
- **CTAI-211 (30 tests), FAC-721 (5), SQ-315 (1):** they removed tests and merged after the count was taken. I did not read whether their
  RESULTs say it in other words.

## What it does not see

A test that stays and checks less, a dropped `parametrize` case, a test left out by configuration, a skip inside a helper or
fixture, a conditional `pytest.skip` that lost its condition, and tests that are not Python.

## Evidence

| Check | Result |
|---|---|
| The new test file before the code (`docs/evidence/deleted_tests/red_finish.txt`) | 26 failed, 17 passed; the 17 are cases where nothing should be named or asked |
| The same file after, with whole serial and parallel passes that merge | 43 passed |
| Replay (`docs/evidence/deleted_tests/replay.txt`) | as above; no merge failed to compare |
| Time per merge, on a machine with load above 40 | median 0.32 s, longest 8.5 s |
| Serial transcript, re-recorded | equal to the old one once the new keys are removed (`transcript_check.py`) |
| 83 test files (the gate's own plan of 16, and the dispatcher, finish, merge and Stop gate files), each in its own process | 1415 passed, 3 failed; the 3 are not from this change, see below |

The whole suite was not run; the merge gate selects for this change.

**A failure that was there before:** three tests of `tests/test_sel125_r41_reads_a_merged_finish.py` fail when the file runs alone,
because the test database they read does not exist (`DatabaseNotFound`). The starting commit `239ef318` fails the same three in the
same way. It seems another file has to create the database first. I did not fix it.

**The Stop gate refused this session once, and the fault was in my tests.** They ran the Stop hook with no Neo4j password, so it
offered a default one. Three wrong logins lock Neo4j for every process on the machine for 5 seconds, and one test met that lock. The
hook's scratch project now names an address nothing listens on, as `tests/test_init.py` does. I fixed the same fault in
`tests/test_a_session_is_told_of_a_part_it_did_not_record.py`. Three runs side by side then passed, with no new failed login in
Neo4j's log. `tests/test_friction002_stop_hook_gate.py` and `tests/test_sel124_answering_session_stops_with_its_consumer_section.py`
start the hook with a like environment; I did not check or change them.

**The number to watch:** finishes with a non-empty `tests_removed_unsaid`, read 30 days after this is released, beside the count of
merges that removed a test (`count.py` gives it). The replay's 59 is what sessions wrote when nobody asked them, so it should fall.

**Files outside Touches:** `seldon/commands/dispatch.py` (the one writer of every finish), `seldon/commands/dispatch_stations.py` (the
Stop hook), `docs/conventions/dispatched_session_protocol.md`, and `tests/test_dispatch_serial_transcript.py` with its fixture.
