# SEL-225 item 1: what was read, before any change

Read on 2026-12-10 in worktree `bubbly-booping-bumblebee`, at main's `c1be35c1`.

## SEL-216's RESULT and `docs/evidence/sel216/`

- SEL-216 stopped at its stop condition and changed nothing. Refusing a departure from the class's computed estimate
  would refuse machine-written tasks under every rule it tried (`stop_condition.out.txt`: 1,582 rows with a ratio,
  61 returns, 468 tick-template tasks, 1,053 authored).
- The cause it named is the class (Flyvbjerg 2006 step 1). A return was classed under its repository's prefix,
  beside build tasks: HB's median actual was 303k against a return's 100k constant. Its recommended order is:
  1. give returns their own class;
  2. have machine writers write the class's stored median;
  3. only then test authored departures.
- The figure is the median (Flyvbjerg 2006 p. 13, 50th percentile for a portfolio whose overruns and underruns
  offset). It comes from seldon's own record (`qc.spend_rows` + `stations.task_class`), stored by
  `seldon qc spend-points --write`, because a live read takes about 15 s.
- Its detector for a return was the Spend text "applying a change another repository landed". SEL-225 keeps that
  phrase in a return's Basis, so the script still finds returns (`returns.SPEND_WHAT`).

## SEL-170's RESULT and `seldon qc spend-points`

- `qc.spend_rows` gives one row per `dispatch_finished` in every registered repository. A finish carrying SEL-158's
  `spend` (every finish since 2026-12-06) is `recorded`, with the class it was recorded under. An older one is
  `reconstructed`: `stations.finish_spend` is run now over the task file, so it gets **the current**
  `task_class`.
- `qc.spend_points` computes `spend_stats` on ratios, overall and per class with `n >= min_class_n` (30).
  `points_block` stores `n, mean_log, sd_log, sd1..sd3`, and `--write` rewrites only that block. The same records
  give the same values, and the `computed` date moves only when they change.
- Before this task, the block stored **no actual-token figure**, only ratios. There was nothing a writer could read
  as Spend.

## `stations.task_class`

- Before this task: the `**Kind:**` header (lower-cased first word), else the file-name token's prefix, else
  `unnumbered`. A return carries no `**Kind:**` header (`returns.render` writes `**Returns:**`, `**After:**` and the
  merged headers), so it fell to its prefix. `_header_value` reads the header block only (AD-038-R14), so a
  `**Returns:**` line in a body is not a header.

## `returns.DEFAULT_HEADERS`

- `Spend: "est. 0.1M tokens. Basis: applying a change another repository landed; no model calls of its own."`.
  `write_return` merges `DEFAULT_HEADERS`, then the producer's `returns.headers`, then the RESULT section's headers.
  No `seldon.yaml` in the portfolio sets `returns.headers.Spend` (grep of seldon, factory, squiddy, hazbrief-mcp,
  critical-thinking-ai, aacps-ai-policy).

## `spend_investigation.SPEND_TOKENS`

- 450,000, marked "NO MEASURED BASIS of a spend investigation's own". `render` formats it into the Spend line. The
  file is numbered `DIAG-NNN` (`TOKEN_PREFIX`), so its class is `DIAG`. Its only caller is
  `dispatch_worktree._file_spend_investigation`, which has the project's config. That file is outside the task's
  Touches; it got a one-argument edit to pass `qc.spend_points` through.

## `reference_class.py`

- SEL-066: it prints factory's opaque command's output at registration. It records nothing and refuses nothing. It
  has no seldon-side figure.

## Registration (`cc._register_task_file`)

- `create_artifact`'s properties are the `artifact_created` payload. Artifact properties are not checked against the
  domain schema (only relationship properties are, `domain/loader.validate_relationship_properties`). The new
  properties are documented in `seldon/domain/research.yaml` like `verdict_work_for`. They are added to
  `_REGISTRATION_OWNED_PROPERTIES`, so a caller's `properties=` cannot overwrite them.

## Decisions taken on this reading (logged; overridable)

1. **`return` is decided by the `**Returns:**` header, checked before `**Kind:**`.** The task says "a task carrying
   a `**Returns:**` header", and a return carries no `**Kind:**`.
2. **Recorded finishes keep their recorded class; reconstructed rows take the current rule.** This is
   `qc.spend_rows`' existing semantics (SEL-170), and the task says the finish record's class changes "from the
   date this merges". The result (`return_rows.out.txt`):
   - 100 pre-2026-12-06 returns (all reconstructed) are now classed `return`;
   - 16 returns finished since 2026-12-06 stay under FAC/SEL/CTAI, as recorded;
   - the `return` median is 82,158 with or without those 16 (their own median is 81,852).
3. **The median is stored per class only.** The overall block keeps SEL-170's keys
   (`tests/test_sel170_...::test_the_recompute_command...` pins them), and a class under `min_class_n` stores
   nothing, so its writer keeps its constant.
4. **A writer reads the block from the config it already has.** For a return that is the producer's `seldon.yaml`
   (`write_return`'s `config`). For an investigation it is the dispatching project's. Only seldon stores
   `qc.spend_points` today, so a return written by another producer keeps the 0.1M constant, and its Basis says
   "No qc.spend_points is stored in this project's seldon.yaml".
5. **Machine Spend is written as an exact token count** (`est. 82,158 tokens.`): the same records give the same
   figure, and `dispatch.spend_tokens` reads it exactly.
6. **A malformed or pre-SEL-225 block never raises in a writer.** The constant stands and the Basis names the
   error. Registration records it as `spend_class_error`. Nothing is guessed and nothing is swallowed.
