# SEL-151: the outage test creates the per-process test database it reads and lifts the outage by restoring one attribute

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-05. **Authored by:** factory OODA-297 (the coordinator), on the `filing_unanswered` episode the factory's age watch raised for filing `155ded79` (48.3 h unanswered).
**Answers:** seldon:2026-12-03_filing_from_factory_an_outage_test_fails_alone_because_it_does_not_create_the_per_process_test_database_it_reads
**Filing answered:** `155ded79`, `cc_tasks/2026-12-03_filing_from_factory_an_outage_test_fails_alone_because_it_does_not_create_the_per_process_test_database_it_reads.md`.
**Failure class:** test:seldon:tests/test_friction001_registration_premises.py | seen before: 2 (seldon:DIAG-001, seldon:REVIEW-012) | cause: the fixture `dispatch_project` requests `neo4j_available` but not `clean_test_db`, and `_outage(monkeypatch, False)` runs `monkeypatch.undo()`, so the test's "database is back" pass reads `seldon-test-p<pid>` only if an earlier test on the worker created it (record: tests/test_friction001_registration_premises.py:107 and :126) | change: removes the cause | sfv: unclassed
**Governing:** SEL-091 and SEL-094 (order-dependent and seed-dependent gate reds); AD-036 (a filing is answered by its task: R6, R17); `~/GitHub/CLAUDE.md` section 5 (a test owns its preconditions). On main at 2026-12-05 the fixture and `_outage` still read as the filing describes.
**Prior art:** test isolation and order dependence (Luo et al., "An Empirical Analysis of Flaky Tests", FSE 2014: order-dependent tests are fixed by making each test set up the state it reads); pytest's `monkeypatch.setattr` returns nothing to undo singly, so the outage keeps the original and restores it.
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Model:** primary
**Spend:** est. 0.2M tokens. Basis: one fixture line and one helper in one test file, the test run alone red then green, and the suite run once.
**Parts:** A 1.
**Network:** none
**Exclusive:** no
**Touches:** tests/test_friction001_registration_premises.py

## Part A: the test owns its precondition

1. Reproduce it alone on this base, before any change:
   `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest "tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback" -q -p no:randomly -p no:cacheprovider`.
   Record the result in the RESULT. If it passes alone, write that and the run's output, and still make steps 2 and 3,
   which remove the order dependence the reading shows.
2. Make `dispatch_project` request the fixture that creates the per-process database (`clean_test_db` in
   `tests/conftest.py`; confirm its name there).
3. Make `_outage` lift the outage by restoring the one attribute it replaced (keep the original
   `dispatch_cmd._claim_in_flight` and `monkeypatch.setattr` it back), not `monkeypatch.undo()`, so the fixture's
   `delenv` of `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` holds for the whole test.
4. Run the test alone (the command of step 1) green, then the whole file, then the full suite.
5. The RESULT carries a section `## For factory` that says the test now passes alone, so a scoped gate that schedules
   it first on a worker no longer reads red on any branch; nothing is asked of factory.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback -q -p no:randomly -p no:cacheprovider` passes.

## What NOT to do

- Change no code under `seldon/`; the defect is in the test.
- Do not mark the test flaky, skip it or add a retry.
- Edit no file in another repository.
