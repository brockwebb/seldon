# SEL-247: premise_until before the change

Recorded 2026-12-13 at the worktree's base (8b71f2dc) by `/tmp/sel247_before.py` (run with `PYTHONPATH=.`). FAC-349's dated premise reads `2026-12-08`, the reference date in its prose; its check waits for `20261216`.

FAC-349 lines 14-16 (/Users/brock/GitHub/factory/cc_tasks/2026-12-09_FAC-349_seven_days_after_seldon_opened_its_second_lane_factory_reads_seldon_s.md):

    **Premises:**
    - premise: seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08 (2026-12-16 or later) | check: sh -c "test $(date +%Y%m%d) -ge 20261216" | at: launch
    - premise: factory's seldon sessions grant for this allowance week is not spent (FAC-30, F-045) | check: /opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project factory --unit seldon_sessions --stop-only | at: launch

| input | premise_until |
|---|---|
| FAC-349 line 2: statement `seven full days have passed at two lanes since SEL-181 opted seldon in on 2026-12-08 (2026-12-16 or later)`, command `sh -c "test $(date +%Y%m%d) -ge 20261216"` | `2026-12-08` |
| FAC-349 line 3: statement `factory's seldon sessions grant for this allowance week is not spent (FAC-30, F-045)`, command `/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/cost_manager.py status --project factory --unit seldon_sessions --stop-only` | `None` |
| SEL-065 `{'statement': 'a week has passed (2026-12-05 or later)'}` | `2026-12-05` |
| SEL-065 `{'statement': 'later', 'command': 'test $(date +%Y%m%d) -ge 20261205'}` | `2026-12-05` |
| SEL-065 `{'statement': 'the export exists', 'command': 'test -f out.json'}` | `None` |
| SEL-065 `{'statement': 'on 2026-13-45'}` | `None` |

seldon.core.stations from /Users/brock/GitHub/seldon/.claude/worktrees/lucky-bouncing-newt/seldon/core/stations.py; python 3.12.4
