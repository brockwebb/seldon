# REVIEW-009: seldon's code merged from e32d3b5c to e06a596e, reviewed by sessions that did not write it

**Task:** `cc_tasks/2026-12-02_REVIEW-009_review_3450_changed_lines_of_seldon_code_merged_since_e32d3b5c.md`
**Method:** factory DN-007 / F-048, harness FAC-63: the diff alone given to fresh subagents with
`review_prompt_change.md` and `review_prompt_generic.md`; every finding then read against the live line by this
session. Record: `findings.yaml` beside this file. Reviewers' reports, verbatim: `reviewer_part1.md` (group one),
`reviewer_part2.md` (group two).

## Coverage

- `git merge-base --is-ancestor e06a596eec46b2a0889b9a2ddeaf6b02f6475904 main` held (exit 0).
- `git diff --no-renames e32d3b5c e06a596e` over the task's counted globs, less its exclusions: **3450 changed lines in
  25 files**, matching the task's count. The range is SEL-076's landing (merge evidence as an allow-list of declared
  commands, tracked evidence receipts; via SEL-090/SEL-091), SEL-093's write-set measurement script, SEL-094's gate
  recorder and store-lock journal, SEL-095's computed check limit (AD-034 ADDENDUM 23) and the family verdict
  (AD-036-R40) with its re-verify scripts, and a models lock refresh.
- Over 3,000 lines, so two groups, each under the bound: group one, the scripts and configuration
  (`models/models.lock.yaml`, `scripts/sel089/verify_all.py`, `scripts/sel093_write_sets.{py,toml}`,
  `scripts/sel095/*`, `seldon.yaml`; 1,444 lines; `/tmp/chg_e32d_e06a/one.diff`), and group two, the `seldon/`
  package (17 files, 2,006 lines; `/tmp/chg_e32d_e06a/two.diff`).
- One fresh general-purpose subagent per group, prompt in the task's order (the scope paragraph naming `CLAUDE.md` and
  `~/GitHub/CLAUDE.md`, the change prompt with the group's diff path, the generic prompt verbatim). Group one: 122,047
  tokens, 27 tool calls, 4 min 32 s. Group two: 185,297 tokens, 33 tool calls, 7 min 26 s. Neither ran the suite
  (this session did); both ran pyflakes (clean by the project's `noqa` rule) and read-only probes.
- Both reviewers audited every removed or changed guard line (their tables are in the reports). Group two found one
  regression among them: the program word is now matched by basename (F-01).

## Verification

Each lens finding was read against the live line in this worktree; probes ran this snapshot's code with
`python -P` and the worktree first on `sys.path`.

- **part2 L3-1** (F-01): `_launch_reading` returns `Path(argv[0]).name` (`dispatch_worktree.py:1095`, `:1125`).
  `evidential_check("/tmp/evil/pytest tests/", T)` and `evidential_check("./pytest", T)` are True. CONFIRMED.
- **part2 L1-1, L4-1** (F-02): `_PYTEST_NEVER` (`:1076`) lacks `--collectonly`; `python -m pytest --collectonly` on a
  planted red test exited 0, and `evidential_check("pytest --collectonly", T)` and `("pytest -c fake.ini", T)` are
  True. (`pytest --help` lists `-c FILE, --config-file=FILE`; `--collectonly` is a hidden alias.) CONFIRMED.
- **part2 L3-2, part1 L3-1** (F-03): `executed_command` reads `env --unset pytest echo hi` as `['pytest', 'echo',
  'hi']`, `env -iu pytest true` as `['pytest', 'true']`, `env -iC/tmp pytest` as `['pytest']`, `env PYTHONPATH=/x
  seldon gate run` as `['seldon', 'gate', 'run']` and `python -m dotenv -f evil.env run pytest` as `['pytest']`; each
  is evidence. CONFIRMED.
- **part2 L1-2** (F-04): `evidential_check("seldon gate run --base HEAD", T)` is True; `gate_plan.plan` takes the
  merge base of HEAD and `base` (`:499`), so with `--base HEAD` nothing has changed and the plan is scoped
  `declared_none` (`:606-611`). Not run as a gate here; CONFIRMED on reading.
- **part2 L7-1, L7-2, L3-3** (F-05): the root-cause reading rests on the reviewer's argument and the history of
  REVIEW-001 to REVIEW-004; PLAUSIBLE, queued with F-01 to F-04 so SEL-107 decides it.
- **part2 L2-1, L1-3, L4-3** (F-06): `category("seldon", "python -m pytest tests/ -q")` equals the single-file form's
  category; `sh -c 'cd a/b && pytest'` masks to `sh -c <path>`; `limit_for` over 22 single-file passes at 5 s gives the
  whole-directory command `stop_s` 10.0, `basis: computed`. CONFIRMED.
- **part2 L2-2** (F-07): nine consecutive stops with no pass give `stop_s` 921,600 from a 1,800 s hand limit.
  CONFIRMED; declined below the bar (class `other`, reasons in the record).
- **part2 L2-3** (F-08): `check_limits.py:337` as quoted. CONFIRMED. **part2 L2-4** (F-09): the launch computes the
  hook limit (`dispatch_worktree.py:781-784`) and the Stop gate recomputes per-check stops; whether a hook has been
  killed so was not seen. PLAUSIBLE.
- **part2 L5-1** (F-10): `verified_evidence_blob` appears in `seldon/` only at `result.py` and `research.yaml`.
  CONFIRMED. **part2 L5-2** (F-11), **L7-3** (F-12): as quoted; the journal held 47 lines on 2026-12-02.
- **part2 L6-1** (F-13): rejected; no `seldon.yaml` under `~/GitHub/*/` declares `evidential_checks`.
- **part2 L4-2** (F-14): only seldon's own `gate_command` assigns `PYTHONPATH` (grep of every consumer's
  `seldon.yaml`). CONFIRMED, declined.
