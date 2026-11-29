# RESULT: SEL-069, the reconciler commits a Desktop session's untracked governed write once it has been quiet (AD-038-R50 built)

**Task:** `cc_tasks/2026-11-29_SEL-069_the_reconciler_commits_a_desktop_sessions_untracked_governed_write_once_it_has_been_quiet.md`
(`bd13a536`). No addenda existed at launch (globbed `*SEL-069*ADDENDUM*.md`: none).
**Branch:** `worktree-zany-zooming-fiddle`. Commits: `feat: SEL-069 builds AD-038-R50 ...` (code, config, tests),
`docs: SEL-069 marks AD-038-R50 built ...` (ADDENDUM 19 erratum and one pending register record), and this RESULT.
**Recall used:** none. The hits were the rules the task already names (AD-038-R50, R1, DESK-001, SEL-066, SEL-067's
R50 numbering check); R23's per-filing commit shape, which the task pointed to, is what was copied.

## What was done

R50 is built as ruled, with its statement unchanged.

- **`seldon/core/reconcile.py`.** A new class, `desktop_write`, last in `CLASSES`. A dirty path is admitted when it
  is untracked, no earlier class admits it, it lies under the project's `desktop_commit` allowlist, and its mtime is at
  least `reconcile.desktop_quiet_s` seconds old. The allowlist is read with `desktop_commit.settings` and `kind_of`, so
  R49's matcher is the only glob dialect. `reconcile()` commits each such file in a commit of its own, by calling
  `desktop_commit.commit_governed(project_dir, [path], config)` unchanged. So the allowlist, the secret scan, the
  hooks and `draft:` for an unverified note all apply. A refusal goes to `unreconciled` as
  `commit_governed refused: <the refusal's text> (AD-038-R50)`. A file still inside the quiet period is left. c7 names
  it as `a Desktop write inside its quiet period (<age> s of reconcile.desktop_quiet_s <n> s); a later pass commits it
  once it is quiet (AD-038-R50)`. A tracked file edited in place never enters the class, and keeps c7's existing
  reason.
- **Why last.** The `decision_register` class commits a note's register records before the note's own commit is
  gated on them. DESK-002's hook refuses a design note whose label has no record in the register.
- **`reconcile.desktop_quiet_s`.** The value is configuration (Standards §2). The named default is
  `DESKTOP_QUIET_S_DEFAULT = 600` s. In HB-230, a Desktop note, its three register records and the render landed
  within five minutes (ADDENDUM 19 §1 item 3). 600 s is twice that span. At the 300 s poll, a forgotten write is
  committed within three passes. `seldon.yaml` writes the key out with that basis and the prior art (Watchman `settle`,
  lsyncd `delay`, as ADDENDUM 19 §2 cites them). A malformed value raises `ReconcileConfigError`: a value that is not a
  number, is negative or is a bool, or a `reconcile:` that is not a mapping. It is read before the tree, so every pass
  reports it, not only a dirty one. It is a `RuntimeError`, and `_reconcile` catches it by name. It prints
  `reconcile: NOT run: ...` and commits nothing, so a dirty tree stays on c7. It is never replaced by a default.
- **`seldon/commands/dispatch.py` (`_reconcile`).** A committed write prints
  `desktop_write_committed: <path> -> <sha> (<message>)`, as a filing prints `filing_committed:`. A refusal and a
  quiet-period hold print on the `record: ... NOT committed:` line that every other governed refusal already uses.
- **Registration is not run.** `register_tasks` keeps `commit_governed`'s default of False. If R50 commits a base task
  file nobody registered, the file is committed and unregistered, the same state as a file whose registration
  `commit_governed` refused (SEL-023 Part C). `seldon cc register` takes it from there. The reconciler does not write
  to the graph. R50 says "commits", not "registers".

### Red first

`tests/test_sel069_r50_desktop_write_reconciled.py` was written before any code. It was run against main's code
(the unchanged tree at `bf05795`): **14 failed, 2 passed.** The 2 that passed are the negative controls (a tracked
file edited in place, and an untracked file outside the allowlist). They pass on main by design, and they still pass.
Each of the 14 failed on missing behaviour:

