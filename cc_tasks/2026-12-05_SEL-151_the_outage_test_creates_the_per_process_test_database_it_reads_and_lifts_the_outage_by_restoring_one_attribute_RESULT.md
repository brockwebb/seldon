# RESULT: SEL-151, the outage test creates the per-process test database it reads and lifts the outage by restoring one attribute

**Done.** `test_an_outage_is_one_refusal_and_one_notification_not_a_traceback` was red when run alone on this base.
It is now green alone, across the whole file and in the full suite. Only the test file changed. No code under
`seldon/` was touched.

**Date:** 2026-12-06. **Task:** `cc_tasks/2026-12-05_SEL-151_the_outage_test_creates_the_per_process_test_database_it_reads_and_lifts_the_outage_by_restoring_one_attribute.md`. There were no addenda.
**Answers:** seldon:2026-12-03_filing_from_factory_an_outage_test_fails_alone_because_it_does_not_create_the_per_process_test_database_it_reads
**Recall used:** none. The SEL-091 RESULT (the autouse cleaner for `neo4j_driver` users) explains why the fixture
was missed: the cleaner runs only for tests that already request `neo4j_driver`, and this one did not. The task
file had already named the change, so the recall did not alter the approach.
**Spend:** 61,555 tokens at `part_complete` Part A (est. 0.2M), wall 1,852 s.

## Step 1: reproduced alone, before any change

`python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest "tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback" -q -p no:randomly -p no:cacheprovider`

```
E       neo4j.exceptions.ClientError: {neo4j_code: Neo.ClientError.Database.DatabaseNotFound} {message: Database does not exist. Database name: 'seldon-test-p65712'.} {gql_status: 22000} {gql_status_description: error: data exception}
FAILED tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback
1 failed in 3.75s
```

The failure matches the filing's reading. The "database is back" pass reads `seldon-test-p<pid>`, and nothing in
the test creates that database.

## Steps 2 and 3: the changes (`tests/test_friction001_registration_premises.py`)

- `dispatch_project` now requests `clean_test_db` (the name is confirmed in `tests/conftest.py:199`). It depends on
  `neo4j_driver`, which creates the per-process database. Because `neo4j_driver` is now in the fixture closure,
  SEL-091's autouse `_neo4j_tests_start_on_an_empty_graph` applies to this test as well.
- `_outage(monkeypatch, False)` now restores the one replaced attribute,
  `monkeypatch.setattr(dispatch_cmd, "_claim_in_flight", _REAL_CLAIM_IN_FLIGHT)`. Before, it called
  `monkeypatch.undo()`. The original function is captured once, at module import (`_REAL_CLAIM_IN_FLIGHT`). With
  `undo()` gone, the fixture's `delenv` of `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` stays in force for the
  whole test. The module import of `seldon.commands.dispatch` was moved to the top of the file to support this.

The test is not marked flaky or skipped, and no retry was added.

## Step 4: green

- Alone (the Step 1 command): `1 passed in 6.20s`.
- Whole file: `6 passed in 8.74s`. `pyflakes` on the file is clean.
- Full suite (`-n auto`, `PYTHONPATH` set to the worktree, run through dotenv): `5462 passed, 8 skipped in 1692.25s (0:28:12)`, `EXIT=0`.

## For factory

The outage test now passes when run alone. A scoped gate that schedules it first on a worker therefore no longer
reads red, on any branch. Nothing is asked of factory.
