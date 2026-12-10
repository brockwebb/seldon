# RESULT: SEL-226. seldon's merge gate runs a red's failed files alone on the tip and the base: `dispatch.gate.red_alone` is on at 300 s

**Date:** 2026-12-10. **Task:**
`cc_tasks/2026-12-10_SEL-226_seldons_merge_gate_runs_a_reds_failed_files_alone_red_alone_is_switched_on_at_300_s.md`.
No addenda.
**Recall used:** seldon:2026-12-10_SEL-214_a_red_merge_gate_runs_its_failed_test_files_alone_on_the_merged_tip_an_RESULT,
seldon:2026-12-06_SEL-174R_the_merge_gate_runs_a_budgeted_share_of_the_selected_tests_and_the_scheduled_run_on_main_runs_the_rest_as_the_field_does_RESULT.
- SEL-214's RESULT gave the block word for word, the replay numbers the prediction uses, and the field to read
  (`merge.red_class.class` beside `merge.red_alone`).
- SEL-174R (with its ADDENDUM 02) set the order: confirm the promoted release first, then add the key.

## What was done

1. **Release check (step 1).**
   - `seldon release status` read `current: 6e87970b8f4bb00fa1c58d81dbc4ebfb4ef768a5`, and seldon follows current.
   - `git merge-base --is-ancestor e95cb88b 6e87970b8f4bb00fa1c58d81dbc4ebfb4ef768a5` exited 0.
   - Stop condition 1 does not apply.
2. **Prediction (step 2).** `docs/evidence/red_alone_switch_on/prediction.md` was committed alone, as `b5e626f5`,
   before the yaml change.
3. **`seldon.yaml` (step 3).** The block from SEL-214's RESULT was added under `dispatch.gate:`, after
   `warn_seconds:`:
   - `red_alone: {timeout_s: 300}`. There is no `test_command`, so it defaults to the gate's `test_command`.
   - The block keeps SEL-214's comment. Two sentences were added to it, naming this task and the prediction.
   - Nothing else in the file changed.
4. **Pin (step 4).** `tests/test_seldon_yaml_switches_red_alone_on.py` has three tests:
   - The declared value is exactly `{timeout_s: 300}`.
   - `gate_plan.load_red_alone` accepts it and fills in the gate's `test_command`.
   - `gate_plan.load_gate_config`, the loader a pass uses, loads the whole `dispatch.gate` block with the key on.
5. **No code under `seldon/` changed** (stop condition 2). No test was weakened.

## Acceptance

| check | result |
|---|---|
| `test -f docs/evidence/red_alone_switch_on/prediction.md` | passes |
| `python -c "import yaml; assert ...['red_alone']['timeout_s'] == 300"` | passes |
| `python -m pytest tests/test_seldon_yaml_switches_red_alone_on.py -q -p no:cacheprovider` | 3 passed, 0.98 s |

## This task's own gate (step 5)

These are the tests this session ran. The dispatcher's merge gate runs the rest and records its own run.

```
python -m dotenv -f "$SELDON_PRIMARY_CHECKOUT/.env" run -- env PYTHONPATH="$(pwd -P)" python -m pytest \
  tests/test_seldon_yaml_switches_red_alone_on.py \
  tests/test_a_red_merge_gate_runs_its_failed_files_alone_on_the_tip_and_on_the_base.py -q -p no:cacheprovider
```

20 passed in 55 s (about 0.9 minutes). The whole suite was not run.

## The number to watch (for the check-in after 10 blocks)

Run this in the primary checkout. It reads seldon's `merge_blocked` finishes with reason `regate_red`. Each row
prints:

- the time and task;
- `merge.red_class.class`;
- whether `merge.red_alone` is present;
- the tip and base seconds, the pair's own wall time, and the pair's `why`.

After the rows it prints the number classed `unshared`, the number with `red_alone`, and the median pair.

```
cd /Users/brock/GitHub/seldon && python -c "
from pathlib import Path; from statistics import median
from seldon.core.events import read_events
rows=[e for e in read_events(Path('.')) if e.get('event_type')=='dispatch_finished'
      and (e.get('payload') or {}).get('outcome')=='merge_blocked'
      and ((e['payload'].get('merge') or {}).get('reason'))=='regate_red'
      and e['timestamp']>='2026-12-10T12']
pairs=[]
for e in rows:
    m=e['payload']['merge']; ra=m.get('red_alone') or {}
    t=(ra.get('tip') or {}).get('seconds'); b=(ra.get('base') or {}).get('seconds')
    if ra.get('seconds') is not None: pairs.append(ra['seconds'])
    print(e['timestamp'][:16], e['payload'].get('task_id','')[:8], (m.get('red_class') or {}).get('class'),
          'red_alone' if ra else '-', t, b, ra.get('seconds'), ra.get('why'))
print('n', len(rows), 'unshared', sum((e['payload']['merge'].get('red_class') or {}).get('class')=='unshared' for e in rows),
      'with red_alone', sum(bool(e['payload']['merge'].get('red_alone')) for e in rows),
      'median pair', median(pairs) if pairs else None)
"
```

- Refuted if more than 5 of the first 10 carry no class from the pair, or the median pair is above 600 s
  (`prediction.md` section 2).
- The key names were read from `gate_plan.alone_pair` and `_summary`:
  - `red_alone.seconds` is the pair's own wall time, and the median is taken over it.
  - `red_alone.why` says why a pair gave no class.
  - `tip` and `base` each carry their own `seconds`.
  - `base` is None when the tip's run gave no reading, or when main's base holds none of the files.

## What was found that the task did not say

None of the 23 recorded `regate_red` blocks in seldon's store carries `merge.red_class`. The newest is
2026-12-09T17:45Z, and SEL-163's writer (`7300941c`) landed at 2026-12-10T01:45Z. So "today's records class about 6 a
week `unshared`" is SEL-214's replay computing the class over those records; no block recorded it. The first
recorded classes will come from this change's population. The `2026-12-10T12` filter in the command above therefore
starts the count at this task's merge, not at SEL-163's.

## Spend

The task estimated 0.25M tokens. The actual is in the dispatch log. No model calls were made besides this session.
