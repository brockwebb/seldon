# RESULT: SEL-178R, a coordinator thread starts with the record that bears on its handoff, and the search reaches results and after-action reports

**Done. Part A is complete on SEL-180's merged work, and its three checks pass on this branch's code. Part B built
AD-036-R48 to R50 as ADDENDUM 26 decided, test first. Every prediction in ADDENDUM 26 section 4 came out as stated.**

- **R48, the record tier.** `prior_art.internal.record_include` is optional. When it is set, the internal arm
  searches a second tier: every root, with that include and its own BM25 statistics. That tier is printed under its own
  heading after the design tier's receipts.
  - A receipt can name `| tier record |`, and `verify` re-runs that tier at the receipt's commit.
  - Without the key there is no record tier, and every search prints what it printed before.
- **R49, the start line.** `seldon go [--brief] <handoff>` now prints `## Recall for this handoff` before anything else.
  It shows at most `recall.top_n` one-line hits with ids, and makes no model call.
- **R50, the turn of need.** `seldon recall --query "<text>"` prints the same kind of block for a question. The record
  tier comes first, then RECALL-001's lexical candidates.
- **Measured through the built code** (`docs/evidence/sel178/after/after_built.json`), with `record_include` set in
  memory only:
  - 17 of 21 questions are answered in either tier's top 5, against 1 of 21 today.
  - 20 of 20 controls stay in the design tier's top 5, at ranks identical with and without the key.
  - The record tier's median query time after load is 1.99 s.
  - The start line prints 8 records for each of the 13 handoffs, in 2.2 to 6.2 s.
  - The start line printed neither of the morning's two misses, as predicted. R50 put both answering files at rank 1.
- **The key is not added on this branch**, as the task requires. The exact line to add is below, under "For factory".
- **One correction to SEL-180's RESULT.** It said seldon AD-023 still stands as accepted. In fact the register has
  held it `deprecated` since 2026-10-04 (record 00099, probe F28). So the operator question SEL-180 posed is already
  settled in the record (see "For the operator").

Recall used: none

(The eight hits were read for their bearing. SEL-176's RESULT is the reason a key the running release cannot read is
not added, but ADDENDUM 02 item 2 already said so. SEL-158's RESULT is the answering file of Q02, data rather than
approach. SEL-178's task file is this task's parent. MODEL-002 and the squiddy and AD-029/AD-031-R7 decisions share
words only.)

## Part A (ADDENDUM 01: done by SEL-180, confirmed here)

SEL-180 (`a8a6f9aa`) is merged on main. Its RESULT, `docs/evidence/sel178/` and ADDENDUM 26 were read first. Part A
was not redone. Its three checks were run as written:

- `test -f docs/evidence/sel178/prior_art_held.md`: present, exit 0.
- `test -f docs/evidence/sel178/claude_mem_evaluation.md`: present, exit 0.
- `python -m seldon prior-art verify docs/design/AD-036_prior_art_receipts_gate.md`: **PASS**, exit 0, on this
  branch's code (R48 changed the receipt grammar and the verifier, so ADDENDUM 02 item 7 asked for the run after the
  change).
  - Results: 357 pass, 12 pass (superseded), 7 self-citations, 0 failed. The output is
    `docs/evidence/sel178/after/ad036_verify_on_branch_code.txt`.
  - The verdict is ledger event `49f4655a02b04b4b90e497914da9953c`, committed in `77637454`.
  - The run was detached and polled to its EXIT line, at about 13 minutes.

## Part B

### Step 1: the failing tests first

`tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py` has 20 tests, on a scratch git
repository. The served arm, the only part of recall that loads an encoder, is replaced by a guard that fails the test
if it is asked to run.

- **Red first.** 19 of them were red against an unchanged `git archive` of `b3ff87ac`:
  `docs/evidence/sel178/partb_red_on_head_b3ff87ac.txt`.
- The 20th, `test_an_id_is_matched_as_a_whole_token`, was added after a substring defect was found in review of
  my own code (`SEL-15` matched inside `SEL-158`). The fix came first, so that test was never seen red.
