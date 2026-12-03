# SEL-113 Part B: every registered repository's parallel opt-in

Read 2026-12-03T14:38:23Z by `scripts/sel113_opt_ins.py` (zero tokens, read-only) over the registry `../factory/seldon.yaml#portfolio.repositories`: each repository's own `seldon.yaml` `dispatch.max_parallel`, and the R9 readings its opt-in is read from (`qc.parallel_records`: its register and seldon's), judged by `qc.parallel_readings` and `qc.parallel_findings` (AD-037-R9 as amended, ADDENDUM 10; SEL-083, SEL-086). A record that does not count allows one lane only; since SEL-113 a pass so held runs at one lane rather than refusing.

| repository | max_parallel | R9 record | counts | finding |
|---|---|---|---|---|
| seldon | 1 | none | - | none |
| squiddy | 1 | none | - | none |
| hazbrief-mcp | 1 | none | - | none |
| ai-readiness-kg | 1 | none | - | none |
| icsp_notebook | - | - | - | no `dispatch:` block: no dispatcher |
| arnold | 1 | none | - | none |
| aacps-ai-policy | 1 | none | - | none |
| critical-thinking-ai | 1 | none | - | none |
| factory | 2 | factory:F-061 (2026-12-01) | yes | none |

Repositories with a finding: none.
