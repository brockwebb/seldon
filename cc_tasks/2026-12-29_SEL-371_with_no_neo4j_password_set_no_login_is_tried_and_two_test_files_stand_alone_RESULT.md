# RESULT: SEL-371, with no Neo4j password set no login is tried, and both test files stand alone

1. **The made-up password is gone from `get_neo4j_driver`.** With none set, the first use of the graph raises `ServiceUnavailable`, naming `NEO4J_PASSWORD or NEO4J_PASS`. No connection is opened, so nothing counts toward the lockout.
2. **Code that goes on when Neo4j is down also goes on here.** The error has the same class and comes at the same moment. No caller had to change.
3. **`tests/test_sel125_r41_reads_a_merged_finish.py` passes alone:** 24 passed; before, 3 failed.
4. **The same default is still in two other places:** `seldon/commands/ontology.py:117` and `seldon/commands/init.py:275`. Both make their own driver and are outside Touches, so I left them. I filed nothing for them.

**Task:** `cc_tasks/2026-12-29_SEL-371_with_no_neo4j_password_set_no_login_is_tried_and_two_test_files_stand_alone.md`. There were no addenda.
**Branch:** `worktree-zippy-coalescing-pillow`.
Recall used: seldon:2026-12-28_SEL-363_a_finish_names_the_tests_a_branch_removed_or_newly_skips_when_neither_RESULT, seldon:2026-12-26_SEL-328_a_merged_task_held_for_its_unfiled_return_is_completed_by_the_dispatch_RESULT

## Part A

- **How:** the driver has a documented `resolver` option, which it calls before it opens a socket. With no password set, ours raises.
- **Why it is not raised when the driver is made:** `dispatch once` makes its driver before the `try` that handles an outage. Raised there, a missing password would be a traceback on every pass.
- **One behaviour is better than before:** `dispatch once` and a finish did not catch the old wrong-login error. They now treat a missing password as `database_unavailable`.
- **No recorded decision wants the default.** I searched `docs/`, `cc_tasks/` and `handoffs/`. One test asserted it, `test_defaults_when_no_env_vars_set`; it is now `test_no_password_is_made_up_when_no_env_vars_set` and asserts the opposite.
- **`tests/test_friction002_stop_hook_gate.py`:** the Stop hook's scratch project now names an address nothing listens on.

## Part B

The read is not a fault. Since SEL-328, completing a merge held `return_unfiled` on evidence narrower than a full gate asks the graph whether the return is filed. The three test functions that do this now ask for `neo4j_driver`, which creates the database. The docstring says so. No assertion changed.

## Evidence

| Check | Result |
|---|---|
| New tests before the change (`red.txt`) | 2 failed: `('neo4j', 'password')` was offered |
| Part A's check | 15 passed |
| Part B's check | 24 passed |
| Fourteen more test files that use the driver, verify, init and dispatch | all passed |
| The other ten files the gate plans for this change | 222 passed, 1 failed |

**The one failure was main's, and it is repaired here.** `test_sel081_no_pyflakes_message_in_the_package` named an unused import in `_unrecorded_parts` (`seldon/commands/dispatch_stations.py:649`), left by SEL-363. My Stop gate runs that test because main is red on it, and refused this session once. I deleted the line and corrected the comment above it, which is the whole edit SEL-380 (`5f05fd7f`) asks for. SEL-380 had not started; its step 1 says to change nothing if the test is already green. After the edit, SEL-380's own acceptance command passes.

The whole suite was not run. No test or hand run offered the live server a wrong password.

**The number to watch:** failed logins in Neo4j's security log. Any that remain come from the two places in item 4 or from outside `get_neo4j_driver`. I did not count them before or after.

## Where to look

- `docs/evidence/no_password_no_login/callers.md`: who goes on without the graph, and by which exception. `callers.py` beside it prints the full list.

## Outside Touches

`tests/test_env_var_fallback.py`, the test that asserted the old default. `seldon/commands/dispatch_stations.py`, the unused import above.
