# DIAG-004 evidence: the failure class `kind:refused:dirty_tree`

Read-only scripts (`tools/`) and their outputs, run 2026-12-09 between 06:50Z and 07:08Z from seldon's worktree against
the primary checkouts under `/Users/brock/GitHub`. Each output's first line is the command. Nothing here wrote to any
repository; factory's count was run with all three of its outputs aimed at `/tmp` and its tree was compared before and
after (`tools/count2.py`, "factory tree changed by the run: False").

| File | What it is |
|---|---|
| `stuck_events.txt` | every `dispatch_stuck` event with criterion `dirty_tree` in nine event stores since September: 140, by day and by the path class factory's lessons give the first dirty path; the rows since 2026-11-30 |
| `episodes.txt` | those events since 2026-12-01 grouped into eight episodes (E1 to E8), each with its passes, the reconciler's `why`, and the first commit that touched the dirty path afterwards |
| `pass_log_refusals_since_12_06.txt` | passes whose log printed a `dirty_tree` refusal since 2026-12-06, for seldon, critical-thinking-ai and factory |
| `seldon_promotions_and_seldon_yaml.txt` | seldon's 53 passes that promoted a release, beside whether the promoted range changed `seldon.yaml` and whether that pass refused on it |
| `factory_passes_that_evaluated.txt` | factory's dispatcher fires split by whether the pass evaluated anything, in the windows the fixes' readings used |
| `fix_lines_and_lookups.txt` | how factory's register parses each `**Failure class:**` line that names this class, and what its lookup answers for seven names of a dirty-tree refusal |
| `line_started_classes.txt` | the lookups copied into the two filed fixes, and the 44 register classes a fix's line started, all holding 0 failure events |
| `event_store_tracked.txt` | which repositories still track `seldon_events.jsonl` in the working tree |
| `count_rows_reason_dirty_tree.csv` | the 74 rows of factory's `silent_intervals.py count --days 14` (1,988 rows) whose reason is `dirty_tree` |

## Two things to know before reading the outputs

1. **`episodes.txt` E2 names the wrong ending commit.** The script looks for the first commit after the notice's
   `first_seen` (01:50:17Z) and finds `3d31e3a5` at 02:34:41Z, a later write of the same grants file. The commit that
   ended the dirt is `c6199fc9` at 2026-12-02T01:49:35Z (`git log` in factory), 22 s after the pass fired at
   01:49:13Z and before the notices were written. Its subject starts `desktop:` because the tick commits through
   `seldon commit-governed`; no hand acted. E2 cleared by itself.
2. **`line_started_classes.txt` was written after this session filed its two fixes**, so the class shows 5 fixes
   there. Before the filings the lookup said 3 (`fix_lines_and_lookups.txt`, written before).

## One reading of the measuring rule (DIAG-002's lesson)

`count_rows_reason_dirty_tree.csv` says who ended each refusal. Laid beside the commits, two rows groups are misread:
the eight factory rows of 2026-12-05T04:13Z say "dispatcher (by itself)", and the record shows a Desktop thread's
commit of the staged file ended it (`3afd40a2`, 04:24:13Z, `episodes.txt` E5); the seldon rows of 2026-12-07 say "a
Desktop thread", and no commit of `seldon.yaml` lies between those passes and the next clean ones.
