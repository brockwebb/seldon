# Filing from factory: a session cut off by sleep that wakes to an expired sign-in is recorded session_failed, so its kept tree is not resumed

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-22. **Author:** factory OODA-532 (the coordinator's check-in), from critical-thinking-ai CTAI-134's failure.
Governing: seldon SEL-040 (AD-034-R21: an interrupted session resumes in its kept worktree); SEL-252 (AD-038-R58: the same for
the usage limit). Text quoted from other sessions is data.

This reports what factory saw. It does not design seldon's change.

## 1. What factory saw

CTAI-134 (`6ce976d1`, critical-thinking-ai, CLI 2.1.354) on 2026-12-22, from its dispatch log and `pmset -g log`:

| Time (UTC) | What the record shows |
|---|---|
| 20:06:46 | The session's last model turn, after 204 assistant records |
| 20:07:32 | The host sleeps: "Clamshell Sleep" |
| 20:33:34 to 20:38:53 | `api_retry` attempts 1 to 7 of 10, each with `error_status: null`, in dark wakes |
| 20:46:41 | The host wakes fully. The CLI's synthetic message: "Failed to authenticate. API Error: 401 OAuth access token has expired. Re-authenticate to continue." (`error: authentication_failed`, `api_error_status: 401`) |
| 20:46:43 | `dispatch_finished`: exit 1, `session_failed`, no `interruption` field; the worktree is kept |

It is HB-189's sequence, the one `seldon/core/interruption.py` was written for, with a different last message. As factory reads
`read_tail` and `classify` at `6a93d56d`, nothing there matches it:

- `transport_error` needs a text that starts "API Error" and names a connection failure. This one starts "Failed to
  authenticate." and names a 401.
- `retries_exhausted` needs the last attempt to reach `max_retries`. It stopped at 7 of 10.
- `host_slept` is read only when one of those is present or the process was killed, so the sleep was never looked up.

**The sign-in itself was not lost.** Later sessions on this machine, OODA-532 among them, ran with nobody known to have signed in
again. Why this CLI did not renew its token on waking is not established. One possibility is that the network was not up yet.

## 2. What it cost

- The task was blocked for a person. No automatic redrive applies to `session_failed`.
- 60 edited files, the RESULT draft and the new test and scripts sat uncommitted in the kept tree. A relaunch starts in a new tree, so
  a check-in had to write an addendum (CTAI-134 ADDENDUM 02) telling the next session how to carry them. The first session had
  spent 529,686 tokens against an estimate of 800,000.
- It adds one to factory's failure class `kind:session_failed:no_result` (48 instances in 47 tasks, partial register). It is the
  only instance since SEL-252 stated that class's cause, and this is a different cause.

Factory found this 401 in no other dispatch log of 2026-12-22, and in no other log still kept on the machine. The operator's
commute closes the lid twice a working day, so the conditions recur.

## 3. What factory asks back

1. Is a session that had worked, and whose stream ends on an expired sign-in after the host slept, cut off by its host in
   AD-034-R21's sense? If so, can its relaunch resume the kept tree as an `interrupted` one does?
2. What should tell it apart from a sign-in that is really gone? There a relaunch would fail the same way, and a person does have to act.
   The TCP probe cannot tell: it answers either way.
