# SEL-289 Part A step 1: what a left-out test file does to each reader of the table

Found with `grep -rnE "\.units\b|by_func|\.reads\b|\.lists\b|\.seconds\b|readers\(" seldon/`. "The rule" is the planner's:
a test file the table does not hold always runs.

| reader | what a left-out file does to it |
|---|---|
| `gate_plan.plan`, `not_in_table` | Selects it: it is a test file on disk, under a test root, not in `units`. **One gap, fixed:** the list was made from `test_globs`, while the recorder finds its files by `record.unit_glob`. A recorded file outside `test_globs` was selected only by its row, so left out it would never run. The plan now also selects every file named in `refused_rows`. No project has this today: seldon, squiddy and factory use the default globs. |
| `gate_plan.plan`, an untrusted table | Uses no row at all. Unchanged. |
| `gate_plan.plan`, `Table.readers`; `gate_reach.select_code` (`by_func`, `reads`, `lists`) | The file is missing from the sets, so it is not selected by reach. The rule selects it. |
| `gate_reach.select_code`, a function no row holds | It is taken as new only when the table's commit did not define it, so a function that only the left-out file reaches adds nothing. The rule covers its one reader. |
| `gate_reach.name_index` (`Table.files`) | A code file only the left-out file ran is not indexed. No other test file ran it, so none is missed. |
| `gate_reach.select_code`, the import smoke | The cheapest importer is chosen among the rest. If the left-out file was the only one, the rule runs it. |
| `gate_plan._deleted_tests` | Reads `test_roots` and the source on disk, not the rows. Unchanged. |
| `gate_budget.apply` | Puts it in the set that always runs (`new`). Its cost is counted as 0 s, because the seconds were in its row. |
| `gate_plan.reach_age`, `recorder_mismatch`, `load` | Read the commit, the recorder and `copies`, not the rows. |
| `carry_forward`, with the table as the next `previous` | **Would have taken the file as reaching nothing, fixed.** The previous table had no row for it, so the pairs ADDENDUM 43 keeps were lost after one refusal, and a faster run could then narrow the row. The refused table never replaced the old one, so this could not happen before. The pairs are now held in `held_reach` until the row is back. |
| `dispatch_gate.record_reach`, `current` | A main with nothing new is not recorded again, so the file stays left out until main changes. The event names it again. |

The first row was checked on a scaffold project, not only read:
`test_the_planner_always_runs_a_left_out_file_and_selects_the_rest_by_reach`.