- **R48:**
  - a RESULT, an after-action report and an evidence file are found by the record tier and not by the design tier;
  - the design tier's printed hits and receipts are line-for-line identical with and without the key;
  - the record tier prints under its own heading, after `Receipts:`;
  - a record-tier receipt names its tier and verifies `pass`;
  - the same hit with the tier removed is `id_not_returned`, which shows verify re-runs the named tier;
  - a record-tier receipt where the key is absent is `malformed`;
  - a receipt in the old form verifies as before;
  - a malformed `record_include` is refused by name.
- **R49:** the section is the first block of `seldon go` and holds 1 to `top_n` lines with ids. It reaches through the
  record tier an id RECALL-001 holds no candidate for, logs one line and commits it, and is absent without a `recall:`
  block. The JSON form carries it.
- **R50:**
  - It prints 1 to `top_n` lines with the answering RESULT first.
  - Without the key it answers from RECALL-001 and says there is no record tier.
  - It logs one line and commits it.
  - Without a `recall:` block it is refused by name.

### Step 2: the change

| File | What |
|---|---|
| `seldon/core/prior_art.py` | `Settings.record_include` and `record_roots`. `_record_include` validates the key. `Internal(s, tier)` caches by root, include and commit, and adds `excerpt()`. `receipts()` writes `\| tier record \|`. The grammar takes an optional `tier (design\|record)`, so `Receipt.tier` exists. `_verify_internal` re-runs the named tier, and its log line carries `tier`. |
| `seldon/commands/prior_art.py` | `run_search` adds `out["record"]` only when the tier exists. `record_search()` logs with `tier: record`. The CLI prints the record tier last, under its own heading. |
| `seldon/core/record_recall.py` (new) | `for_handoff` (R49), `for_query` (R50) and `render`. Lexical only, served arm off, one log line per run, committed as a search's is (AD-036-R11). |
| `seldon/commands/recall.py` (new) | `seldon recall --query`. |
| `seldon/commands/go.py` | `_get_handoff_recall_section`, put first in `assemble_go_context`. The JSON key is present only when the section is, so the key set pinned by `tests/test_go.py` is unchanged without a handoff. |
| `seldon/cli.py` | One line: `"recall": "seldon.commands.recall:recall_command"`. |

**Departures and choices, each stated:**

- **`seldon/cli.py` is not in `Touches`.**
  - The CLI form ADDENDUM 02 item 1 asks for cannot exist without its entry in `SUBCOMMANDS`.
  - `Touches` schedules lanes. It is not a merge-time refusal: `dispatch.py` reads it only for overlap. So the one
    line was added, and it is named here.
  - `seldon/mcp_server.py` was left alone, as item 5 says.
- **The record tier applies `record_include` to every root**, including the two that set their own include
  (wintermute, workbench-audit).
  - SEL-180's in-memory preview replaced only `default_include`, so those two roots kept their own include. R48 says "a corpus of its own"
    with `record_include`.
  - The measured rate is the preview's, 17 of 21.
- **R49 runs whenever a handoff is named**, with or without `--brief`. The decision is about the handoff a thread opens
  from; `--brief` only drops the system CLAUDE.md. A project without a `recall:` block prints exactly what it did.
- **R49's record-tier fill.** After RECALL-001, for each id the handoff names that no line covers, the tier takes
  the best hit in a file of that id: its name carries the id, or its evidence directory is the id (`docs/evidence/sel158/`).
  - On all 13 coordinator handoffs RECALL-001 already fills the 8 slots, so the fill never ran there.
  - It is tested on the scratch repository only.
- **Logging.** One line per run goes into the existing prior-art query log, `arm: recall`, `purpose: coordinator_start` or
  `recall_query`, with the ids printed and the seconds, and is committed as a search's line is.
  - In factory, a coordinator's `seldon go <handoff>` will commit one line to factory's
    `state/prior_art_queries.jsonl`, exactly as `seldon prior-art search` there already does.
- **No key added.** `seldon.yaml` on this branch has no `record_include`, so the merged code behaves as before until the
  key is added.

### Step 3: the experiment, predicted beside actual

