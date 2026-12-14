# RESULT: SEL-254, a key under a name seldon does not list is not inherited by a dispatched session unless the project declares it

Answers filing `531b869c`
(`cc_tasks/2026-12-14_filing_from_factory_an_anthropic_key_under_another_name_in_a_project_env_reaches_every_dispatched_session.md`).
Return filed by `seldon cc return`: factory FAC-455 (task 9f90e69b); the filing closes when this task merges.

**Decision** (`docs/evidence/key_under_another_name/decision.md`): sudoers(5) `env_reset` + `env_keep` (systemd.exec(5)
`PassEnvironment=`) over the layer a project writes. Every name the project's `.env` sets is withheld from a
dispatched session unless the project's `seldon.yaml` lists it in `dispatch.session_env_keep`, which is empty by
default. sudoers' `env_delete` (a denylist) covers the dispatcher's own environment as a second layer: a name matching
`dispatch.session_env_withhold` (default `anthropic.*(key|token|secret)`, case-insensitive) is withheld too unless
kept. Seldon strips these names and does not refuse the pass. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` still
refuse the pass (DD-007, unchanged), and a keep list that names either is refused at load.

**What a session's environment now holds:** the dispatcher's environment, minus `API_KEY_VARS`, the network
allowlist, the board token, `PYTHONPATH` and the release markers (as before). Also minus every `.env` name and every
key-shaped name that `session_env_keep` does not list. Then seldon's own additions. icsp_notebook's
`FSSKG_ANTHROPIC_API_KEY` is not in it.

Recall used: seldon:2026-12-14_SEL-252_filing_bfd97bf0_is_answered_a_session_the_usage_limit_cuts_off_after_work_resumes_RESULT, seldon:2026-12-13_SEL-248_seldon_go_and_adoption_say_when_every_pass_will_refuse_the_on_off_read_RESULT, seldon:LESSON-002, seldon:LESSON-003, seldon:LESSON-004

- SEL-248: `env_file_api_keys` reads the `.env` with `dotenv_values`, names only. The new reader uses the same parser
  for the same reason: it is the parser that loaded the file into the dispatcher.
- SEL-252 / SEL-253: the form of the RESULT and of its `## For factory` section.
- LESSON-002: both acceptance checks are plain commands, with no shell syntax.
- LESSON-003: this RESULT is named with the task file's full stem.
- LESSON-004: I made one git call per command and wrote compound steps to /tmp scripts: the names-only survey and
  the three call-site edits.

**Failure class:** key_under_another_name_inherited | seen before: first | cause: confirmed: `_run` built the session's environment from the dispatcher's, into which `load_project_config` had loaded the project's `.env` (`seldon/config.py:56`), and dropped only `API_KEY_VARS` (`seldon/core/dispatch.py:1013`, `seldon/commands/dispatch.py` `_run` at about line 3838), so every other `.env` name, icsp_notebook's `FSSKG_ANTHROPIC_API_KEY` among them, reached every dispatched session (record: seldon/core/dispatch.py:1013) | change: removes the cause

## What changed

- **`seldon/core/dispatch.py`**
  - `SESSION_ENV_KEEP_KEY`, `SESSION_ENV_WITHHOLD_KEY` and `SESSION_ENV_WITHHOLD_DEFAULT`.
  - `_load_session_env_config` validates both keys in `load_dispatch_config`. A keep entry that is not an
    environment variable name, or that names an `API_KEY_VARS` name, is refused. So is a pattern that does not
    compile.
  - `compile_withhold`.
  - `session_env_withheld(environ, project_dir, keep, withhold)` returns `{"withheld": [...], "kept": [...]}`,
    names only. An unreadable `.env` raises, so a launch whose withholding is unknown does not start.
