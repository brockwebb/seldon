# SEL-189 evidence: where each other repository's test time goes

Read-only. No test, kit pass or script was run in any repository. Start with `summary.md`.

- `summary.md`: one table across the four repositories, with seldon's for comparison.
- `critical-thinking-ai.md`, `hazbrief-mcp.md`, `factory.md`, `squiddy.md`: steps 1 to 5 per repository.
  The book's file also covers ADDENDUM 01 items A to D.
- `guard.md`: step 8, the sensors and the instruction sites. Proposed, not built.
- `book_ownership.csv`: ADDENDUM 01 item A, every file under the book's `tests/` and `scripts/` (527 rows). The
  totals (item B) are in `data/book_ownership_totals.md`.
- `work/`: the readers' full readings and the two ownership tables before they were joined. Each reading cites
  `file:line`.
- `data/`: tool outputs, one JSON per repository and tool.
- `tools/`: this task's tools.
  - `gate_records.py` reads each repository's gate JUnit metas and `gate_run` events.
  - `squiddy_gate_logs.py` reads squiddy's kit-pass gate logs.
  - `junit_profile.py` ranks a whole-suite JUnit.
  - `growth_by_fixture.py` gives new test files per month and ISO week, split by `heavy_markers.json`.
  - `ownership_totals.py` joins and totals the ownership tables.
  - `run_*.py` are the drivers that produced `data/`.
  - `readers/` holds the reader sessions' scripts, copied from `/tmp/sel189/`.

## Reproduce

From the seldon checkout, with seldon importable:

```
python docs/evidence/sel189/tools/run_all.py gate_records.py
python docs/evidence/sel189/tools/run_junit.py
python docs/evidence/sel189/tools/run_growth.py
python docs/evidence/sel189/tools/squiddy_gate_logs.py ~/GitHub/squiddy > docs/evidence/sel189/data/squiddy_gate_logs.json
```

The drivers name the JUnit files they read and the worktree path they write to. Edit those lines to re-point them.
