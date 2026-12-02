SEL-061 (`2098b773`) can launch: c14 no longer holds it. `governing_unverified` on its task file returns `[]` in this worktree after the verdict was recorded. AD-031 ADDENDUM 01 passed `seldon prior-art verify` on its unchanged bytes (sha256 `e9d30157f6ec`). No note was edited, and nothing held contradicts a ruling.

# RESULT: SEL-099, AD-031 ADDENDUM 01 gets a passing prior-art verdict

Recall used: none. The eight hits were read. AD-036-R1, R7, R37 and R38 are the rules this task carries out, and SEL-082's RESULT gave its shape. None of them changed the approach, because step 1 passed and the task says to stop there.

Spend: 88,109 tokens at Part A's second `part_complete` (estimate 0.55M). Wall time 1,636 s, most of it the full gate. One Part. No addendum to this task existed. Network: none, and nothing was fetched.

## Step 1: the verify passed unchanged

`docs/evidence/sel099/verify_before.txt`, exit 0:

- The verify judged the family: base note `docs/design/AD-031_rulings_reach_the_task_by_retrieval.md` (sha256 `6d9469d7893f`) with ADDENDUM 01 (sha256 `e9d30157f6ec`), and returned PASS.
- 28 receipts passed: 6 External library receipts (lines 61-66) and 22 Internal receipts (lines 70-91). None failed.
- The verdict was recorded in the governed ledger as event `3efd5933a1ea48368948c27c5944b559`.

The hold was the case where no verdict was recorded, not a FAIL: no verdict existed for these bytes. As the task says, a recorded run on the same bytes is enough.

The note has no external item cited from memory. A grep for "memory" and "recall, not held" finds none, so steps 2 to 5 had nothing to do and were not run. The note is unchanged, so there was no note commit for step 6.

## Acceptance

- `docs/evidence/sel099/verify.txt` holds the output of `python -m seldon prior-art verify --no-record` on the addendum: exit 0, PASS, 28 receipts passed.
- `python -c "from seldon.core.dispatch import governing_unverified; ..."` on `cc_tasks/2026-11-27_SEL-061_recalls_use_recounted_a_week_after_sel_060s_selection_reached_main.md` returned `[]`.

## Outside the task's Touches: the gate commands in `seldon.yaml` (stop-gate round 1)

The stop gate refused the session. The Part gate (`seldon gate run`, scoped) exited 1 before running a single test:
`ImportError: Error importing plugin "seldon_gate_recorder": No module named 'seldon_gate_recorder'`.

The cause is in main, not in this task's work:

- Since SEL-094 (`9c8c7d79`), `gate_plan.run` copies the recorder plugin into a scratch directory, puts that directory first on `PYTHONPATH`, and adds `-p seldon_gate_recorder` to `PYTEST_ADDOPTS` (`_recorder_env`).
- `dispatch.gate_command` and `gate.test_command` in `seldon.yaml` both ran `env PYTHONPATH=. python -m pytest`. That replaced the variable and dropped the scratch directory, so pytest could not import the plugin it had been told to load.
- SEL-094's own gate log (`logs/dispatch/2026-12-01_SEL-094_...gate.log`) shows the same failure on the committed form at 08:30Z, 08:32Z, 08:58Z and 11:39Z. The two green runs, at 08:36Z and 10:15Z, used `env PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"`, a form that was never committed to `seldon.yaml`. Every gate on main has failed the same way since that merge.

The fix is commit `681af81c`. Both commands now prepend `.` to `PYTHONPATH` with the form SEL-094 ran by hand, and a comment records why. No code changed. The tests that name `env PYTHONPATH=.` (`test_sel070_part_a`, `test_sel072_part_a`, `test_sel076_part_a`) pin their own literal strings, not `seldon.yaml`. Because `seldon.yaml` changed, the gate plan promotes this branch to the full tier. `seldon gate run` on `681af81c` ran the full tier and passed: 4,630 passed, 8 skipped, in 1,300 s. The recorder loaded, and the run is `gate_run` record `42070a70` (log `logs/dispatch/2026-12-02_SEL-099_...gate.log`).

