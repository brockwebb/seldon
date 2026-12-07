# SEL-183 evidence: the dispatcher's architecture, measured

Task: `cc_tasks/2026-12-07_SEL-183_the_dispatcher_gets_a_modular_architecture_rules_ports_and_a_thin_pass_decided_on_record_with_the_first_seam_measured.md`.
Decision: `docs/design/AD-041_the_dispatcher_is_layered_into_rules_ports_and_a_thin_pass_and_a_rule_is_tested_where_it_lives.md`.

| file | what it is | Part |
|---|---|---|
| `sources_read.md` | the held sources (`~/kg-archive/inbox/dispatcher_architecture_2026-12-07/`), what each prescribes and measured, and its verdict on each layer | A |
| `prior_art_searches.txt` | the six `seldon prior-art search` runs on both arms, verbatim, with receipts | A |
| `profile.md` | where `tests/test_dispatch_launch.py`'s seconds go: three plain runs, one instrumented run, five cProfiles | B1 |
| `classification_launch.md` | that file's 35 tests: rule already pure, rule inside a command, or wiring | B2 |
| `classification_next4.md` | the same for the next four costliest scaffold files (by a subagent, from reading) | B2 |
| `prediction.md` | the first seam's hypotheses, written after the trial (stated there) | B3 |
| `trial/` | three tests rewritten to call their rules, and their runs green and against hand-made breaks | B4 |
| `data/instrumented_next4.md` | the instrumented run of the next four files: the probe, the hooks and git in each | B (extension) |
| `data/` | JUnit rankings, per-test seconds, attribution per test, cProfile summaries, reach shares, growth by month | B |
| `tools/` | every script that produced a number here; `tools/prof/` holds the three instruments (none is in seldon) | |

Reproduce: the tools take the worktree path as their first argument; the JUnit files they read are in the primary
checkout's `logs/dispatch/` (SEL-175's and SEL-172's whole-suite gates). `tools/launch.py` runs a command detached
with a final `EXIT=` line.
