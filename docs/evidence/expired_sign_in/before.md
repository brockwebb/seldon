# SEL-286 before: what seldon makes of a session that sleep cut off and that woke to an expired sign-in

Recorded 2026-12-23 on this branch before any change to `seldon/` (HEAD `aab37aa6`).

## The record

critical-thinking-ai CTAI-134 (`6ce976d1`), first session, log lines 1 to 734 (`EXIT=1`). Line 735 starts a later session.

| Time (UTC) | Log line | Record |
|---|---|---|
| 20:06:46 | 719 | the last model turn, `claude-opus-5-6`, a Bash call |
| 20:07:32 | (power log) | "Entering Sleep state due to 'Clamshell Sleep'" |
| 20:33:34 to 20:38:53 | 724 to 730 | `api_retry` attempts 1 to 7 of 10, `error_status` null |
| 20:46:41 | (power log) | the host wakes fully |
| 20:46:41 | 731 | the CLI's `<synthetic>` turn: `error: authentication_failed`, `api_error_status` 401, "OAuth access token has expired" |
| 20:46:41 | 732 | `result`, `is_error` true, `terminal_reason: api_error` |
| 20:46:43 | (event 0a469fc2) | `dispatch_finished`: exit 1, `session_failed`, no `interruption` field, Stop gate `{passed: true, runs: 0}` |

`cut_fixture.py` cuts lines 719, 724 to 732 into `tests/fixtures/expired_sign_in/ctai134_expired_sign_in_after_sleep.jsonl`,
with every identifier dropped. `power_log.txt` is the host's own Sleep and Wake lines for that hour.

## Reproduced

`PYTHONPATH=. python docs/evidence/expired_sign_in/read_finish.py`, on unchanged code:

```
seldon read from: seldon/core/interruption.py
sleeps in the power log over the session's end: 4
interruption.classify: {"interrupted": false, "evidence": [], "undecided": null, "excluded": null, "host": null}
worth recording: False
finish: outcome=session_failed record_keys=[]
```

That is the recorded finish: `session_failed` and no `interruption`.

## The cause, confirmed

- `read_tail` sets `transport_error` only for a text that starts "API Error" and names a connection failure. This one starts
  "Failed to authenticate." and names a 401.
- `retries_exhausted` needs the last attempt to reach `max_retries`. The CLI stopped at 7 of 10, because the eighth call was
  answered, with the 401.
- `classify` reads the power log only when one of those two is present or the process was killed. `host` is null: the four
  sleeps were there and nobody looked.
