# AD-034 ADDENDUM 49: an expired sign-in after a sleep is an interruption

**Date:** 2026-12-23. **Status:** Accepted. Decided in the task that builds it, SEL-286
(`cc_tasks/2026-12-23_SEL-286_filing_a4a4b3e1_is_answered_a_session_cut_off_by_sleep_that_wakes_to_an_expired_sign_in_resumes.md`,
filed by factory OODA-552). The operator may override it afterwards.
**Answers:** factory filing `a4a4b3e1`
(`cc_tasks/2026-12-22_filing_from_factory_a_session_cut_off_by_sleep_that_wakes_to_an_expired_sign_in_is_recorded_session_failed.md`).
**Adds:** AD-034-R69. **Extends:** AD-034-R21 (what counts as an interrupted session) with one more reading.
**Reads, does not amend:** AD-034-R22 (two resumes, tokens carried), AD-034-R23 (the probe and the kept tree), AD-038-R58
(the usage limit's cut-off).
**Numbering:** 48 and AD-034-R68 are on SEL-283's branch, which has not merged.
**Code:** `seldon/core/interruption.py` (`_sign_in_refused`, `read_tail`, `classify`, `_sign_in_undecided`, `resume_clause`).
**Tests:** `tests/test_an_expired_sign_in_after_a_sleep_resumes.py`.
**Evidence:** `docs/evidence/expired_sign_in/` (`before.md`, `red.txt`, `green.md`, `replay.md`).

## 1. Why

critical-thinking-ai CTAI-134 had worked for 28 minutes when the laptop's lid closed. It woke 40 minutes later with an
access token that had expired. The API answered with a 401, and the CLI exited 1. R21 knows a failed connection and
exhausted retries; this was neither, so the power log was never read and the finish was `session_failed`. Nothing
redrives that. 60 edited files waited in the kept tree for a person.

The sign-in was not lost. Later sessions ran, and nobody is known to have signed in again.

## 2. Prior art

### External

- **RFC 6750, section 3.1** (`invalid_token`: an expired access token is answered 401, and the client may request a new
  one and try again). *Followed:* the 401 is about the token the session held, and a new process gets a new one. Named
  by the task from memory and not held in either graph; requires verification.
- saved receipt: e1e3fafbdef7c04f
- saved receipt: 72ace726336841d4

  By the lines the two searches printed, the rows match the words "token", "usage" and "access" and none is about how
  a client answers an expired sign-in.

### Internal

- AD-034 ADDENDUM 10 (R21 to R23): a disruption is classed before it is counted. *Followed.* Its section 4 says a 4xx
  refusal is not an interruption, because the API answered. *Departed from* for a 401 with a sleep before it: the API
  answered, but what it refused was a token that ran out while the host slept.
- AD-034 ADDENDUM 10 also takes a sleep as corroboration only. *Followed:* the sleep alone decides nothing here either.
- AD-038 ADDENDUM 29 (R58): the reading asks that no model turn follow the refusal. *Followed.*
- saved receipt: add76bf9e5caa47e
- saved receipt: 33b7082e58fab7fb

## 3. Ruling

- <a id="AD-034-R69"></a>**AD-034-R69. A session whose stream ends on the CLI's own authentication failure with HTTP status 401 is `interrupted`, as AD-034-R21 means it, when it had made at least one real model turn and the host's power log shows a sleep between its last real model turn and that 401.**
  The evidence is `sign_in_refused`, beside `host_slept`. The 401 alone does not decide: with no sleep on record, or a
  power log that cannot be read, the finish is what it was and `interruption.undecided` says what was seen. A 401
  before any real model turn is never an interruption. R21's exclusions and R22's limit of two apply unchanged.

## 4. What follows from it

- **A sign-in that is really gone costs one relaunch and no tokens.** The relaunch ends on the 401 before any model
  turn, so it is `session_failed` and waits for a person. Nothing probes the sign-in and nothing reads a credential. The
  TCP probe of R23 answers either way.
- **The relaunch's reading cannot take the first session's turns for its own.** Both sessions write to one log file. The
  finish reads from the offset its own launch recorded, and a resume starts a new CLI session that replays nothing.
- **A login the CLI says cannot be renewed is not this reading.** Its record has no 401 status (hazbrief HB-165).
- **The resumed session is told the cause:** the host slept, and the API refused the sign-in it held.
- **Rejected: calling any 401 after work an interruption.** Without a sleep nothing explains the refusal but the sign-in.
- **Rejected: a rule on the message's words.** The status and the error name are fields, and the words change.

## 5. What to watch

The next finish with `sign_in_refused` and `host_slept` in its evidence. Its relaunch should be served a model turn. In
three kept sessions of three where the CLI itself tried again after such a 401, it was (`replay.md`). If a relaunch
gets the 401 again and a later session is served, the relaunch came too soon after the wake.