- the commit assertions: no `desktop_write` class, and the file was left;
- the reason assertions: the old `not machine-written governed state (untracked)`;
- the configuration tests: `AttributeError` on `desktop_quiet_s`, `DESKTOP_QUIET_S_DEFAULT` and
  `ReconcileConfigError`;
- the two pass tests: `dirty_tree` with the old reason.

After the build: **16 passed.**

The tests, mapped to the task's list:

| Task's case | Test |
|---|---|
| HB-230's shape, committed alone through `commit_governed`, the next pass clean | `test_a_quiet_untracked_design_addendum_is_committed_alone_through_commit_governed` (a spy confirms the one call `[[path]]`, one commit, the subject `desktop: design: <name>`, and `classify` empty after); end to end: `test_the_pass_commits_a_quiet_desktop_write_and_launches` (prints `desktop_write_committed:`, no `dirty_tree`, the candidate launches) |
| One commit per file | `test_two_quiet_writes_are_two_commits` |
| Inside the quiet period: left, c7 names the reason | `test_a_write_inside_the_quiet_period_is_left_and_c7_names_its_reason`; end to end: `test_the_pass_leaves_a_fresh_desktop_write_on_c7_with_its_reason` |
| A refusal stays on c7 with its reason | `test_a_refused_write_stays_on_c7_with_the_refusals_reason` (the secret scan flags it: `secret_found` and the scanner's hit in the reason, nothing committed, the file still `??`) |
| Negative controls | `test_a_tracked_file_edited_in_place_is_not_committed`, `test_an_untracked_file_outside_the_allowlist_is_not_committed` |
| Config, never a literal; fail loud | `test_the_quiet_period_comes_from_configuration`, `test_a_malformed_quiet_period_fails_loud` (5 values), `test_a_malformed_reconcile_block_fails_loud`, `test_seldon_yaml_declares_the_quiet_period` |

### One existing test changed

`tests/test_sel025_dispatcher_cannot_dirty_its_own_tree.py::test_an_untracked_scratch_file_still_refuses_and_is_named`
pinned the reason `not machine-written governed state (untracked)` for a fresh non-filing `cc_tasks/scratch.md`.
`cc_tasks/` is a default `desktop_commit` root, so under R50 that file is a Desktop write inside its quiet period. It
still refuses, it is not committed, and it is not taken as a filing, which is what the test is for. Only the reason
string changed, and a comment cites R50. No other test pins the reason for an allowlisted path. I checked by grepping
`tests/` for `unreconciled`, `R.classify`, `reconcile(` and `NOT committed`, and running every file that matched.

## Decisions

No new decision. R50 was ruled in AD-038 ADDENDUM 19 §3. SEL-067 did not take the label R50 (its RESULT does not
mention it, and the register holds `00440_seldon-ad-038-r50_accept.yaml` from SEL-066), so no renumbering erratum was
needed.

- **ADDENDUM 19 §3 erratum** (line 70, after R50's recorded lines 64 to 70, so the record's source hash is
  unchanged): "AD-038-R50 built", naming the code, the config key and the tests.
- **`docs/decisions/register/pending/00001_e31ccdbd39a175cc_seldon-ad-038-r50_amend.yaml`.** R50's consumer list is
  amended to name this task, `seldon/core/reconcile.py`, `seldon/commands/dispatch.py`, `seldon.yaml` and the test
  file, as SEL-066's record did for R49. The statement is unchanged. `seldon decision check`: `register: clean`.

## Gate

I ran `python -m seldon gate run` on the tree with both commits (`f22a2031`, fork `bf057955`). The plan was `full`:
`seldon.yaml`, `seldon/commands/dispatch.py` and `seldon/core/reconcile.py` match no slice (AD-034-R32).

- **Run** (record `fe262063`, 3,422 s): 3,941 tests, **3,940 passed, 8 skipped, one red**:
  `tests/test_dispatch_parallel.py::test_union_merge_of_two_event_appends_is_valid` (`merge_blocked`,
  `main_kept_moving` after three attempts).
- **That test run alone on this branch: 1 passed (50.5 s).** It is the union-merge timing test recorded red alone on a
  loaded main in SEL-065 and SEL-068.
- **Why this change cannot move that test's main.** The new class commits only files at least
  `reconcile.desktop_quiet_s` old (600 s by default; the test's project declares no `reconcile:` block). Every file
  that test writes is seconds old.

So no test is red on this branch's code. I did not make a second full run (about 57 minutes). The dispatcher's merge
round re-runs the gate if main changed a file this task changed.

Before the gate, I ran every test file that touches the reconciler, the pass's c7 or `commit_governed`, all green
after the one SEL-025 assertion change:

- `test_desk001_desktop_commit`, `test_desk004r_*`, `test_dispatch_serial_transcript`;
- `test_friction001_reconcile`, `test_friction001_stations_tree`, `test_friction001_registration_premises`;
- `test_sel025_*`, `test_sel034_*`, `test_sel038_*`, `test_sel010r2_*`;
- `test_sel066_part_a_*`, `test_sel066_part_b_*`, `test_dispatch_stuck_and_journal`.

`test_dispatch_stuck_and_journal::test_a_project_with_no_dispatch_block_is_left_alone` failed once before the code was
committed. The MCP tool's reply named "uncommitted changes under seldon/", and the test asserts the word "committed"
is absent. After the commit it passed.

## What is left, and notes

- **A tracked file edited in place stays c7's**, as R50 rules. A Desktop session that edits a tracked note and does
  not commit it still stops the queue until someone commits it.
- **`_written_after` (SEL-066)** names a path of a governed class that appeared after the reconcile ran. A Desktop
  write that becomes quiet between this pass's reconcile and its c7 read is already in `unreconciled` with the
  quiet-period reason, so it is not double-named. The next pass commits it.
- **A malformed `reconcile:` block on a clean tree** is printed on every pass, but it does not stop a launch: c7 reads
  a clean tree. That is deliberate. Stopping the queue over a setting that has nothing to act on would be a new c7
  criterion, which R50 does not rule.
- **Returns filed:** none. The task says "Do not edit factory from here", and its "Do not" list forbids writing in
  another repository. So the note below is the consumer's channel. No filing named R50 as unanswered: `b4951088`
  was closed against FAC-96 by SEL-066.
- **Spend:** 153k tokens (input, cache writes and output), read by `stations.session_tokens` from this session's
  dispatch log after the gate. That is 0.25 of the 0.6M estimate, below SEL-066's reference median of 245k. 8.3M cache
  reads are not counted. The gate was 57 minutes of wall clock and no tokens.

## For the consumer

### For factory

AD-038-R50 is live once this branch is on seldon's main. Check that `seldon/core/reconcile.py` defines
`DESKTOP_QUIET_S_DEFAULT`. The live behaviour:

- The standing dispatcher's reconcile commits an untracked file under a project's `desktop_commit` allowlist (its
  `paths:`, or the default roots) once the file has been unmodified for `reconcile.desktop_quiet_s` seconds (default
  600). Each file gets one commit, through `commit_governed`, with the subject `desktop: <kind>: <name>` (or
  `desktop: draft: ...`). The pass prints `desktop_write_committed: <path> -> <sha>`.
- A fresh file, or one that `commit_governed` refuses, stays on c7. Its reason is
  `a Desktop write inside its quiet period ...` or `commit_governed refused: <refusal> (AD-038-R50)`.
- A tracked file edited in place is still c7's.

So factory's `stuck:dirty_tree:task_or_design_write` disposition in `scripts/lessons.yaml` can cite R50 as built
(ruling: AD-038 ADDENDUM 19 §3; build: SEL-069). An untracked governed write now clears itself within about three
passes. A `dirty_tree` episode whose path carries R50's quiet-period reason clears itself. One carrying a
`commit_governed refused:` reason needs a person: usually a secret-scan hit or a hook refusal. A consumer that wants a
different period declares `reconcile: {desktop_quiet_s: <seconds>}` in its own `seldon.yaml`.
