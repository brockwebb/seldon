# SEL-169 ADDENDUM 01 item 3: pytest-testmon, tried first

## Installed

`pytest_testmon-2.3.1-py3-none-any.whl`, fetched by `pip download` from pypi.org (the one network use, which ADDENDUM 01
item 3 asks for). It was installed into `/tmp/sel169/tm`, a venv made with `--system-site-packages`, never into the
shared environment. SEL-041 used the same version on 2026-11-21.

## What its code shows (read in `testmon/testmon_core.py` and `pytest_testmon.py` as installed)

- `TestmonCollector.setup_coverage(self, subprocess=False)` calls `self.setup_subprocess(...)` only `if subprocess:`.
  That method writes an rc file with `parallel=True`, and sets `COVERAGE_PROCESS_START` and `COVERAGE_CORE`.
- The only call is `self.setup_coverage()`, in `start_testmon`, which passes no argument. `grep -n setup_coverage`
  shows the definition and that one call, nothing else. So the subprocess path is never taken.
- Nothing reads the child data files back: the package has no `combine` and no read of `.tmontmp/`. A child's coverage
  would carry no test context either.
- `--testmon-singleprocess` ("Don't track subprocesses") sets an option that this path never reads.
- The package metadata (`pytest_testmon-2.3.1.dist-info/METADATA`) never mentions subprocesses.

So testmon 2.3.1 records only the pytest process. ADDENDUM 01's lead said testmon "supports subprocesses through the
coverage hook". That lead does not hold for this version.

## The map, built once on this branch's suite

In `/tmp/sel169/tmroot/seldon` (a shared clone of this branch at `5c86077`):

```
/tmp/sel169/tm/bin/python -m dotenv -f .env run -- /tmp/sel169/tm/bin/python -m pytest tests/ -q -p no:cacheprovider --testmon -n 3
6 failed, 5495 passed, 2 skipped in 5036.74s (1:23:56)
```

`.testmondata` is 4.5 MB. The six failures are in `test_sel063_part_b` (three tests), `test_sel114_promotion`,
`test_go` and `test_qc_chart`. These four files fail with nothing seeded in every clone this task made, because they
read where the checkout sits. The run went at `-n 3`, beside the recorder's run at 5 workers.

## Its selection for each seed

`tools/seeds.py tmselect` edited each seed into the clone, one at a time, and asked
`pytest tests/ --testmon-nocollect --testmon --collect-only -p no:randomly`. It then restored the file.
`/tmp/sel169/tm_select.json` holds the test files each seed selected. testmon always re-selects tests that failed in
its last run, so the four files above are in every selection. Judged against the whole suite (`seeds.md`):

- it caught 13 of the 22 seeds that broke a test, and missed 304 failing test files in all. The table at row format 2
  missed none.
- Its misses are tests that reach the seed through a child process:
  - S13, S14 and S15, the `git` hooks, which run inside `git commit`: 24 of 24, 117 of 118 and 117 of 118 failing files
    missed;
  - S18, `mcp_call_command`, which runs inside `python -P -m seldon mcp-call`: 18 of 19 missed;
  - S01, `adopt._kit_dir`: 19 of 20 missed;
  - S25, the copied gate plugin: 6 of 6 missed;
  - S20, a script run as a child: 1 of 1 missed.
- It also missed one file under S04 and one under S21, the same file both times:
  `test_sel091_neo4j_tests_start_on_an_empty_graph.py`. Why it missed that file was not examined.
