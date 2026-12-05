# RESULT: SEL-140, filing b33fcbdd is answered: a task above the band is refused at registration with both numbers, alarmed on its first refused pass, and the verdict batch size is measured

**Task:** SEL-140 (`ec0fe4f8`). **Branch:** `worktree-dreamy-forging-mccarthy`.
**Commits:** `0162e906` (Part A: code, tests, AD-038 ADDENDUM 25, the R12 amend record, evidence), then a wording fix
and this RESULT.
**Addenda:** none (no `*SEL-140*ADDENDUM*.md` exists).

Recall used: seldon:2026-10-26_SEL-011_registration_refuses_what_dispatch_would_refuse_and_every_non_candidate_gets_a_reason_RESULT, seldon:2026-11-01_SEL-022_the_dd007_refusal_rings_the_stuck_alarm_once_and_stops_dirtying_the_log_RESULT, seldon:AD-038-R11

- SEL-011's RESULT: registration and the dispatcher share one function, `static_checks`. So the band check goes
  in there behind `registration=True`, and the pass's own call is not refused. Its "dispatch-only (live state)" line
  is the clause this task amends.
- SEL-022's RESULT: a copied project map (`{dirty_tree: 1}`) hides a new kit default. So `above_band` also goes in
  `STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED`, not only in the default the task named.
- AD-038-R11: Spend is read from the base file only. That is why no later pass can clear `above_band`, and it is
  the ground for both changes.
- DESK-001, DIAG-002, SEL-126 and SEL-082 did not change the approach.

Spend: 172,749 tokens at the Part A boundary (`seldon dispatch part-complete --part A`, wall 3,473 s), against the 0.7M estimate.

## Part A: above the band is said at registration and alarmed at once

**Registration** (`seldon/commands/cc.py` `registration_static_refusal`; `seldon/core/dispatch.py` `static_checks`):
- `registration_static_refusal` resolves the band with `resolve_standing_band` when the project has a `dispatch:`
  block and the file is not `**Kind:** filing`. It passes the band to `static_checks(..., registration=True,
  band=band)`.
- A declared Spend above the band fails as `above_band`. The message comes from `above_band_message`, for example:
  `above_band: Spend declares 400,000 tokens, above the standing band of 300,000 (controls.yaml#spend.daily_tokens);
  the dispatcher never launches it while the band stays there. The filer re-files the work within the band, split
  into tasks that each fit; the operator is asked only when it cannot be split under it.`
- A file at the band registers.
- A band that does not resolve refuses as `dispatch_config_unreadable`, the same as a `dispatch:` block that does
  not load. Every pass would stop on it too.
- `seldon cc file` (the CLI, and the MCP filing tool at `seldon/mcp_server.py:1795`) goes through `filing.file_task`, then `register_task_file`, then
  this function. Desktop commits and returns go through `register_task_file` as well. So every filing route gets the
  same refusal. This answers the filing's "did not read" item 2.

**The pass keeps c4.** `evaluate` calls `static_checks` without a band, so the pass still refuses on c4 against the
band it resolved. That covers a band that moves down after registration (AD-038 ADDENDUM 04 section 4). c4 now also
carries `message` with the same text.

**The alarm** (`seldon/core/dispatch.py`, `seldon/commands/dispatch.py` `_stuck`):
- `above_band: 1` is in `STUCK_AFTER_PASSES_BY_CRITERION_DEFAULT`, with a comment citing this filing beside
  DESK-001's and SEL-022's.
- It is also in `STUCK_AFTER_PASSES_BY_CRITERION_UNLESS_NAMED`. factory, hazbrief-mcp, critical-thinking-ai and
  ai-readiness-kg carry the copied `{dirty_tree: 1}` map (read 2026-12-04), and without this they would still wait
  three passes. squiddy names no map and gets the default. A project that names `above_band` keeps its own value.
- The `dispatch_stuck` payload for `above_band` carries `declared_tokens`, `standing_band` and `band_ref`, taken from
  the row's c4.
- The STUCK line and the notifier's `SELDON_NOTIFY_MESSAGE` give both numbers instead of "dirty: (none)".

**Tests:** `tests/test_above_band_at_registration.py`, 12 tests.
- Red first: 8 failed and 4 passed (`docs/evidence/above_band_at_registration/red_before_fix.txt`). The 4 that passed
  pin behaviour that was already right: at-band registers, a filing is exempt, the pass's static checks do not
  refuse, and c4 refuses at the pass.
- Four existing pins asserted the old rule and were updated, each with a SEL-140 comment:
  - `test_desk001_desktop_commit.py::test_dirty_tree_alarms_on_the_first_pass_by_default` used `above_band` as its
    three-pass example. It now uses `network_undeclared`.
  - `test_sel022_standing_pre_lease_refusals.py`'s copied-map pin.
  - `test_dispatch.py::test_c4_fails_above_the_standing_band`, which gains c4's `message`.
  - `test_sel088_held_fail_gets_verdict_work.py`'s default config, 150,000.