- **Before.** SEL-180's three tools were run unchanged, on main's installed code (`docs/evidence/sel178/before/`). They
  reproduce SEL-180:
  - today 1 of 21;
  - the record tier 16 of 21;
  - either tier 17 of 21;
  - the merged widening keeps 13 of 20 controls;
  - the start-line preview prints 8 records for each of the 13 handoffs and neither miss.
- **After.** `docs/evidence/sel178/tools/after_built.py` is new; no old tool was edited. It runs the 21 questions and
  the 20 controls of `h1_control.json` through the built R48 search and the built `for_query`, and the 13 handoffs
  through the built `for_handoff`.
  - `record_include` was set in memory by wrapping `prior_art.resolve_block`, which reaches factory's referencing block
    too.
  - The output is `docs/evidence/sel178/after/after_built.json` and `.txt`.

| Prediction (ADDENDUM 26 §4) | Predicted | Actual | |
|---|---|---|---|
| H1: answered in either tier's top 5 | ≥ 14 of 21 (preview 17) | **17 of 21** (record alone 16, design alone 1) | as predicted |
| H1: controls stay in the design tier's top 5 | 20 of 20 | **20 of 20**, ranks identical with and without the key | as predicted |
| H1: record tier median s/query after load | ≤ 3 s | **1.99 s** (load 21.1 s) | as predicted |
| H2(a): start line prints 1 to `top_n` lines within 30 s, each handoff | 13 of 13 | **13 of 13**, 8 lines each, 2.2 to 6.2 s | as predicted |
| H2(b): start line prints a miss | no (predicted to fail) | **no** | as predicted |
| H2(b): R50 puts Q01's and Q02's answer in its top 5 | both | **Q01 rank 1, Q02 rank 1** | as predicted |

The rows are in `h1.rows`. Q11 and Q14 are unanswered in every variant, as SEL-180 found. Q15 and Q16 are answered only by the
design tier.

Measured alongside, with no prediction attached:

- **R50 on the bare question sentence** answers only 5 of 21; its query text answers 16 of 21.
  - Conjunctive matching needs the few words a reader types, not a sentence such as "How many of ... read?".
  - This is reported, not tuned (ADDENDUM 02 item 4).
  - The command's help says "in a few words".
- **R50's own time** is a median of 2.1 s per query on loaded corpora, and at most 11.8 s.
  - The real command reads RECALL-001's candidate pool each time.
  - Without the key, `seldon recall --query "session passes spend estimate stopped"` took 19.4 s and put SEL-158's
    RESULT first (`docs/evidence/sel178/after/seldon_recall_cli_without_key.txt`).
- **`docs/evaluations/**` was not added to the first value.** Q14's answering file is there, and SEL-180's W2
  variant covers all of `docs/`. W2 leaves Q14 unanswered (re-run `before/h1_rank.txt`), so the numbers do not support
  it.

### Step 4: monitoring

There is no stop, alert or check-in. These are readings, taken weekly from the logs and handoffs:

- **Starts that printed records.** Count rows with `"arm": "recall", "purpose": "coordinator_start"` in factory's
  `state/prior_art_queries.jsonl`. Each row lists the ids printed and the seconds taken.
- **Lookups at the turn of need.** Count `"purpose": "recall_query"` rows, beside the searches
  `tools/item3_searches_per_thread.py` already counts.
  - That tool counts `prior-art search` lines only, so the new rows are a second column for its reader.
- **The number that shows the fix worked.** Count class A items per coordinator handoff: questions put to the
  operator whose answer was on record, from each handoff's "WHAT FCT-N GOT WRONG" list, read by
  `tools/item3_went_wrong_lists.py`.
  - Baseline: 3 class A items (4 questions) in 13 handoffs over 2026-11-26 to 2026-12-07.
  - Class A and class B together were 2.2 per coordinator-day.
  - It should fall toward zero. It is a lower bound, since a handoff records only what was noticed.

## Checks

- Part A: the three checks above. All pass, all exit 0.
- Part B: `python -m pytest tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py -q -p no:cacheprovider`:
  20 passed.
