# SEL-280: factory's seven Hive test files, recorded on the fixed code

Recorded 2026-12-23 in a scratch clone of factory at eafd1669 by this branch's recorder (version df64e9c52664), with
`tools/record_units.sh` and printed by `tools/rows.py`. The columns `error`, `hook_errors`, `no_coverage` and
`unmeasured` are every refusal `table_from_checkpoint` makes. That function was also run for real on these rows, with
nothing carried from an older table, and wrote a table of 7 units.

| unit | exit | tests | error | hook_errors | no_coverage | unmeasured | helpers that ran no project code | (file, function) pairs | s |
|---|---:|---|---|---:|---|---|---|---:|---:|
| `tests/test_fac127.py` | 0 | 7 passed in 55.19s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 713 | 58.6 |
| `tests/test_fac45_hive.py` | 0 | 25 passed in 3.10s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 65 | 6.9 |
| `tests/test_fac60.py` | 0 | 15 passed in 6.83s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 88 | 10.6 |
| `tests/test_fac69_pages_hive.py` | 0 | 26 passed in 11.20s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 407 | 14.7 |
| `tests/test_hive.py` | 0 | 24 passed in 3.09s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 87 | 6.7 |
| `tests/test_hive_fac41.py` | 0 | 23 passed in 2.50s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 86 | 5.4 |
| `tests/test_the_hive_section_says_what_the_hive_has_carried.py` | 0 | 8 passed in 1.50s | None | 0 | [] | None | ['/Users/brock/.factory/hive/venv/bin/python'] | 55 | 4.2 |

7 rows, 0 refused, 0 with failing tests

`test_hive.py` and `test_fac60.py` hold the same number of (file, function) pairs as before the fix (87 and 88,
`before.txt`): the change decides whether a row is believed, not what is in it.

The recorder's own output:

```
2026-12-23T07:07:39 reach record: start: 7 units, 0 already done, 7 to run; commit eafd166911 recorder df64e9c52664 workers 5
2026-12-23T07:08:38 reach record: pilot: 7 units in 59 s wall (8.4 s/unit at 5 workers); projected for 0 more: 0 min; tokens 0
2026-12-23T07:08:38 reach record: end: 7 run this time in 59 s, failures 0, ceiling no
reach record: 7 units, 762 (file, function) rows, commit eafd166911; 0 pair(s) carried; written /tmp/s280/seven.json.gz
EXIT 0
```
