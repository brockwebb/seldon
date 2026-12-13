# SEL-248 replay: predicted beside found (2026-12-13T20:28Z to 20:29Z)

Base `a31b71e3` ("before", its `seldon/` package from `git archive` in `/tmp/sel248_before_tree`) against this
branch's working tree ("after"). Predictions: `hypothesis.md`, written before the change. No value of any variable is
in this file, and the planted texts are no key.

## 1. `reproduce.py`

| run | predicted | found |
|---|---|---|
| `reproduce.py seldon.yaml <scratch>`, before | exit 0, `REPRODUCED` | exit 0, `REPRODUCED` (`before.md`) |
| the same, `--fixed`, before | exit 1, `NOT FIXED` | exit 1, `NOT FIXED` (`before.md`) |
| `reproduce.py seldon.yaml <scratch>`, after | exit 1 | exit 1, `NOT REPRODUCED` |
| the same, `--fixed`, after (the task's check) | exit 0, step 4 `on: False`, why names `ANTHROPIC_API_KEY` and the `.env` | exit 0, `FIXED` |
| `--fixed` with icsp_notebook's `seldon.yaml`, after | exit 0 | exit 0, `FIXED` |
| steps 1 to 3, every run | unchanged: None, then the name; the pass refuses | unchanged in all five runs |

Step 4 after, as printed (the task's check form, 20:28Z):

```
4. dispatch_state = {'on': False, 'why': "every pass refuses: /tmp/sel248_reproduce_check/.env sets ANTHROPIC_API_KEY, which seldon's own load of that file brings back after the wrapper unsets it, so the pass refuses before any launch; remove ANTHROPIC_API_KEY from the dispatcher's environment and the project's .env (DD-007)"}  (dispatch.enabled in the copied config: True)
FIXED: the pass still refuses and the reader says off, naming the variable
EXIT=0
```

## 2. icsp_notebook as it was at 19:38:15Z

`tools/icsp_copy.py /Users/brock/GitHub/icsp_notebook/seldon.yaml <scratch>`: its `seldon.yaml` copied, the streak
record OODA-409 read (`dispatcher:api_key_present`, passes 5, notified, first seen 19:14:29Z) planted at the path
`stuck_state_path` gives for that block, a planted key line. Read 20:29Z.

| case | predicted | before | after |
|---|---|---|---|
| a. key line + streak (19:38:15Z) | off, criterion, passes, first seen, remedy, the file | on | off: "every pass refuses: the dispatcher's streak record .../.seldon/dispatch_stuck.json holds `dispatcher:api_key_present`, 5 refused pass(es) since 2026-12-13T19:14:29Z; and .../.env sets ANTHROPIC_API_KEY, ...; remove ANTHROPIC_API_KEY from the dispatcher's environment and the project's .env (DD-007)" |
| b. streak only (line removed, next pass not yet run) | off, from the record | on | off, the streak and the remedy |
| c. key line only (19:09:30Z to 19:14:28Z, what ICSP-012 read) | off, the file and the variable | on | off, the file, the variable and the remedy |
| d. key in the process environment only | on | on | on, why unchanged |

Script verdict: after `AS PREDICTED`, before `NOT AS PREDICTED`. The planted text is in no answer.

The remedy is said once in case a: the first form of the line repeated it for the streak and the `.env` line, seen
in this replay and changed before the readings below (`dict.fromkeys` over the remedies).

## 3. Every repository with a dispatcher job, before and after in the same minute

`tools/read_repos.py`, run by `/tmp/sel248_readings.sh`: base reader, changed reader, then the changed reader again
with `ANTHROPIC_API_KEY` exported in the caller's shell. Every row read in minute 2026-12-13T20:29Z.

| repository | before | after | after, key in caller's shell | `dispatcher:` streaks | key names in `.env` | same? |
|---|---|---|---|---|---|---|
| aacps-ai-policy | off (STOP file) | off (STOP file) | off | none | none | yes |
| ai-readiness-kg | off (STOP file) | off (STOP file) | off | none | none | yes |
| arnold | off (enabled false) | off (enabled false) | off | none | none | yes |
| critical-thinking-ai | on | on | on | none | none | yes |
| factory | on | on | on | none | none | yes |
| hazbrief-mcp | off (STOP file) | off (STOP file) | off | none | none | yes |
| icsp_notebook | on | on | on | none | none | yes |
| seldon | on | on | on | none | none | yes |
| squiddy | on | on | on | none | none | yes |

Predicted: the same answer and the same `why` for every repository with no stuck `dispatcher:` streak and no key
name in `.env`. Found: all nine identical, answer and `why` (`why_same: true` in each row). None held either condition
at 20:29Z. Factory's `dispatcher:environment_in_flight` streak of 20:20:39Z (`before.md`) had cleared by itself before
this minute, which is the reason that a streak whose alarm has not rung is not `off` (`hypothesis.md`); the test
`test_a_streak_whose_alarm_has_not_rung_stays_on_and_is_named` holds that state.

A key exported in the caller's shell changed no answer (column 4): predicted, found.

`grep -c planted` over the three output files: 0, 0, 0.

## 4. Values

No value of any variable appears in any output: each test asserts the planted text is absent from the reader's answer
and from the adopt and `project new` output; `tools/icsp_copy.py` asserts it of every answer; the per-repository tool
reads `.env` names only (python-dotenv's `dotenv_values`, values dropped in the same expression). The reader writes no
event and no file.

## 5. Tests

- `tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py`: 16 of 22 failed on the base code (the six that
  passed are the cases whose answer must not change: neither condition, a key in the caller's environment, three
  commented or empty lines, `enabled: false` first); 22 of 22 pass after.
- The files that call `dispatch_state`, `_get_dispatch_line` or `dispatch_adopt`, or test the API-key refusal:
  `test_go.py`, `test_a_project_with_no_merge_gate_is_told.py`, `test_adopt_writes_the_creating_event_for_a_live_node.py`,
  `test_sel010r2_ooda_gate_and_adopt.py`, `test_sel022_standing_pre_lease_refusals.py`, `test_sel019_project_new.py`:
  124 passed. `test_dispatch_launch.py::test_an_api_key_refuses_before_any_claim` and
  `test_dispatch.py::test_an_api_key_in_the_environment_is_detected`: 2 passed.