**Step 3, the verdict estimate** (`seldon/core/verdict_work.py`):
- `SPEND_TOKENS_DEFAULT` is now 150,000 a note, down from 550,000.
- Basis, in the constant's comment and in `docs/evidence/above_band_at_registration/spend_per_note.md`, copied from
  factory DIAG-002's `verdict_work_actuals.txt` at factory `8955783e`:

  | task | tokens a note |
  |---|---:|
  | FAC-168 | 86,825 |
  | CTAI-040 | 93,464 |
  | SEL-082 | 118,275 |
  | SEL-094 | 131,712 (395,137 over three notes) |

  Median 105,870, max 131,712, n=4. The value is the max rounded up to the next 50,000 (reference-class forecasting,
  Flyvbjerg 2006; with n=4 the top is taken, not a percentile).
- The stop gate's ceiling is 1.2 times the estimate, so 180,000 for one note.
- At the new value a 13-note batch is 1.95M, under a 2.0M band.
- The filed task's Spend line names this basis (`SPEND_BASIS`) instead of "estimated at 0.55M".
- SEL-099 (57,807 tokens, stopped on a block verdict) is left out because it did not finish.
- `scripts/sel089/render_tasks.py` is a one-off: SEL-089's census, one commit (`2f301680`), no caller. It is left as
  the task allows. Its prose still says "0.55M each". Any batch it or anything else files is now held against the
  band at registration, which is the split-when-over guard the filing asked for, enforced in one place.

**Step 4, AD-038.** ADDENDUM 04 is committed, so it cannot be edited (AD-036-R7). The sentence and the ruling are in a
new file, `docs/design/AD-038_ADDENDUM_25_a_task_above_the_band_is_refused_at_registration_and_alarmed_on_its_first_pass.md`.
- Its section 4a, "beside ADDENDUM 04 section 4", reads: "An `above_band` refusal is the filer's: they re-file the
  work as tasks that each fit within the band, and the operator is asked only when the work cannot be split under it."
- Amendment 25.1 to AD-038-R12 is recorded as
  `docs/decisions/register/pending/00001_e5b306e2766a5208_seldon-ad-038-r12_amend.yaml` (decided_by `cc:ec0fe4f8`).
- `seldon prior-art verify` on the AD-038 family with ADDENDUM 25: PASS, recorded as ledger event `c7d819e3` for the final bytes (`fd07ba6a` was the
  first draft's).
- This is the file-change-elsewhere the task's "Read first" paragraph allows. The `Touches` line named ADDENDUM 04.

**Full suite:** Run at `0162e906`: `python -m dotenv -f .env run -- python -m pytest tests/ -q -n 8 -p no:cacheprovider`,
with `PYTHONPATH=<worktree>`. Result: 5305 passed, 1 failed, 8 skipped, EXIT 1, in 2,498 s.
- The one failure is `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`. It
  asserts no "uncommitted changes under seldon/" in the release line, and a comment edit to `seldon/core/dispatch.py`
  was uncommitted while the suite ran.
- After that edit was committed (`897886cd`), that test, `test_above_band_at_registration.py` and the SEL-022 file
  passed: 19 passed.
- The acceptance check, `python -m pytest tests/test_above_band_at_registration.py -q`, gives 12 passed.

## Limits and observations

- Tasks already registered above their band are not re-checked. SQ-169's streak already rang on 2026-12-02, so it
  does not ring again. A streak that has not rung yet rings on the next pass that counts it.
- The consumers run the seldon release their environment pins (`SELDON_RELEASE`). Registration and the first-pass
  alarm reach a consumer when its pin moves past this merge.
- What `above_band` costs a filer who cannot split is unchanged. This ruling says the operator is asked then. It
  builds no channel for asking: the existing outlets (a `for_operator` item, the Hive) are the route.

## For factory

**Nothing to build:** seldon now refuses an above-band file at registration and alarms on the first refused pass with both numbers, so FAC-188's first-sight raise is redundant.

What landed in seldon (AD-038 ADDENDUM 25, amendment 25.1 to AD-038-R12):
1. `seldon cc file` and `seldon cc register` refuse a task file whose Spend is above the band as it resolves at that
   moment. The reason code is `above_band`. The text names the declared tokens, the band and `standing_band_ref`, and
   says the filer re-files within the band. A `**Kind:** filing` is not held to it.
2. The pass keeps c4 for a band that moves down later. A candidate refused `above_band` raises `dispatch_stuck` on
   its first refused pass. That holds under the kit default and under the copied `{dirty_tree: 1}` map that factory,
   hazbrief-mcp, critical-thinking-ai and ai-readiness-kg carry.
3. The `dispatch_stuck` payload for it carries `declared_tokens`, `standing_band` and `band_ref`.
4. `dispatch.verdict_work.spend_tokens` defaults to 150,000 a note, measured from your DIAG-002 actuals.
5. Whose it is: the filer's, to re-file within the band. The operator is asked only when the work cannot be split
   under it.

**FAC-188 (the tick raises an above-band task at first sight) is now redundant.**
- A new above-band file never registers.
- A band that moves down after registration rings `dispatch_stuck` on the first pass that refuses it, which is the
  first pass that counts the refusal (a pass with a claim in flight counts none). That is no later than FAC-188's
  tick would first see it in the last-pass record.
- The raise therefore duplicates an alarm seldon already writes once per streak.
- What factory's check-in still owns is the re-file. It can read the two numbers from the `dispatch_stuck` payload
  instead of resolving the band itself.
- If FAC-188 is not built yet, withdraw it or narrow it to reading that payload.

Until a repository's seldon pin moves past this merge, its registration and its alarm behave as before. A
`refused:above_band` the age watch sees there after the pin has moved is a seldon defect to file back if the task
registered after the move and the band has not moved down since.
