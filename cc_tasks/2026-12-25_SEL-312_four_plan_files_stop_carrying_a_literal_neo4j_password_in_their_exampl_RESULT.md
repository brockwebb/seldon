# RESULT: SEL-312, four plan files stop carrying a literal Neo4j password, and a test keeps it so

**Part A:** done. **Date:** 2026-12-25. No addendum existed.

Recall used: arnold:2026-12-24_ARN-002_eleven_scripts_and_one_test_file_stop_carrying_the_old_neo4j_password_RESULT

## In plain words

- **The four plans now name the variable.** All 35 written-in values are `$NEO4J_PASSWORD`: 11, 13, 8 and 3 lines, as FAC-641 counted. Nothing else in them changed.
- **A new test keeps it so.** `tests/test_no_tracked_file_holds_a_database_password.py` reads every tracked text file and names a finding by file and line only.
- **One mistake in this session:** the value was printed once to the session's own output. See "Where the value was printed".

## Checks

| Check | Before | After |
|---|---|---|
| `squiddy.secret_scan` over the tracked files, `env_value:NEO4J_PASSWORD` hits | 35, all in the four plans | **0** |
| The new test | red: the 35 lines, and one line of its own (below) | 31 passed |

- With one plan's old text put back, the finished test went red on that plan's three lines. The text was then restored.
- The scan still exits 1 for four other lines, which it also reported before: `seldon/config.py:101`, `tests/conftest.py:192` (`assignment`),
  `tests/test_sel020_project_new_state_and_commit_paths.py:180` (`aws_access_key_id`) and
  `tests/test_sel022_standing_pre_lease_refusals.py:31` (`anthropic_key`). They are outside this task and were not examined.
- The whole suite was not run here; the merge gate selects its tests.

## Decided here

- **19 other files hold harmless stand-ins,** such as `password`, `unused` and `<redacted>`. The test lists each with its file. A stand-in in a file not listed is red.
- **The variable's other name is allowed as a value** (`"NEO4J_PASSWORD", "NEO4J_PASS"`): that is a list of names. The first version flagged its own list.

## What the test does not cover

- **Unquoted values:** it reads quoted ones only, as the task asked.
- **When it runs:** `seldon.yaml` does not name it in the `documents` or `task_records` slice, so a change to documents alone does not run it at the merge gate. Main's
  scheduled full run does. `seldon.yaml` is outside this task's Touches, so it was left alone.

## Where the value was printed

For factory, whose work the value itself is. A masking command in this session stopped at a quote character, and most of the written-in value was printed to the
session's output. So this session's transcript under `~/.claude/projects/`, and its log under the primary checkout's `logs/dispatch/`, may hold it. Neither is tracked by
git. Count both among the places that hold the value. Nothing was deleted here, and nothing was filed to factory: this section is the notice.
