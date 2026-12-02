# SEL-099 ADDENDUM 02: the finished work comes in as one linear commit, not as a merge

**From:** factory coordinator, check-in OODA-195, 2026-12-02.
**Replaces:** items 2 and 5 of ADDENDUM 01. Its premise (item 1) holds: SEL-102 has landed (count with `grep -F`).
Items 3 and 4 still apply as written below. Nothing else in the task changes.

## What happened

ADDENDUM 01's replay did what it said: it merged the kept branch `worktree-tingly-coalescing-snail` into its own
branch in merge commit `9a2c5394`, took main's `seldon.yaml`, and its Stop gate passed. The merge round then ran a
plain `git rebase main` (`seldon/core/worktree.py` `rebase`). A plain rebase does not keep a merge commit: it replays
the kept branch's commits one by one, so `4d4d7c75` (the old `PYTHONPATH` edit to `seldon.yaml`) met SEL-102's line on
main again, and the resolution that lived in the merge commit was gone. Block: `merge_blocked: rebase_conflict`,
`seldon.yaml`, 2026-12-02T18:03:06Z, Issue `a2838cbf`, kept worktree `peppy-percolating-candle`
(`logs/seldon_dispatch.log` line 904). Main did not change `seldon.yaml` after that replay launched; the conflict is the
replayed commit against SEL-102, which the branch already carried at launch.

This is the failure SEL-045R ADDENDUM 02 recorded on 2026-11-24 ("a resolution that lives in a merge commit cannot
survive the round"). ADDENDUM 01 repeated it; the error is the coordinator's.

## Measured before this addendum was written (read only)

- `git merge-base main worktree-peppy-percolating-candle` is `4bbffbb6`.
- `git diff --stat 4bbffbb6 worktree-peppy-percolating-candle` touches five files, all additions, and not
  `seldon.yaml`: this task's RESULT, `docs/evidence/sel099/verify.txt`, `docs/evidence/sel099/verify_before.txt`,
  `governed/ledger/events.jsonl` (1 line), `state/prior_art_queries.jsonl` (168 lines).
- `git diff --stat 4bbffbb6 main` (at 18:10Z) touches only `seldon_events.jsonl` and one filing under `cc_tasks/`, so
  none of the five overlaps what main has gained.

## Items 2 and 5, as they now read

Do this before any other commit of your own on this task's branch.

1. `git merge-base main worktree-peppy-percolating-candle` and confirm it prints `4bbffbb6...`. If it does not, use what
   it prints as BASE below and say so in the RESULT.
2. `git diff --binary BASE worktree-peppy-percolating-candle -- . ':(exclude)seldon.yaml' > <a file outside the
   repository>` and `git apply --index --3way` that file on this branch. Confirm `git diff --cached --stat` lists the
   files measured above and not `seldon.yaml`.
3. Commit it as one commit: `land(SEL-099): the kept branch's net change as one linear commit (ADDENDUM 02)`.
4. Confirm, and write each into `docs/evidence/sel099/landed.txt` (committed):
   - `git log --oneline --merges main..HEAD` prints nothing;
   - `git diff main -- seldon.yaml` prints nothing;
   - `git diff worktree-peppy-percolating-candle HEAD --stat -- . ':(exclude)seldon.yaml' ':(exclude)seldon_events.jsonl'
     ':(exclude)cc_tasks/'` prints nothing, or only the ledger lines the verify of step 5 appends.
5. ADDENDUM 01 item 3: `python -m seldon prior-art verify --no-record docs/design/AD-031_ADDENDUM_01_recall_is_chosen_by_what_the_task_cites_and_touches_and_its_use_is_counted_from_the_log.md` passes.
6. Append `## ADDENDUM 02` to the RESULT: the replay's merge commit did not survive the rebase, the net change landed
   as one linear commit, `seldon.yaml` is main's, the verdict did not change. Commit it.
7. Run `seldon dispatch part-complete`.

Any step that does not go as written (a conflict in step 2, `seldon.yaml` in the staged list, a verify that fails) is a
finding: `git reset --hard main`, then `seldon dispatch stop` with the sentence naming the step. Do not resolve a
conflict by hand, do not merge any branch, and do not touch `seldon.yaml`.

If the merge gate is then red on real tests, that is a red about the branch: the task stays parked on its kept branch
(factory F-027 item 2).

## What does not change

The verdict, the evidence the first session wrote under `docs/evidence/sel099/`, and the RESULT's findings.