## Not done

- No held task file was edited, and no Governing line was changed.

## ADDENDUM 01

The replay brought in the branch after SEL-102 had fixed main's gate command.

- **Premise.** `git show main:seldon.yaml | grep -cF 'PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"'` printed 2, so SEL-102 has landed. The addendum's own line, a plain `grep -c` without `-F`, prints 0 on macOS because of the `$` and `{` in the pattern. The `-F` count is the right one.
- **Merge.** The kept branch `worktree-tingly-coalescing-snail` merged into this branch (merge commit `9a2c5394`). `seldon.yaml` was the only conflict, and I took main's side. Afterwards `git diff main -- seldon.yaml` is empty, so the branch's `4d4d7c75` no longer changes the gate command, and SEL-102's command stands. No other code, test or design note changed. The other merged files are the RESULT, `docs/evidence/sel099/` and the append-only ledgers `governed/ledger/events.jsonl` and `state/prior_art_queries.jsonl`.
- **Verdict unchanged.** On the merged tree, `python -m seldon prior-art verify --no-record docs/design/AD-031_ADDENDUM_01_...` reports PASS for AD-031 (sha256 `6d9469d7893f`) together with ADDENDUM 01: 6 External library receipts and 22 Internal receipts, all pass. The verdict, the evidence and the findings above are as the first session left them.
- The section "Outside the task's Touches: the gate commands in `seldon.yaml`" above describes `681af81c` (`4d4d7c75` on the kept branch). That change is superseded by SEL-102 and is not in the merged tree's `seldon.yaml`.

## ADDENDUM 02

ADDENDUM 01's merge commit did not survive the merge round's rebase. This time the net change landed as one linear commit, `seldon.yaml` is main's, and the verdict did not change. Evidence: `docs/evidence/sel099/landed.txt`.

- **Premise.** `git show main:seldon.yaml | grep -cF 'PYTHONPATH=".${PYTHONPATH:+:$PYTHONPATH}"'` printed 2.
- **Base.** `git merge-base main worktree-peppy-percolating-candle` printed `4bbffbb63dce`, as the addendum expected.
- **Landing.** I wrote `git diff --binary 4bbffbb6 worktree-peppy-percolating-candle -- . ':(exclude)seldon.yaml'` to `/tmp/sel099_land.patch` and applied it with `git apply --index --3way`. There was no conflict. The staged list was exactly the five files measured (the RESULT, `docs/evidence/sel099/verify.txt`, `verify_before.txt`, `governed/ledger/events.jsonl` +1 and `state/prior_art_queries.jsonl` +168), and `seldon.yaml` was not among them. It went in as one commit, `40cc8fd3`.
- **Checks.**
  - `git log --oneline --merges main..HEAD` prints nothing.
  - `git diff main -- seldon.yaml` prints nothing.
- **One check did not print nothing as written.** `git diff worktree-peppy-percolating-candle HEAD --stat` (with the three exclusions) lists 10 files under `seldon/` and `tests/`.
  - These are main's own gains since the addendum measured main at 18:10Z: SEL-100 (`ee90efec`) merged afterwards. `git diff --stat 4bbffbb6 main -- seldon/ tests/` lists the same 10 files with the same counts.
  - `git diff --stat main HEAD` lists only the kept branch's five files. So nothing of the kept branch is missing, and this branch adds no code.
  - It also lists `state/prior_art_queries.jsonl` +28. Those are the ledger lines step 5's verify committed itself (`b32679d2`, AD-036-R11), which step 4 allows.
  - The addendum's stop list names a conflict, `seldon.yaml` in the staged list and a failing verify. This was none of those, so I recorded it and went on rather than resetting.
- **Verdict unchanged.** `python -m seldon prior-art verify --no-record docs/design/AD-031_ADDENDUM_01_...` exits 0. AD-031 (sha256 `6d9469d7893f`) with ADDENDUM 01 is PASS: 6 External library receipts and 22 Internal receipts pass, and none fail.