- **part1 L1-1, L2-1, L2-2, L2-3, L2-4, L4-1, L5-1 to L5-4, L7-1, L7-2, L2-5** (F-15 to F-23): each read as quoted in
  `scripts/sel089/verify_all.py`, `scripts/sel095/*.py` and `scripts/sel093_write_sets.py`. CONFIRMED. The three
  reported major (L1-1, L2-1, L5-1) and L4-1 are downgraded to minor: they are finished one-off evidence scripts, not
  imported by the package and not rerun, whose outputs are committed.
- **part1 L8-1** (F-24): duplicate of REVIEW-008 F-15 (the same unread `model_call_ceiling`, same reader).

No finding was of class `data_loss`, `unbounded_spend` or `operator_authority`: the evidence-reader gaps follow the
precedent of REVIEW-002 F-10, REVIEW-003 F-01 and REVIEW-004 F-01 (class `other`, queued), and F-07's growth is a
held check's wall clock that each further stop has already spent, not paid calls. So Part B fixes nothing here; the
six major findings are queued to two follow-ups, SEL-107 (F-01 to F-05, the evidence reader) and SEL-108 (F-06, the
check-limit category).

## Findings

<!-- findings-table:begin -->
| Id | Severity | Verdict | Class | Location | Finding | Disposition |
|----|----|----|----|----|----|----|
| F-01 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1125` | The evidence reader takes the program by its basename (Path(argv[0]).name, also :1095), so /tmp/evil/pytest tests/ and ./pytest match the pytest template and count as merge evidence while check_argv executes the literal path (run on this snapshot); before SEL-076 re.match("pytest", ...) refused a pathed program, so this is a regression | queued: 2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow |
| F-02 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1076` | _PYTEST_NEVER omits --collectonly (pytest's alias of --collect-only; pytest --collectonly on a red test exits 0) and -c FILE / --config-file is not read as an addopts override, so pytest --collectonly and pytest -c x.ini (addopts = --co) count as evidence (evidential_check True, run on this snapshot), against R26's "no option that runs no test" | queued: 2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow |
| F-03 | major | CONFIRMED | other | `seldon/commands/dispatch_worktree.py:1098` | The env and dotenv read-through follows forms it does not model - env --unset pytest echo hi reads as pytest (env runs echo), env -iu pytest true and env -iC/tmp pytest read as pytest, env PYTHONPATH=/x seldon gate run reads through to another checkout's package, and python -m dotenv -f <file> run pytest reads through whatever the file sets; each returned evidential_check True on this snapshot | queued: 2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow |
| F-04 | major | CONFIRMED | other | `seldon/core/gate_plan.py:606` | seldon gate run --base HEAD counts as merge evidence under seldon's own evidence_commands (seldon.yaml:254-256, evidential_check True on this snapshot), yet merge-base HEAD HEAD is HEAD, the change set is empty and the plan is declared_none and passes at once (gate_plan.py:499-506, :606-611); completion_evidence (:950-958) already says a gate that ran nothing is not evidence | queued: 2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow |
| F-05 | major | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:1162` | Root cause of F-01 to F-04 and of REVIEW-001 F-08, REVIEW-002 F-10, REVIEW-003 F-01 and REVIEW-004 F-01 - merge evidence is judged from a check's command text, while what runs depends on files and environment the session controls (pytest.ini, conftest.py, .env); the argument reader and NO_EVIDENCE_PROGRAMS (load-time template validation) are again hand-written deny-lists, and a project may declare a template such as python -c that allows anything | queued: 2026-12-02_SEL-107_merge_evidence_refuses_a_program_named_by_path_pytests_collection_and_ini_options_and_env_forms_it_cannot_follow |
| F-06 | major | CONFIRMED | other | `seldon/core/check_limits.py:189` | _is_path masks any token with a slash to <path>, so python -m pytest tests/ -q and python -m pytest tests/test_x.py -q share one category, and a whole sh -c string is one <path> token; run on this snapshot, 22 single-file passes at 5 s give the whole-directory command a computed stop_s of 10.0 (hand limit 1,800 s), so a whole-suite check would be stopped as limit_stop and the Stop gate blocked | queued: 2026-12-02_SEL-108_a_check_limit_category_keeps_a_commands_path_scope |
| F-07 | minor | CONFIRMED | other | `seldon/core/check_limits.py:428` | The Karn back-off multiplies a category's stop by backoff per consecutive limit stop with no ceiling; run on this snapshot, nine stops and no pass take a 1,800 s hand limit to a stop of 921,600 s, and stop_hook_limit raises the Stop hook's timeout to the sum | wont_fix: recorded below the work bar (DN-016) - no test shows harm: each doubling needs a recorded limit stop at the previous stop, so the next stop is never more than the wall clock the category has already spent stopping (the geometric sum), which is RFC 6298 section 5.5 as DN-013 adopts it; section 2.5's maximum is a MAY. Not class unbounded_spend: the time is a held check, not paid calls, and a task its Stop gate blocked is relaunched only by seldon dispatch redrive (dispatch.py:2296). A ceiling would be a new config value with its own basis, which this task may not decide. |
| F-08 | minor | CONFIRMED | other | `seldon/core/check_limits.py:337` | ledger_samples calls row.get on every parsed line, so a ledger line that is valid JSON but not an object raises AttributeError, which limit_for does not catch (only CheckLimitConfigError and OSError), crashing the Stop gate's limit computation | wont_fix: recorded below the work bar (DN-016) - no test shows it on a real ledger: the only ledger a nested ceiling names is squiddy's kit/ledger/passes.jsonl, written only by squiddy's own record-pass as one JSON object per line. |
| F-09 | minor | PLAUSIBLE | other | `seldon/commands/dispatch_worktree.py:784` | The Stop hook's timeout is computed from the store at launch, while stop_gate recomputes each check's stop at Stop time; a limit stop recorded in between doubles a check's stop above what the hook was sized for, so Claude Code can kill the hook before the check's own stop, with nothing recorded | wont_fix: recorded below the work bar (DN-016) - not shown by a test or a recorded run; a killed Stop hook ends the session without a passing gate, and the merge then still needs gate evidence or runs the project's gate (AD-034-R26), so no unverified work merges. |
| F-10 | minor | CONFIRMED | other | `seldon/commands/result.py:438` | verified_evidence_blob is written on every verification but no code reads it; check_evidence_receipts compares the working copy with the index (ls-files -s), so nothing checks that the recorded blob reached a commit any clone can resolve | wont_fix: recorded below the work bar (DN-016) - no test shows a receipt whose blob is missing from history; grep of seldon/ on 2026-12-02 finds the key only where it is written (result.py) and declared (research.yaml). |
| F-11 | note | CONFIRMED | other | `seldon/core/gate_plan.py:684` | The gate recorder's per-test JUnit, order and meta files live in dispatch.log_dir, which is ignored runtime state, while the gate_run record names them by path and sha256, so the receipt names files that exist in one checkout only | wont_fix: recorded below the work bar (DN-016) - the per-test files are measurements for gate timing (SEL-094), not merge evidence; the record's sha256 pins what was read, and no reader is shown to need them from another clone. |
| F-12 | note | CONFIRMED | other | `seldon/core/dispatch.py:2471` | The store lock journal (lock_journal.jsonl) gains fsynced rows on each request, acquire and release with no rotation or size bound | wont_fix: recorded below the work bar (DN-016) - on 2026-12-02 the primary checkout's .seldon/lock_journal.jsonl held 47 lines, 13,206 bytes; growth is a few hundred bytes per pass, not shown to matter by any test. |
| F-13 | minor | CONFIRMED | other | `seldon/core/dispatch.py:1240` | A consumer seldon.yaml still declaring the retired dispatch.evidential_checks now fails load_dispatch_config, and the dispatcher stops for that project at runtime, with no earlier report | rejected: No consumer declares the key - grep -l evidential_checks over /Users/brock/GitHub/*/seldon.yaml on 2026-12-02 found none, so the refusal fires on no project; a loud refusal of a retired key is the intended behaviour. |
| F-14 | minor | CONFIRMED | other | `seldon/core/gate_plan.py:693` | The test that gate commands load the recorder plugin parametrizes over seldon's own seldon.yaml only, though the runner injects the recorder into every consumer's gate | wont_fix: recorded below the work bar (DN-016) - the failure it guards (a gate command that assigns PYTHONPATH) occurs only in seldon's own gate_command; grep of every /Users/brock/GitHub/*/seldon.yaml on 2026-12-02 found no consumer gate_command assigning PYTHONPATH. |
| F-15 | minor | CONFIRMED | other | `scripts/sel089/verify_all.py:64` | For SEL-095's family re-verify the unit key and the note-changed check hash only the family root's bytes (reverify.yaml:4-5, verify_all.py:162), though a family verdict (AD-036-R40) covers every member, so a resume after an addendum edit would reuse the older verdict silently; reported major, downgraded to minor because the script is a finished one-off evidence run | wont_fix: recorded below the work bar (DN-016) - no test shows it: SEL-095's re-verify is finished and its checkpoint came from one run, so no resume crossed an addendum edit; the script is not part of the seldon package and nothing reruns it. |
| F-16 | minor | CONFIRMED | other | `scripts/sel095/render_reverify.py:38` | render_reverify counts a note as cleared ("their family passes for its current bytes") without comparing the verdict row's sha256 with the bytes on disk; reported major, downgraded with F-15 | wont_fix: recorded below the work bar (DN-016) - the report was rendered once from the finished checkpoint (docs/evidence/sel095/family_reverify.md); the live verdicts are what c14 reads (prior_art.judge_path), not this report, so a stale render misstates evidence but gates nothing. |
| F-17 | minor | CONFIRMED | other | `scripts/sel095/families.py:29` | structural keeps the newest verdict per unit key, which includes the sha256, so a note verified at two byte versions contributes two rows and a stale FAIL is kept beside a later pass | wont_fix: recorded below the work bar (DN-016) - finished one-off evidence script; no test or later run shows a duplicated member in docs/evidence/sel095/families.json. |
| F-18 | minor | CONFIRMED | other | `scripts/sel093_write_sets.py:198` | The write-set measurement splits git diff --name-only output on whitespace, so a path with a space or a quoted non-ASCII path corrupts the write sets | wont_fix: recorded below the work bar (DN-016) - git ls-files in seldon on 2026-12-02 lists 0 paths containing a space; the script is a finished one-off measurement (SEL-093). |
| F-19 | minor | CONFIRMED | other | `scripts/sel093_write_sets.py:498` | shared_paths is truncated to 20 for display and the truncated list then feeds the directory tallies and the cold and top analyses (:851-852, :910-911, :946), so aggregates drop every shared path after the 20th | wont_fix: recorded below the work bar (DN-016) - finished one-off measurement script; the design addendum it informed (AD-034 ADDENDUM 22) rests on its per-pair verdicts, not these tallies. |
| F-20 | minor | CONFIRMED | other | `scripts/sel093_write_sets.py:25` | The docstring claims a rerun with the recorded window end reproduces the output, but the script reads link removals after the end (:154), branch tips as they are now (:295), and task files and addenda as they are now (:368); reported major, downgraded because the claim is a script docstring and the run is finished | wont_fix: recorded below the work bar (DN-016) - no test shows a rerun diverging; the measurement's output is committed (docs/evidence/sel093), so the evidence the addendum cites does not depend on a rerun. |
| F-21 | minor | CONFIRMED | other | `scripts/sel093_write_sets.py` | About 1,330 lines of new measurement scripts (sel093_write_sets.py, sel095/families.py, sel095/render_reverify.py, and verify_all.py's new {root} substitution) have no test; reported major, downgraded because they are finished one-off evidence runs outside the package | wont_fix: recorded below the work bar (DN-016) - the scripts are not imported by seldon and are not rerun; their outputs are committed evidence. The same disposition as REVIEW-008 F-16 for the SEL-084 census. |
| F-22 | minor | CONFIRMED | other | `scripts/sel093_write_sets.py:1148` | The one-off scripts' provenance is incomplete - the Command line omits a --config given from the shell (:1148), verify_all rows record no seldon commit of the code that judged (verify_all.py:170-175), and render_reverify writes literal counts and note names into generated evidence (render_reverify.py:53-56) | wont_fix: recorded below the work bar (DN-016) - finished one-off evidence runs; each RESULT names the branch and commit that ran them, and no test shows a misattributed verdict. |
| F-23 | minor | CONFIRMED | other | `scripts/sel093_write_sets.toml` | sel093_write_sets reads each repository's seldon_events.jsonl by a configured literal path instead of the event store's placement-aware accessor (events.store_relpath), so once a store moves (AD-040) a leftover file is read as current; it also carries magic limits (:730, :1086, :498) and an uncaught ValueError for a base outside the checkout (:53) | wont_fix: recorded below the work bar (DN-016) - the run finished before any store moved (AD-040's switch is off in every project on 2026-12-02); the script is not rerun. |
| F-24 | minor | CONFIRMED | other | `scripts/sel095/reverify.yaml:17` | model_call_ceiling is declared in the SEL-095 re-verify config and read by no code (verify_all.py prints a literal zero) | duplicate: REVIEW-008 F-15 recorded the same claim for the same reader (scripts/sel089/verify_all.py, whose config this file is a copy of) and declined it - verify makes no model call. |
<!-- findings-table:end -->
