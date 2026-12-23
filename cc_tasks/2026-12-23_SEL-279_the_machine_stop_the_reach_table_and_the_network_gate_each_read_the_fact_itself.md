# SEL-279: the machine stop, the reach table and the network gate each read the fact itself

**Status:** proposed
**Author:** REVIEW-017 (a dispatched session that did not write the reviewed code), 2026-12-23, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85
**Found in:** seldon:docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/review.md#F-06
**Failure class:** none (the lookups of seldon/core/usage_limit.py, seldon/core/controls.py, seldon/core/gate_reach.py and tests/test_sel115_network_gate.py returned only a candidate group; no class holds machine_stop_unread) | seen before: first | cause: each decision reads a stand-in for its fact: the whole registry for one path, the direct parent for the tree above it, a tool's name for what the call does (record: docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/findings.yaml F-06 to F-08) | change: removes the cause | sfv: unclassed
**Governing:** AD-038-R57 as amended by REVIEW-016 (the machine's stop file); AD-037-R32 (an unreadable configuration does not stop the promotion that repairs it); AD-034-R38 and the reach-table rulings `seldon/core/gate_reach.py` cites; AD-038-R44 and R45 as amended by ADDENDUM 24 (the Network header at the tool gate and its planted controls).
**Prior art:** fail-safe defaults and complete mediation (Saltzer and Schroeder 1975): decide on the access itself, not on its name; a tolerant reader that takes only the field it needs (Fowler 2011, "Tolerant Reader"). It departs from neither.
**Spend:** est. 600k tokens. Basis: three findings, each one small change with a red test first, at the 150k each SEL-273 used as its basis, plus one addendum and its register records.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/models.py, seldon/core/usage_limit.py, seldon/core/gate_reach.py, seldon/core/controls.py, tests/test_sel279_each_decision_reads_the_fact_itself.py, docs/design/AD-038_ADDENDUM_31_the_network_gate_reads_what_a_local_tool_call_reaches.md, docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/
**Parts:** A 1.0.

Read first: `docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/findings.yaml` (F-06, F-07 and F-08) and
`reviewer.md` beside it, whose line numbers are at seldon `5b2e97f8`; read each live line again before changing it.
Follow the fixing-a-fault skill.

## Part A: three decisions, each on the fact itself

Write each red test in `tests/test_sel279_each_decision_reads_the_fact_itself.py`, run it red, then fix.

1. F-06: the stop path needs one key, `refresh.holds_dir`, and `usage_limit.record_path` validates the whole registry to
   read it. A release reads the registry from the live checkout, so a value only newer code accepts makes the running
   release refuse every pass, seldon's own included, before the step that would promote that newer code. Read that key
   alone, checked as a non-empty string, for the stop path. When that key cannot be read the refusal stays as
   AD-038-R57 has it, for the release step too: whether he stopped the machine is then unknown.
   Tests: a registry with a value this code refuses elsewhere still gives the stop path, and in seldon's own checkout
   the pass gets as far as its release step; a stop file placed there is obeyed; a registry with no `holds_dir` still
   refuses. `tests/test_review016_the_operators_word_and_a_lost_holders_session.py` breaks the registry with a bad
   `cache_boundary_utc`: change that plant to one that loses `holds_dir`, and say so in the RESULT.
2. F-07: `gate_reach.select_code` asks `table.lists` for an added or deleted file's direct parent only. A file in a
   directory that did not exist when the table was recorded selects none of the tests that walk the tree above it. Ask
   the nearest directory above it that existed at the table's commit (or every ancestor, as `Table.readers` does; choose
   by counting what each selects on the last 20 merges that added a file, and record the count). Never ask the root:
   SEL-266 plans full for that.
   Tests: a file added in a new nested directory selects a test that lists the directory above; one added in a directory
   the table holds selects what it does today.
3. F-08: `controls.LOCAL_TOOLS` admits a tool by name. Under `Network: none`, `Monitor` with `ws: {url}` opens a
   WebSocket to any host and `Agent` with `isolation: "remote"` starts an agent in the cloud, with no refusal and no
   record, and `egress_outside` reads no Monitor command although the comment at `LOCAL_TOOLS` says it does. Hold
   `ws.url`'s host to the allowlist as WebFetch's is; refuse `Agent` and `Task` under any header when `isolation` is
   given and is not `worktree`; read whether `Workflow` can pass the same option, and treat it the same if it can; read
   Monitor's `command` in `egress_outside`. Add each form to `_NETWORK_PLANTS`, with a plain Monitor command and a
   worktree Agent as plants that must be admitted.
   Write the amendment of AD-038-R44 and R45 as the addendum named in Touches (the next free number if 31 is taken) and
   record it in the register.
4. Run the tests the changes touch.
5. Set each finding's row in `docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/findings.yaml` to `disposition: fixed` with its `test:` (or `rejected` or
   `wont_fix` with `evidence:`), keep its `task:`, and re-run `/opt/anaconda3/bin/python
   /Users/brock/GitHub/factory/scripts/review_findings.py issues --record docs/reviews/2026-12-23_REVIEW-017_review_1313_changed_lines_of_seldon_code_merged_since_7a7edf85/findings.yaml`.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_sel279_each_decision_reads_the_fact_itself.py -q -p no:cacheprovider` passes.

**This task may not:** let a pass run when `holds_dir` cannot be read, admit a tool the gate refuses today, or edit a
file in another repository.
