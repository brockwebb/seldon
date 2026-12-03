# Filing from factory: `test_an_outage_is_one_refusal_and_one_notification_not_a_traceback` fails alone and passes with its file, so a scoped gate can go red on an order it did not choose

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-03. **Author:** factory OODA-212 (the coordinator's check-in), from seldon DIAG-001's RESULT section 4,
last bullet, which named this and filed nothing for it (its three-task limit was spent). Governing: seldon SEL-091 and
SEL-094 (order-dependent and seed-dependent gate reds).

## What the record says

- seldon DIAG-001's stop gate, round 2, ran seldon's scoped gate (documents, task_records): `1 failed, 665 passed,
  1 skipped`. The one failure was
  `tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback`,
  raising `DatabaseNotFound ... 'seldon-test-p<pid>'` from `seldon/commands/dispatch.py:213` (`_claim_in_flight`).
- DIAG-001's branch changed no code. Run alone in its worktree, the test failed the same way twice; run with its whole
  file it passed (`6 passed`).
- Reading (this check-in's, of the test's text; not reproduced here): the test's middle step, "the database is back",
  calls `_outage(monkeypatch, False)`, which runs `monkeypatch.undo()` and restores the real `_claim_in_flight`. That
  pass then reads the per-process test database (`tests/conftest.py`, `seldon-test-p<pid>`). The test's fixture
  `dispatch_project` requests `neo4j_available` but not `clean_test_db`, which is what creates that database, so the
  test passes only when an earlier test on the same worker made it. `monkeypatch.undo()` also undoes the fixture's
  own `delenv` of `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` for the rest of the test, a second order effect worth
  removing in the same fix.

## What is asked

Reproduce it alone on main (`python -m pytest "tests/test_friction001_registration_premises.py::test_an_outage_is_one_refusal_and_one_notification_not_a_traceback" -p no:randomly`), and
make the test own its precondition: it (or `dispatch_project`) requests the fixture that creates the per-process
database, and the outage is lifted by restoring the one attribute rather than `monkeypatch.undo()`. Answer with the task that does it, or a recorded decline. Until then a scoped
gate that happens to schedule this test first on a worker reads red on any branch; DIAG-001's round-2 red was one.
