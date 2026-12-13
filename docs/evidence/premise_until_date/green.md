# SEL-247: tests after the change

Files named by `grep -l -E "premise_until|premise_wait_expired" tests/test_sel070*.py tests/test_sel137*.py`: tests/test_sel070_part_a.py
(no SEL-137 test file names either function).

```
.................................................................        [100%]
65 passed in 47.75s
EXIT=0
```

After-state readings:

| input | premise_until |
|---|---|
| FAC-349 line 2: statement `seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08 (2026-12-16 or later)`, command `sh -c "test $(date +%Y%m%d) -ge 20261216"` | `2026-12-16` |
| FAC-349 line 3: statement `factory's seldon sessions grant for this allowance week is not spent (FAC-30, F-045)`, command `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project factory --unit seldon_sessions --stop-only` | `None` |
| SEL-065 `{'statement': 'a week has passed (2026-12-05 or later)'}` | `2026-12-05` |
| SEL-065 `{'statement': 'later', 'command': 'test $(date +%Y%m%d) -ge 20261205'}` | `2026-12-05` |
| SEL-065 `{'statement': 'the export exists', 'command': 'test -f out.json'}` | `None` |
| SEL-065 `{'statement': 'on 2026-13-45'}` | `None` |

SEL-137's test file reads `until` but names neither function, so `grep -l` does not list it; it was run as well, since its fixture's command names no date and its statement does:

```
$ /opt/anaconda3/bin/python -m dotenv -f .env run -- /opt/anaconda3/bin/python -m pytest -q -p no:cacheprovider tests/test_premise_wait_releases_parallel_slot.py
6 passed in 38.52s
```
