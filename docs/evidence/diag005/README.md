# DIAG-005 evidence: the failure class `kind:stuck:dirty_tree:other`

Read-only scripts (`tools/`) and their outputs, run 2026-12-10 between 01:55Z and 02:10Z from seldon's worktree
against the primary checkouts under `/Users/brock/GitHub`. Nothing here wrote to any repository except the two
filings (`tools/file_fix.py --file`, which runs `seldon cc file`). factory's count and its register lookup were run
with factory's tree compared before and after ("factory tree changed: False" in both outputs).

| File | What it is | Script |
|---|---|---|
| `instances.txt` | the class as factory's register holds it (11 instances, 10 tasks, the cause it read from FAC-330's line), then all 33 `dispatch_stuck` events with criterion `dirty_tree` whose first dirty path factory's lessons class `other`, each with its store line, paths and the reconciler's reason | `tools/instances.py --register` |
| `episodes.txt` | those 33 events grouped into ten episodes (P1 to P10), nine path sets; for each dirty path the last commit before the episode and the first after | `tools/episodes.py` |
| `pass_log_runs_since_october.txt` | every run of consecutive passes that refused a task `dirty_tree`, from each repository's pass log as far back as it goes (DIAG-004's `relaunch/tools/passlog2.py`, run with `2026-10-01T00:00:00Z`) | `docs/evidence/diag004/relaunch/tools/passlog2.py` |
| `endings.txt` | how P1, P3, P5 and P6 ended (commits and station events around each), and SEL-176 on main with every pass that printed `seldon.yaml NOT committed` | `tools/endings.py` |
| `ds_store_by_repository.txt` | for each of nine repositories: whether a tracked `.gitignore` rule, `.git/info/exclude` or nothing hides `.DS_Store`, the exclude file's modification time, the files on disk; then the machine's own ignore file | `tools/ds_store.py` |
| `sweep_writer.txt` | the search for who wrote the exclude lines: every event and commit in five repositories from 18:15Z to 18:40Z on 2026-12-08, and every file modified since that names `info/exclude` or `.DS_Store` | `tools/sweep_writer.py` |
| `fct20_handoffs.txt` | the handoffs that name Desktop thread FCT-20 or are dated 2026-12-08/09, with any line about a dirty tree or an ignore rule (none), and the headers of the two files that thread wrote in critical-thinking-ai in the minute of the sweep | `tools/fct20.py` |
| `count_rows_reason_dirty_tree.txt` | factory's `silent_intervals.py count --days 14` re-run (2,022 rows; 64 with reason `dirty_tree`), grouped by repository and hour with the count's ender | `tools/count.py` |
| `lookup_before_filing.txt` | the register's lookup for the class, the reason code and the names a fix would use, before anything was filed | `tools/lookup.py` |
| `prefile.txt` | what was already filed for either condition (nothing), the tests and readers each fix draft names, the highest task numbers | `tools/prefile.py` |
| `filed_sel212.txt`, `filed_fac367.txt` | the tail of `seldon cc file`'s output for each filing | `tools/file_fix.py <draft> <repo> --file` |

`tools/station.py` is DIAG-004's, used for this task's own station record (one earlier launch, 2026-12-09T00:56Z
to 00:58Z, `session_failed` after two minutes with no work).

## Three things to know before reading the outputs

1. **`episodes.txt` P7 and P4 name a later commit as "first commit after".** The script looks from the notice's
   `first_seen`. For P7 the commit that ended the dirt is `c6199fc9` at 01:49:35Z, shown there as "last commit
   before" (the pass fired at 01:49:13Z and wrote its notice at 01:50:17Z; DIAG-004 found the same). For P4 it is
   `26af8aba` at 03:33:18Z, one second after the pass fired at 03:33:17Z. Both cleared with the writer's own commit.
2. **The count's `hours` are a task's wait until it launched, not the dirt's life.** The seldon rows of 2026-12-07
   say 5.17 h and 16.40 h for refusals that lasted one pass each; the critical-thinking-ai row says 7.51 h for
   dirt that lasted 26 minutes. Its ender for the seldon rows, "a Desktop thread", is right: the thread restored
   the file (seldon SEL-176 ADDENDUM 01). DIAG-004's README called that ender wrong because no commit lies
   between; a restore from HEAD leaves no commit.
3. **`sweep_writer.txt` reads only the registered repositories.** The Claude Desktop application's own store was
   not read: it is not a registered repository, and it holds the operator's conversations on every subject.
