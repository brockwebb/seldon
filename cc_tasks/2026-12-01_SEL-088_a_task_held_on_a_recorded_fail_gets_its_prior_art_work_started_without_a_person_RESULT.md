# RESULT: SEL-088, a task held on a recorded FAIL gets its prior-art work started without a person

Once this branch merges, the dispatcher files the verdict work for any task c14 holds. On the pass that sees the hold,
it files one task in the SEL-082 shape for the note, at most twice per note, then escalates to a person once.
Part B keeps the newest-wins rule, with its reason recorded. DN-019's FAIL on the same bytes came from a library release
that was served but never registered. AD-036 ADDENDUM 11 fixed that at the tool, 52 minutes after the FAIL. No such
flip is in any of the nine ledgers after 2026-11-08.

Recall used: seldon:AD-036-R37, seldon:2026-12-01_SEL-082_ad034_addendum_19_gets_its_prior_art_verdict_from_held_work_so_sel081_which_it_governs_can_launch_RESULT, seldon:AD-038-R52.
- R37 says registration never re-runs a recorded FAIL. That is why the route files an agent's task and does not have the
  dispatcher re-verify.
- SEL-082's task and RESULT are the template for the filed task.
- R52's `owner` split is why the escalation carries `owner: person` and rings `notify`.
- AD-036-R16, AD-038-R17 and AD-028 were read. They are cited as prior art but did not change the approach.

Spend: not measured in-session (no token counter is readable from inside the session); the dispatcher's log carries it.

## Part A: a task held on a recorded FAIL

**Step 1, what the line already does, and the reading.** The census (`docs/evidence/sel088/held_fail_cases.md` §1) has
seven of SEL-084's fourteen refusals still held under R37 on a recorded FAIL:

- HB-130R and HB-134R2 (DN-019)
- SQ-146 (DN-058)
- FAC-81 (DN-008)
- REVIEW-001-F1R and REVIEW-002-F1R (DN-001 ADDENDUM 07)
- SEL-081 (AD-034 ADDENDUM 19)

They were held for 2 h 52 m to 6 h 22 m, almost 32 hours in all. Every hold ended when a person, a Desktop thread or
a coordinator noticed it and filed the work.

The dispatcher already turns held states into work on a pass:

- the OODA knowledge source (AD-038-R16, R17);
- the return an answering task files itself (AD-036-R16);
- the coordinator-owned held ring (AD-038-R52).

factory's FAC-126 reading supports two things:

- A gap the agent can close is the agent's work.
- The work is bounded, and escalates to a person once the retry budget is spent (OpenAI p. 31, through FAC-126).

It has no support for a code stop on whether an agent's own work is complete.

**Step 2, the decision. AD-036 ADDENDUM 21, AD-036-R38.** The ruling: on every pass with no claim in flight, after the
queue is evaluated and the filing lock released, the dispatcher files one verdict task for each note c14 holds a
candidate on.

- **Route:** through `filing.file_task`, the call `seldon cc file` makes. It writes the task, commits it through the
  hooks and registers it, so the task meets every gate a person's filing meets.
- **Governing line:** names AD-036 (a baseline note in seldon) and never the held note. c14 cannot hold the work that
  clears c14.
- **Bounds:**
  - It files nothing while that note's verdict task is still open.
  - It does not re-file note bytes whose filing registration refused.
  - It stops at `dispatch.verdict_work.max_filings_per_note` filings (default 2). Then it records
    `prior_art_work_exhausted` and rings `notify` once per note bytes, with `owner: person`.
- **What it does not do:** waive a verdict, edit a held task's file, take a note off a Governing line, or add a
  refusal. A missing verdict at pass time (the note changed after registration) gets the same task, whose step 1 is the
  recorded verify.
- **Considered and rejected:**
  - The dispatcher re-running verify on a FAIL. R37 leaves a recorded verdict to an agent, and a re-run every pass
    until the environment lets the note pass is a verdict waived by repetition.
  - A check earlier in the line. F-054 rules it out, and so does this task.
- **Prior art:** both arms. The library holds DSPy Assertions' bounded retry count. Nothing held covers flaky tests,
  reference rot or hermetic builds; those are marked "from recall, not held; not relied on". The internal arm found no
  ruling on which of two verdicts governs.
- **Register records (pending):**
  - `docs/decisions/register/pending/00001_25d9c07d4112b5ed_seldon-ad-036-r38_accept.yaml`
  - `docs/decisions/register/pending/00002_ed95b3fdbdf9c4a7_seldon-ad-036-r39_accept.yaml`
