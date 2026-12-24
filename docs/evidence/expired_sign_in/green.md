# SEL-286 green

Recorded 2026-12-23 on the changed code. The first row holds the new tests; the others are the existing tests that
name `interruption` or the resume clause (`tests/test_go.py` names it only in prose).

| Test files | Result |
|---|---|
| `test_an_expired_sign_in_after_a_sleep_resumes.py` (15 new) and `test_finish_rule.py` | 57 passed in 42.05s |
| `test_sel040_interrupted_session_resumed.py` | 19 passed in 66.07s (0:01:06) |
| `test_a_session_the_limit_cuts_off_after_work_resumes.py`, `test_usage_limit_stop_is_redriven_at_its_reset.py` | 23 passed in 81.97s (0:01:21) |
| `test_sel165_breaker_from_the_clis_record.py`, `test_sel077_part_b.py` | 27 passed in 30.27s |

Before the change the new file gave 10 failed, 3 passed, 2 errors (`red.txt`).

`read_finish.py`, the same facts as `before.md`, with the host's own power log:

```
seldon read from: seldon/core/interruption.py
sleeps in the power log over the session's end: 4
interruption.classify: {"interrupted": true, "evidence": ["sign_in_refused", "host_slept"], "undecided": null, "excluded": null, "host": {"read": true, "sleeps": [{"at": "2026-12-22T20:07:32Z", "what": "Entering Sleep state due to 'Clamshell Sleep':TCPKeepAlive=active Using Batt (Charge:100%) 593 secs"}, {"at": "2026-12-22T20:17:33Z", "what": "Entering Sleep state due to 'Maintenance Sleep':TCPKeepAlive=active Using Batt (Charge:100%) 960 secs"}, {"at": "2026-12-22T20:33:36Z", "what": "Entering Sleep state due to 'Sleep Service Back to Sleep':TCPKeepAlive=active Using Batt (Charge:100%) 317 secs"}, {"at": "2026-12-22T20:39:26Z", "what": "Entering Sleep state due to 'Maintenance Sleep':TCPKeepAlive=active Using Batt (Charge:100%) 434 secs"}], "error": null}}
worth recording: True
finish: outcome=interrupted record_keys=['failure', 'interruption']
```