- Related suites, each run with the worktree on PYTHONPATH, 170 passed:
  - `test_go`, `test_prune002_go_generated`, `test_sel079_lazy_cli`;
  - `test_prior_art`, `test_prior_art_caller`, `test_prior_art_ref`;
  - `test_sel052_prior_art_reach`, `test_recall001_registration`, `test_sel060_recall_selection`.
- Full suite (`pytest tests/ -n 6`, the gate command's form): **5605 passed, 8 skipped, exit 0**, 2,624 s (43.7 min), on `5acfed72` plus this RESULT's evidence files.

## For factory

1. **Turn the record tier on, after this merges and its release is promoted.**
   - Under `prior_art: internal:` in seldon's `seldon.yaml`, after `default_include`, add:

     ```yaml
         # AD-036-R48 (SEL-178R): the record tier, searched and printed beside the design tier, ranked on its own.
         # First value from AD-036 ADDENDUM 26; measured in docs/evidence/sel178/after/after_built.json.
         record_include: ['cc_tasks/**', 'docs/after_action/**', 'docs/evidence/**']
     ```

   - Factory, critical-thinking-ai and hazbrief-mcp take seldon's block by `ref`, so the one line turns it on for each
     of them.
   - A release without this code reads past the key: `prior_art.settings` refuses missing keys only, never extra ones.
     The SEL-176 failure, an unknown `dispatch:` key, cannot occur here.
   - The cost once on: an internal search first loads the record tier, about 20 s for about 8,500 files, and then
     about 2 s per query.
   - Recipe: file it as a one-Part seldon task whose check is
     `python -m pytest tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py -q -p no:cacheprovider`.
     It is additive and authorized by ADDENDUM 26, so the operator does not need to see it.
2. **The coordinator's start line.**
   - Open a coordinator thread with `seldon go --brief <handoff>`, run in factory's checkout. That form is what
     `seldon handoff` already emits.
   - The first block is now the records that bear on the handoff.
3. **DN-024 row 5's tool.** Before asking the operator, or stating a number, run
   `seldon recall --query "<a few words>"` in factory's checkout. Use a few words, not a sentence: the measured
   rates are 16 of 21 against 5 of 21.
4. **Not built here: the two MCP forms.**
   - These are `seldon_go` with a handoff printing the R49 block, and a `seldon_recall` tool for R50.
   - Both belong in `seldon/mcp_server.py`, which this task's `Touches` does not name (ADDENDUM 02 item 5).
   - They are a follow-up task for seldon. A Desktop coordinator reaches R49 and R50 only through them.

## For the operator

Nothing to answer. SEL-180 asked whether claude-mem is still adopted for Wintermute (seldon AD-023). The register already
answers it:

- `seldon decision show seldon:AD-023` reads `[deprecated]`, events `12 accept, 99 deprecate`.
- Record 00099 (2026-10-04, probe F28, SEL-002 Part C) reads: "Retire AD-023 (Wintermute mothballed 2026-09-10); keep it as history".
- So SEL-180's paste line would deprecate a record that is already deprecated; do not run it.
- SEL-180's recommendation (withdraw the adoption) is what the record holds.
- The deprecation was recorded by a Desktop thread, not stated by you (`operator_stated: false`). You can override it.
- The install on disk (`~/.claude/plugins/marketplaces/thedotmack`, `~/.claude-mem`) is untouched. Its removal is not
  proposed.

## Stop conditions

- The 20 controls did not leave the design tier's top 5; their ranks are identical with and without the key. No H1
  or H2 refutation occurred. Nothing was tuned to pass.
- Nothing was installed outside this worktree. No hook was registered in `~/.claude`.
- No session was stopped for spend.
- Outside this worktree: the "after" tool read factory's checkout. It wrote nothing there (`log=False`).

## Follow-ups

- The MCP forms of R49 and R50 (above), in `seldon/mcp_server.py`.
- `record_include` in seldon.yaml after promotion (above).
- `tools/item3_searches_per_thread.py` could count the `recall` rows itself. That was not edited here: SEL-180's
  tools stay unchanged so that they remain the "before".

Spend: 260,470 tokens at Part B's part_complete (estimate 0.7M; Part A 259,892), wall 5,829 s.
