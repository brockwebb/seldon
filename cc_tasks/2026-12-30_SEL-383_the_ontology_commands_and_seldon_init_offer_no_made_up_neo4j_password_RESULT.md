# RESULT: SEL-383, the ontology commands and seldon init offer no made-up Neo4j password

1. **Two places offered the word `password`:** the driver behind `seldon ontology` (`ingest`, `sync`, `sync --all`, `list`), and the one in `seldon init`, which `seldon project new` also uses. Both now use the driver `seldon/config.py` makes. The search found no third driver.
2. **An ontology command with no password set** ends with exit 1 and one line: `Error: no Neo4j password is set, so no login was tried: set NEO4J_PASSWORD or NEO4J_PASS in the environment or in the project's .env`.
3. **`seldon init` with no password set** still goes on and exits 0. Its warning is `Warning: Neo4j setup failed:` followed by the same sentence.
4. **One more line changed:** the `.env` that init writes suggested `# NEO4J_PASSWORD=password`. Uncommented, that was the same wrong login. It is now `# NEO4J_PASSWORD=`, as in `.env.example`.

**Task:** `cc_tasks/2026-12-30_SEL-383_the_ontology_commands_and_seldon_init_offer_no_made_up_neo4j_password.md`. There were no addenda.
**Branch:** `worktree-quizzical-painting-hippo`.
Recall used: seldon:2026-12-29_SEL-371_with_no_neo4j_password_set_no_login_is_tried_and_two_test_files_stand_alone_RESULT

## Part A

- **Addresses are as before:** the ontology commands read `NEO4J_URI`, and init uses the address it resolved for `seldon.yaml`.
- **Ontology commands refuse before a driver is made.** The shared driver refuses on first use, for callers that go on without the graph. No ontology command does, so an early refusal gives a message instead of a traceback.
- **One wording:** `no_neo4j_password_message` in `seldon/config.py` holds the sentence for all three.
- **Side effect:** both commands also get the shared driver's test of idle connections (SEL-316).
- **Not changed:** an ontology command still ends with a traceback when a password is set and Neo4j is down.

## Evidence

| Check | Result |
|---|---|
| New tests before the change (`red_sel383.txt`) | 8 failed; the ontology failures show `('neo4j', 'password')` was offered |
| Acceptance check 1, three test files | 83 passed |
| Acceptance check 2, the grep | passes |
| Other ontology, init, project-new, environment-variable and unused-import test files | passed, after one failure of mine was fixed |

That failure was `test_no_tracked_file_holds_a_database_password`: a new test wrote a stand-in value beside the variable's name. I changed the test, and that file now passes (31 tests).

The whole suite was not run. The new tests use an address nothing listens on, so no wrong password reached the live server.

## Where to look

- `docs/evidence/no_password_no_login/drivers_sel383.md`: every place in `seldon/` that makes a driver or reads the password.

## Outside Touches

`tests/test_no_tracked_file_holds_a_database_password.py`: its list allowed the word `password` in `init.py` and `ontology.py`. Both entries are removed, so writing it in again fails that test.

`tests/test_sel290_a_failed_record_a_refused_claim_and_a_dead_supervisor.py`: the Stop gate failed on `test_a_reap_a_later_tick_returns_still_ends_the_session[recorded]` and refused this session once.
- **Cause:** a fault in the test, not in this change. Every session in the file had the id `child-290`. Since SEL-364 a reap stops every process on the machine that carries the session's id, so a case in one gate worker stopped the session of a case in another. Real session ids are unique, so the dispatcher's code is right.
- **Shown:** three copies of the test at once, before the fix: 2 of 3 failed the same way (the session ended by SIGTERM with no reap of its own).
- **Fix:** each session gets an id of its own. Three copies at once, with the file's other tests that share the helper: 3 of 3 passed. The file's remaining 31 tests pass.

**AI use:** a Claude session did this work and wrote this RESULT. No person has reviewed it.
