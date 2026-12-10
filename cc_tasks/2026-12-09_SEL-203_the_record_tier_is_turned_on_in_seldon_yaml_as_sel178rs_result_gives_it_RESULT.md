# RESULT: SEL-203, the record tier is on: `prior_art.internal.record_include` is in seldon.yaml

**Done.** `seldon.yaml` now carries `record_include: ['cc_tasks/**', 'docs/after_action/**', 'docs/evidence/**']`
under `prior_art: internal:`, after `default_include`, with the two comment lines SEL-178R's RESULT gives. No other
key of the `prior_art` block changed. Factory, critical-thinking-ai and hazbrief-mcp take this block by `ref`, so the
record tier is on for them too once this merges.

**Date:** 2026-12-09 (session clock 2026-12-10 UTC). **Task:**
`cc_tasks/2026-12-09_SEL-203_the_record_tier_is_turned_on_in_seldon_yaml_as_sel178rs_result_gives_it.md`. No addendum
of this stem existed.

**Recall used:** none. The hits (SEL-178R's RESULT, SEL-185, AD-036-R48, SEL-152, SEL-180, SEL-200, AD-037-R32,
squiddy R-275) are either what the task file already cites and quotes or unrelated to this step. None of them changed
how this was done.

**Spend:** 63,039 tokens at `part_complete` Part A (est. 0.15M), wall 146.3 s.

## Part A

1. **Premise, re-checked by hand** (`docs/evidence/record_tier_on/premise.txt`). `grep -q "record_include"
   ~/.seldon/releases/current/seldon/core/prior_art.py` exits 0. The file also records the release `current` resolves
   to and the grep's matching lines.
2. **Test first, seen red.** `tests/test_record_tier_is_on_in_seldon_yaml.py` loads this repository's `seldon.yaml`
   through `pa.settings`. It asserts that `record_include` is the tuple
   `('cc_tasks/**', 'docs/after_action/**', 'docs/evidence/**')`, that `record_roots` is not empty, and that there is
   one record root per design-tier root, with the same names, each using the record globs (R48). Before the edit both
   tests failed with `record_include=None, record_roots=()`. After the edit both pass.
3. **The key.** Added exactly as SEL-178R's RESULT gives it.
4. **Live recall** (`docs/evidence/record_tier_on/recall.txt`). `seldon recall --query "record tier"` ran from this
   worktree using the promoted release on PATH (`/opt/anaconda3/bin/seldon`). It exited 0 and printed 8 `record`-tier
   hits from seldon, icsp_notebook, hazbrief-mcp, wintermute and ai-readiness-kg. The top hit is SEL-178R's RESULT. So
   the tier loads across every root and answers.
5. **First-load seconds.** The command reported **17.091 s** for itself (`no model call`), and the wall time around it
   was **19.4 s**. SEL-178R estimated about 20 s, so the measurement matches the estimate.

## Checks

- `python -m pytest tests/test_record_tier_is_on_in_seldon_yaml.py tests/test_sel178_a_coordinator_start_prints_the_record_for_its_handoff.py -q -p no:cacheprovider`:
  22 passed.

## Not done, and why

- `seldon/mcp_server.py` was not touched. SEL-185's plan P1 is its own task.
- SEL-185's plan items were not filed. The coordinator files them.
- No `for_operator` item was written.
