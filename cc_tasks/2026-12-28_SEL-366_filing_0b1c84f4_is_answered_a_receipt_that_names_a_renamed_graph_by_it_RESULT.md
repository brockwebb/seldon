# RESULT: SEL-366, a receipt that names a renamed graph by its old name still verifies

**Date:** 2026-12-30. **Outcome:** done, Part A. No addendum. Nothing was renamed, and nothing was written in squiddy.

1. **Yes, an old receipt still verifies after the rename.** All 510 lines that say `graph library`, in seven repositories, reach the graph.
   None is refused for its name, with the link or without it. The seldon that runs today would refuse 312 of them.
2. **19 of them were judged in full,** the search run again, on a renamed layout. All 19 pass.
3. **But 14 of the 19 pass in a weaker way, and squiddy should fix the cause before the move.** They are on an older release, and today are
   judged on that release. After the move they pass only because today's release still holds their rows. The filing did not name this.
   Seldon's half of the cause is fixed here. squiddy's half is below.
4. **One graph is one graph.** In squiddy the folder and the link are listed and searched once, under `ai-ml-literature`.

Recall used: seldon:AD-036-R21, seldon:2026-12-09_SEL-201_filing_f8637fd8_is_answered_seldons_prior_art_library_arm_is_renamed_the_graph_arm_RESULT, seldon:LESSON-003

**Decision:** AD-036-R68, `docs/design/AD-036_ADDENDUM_38_a_receipt_reaches_a_graph_by_its_former_name.md`.

## How seldon learns the old name

- **A declared list,** in seldon's own `prior_art.graphs` block: `former_names: {squiddy/library: ai-ml-literature}`. Receipts stay for all
  time and the link does not.
- **It reaches all twelve repositories that have a `prior_art:` block:** seldon's own, and eleven that are a `ref` to it.
- **It does not hold for hazbrief-mcp,** which stays on its old release. Its 52 lines will be refused there after the move. It is stopped
  and shelved.
- **It changes nothing before the move.** Every release on this machine loads the new key and ignores it.
- `library`, `squiddy/library` and `--graph` with either reach the graph. New receipts write the new name.
- An old name that a present graph also has is refused, naming both.

## What was counted

| Repository | In notes | In saved searches | Refused by today's seldon | Refused now |
|---|---|---|---|---|
| seldon | 87 | 55 | 142 | 0 |
| squiddy | 67 | 131 | 0 | 0 |
| factory | 53 | 16 | 69 | 0 |
| critical-thinking-ai | 8 | 24 | 32 | 0 |
| icsp_notebook | 3 | 13 | 16 | 0 |
| slosh-pipe | 0 | 1 | 1 | 0 |
| hazbrief-mcp | 52 | 0 | 52 | 0 |

- "Refused now" is with this branch's code, also in the hazbrief-mcp row.
- The filing's 208 is the notes only, outside squiddy. Saved searches are cited by notes too, so they are counted here.
- slosh-pipe and hazbrief-mcp were added to the task's list.
- The layout was links and a few small copied files under `$TMPDIR`, in a scratch repository with the rename as a real commit. An earlier
  layout of links alone hid point 3.
- **Not tried:** the rename command itself, and the real 18 GB folder after it. squiddy's checks at the move cover those.
- Three older receipts that name no graph (two in squiddy, one in hazbrief-mcp) fail today for another reason, and will fail after.

## Checked

- The new tests failed first: 28 of 42 (`red.txt`), then both tests on older releases (`red_history.txt`). All 44 pass now.
- The acceptance files pass, 141 tests, and so do ten more test files that read this code (285 passed, 1 skipped).
- All 282 releases of four graphs are traced to the same commit as before, by the new way of asking git.
- The AD-036 notes and their addenda pass `seldon prior-art verify`.
- The whole suite was not run; the merge gate selects.

**Filed:** SEL-378 (`084702b6`), for the old path in `seldon.yaml`, `models/calibration/set.yaml` and `scripts/qc001/seed_calibration_set.py`. It
starts when `/Users/brock/GitHub/squiddy/graphs/library` is a link.

**Outside Touches:** `state/prior_art_queries.jsonl`, `state/prior_art_receipts.jsonl` and `governed/ledger/events.jsonl`, which the searches
and the check of the notes write and commit; and SEL-378's task file with its registration. `seldon/commands/prior_art.py` needed no change.

## For squiddy

- **What carries it:** the commit on seldon's main titled `feat(SEL-366): a receipt reaches a renamed graph by its former name...`. It was
  `0e1042d0` on the task branch, and the merge may give it another id. `git -C ~/GitHub/seldon log --grep "feat(SEL-366)" --format=%H` prints it.
- **A dispatcher runs it only once its release link has moved.** Factory's job checks that, with the command below.
- **Points 1 and 2 of your filing are done,** and point 3 is decided: a declared list. Point 4 is SEL-378.
- **One change is yours, best made before the move.** In `squiddy/index.py`, `release_parity_record` asks git for the evidence folder by
  today's path, and `_served_record` does the same for the export register. The rename commit adds every file at the new path, and older
  commits have only the old one. So no release from before the move can be read again.
  - **What it costs if it is left:** the receipts on older releases read `pass (superseded)`. One fails on the day no carried release
    holds one of its rows. No receipt that passes today is in that state yet.
  - **What was tried:** with those two asking for `graphs/library/` at the older commits, all 19 sampled receipts had the same verdict as
    on the real graph. That was a stand-in inside `docs/evidence/renamed_graph_receipts/judge.py` (`--kit-follows`), not a patch.
  - **A form that works:** `git log --follow --name-only` gives a file's path at each commit. seldon's `release_commit_at` uses it.
- DN-075 section 6 says that one receipt that passed before and fails after refutes it. None of the 19 did. It also says a receipt naming
  a past release passes; it does, but as superseded until this change is in.

## For factory

Run on a release folder, read only. It exits 0 when the release carries this change, and 1 when it does not:

```
grep -q "^def former_graphs_of" ~/.seldon/releases/<release>/seldon/core/prior_art.py
```

- For one repository's dispatcher, the folder is the link `~/.seldon/releases/consumers/Users%brock%GitHub%<repository>`, or
  `~/.seldon/releases/current` where there is none.
- Tried on the present release `271371a7`: exit 1. On this branch: exit 0 (`docs/evidence/renamed_graph_receipts/release_test.txt`).
- Expect exit 1 for hazbrief-mcp, which stays where it is.
- Before the move, ask squiddy whether its own change above is in.