- **`seldon/commands/dispatch.py` `_run`**
  - New keywords `env_keep=()` and `env_withhold=None` (seldon's default patterns). A caller that passes neither
    withholds; it never passes everything.
  - The withheld names are dropped from the child's environment.
  - The session log gets one names-only line, `seldon session_env: withheld ...; passed on purpose by
    dispatch.session_env_keep: ...`, only when something is withheld or kept. It is not an `=== ... |` header, so
    the session-segment readers are unaffected, and `tests/test_dispatch_serial_transcript.py` stays byte for byte.
- **The three launchers** pass the project's lists to `_run`: the serial pass (`_launch_inplace`), the worktree
  supervisor (`dispatch_worktree._supervise`) and the OODA (`dispatch_ooda.run_one`).
- **`seldon.yaml`** declares `session_env_keep: [NEO4J_USERNAME, NEO4J_PASSWORD]`. Seldon's check lines and stop gate
  run the Neo4j tier, and `tests/conftest.py` reads the pair from the environment. The file also spells out the
  default `session_env_withhold`.
- **`docs/evidence/key_under_another_name/`**
  - `decision.md`: the prior art, what it implements and where it departs, and what it does not cover.
  - `survey.md`: every project's `.env` names. Names only, read with `dotenv_values(...).keys()`.
  - `red.txt`: the test's red run.

## Tests

`tests/test_a_key_under_another_name_is_not_inherited.py` has 20 tests. I wrote it first. Its red run is
`red.txt`: 19 failed. The 1 that passed checks that the `API_KEY_VARS` refusal is unchanged, so it was right to pass
before the change. All 20 pass now.

- A real `_run` launches a child that writes its environment's names. When the `.env` sets `FSSKG_ANTHROPIC_API_KEY`
  and the shell sets a key-shaped name, the child lacks both. A declared name is passed. `ANTHROPIC_API_KEY` is
  stripped even if a keep list naming it got past the loader.
- The planted value never appears in the session log or in the reader's result.
- The reader withholds slosh-pipe's misspelled `ANTRHOPIC_KEY` and an empty `.env` value. It leaves the model lock's
  `ANTHROPIC_DEFAULT_*_MODEL` ids, `ANTHROPIC_BASE_URL` and `CLAUDE_CODE_OAUTH_TOKEN` alone.
- Load-time refusals, and seldon's own `seldon.yaml` loads.
- The supervisor's launch passes the keep list (driven through the REVIEW-003 F-05 harness). The serial and OODA
  launchers are checked by reading their source for the keyword.

Also run, all green:

- SEL-248's file `tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py`, with
  `test_review003_session_pgid.py`, `test_sel014r_ooda_knowledge_source.py` and `test_sel114_release_pin.py`: 92
  passed.
- `test_dispatch.py`, `test_friction002_worktree_only.py` and
  `test_a_serial_pass_blocks_a_claim_whose_supervisor_is_gone.py`, with Neo4j: 116 passed, 1 skipped.
- `test_dispatch_serial_transcript.py` and `test_sel060_recall_audit.py`: 15 passed. The transcript test failed
  twice while the log line was written unconditionally, which is why the line is now written only when it has a
  name to say.

The Part gate's first round failed one test:
`test_sel171_a_code_change_plans_the_tests_that_reach_it.py::test_every_test_file_that_reads_source_as_text_is_a_declared_source_reader`.
The new test reads source with `inspect.getsource`, so it must be declared. `seldon.yaml`
`coverage_map.source_readers` now names it against `seldon/commands/dispatch.py` and
`seldon/commands/dispatch_ooda.py`. That test and the new file then passed: 49 passed.

## Departures

- **Touches.** The header lists `seldon/core/dispatch.py` and `seldon/commands/dispatch.py`. Two of the three
  launchers live in `seldon/commands/dispatch_worktree.py` and `seldon/commands/dispatch_ooda.py`, and each got a
  one-keyword change. Without them the supervisor and the OODA would still withhold (the `_run` default keeps
  nothing), but seldon's own sessions would lose their Neo4j pair. The dispatcher's rebase and re-gate cover the
  wider footprint.
- **A full `env_reset` of the dispatcher's own environment** was not adopted; the reason is in the decision,
  section 3.2.
- **Not covered:** the `.env` file is linked into each worktree, so code that loads it itself still reads it. The
  merge gate's command is not a session. Both are in the decision, section 5.

## For factory

0. Before acting on this, check that the code is merged: `grep -q "def session_env_withheld"
   ../seldon/seldon/core/dispatch.py`. That checks a function name, never a commit sha, because the dispatcher
   rebases.
1. Your section 3 test is answered by the second branch. A pass in a project whose `.env` holds
   `FSSKG_ANTHROPIC_API_KEY` launches a session whose environment lacks it. The pass does not refuse.
   - The session log says, by name only, `seldon session_env: withheld FSSKG_ANTHROPIC_API_KEY, ...`.
   - `tests/test_a_key_under_another_name_is_not_inherited.py` asserts it with a real launch.
2. How a project intends a dispatched paid run: it lists the variable's name in `dispatch.session_env_keep` in its
   own `seldon.yaml`. That is a reviewed line, not a default. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` cannot
   be listed (DD-007).
3. What changes for the dispatched consumers (names from seldon's `docs/evidence/key_under_another_name/survey.md`):
   - **icsp_notebook:** its Neo4j pair (`NEO4J_USERNAME`, `NEO4J_PASSWORD`) is now withheld too, along with the key.
     A grep of its Python found no reader of the pair. If its sessions need it, add under `dispatch:` in
     `~/GitHub/icsp_notebook/seldon.yaml`:
     `  session_env_keep: [NEO4J_USERNAME, NEO4J_PASSWORD]`
   - **squiddy:** `OPENALEX_API_KEY` is withheld. If its dispatched sessions call OpenAlex with the key, add under
     `dispatch:` in `~/GitHub/squiddy/seldon.yaml`:
     `  session_env_keep: [OPENALEX_API_KEY]`
   - **hazbrief-mcp:** `CENSUS_API_KEY` is withheld from the environment. Its config loads its own dotenv files, so
     it reads the key from the linked `.env` as before.
   - **factory, aacps-ai-policy, ai-readiness-kg, critical-thinking-ai:** no `.env` names, so no change.
4. What this does not cover: the `.env` file is linked into every worktree (`dispatch.worktree_links` defaults to
   `.env`). A session process that loads that file itself still reads the key from it. icsp_notebook's client reads
   `os.environ` only (`kg/conflict_api_client.py` line 98), so for it the withholding is enough. A project whose code
   loads its own `.env` and keeps a paid key there should keep that key out of the linked `.env`, or drop `.env` from
   its `worktree_links`. See the decision, section 5.
