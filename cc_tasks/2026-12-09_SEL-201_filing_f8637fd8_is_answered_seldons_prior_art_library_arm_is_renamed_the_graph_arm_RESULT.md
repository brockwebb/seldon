# RESULT: SEL-201, seldon's prior-art "library" arm is renamed the graph arm, and every committed library receipt keeps verifying

Answers filing `f8637fd8` (`2026-12-05_filing_from_factory_the_operator_wants_one_thing_called_library_factor`).
Built to SEL-199's ruling "filing 6" (`docs/evidence/filing_rulings_2026_12_09/rulings.md`). Ruled in AD-036
ADDENDUM 29 (AD-036-R59, R60, R61; amendments 29.1 to 29.5 to R1, R2, R3, R19, R21).

Recall used: seldon:2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured_RESULT, seldon:2026-12-07_SEL-180_the_read_only_half_of_sel178r_the_record_the_prior_art_held_claude_mem_evaluated_and_the_decision_written_RESULT

(SEL-183: the decision records hash the whole note, so they were filed only after the family verify passed. SEL-180:
the AD-036 family verify runs past the tool limit, so it ran detached and was polled to its EXIT line.)

## What changed

- **The arm** (`seldon/commands/prior_art.py`, `seldon/mcp_server.py`).
  - `seldon prior-art search --graphs "<q>"` runs what `--library` ran. `--graph NAME` still picks one graph.
  - `--library` is a hidden flag that only refuses, in one line: `--library is renamed --graphs (AD-036-R59, AD-036
    ADDENDUM 29): "Library" names factory's Library only; run ...` (`pa.LIBRARY_FLAG_REFUSED`).
  - `run_search("library", ...)` (the MCP path) raises the same line. The MCP tool's `arm` is `internal`, `graphs` or
    `both`.
  - The query log's `arm` is `graphs` for search and verify.
- **The receipt grammar** (`seldon/core/prior_art.py`).
  - The reader takes `graph receipt:` and `library receipt:`, including inside an R41 correction. Both parse to kind
    `graph` (`GRAPH_KIND`). `raw` keeps the line's own words.
  - The writer, `Library.receipt`, writes only `graph receipt:`.
  - A verdict's ledger payload now names kind `graph`. Older ledger lines keep `library`.
  - No committed `library receipt:` line was touched, in any repository.
- **The config key** (`graphs_block`). The reader takes `prior_art.graphs`, still takes `prior_art.library` alone, and
  refuses a block naming both, naming both keys. A block naming neither is refused naming `graphs`.
- **Printed lines.**
  - Registration's look prints `Graphs:` (`filing_look.render`). It was `Library:`. Seen live when SEL-202 was
    registered.
  - `seldon go`'s backlog says "graph hits". Its own-graphs notice and `seldon verify`'s check 'Prior-art own graphs'
    say "graph arm".
  - The verdict work's step 3 tells a session to run `--graphs`.
  - The arm's `PriorArtError` texts say "graph".
  - The registration outcome key `library_look` is now `graphs_look`; its only reader is `mcp_server.py`.
- **Kept, with reasons** (`docs/evidence/sel201/uses.md`, 210 mentions in 24 files, classified).
  - Internal identifiers (`Library`, `Libraries`, `library_plan`, `Settings.library_*`): no person or session types
    or reads them, and 34 test files stand in for the arm by replacing `pa.Library` / `pa.Libraries`.
  - Squiddy's `library` graph name and path.
  - Python's standard library and macOS `~/Library`.
  - Two finished one-off scripts, `scripts/sel089/render_tasks.py` and `scripts/sel037/proof.py`, which are not run
    again.

## Step 4: the config key and the promoted release. Not switched here; filed as SEL-202

- `python -m seldon release status` (2026-12-08): current `7b04458e`, previous `03ce223b`.
- The current release's `prior_art._REQUIRED` contains `"library"`. Every consumer takes seldon's `prior_art` block by
  `ref`. So a `seldon.yaml` with only `graphs` would make every dispatcher and consumer on that release refuse the
  block.
- This release reads either key, and `seldon.yaml` keeps `library`.
- **SEL-202** (task `57b85c24`,
  `cc_tasks/2026-12-09_SEL-202_seldon_yaml_names_the_graph_arms_block_prior_art_graphs_once_the_release_reads_it.md`)
  switches the key. Its condition is two launch premises: both `~/.seldon/releases/current` and `.../previous` carry
  `def graphs_block`. The previous release counts too, so a rollback cannot make every consumer's block unreadable.

## Tests

- **New:** `tests/test_sel201_the_graph_arm_is_not_called_library.py`, 23 tests. It covers each item the task's step
  2 lists, plus the old key alone still read, neither key refused, the `--graph` without `--graphs` refusal,
  `run_search`'s refusal, and the own-graphs notice.
- **Red on the base:** a `git archive` copy of `7926ad8b` gave 22 failed and 1 passed
  (`docs/evidence/sel201/red_on_base.txt`). The one that passed is "the config reader still reads library alone",
  which the base already did.