- **The addendum's own verdict:** PASS, ledger event `35bf8038`, sha256 `e5d6d9b51171`, with all twenty AD-036 addenda
  verified together (`docs/evidence/sel088/verify_ad036_addendum_21.txt`).

**Step 3, built with a test that failed first.**

- **Code:**
  - `seldon/core/verdict_work.py`: settings, `held_notes`, the pure `plan`, `render`, `act` with every side effect
    injected.
  - `seldon/commands/dispatch.py`: `_verdict_work`, which wires `file_task`, the store, the allocator and the
    notifier, and is called in `_pass`.
  - `seldon/commands/dispatch_worktree.py`: `pass_parallel` calls it at the same point.
  - `seldon/core/dispatch.py`: `dispatch.verdict_work` is validated at load.
  - `seldon/core/sync.py`: three audit-only events: `prior_art_work_filed`, `_refused` and `_exhausted`.
- **Tests:** `tests/test_sel088_held_fail_gets_verdict_work.py`, 13 tests.
  - The end-to-end test uses real git, the real hook and real Neo4j, with SEL-084's project. A failing addendum is held
    by c14 and gets one registered, committed verdict task, which is not itself held. The held task stays held and its
    file is untouched. A second pass files nothing. After the first task ends there is one more filing. After the
    second there is one escalation, and only one. A dry run or `enabled: false` files nothing.
  - The pure tests cover the plan's four outcomes.
  - The rendered task passes seldon's own static candidacy checks (SEL-011), and its Governing line resolves only to
    the baseline AD-036.
  - Both passes run the stage (REVIEW-001 F-07's lesson).
- **Red proof:** `docs/evidence/sel088/red_before_wiring.txt` has 6 failed and 7 passed, recorded before the dispatcher
  wiring, the config key and the events existed. The 7 that passed were the plan tests: the pure core module was
  written before its tests, so its red run is not on record. Say so if that matters.

## Part B: the PASS overturned on the same bytes

`scripts/sel088/flips.py` reads the nine ledgers (output: `docs/evidence/sel088/flips.json`). Four (note, sha256) keys
ran PASS and then FAIL, out of 48 keys verified more than once across 373 verdicts. Every one came from the evidence a
receipt names, never from the note or the tool (`prior-art/1` on both sides).

**DN-019, 2026-11-08 17:48.** The base note's line-62 receipt named release `7b72aaa89fe005d3`. squiddy's index stage
had served that release before its seal registered it. When a newer release was served, verify could not rebuild it:
`release_unavailable`. AD-036 ADDENDUM 11 (SEL-029) fixed this at 18:40Z, and the 22:11 verify passed as
`pass (superseded)`. The FAIL also verified a different set from the PASS: ADDENDUM 01 had joined, and the ledger key is
the base note's sha256 alone.

**Kept: AD-036-R39, newest-wins.**

- A verdict is a re-run against the receipts' evidence, so a PASS that outlived its evidence would let a note govern on
  evidence nobody can reach.
- A sticky PASS would apply only to notes someone happened to re-verify.
- It would not have released DN-019 anyway, because the addendum had joined the verified set.
- The 3 h 34 m and 4 h 25 m the flip cost were the time nobody started the work. R38 now starts it.
- `test_sel088_newest_verdict_wins_on_the_same_bytes_kept_with_its_reason` pins the rule.

## Checks

- `python -m dotenv run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel088"`: 13 passed.
- `test -f docs/evidence/sel088/held_fail_cases.md`: present.
- Full suite at -n 6 on this branch (`python -m dotenv run -- python -m pytest tests/ -q -p no:cacheprovider -n 6`,
  PYTHONPATH the worktree): 4373 passed, 8 skipped, EXIT=0, 28 min 31 s.
- `python -m pyflakes seldon/`: no new messages (the three it prints are on lines with `noqa` codes, already on main).

## For later (not done here)

- **The verdict key does not cover the addenda.** `prior_art.verdicts` keys a verdict by the base note's sha256 alone,
  so a base note's verdict changes when an addendum joins. That is correct for R7 (an addendum completes its base's
  section). But a verdict and its key describe different sets. Nothing here depends on changing it.
- **To fetch into seldon-biblio:**
  - Luo, Hariri, Eloussi and Marinov, "An empirical analysis of flaky tests", FSE 2014.
  - Klein et al., "Scholarly context not found: one in five articles suffers from reference rot", PLoS ONE 2014.
- **The filed task runs `python -m seldon prior-art verify --no-record <note>` as its acceptance check.** A library
  verify took about 100 s per graph in this session.
- **Live state:** no task is held on c14 in any of the six repositories with a dispatcher, read 2026-12-01 ~20:00Z. The
  first live filing will come from the next hold.
