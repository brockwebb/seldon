# DIAG-006 evidence: the failure class `kind:merge_blocked:regate_red`

Read-only, zero tokens for every figure. Read at 2026-12-10T02:37Z to 02:58Z from nine event stores
(seldon, squiddy, hazbrief-mcp, ai-readiness-kg, icsp_notebook, arnold, aacps-ai-policy, critical-thinking-ai,
factory), factory's `state/failure_classes.json` (generated 2026-12-10T02:29:26Z) and the gate logs still on disk.
The RESULT is `cc_tasks/2026-12-08_DIAG-006_..._RESULT.md`. Start with `mechanism.txt`.

| file | what it is | made by |
|---|---|---|
| `register.txt` | the class as factory's register holds it: 52 instances in 47 tasks, 6 fixes, the seeded cause | `tools/register.py` |
| `rows.txt` | every `regate_red` block: its gate, every plan reason, failed files, the gate log's failing lines, `red_class`, and what was recorded next | `tools/blocks.py` then `tools/rows.py` |
| `mechanism.txt` | the 52 blocks with the mechanism this diagnosis read for each and its basis; counts by mechanism, who acted next and after how long | `tools/mechanism.py` |
| `gates.txt` | every `gate_run` since 2026-11-21 by repository, call site and tier, red of all; what made each whole-suite gate whole; files red in two or more tasks' gates | `tools/gates.py` |
| `gates_since_the_table_was_re_recorded.txt` | the same from 2026-12-09T22:10:56Z | `tools/gates.py` |
| `table_reason.txt` | ADDENDUM 01 items 1 and 3: members whose gate was whole for a reach-table reason; table-reason gates and release records after SEL-208 | `tools/table_reason.py` |
| `load.txt` | whole-suite gates red against green by the load the record keeps | `tools/load.py` |
| `trigger.txt` | the three fixes the tick's trigger named: their lines, and which are registered tasks | `tools/trigger.py` |
| `count_rows_regate_red.txt` | factory's `silent_intervals.py count --days 14`, re-run with its outputs in `/tmp`: 2,029 rows, 81 naming `regate_red` | `tools/count.py` |
| `lookup_before_filing.txt` | `failure_classes.py lookup kind:merge_blocked:regate_red --repo seldon` before anything was filed | `docs/evidence/diag005/tools/lookup.py` |
| `drafts/`, `filed_*.txt` | the two tasks as drafted, and `seldon cc file`'s output for each filing | `docs/evidence/diag005/tools/file_fix.py` |

`tools/blocks.py` writes a 300 KB JSON that is not kept here; run it again to rebuild it:

```
PYTHONPATH=$(pwd -P) /opt/anaconda3/bin/python docs/evidence/diag006/tools/blocks.py /tmp/blocks.json
/opt/anaconda3/bin/python docs/evidence/diag006/tools/mechanism.py /tmp/blocks.json
```

## How a block's mechanism was read

`mechanism.py` holds a table written by hand, one row per block, with its basis. A basis that starts `record:`
names a task, RESULT, diagnosis or the block's own gate fields that states the cause. A basis that starts `name:`
was read from the failing test's name and the gate's record only. 35 of 52 are from a record; 17 are from a name.
The gate log of a task that was redriven was overwritten by its later gates, so for most older blocks the
assertion itself is no longer on disk; the `gate_run` record's `failed_files` is what remains.

## What was not read

- No test was run. DIAG-008 and SEL-154 ran the red tests alone; their results are quoted, not repeated.
- The cause of seven blocks classed "a red every branch met" from the test's name alone (hazbrief-mcp's
  `test_package_manifest` three times, critical-thinking-ai's `test_review003f1_ctai009` twice, factory's
  `test_fac72` twice) was not traced to the commit that made main red.
- factory-kg's held `systematic-debugging` was read from `factory/corpus/inbox/`, not through the graph: this
  task's `Network: none` holds the MCP tools.
- The `superseded` unnumbered copy of SEL-214 (`filed_unnumbered_copy.txt`): see `tools/supersede_unnumbered.py`.
