# SEL-275 step 6: the two recorded runs through the new reading

Written by Claude Code (SEL-275), 2026-12-22. Tool: `tools/replay.py`, run as
`PYTHONPATH=. python docs/evidence/covered_main_scheduled_run/tools/replay.py <squiddy checkout>` (exit 0). It reads
squiddy's event store, ledger and git objects and writes nothing there. It does not run the record command: the
command's outcome (`pass`, exit 0) and the empty append are the ones each record holds.

Both read as a pass, covered by the commit the command itself named:

| run | recorded | new reading | covered by | the covering commit was made |
|---|---|---|---|---|
| `6f4adc6c` (2026-12-20T20:29:36Z, head `879c13a2db4b`) | fail, `no_line` | pass, `covered` | `9ce572b00c37` | 2026-12-20T15:43:48Z |
| `4ce479a0` (2026-12-22T23:54:01Z, head `0c62f3f31080`) | fail, `no_line` | pass, `covered` | `b9534343d53b` | 2026-12-22T22:30:33Z |

So the passes that covered them were at most 4 h 46 min and 1 h 24 min old. The scheduled runs on squiddy's record from
SEL-266 to this replay are five: three ran the suite and passed (2,085 to 2,197 s), and these two were covered.

## Output

```json
{
 "run": "6f4adc6c",
 "at": "2026-12-20T20:29:36.136739Z",
 "head": "879c13a2db4b",
 "recorded_outcome": "fail",
 "recorded_reading": "no_line",
 "old_reading": [
  "fail",
  "no_line"
 ],
 "new_reading": [
  "pass",
  "covered"
 ],
 "covered_by": "9ce572b00c37",
 "differs_in": [
  "kit/ledger/passes.jsonl"
 ]
}
{
 "run": "4ce479a0",
 "at": "2026-12-22T23:54:01.226268Z",
 "head": "0c62f3f31080",
 "recorded_outcome": "fail",
 "recorded_reading": "no_line",
 "old_reading": [
  "fail",
  "no_line"
 ],
 "new_reading": [
  "pass",
  "covered"
 ],
 "covered_by": "b9534343d53b",
 "differs_in": [
  "kit/ledger/passes.jsonl"
 ]
}
```
