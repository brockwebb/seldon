# SEL-188R evidence: every scaffold test classed, and AD-041's migration sized

Task: `cc_tasks/2026-12-08_SEL-188R_every_scaffold_test_is_classed_as_rule_or_wiring_and_the_whole_migration_is_sized_writing_only_its_own_evidence.md`.
It replaces SEL-188 (`17171dc4`) and its ADDENDUM 01, whose method it follows.

| file | what it is | Part |
|---|---|---|
| `first_pass_check.md` | the 20 % sample check of the coordinator's first pass, why every chunk was re-classed, the citation check, the four doubt rules, what was missed | A 1-5 |
| `classification_all.md` | one row a test: 1,579 tests in 103 scaffold files, with class, other claims, rule function and line, cite check, stage, seconds, basis | A 6 |
| `by_stage.md` | per stage: tests and seconds by class, what moves and stays, the rule functions, the files | A 6 |
| `plan_extension.md` | the 17 rule seams in the plan's item form, ordered by measured seconds, with the port seams that remain | B 2 |
| `end_state.md` | the predicted end state (suite and gate) and what would make it worse; the coordinator's figures corrected | B 1, 3 |
| `side_findings.md` | defects seen on the way that are not the migration's (nothing filed) | B 4 |
| `data/` | every input and intermediate: the collected tests, the sample, the readers' TSVs, the merges, sizing | |
| `tools/` | every script; `tools/rebuild.sh <worktree> <primary> <chunk dir>` rebuilds all derived files in order | |

**The readers.** The classing was done by subagents of this session, read-only, in three waves:
- six blind sample checks (`data/blind_chunk_*.tsv`, Sonnet);
- eight blind full re-classes (`data/full_group_*.tsv`, Sonnet);
- six adjudications of every disagreement (`data/adj_group_*.tsv`, Opus).

Their instructions are in `data/*_instructions.md`, verbatim. No test was run. Seconds come from SEL-186's whole-suite
merge-gate JUnit, in the primary's `logs/dispatch/`.

**Inputs outside this directory:**
- the first pass, `~/kg-archive/inbox/sel188_preclass_2026-12-07/`;
- `docs/evidence/sel183/`: definitions, SEL-183's classification of its five files, the trial's rule-test time;
- `docs/evidence/sel163/data/seeds_judged.json`, the SEL-169 seeds;
- the reach table, copied here as `data/reach_table_copy_38a53fb0.json.gz`.