- **Green on the branch:** 23 passed in 14.32 s (`pytest tests/test_sel201_the_graph_arm_is_not_called_library.py -q
  -p no:cacheprovider`).
- **Existing tests updated to the new names:**
  - `test_prior_art.py`, `test_sel029_superseded_release.py`, `test_sel039_own_graphs_first.py` and
    `test_pa002_release_resolve.py`: kind `graph`, arm `graphs`, `run_search("graphs")`.
  - `test_sel064_release_sealed.py`: `--graphs`.
  - `test_sel123_receipt_erratum.py`: "graph receipt malformed". The `was: - library receipt:` line is unchanged,
    because `raw` keeps the old words.
  - `test_sel130_...py`: `Graphs:`.
- **The 84 test files that mention the arm, prior_art, filing_look or mcp_server**, run with Neo4j through dotenv at
  `-n 6`: 1,483 passed, 1 skipped, 1 failed, in 762 s.
  - The failure was `test_dispatch_stuck_and_journal.py::test_a_project_with_no_dispatch_block_is_left_alone`. Its
    output said "uncommitted changes under seldon/", which contains "committed". That is the known dirty-tree
    artifact.
  - It passed on the committed tree: 1 passed in 19.57 s.
- **Not run:** the whole suite, as the standards direct.

## The addendum and its verify

- `docs/design/AD-036_ADDENDUM_29_the_library_arm_is_renamed_the_graph_arm_and_every_library_receipt_keeps_verifying.md`.
- Its External receipts are `graph receipt:` lines made by the new `--graphs` flag (seldon-biblio: OpenFastTrace's
  lifecycle page, RFC 9162, Nygard 2011, PROV-O, Fuchß et al. 2025). Its Internal receipts are factory's dictation
  line 14 and DN-021, and ADDENDUM 14 (a self-citation).
- `seldon prior-art verify` on the family gave **PASS**, ledger event `03ed8619`. That covers 366 receipts passing and
  9 self-citations, across the base and 29 addenda.
  - Every pre-existing `library receipt:` line passed, read as kind `graph`, and so did the new `graph receipt:` lines.
  - The run took about 14 minutes, most of it rebuilding old releases. Output:
    `docs/evidence/sel201/verify_ad036_family.txt`.
- **Decision records**, pending and numbered at merge, written by `docs/evidence/sel201/file_records.py` after the
  verify passed:
  - three accepts, R59, R60 and R61;
  - five amends, to R1, R2, R3, R19 and R21, each `--by seldon:AD-036-R59`.
- The commit gate passed with them staged (`2accc468`).

## Spend

Estimate 0.8M. Actual at Part A's `part_complete`: 243,913 tokens and 3,980 s of wall time. That is 0.30 of the
estimate, near the build class's median actual-over-estimate of 0.313. About 14 of the 66 minutes were the AD-036
family verify, and about 13 were the 84-file test run.

## For factory

Filing `f8637fd8` is answered once the dispatcher merges this branch. After the merge:

1. **`scripts/fac75_library_search.py` breaks** until renamed. Seldon's `--library` flag is refused with one line
   naming `--graphs`. Rename it in the follow-up DN-021 section 10 step R6 already plans.
   - Replace `seldon prior-art search "<q>" --library` with `seldon prior-art search "<q>" --graphs`.
   - Replace `--library --graph seldon/seldon-biblio` with `--graphs --graph seldon/seldon-biblio`. The `--graph`
     flag is unchanged.
   - Step 0 of that task: `grep -q "def graphs_block" ../seldon/seldon/core/prior_art.py`. That checks for the merged
     code by a function name, never a commit sha (the dispatcher rebases).
2. **Receipts.** New searches print `graph receipt:` lines; paste them as they come. Every committed
   `library receipt:` line in factory keeps verifying, for all time (AD-036-R60). Do not rewrite them.
3. **Config.** Factory takes `prior_art` by `ref` to seldon's `seldon.yaml` and needs no change. Seldon switches its
   own key from `library` to `graphs` in SEL-202, once both promoted releases read `graphs`.
4. **Squiddy's `library` graph rename** (factory's row 1) does not wait on this. It changes only the path value under
   the renamed key, plus which graph an unnamed receipt resolves to: the first graph listed (AD-036-R21).
5. **Registration output** says `Graphs:` where it said `Library:`. On 2026-12-09, grepping factory's `scripts/`
   for `Library:`, `library_look` and `--library` found nothing that parses the line. It found three files besides
   `fac75_library_search.py`:
   - `scripts/hive_answerer.py` calls `pa.settings` and `pa.Libraries` in-process. Those names are kept, so it keeps
     working. Its docstring (line 17) and its printed heading (line 352) say "library arm", and that text is
     factory's to rename in the same R6 task.
   - `scripts/hive_answerer.yaml` (line 45) has the same comment.
   - `scripts/library.yaml` (line 133) is the Library's own text and is correct as it stands.
