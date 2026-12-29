# Has a session left a run of its own behind? (SEL-362 Part C, filing 793d0976)

**Yes: 5 of the 2,169 sessions launched from 2026-12-01 to 2026-12-28. None did damage. Two lost work: a finished test run nobody read, run again by the next session.**
**The dispatcher does nothing about them. When a session ends by itself, nothing is stopped or even noted. When the dispatcher stops a session, the runs it started are not reached.**
**Five is a floor.** The records show some kinds of run and not others (below).

## The five

| Session | How it ended | What still ran | For how long | What came of it |
|---|---|---|---|---|
| squiddy REVIEW-011, 2026-12-05 01:04:34Z | weekly usage limit | whole-suite kit pass (638 of 3,618 tests done) | 40 min 28 s | It passed. Nobody read it; the resumed session ran the suite again. |
| factory OODA-381, 2026-12-12 08:15:52Z | weekly usage limit | two filings of new tasks | at least 1 min 45 s | One task was registered 13 s after the session ended (FAC-394). The record does not show the other one arriving. |
| squiddy SQ-245, 2026-12-21 17:08:23Z | told to stop: disk ceiling | whole-suite kit pass (3,733 of 3,985 done) | 2 min 39 s | It passed. The session's RESULT says "not confirmed", and SQ-245R was filed to run the suite again. |
| factory OODA-568, 2026-12-24 16:34:22Z | by itself, exit 0 | the last steps of filing SQ-264 | at least 29 s | The filing finished. |
| factory FAC-589, 2026-12-24 19:23:18Z | by itself, exit 0 | the last steps of filing SQ-266 | at least 29 s | The filing finished. |

Three of the five ended for a reason outside the session. Those are the ones a rule about polling cannot help.

**Killing these would have been wrong in every case.** Each run finished useful work. What was missing is that somebody knew.

## Which records could show it

| Record | What it can show | Used |
|---|---|---|
| Kept session logs (2,169 sessions, 1,166 with a detached start, 3,907 starts) | a start with no end read after it | `scan.py`, `follow.py` |
| Events in the 11 stores that carry a session's id (1,924 sessions tied to their id) | a `seldon` command that wrote after its session's last line | `after_end.py events` |
| squiddy's test-run records (181 runs, 128 tied to the session that started them) | a kit pass that went on | `after_end.py runs` |
| The dispatcher's finish record | a session that outlived its supervisor. 9 supervisors were lost; in none was a live session found (`terminated=False`) | `lost.py` |
| Sessions' own words, later RESULTs and handoffs | a process somebody reported as nobody's | `said.py`; about 250 lines read, none names a run left by an ended session |

**What no record shows:** a run that wrote neither an event nor a squiddy run record, whose session read some other run's end. That is mostly plain `pytest` and page builds. Three sessions ended with such a run possibly going, and **cannot be told**: critical-thinking-ai CTAI-134 (sign-in expired, 2026-12-22), CTAI-143 and squiddy SQ-256 (network lost, 2026-12-23).
To know, the dispatcher would have to look once, when a session ends, at what that session started and still runs. That is cheap, and it is in the task filed.

**Not counted:** squiddy SQ-206, SQ-265, critical-thinking-ai CTAI-181 and slosh-pipe's trunk study ended when the Mac restarted, which ends every process. squiddy SQ-204 was stopped by hand, and its kit pass stopped in the same second.

## What the dispatcher does today

From `seldon/commands/dispatch.py` and `dispatch_worktree.py`, read 2026-12-28:

- **A session ends by itself** (`_run`): the exit line is written and the finish goes on. Nothing is signalled, listed or recorded.
- **The dispatcher stops a session** (`_reap_group`): SIGTERM to the session's process group, then SIGKILL.
- **A supervisor has died** (`_terminate_orphaned_session`): SIGTERM to the recorded groups only.
- **A tree is about to be removed** (`_worked_in`): a process whose working folder is that tree keeps the tree. The process is not named to anyone.

**A child in a process group of its own escapes.** Tried with seldon's own `_reap_group` on a small tree (`tree_test.py`, output `tree_test.txt`):

| Child of the session | Session ends by itself | Dispatcher stops it |
|---|---|---|
| plain child, and its own child | both still run | both gone |
| child in its own group | still runs | **still runs** |
| child by the start line seldon tells sessions to use (`setsid`) | still runs | **still runs** |

This matters because the Claude CLI starts every Bash call in a group of its own (seen on this session: the shell's group is its own pid, not the CLI's). So the dispatcher's stop reaches the CLI and none of the runs directly. What the CLI does to its own children on SIGTERM was not tried.
The test stopped its survivors by their own pids and left none.

**The environment is only a partial name tag.** A session's children inherit `SELDON_SESSION_ID`, but macOS hides the environment of its own programs: `/bin/sh`, `/bin/sleep` and `/usr/bin/perl` cannot be found by it, the installed Python can (`mark_test.py`). A stop has to walk the process table too, and read it while the parents still live.

## What runs now

Two looks, 2026-12-28 03:57Z (717 processes, 32 with a session id, 5 sessions) and 04:12Z (`now.txt`: 696 processes, 12 of 2 sessions). **Every one belongs to a session that is still running. None was left by a finished one.** Nothing was stopped. The look cannot see a macOS program with nothing else of its session beside it, or a process that dropped the session's id.

## Checked by hand

- **Five counted:** the five above, each read in its log up to the last line and compared with the later record.
- **Five not counted:** squiddy REVIEW-018 (its slow test run ended at 11:02:46Z, 35 s before the session), SQ-273, SQ-232, factory FAC-285 and seldon SEL-322. Each log shows the run's own end before the session's.
- **What the scan got wrong:** `scan.py` marked SQ-245, REVIEW-011 and FAC-589 as "end read" and OODA-568 as "loose", because it takes another run's exit line, or a progress line, for the end. Alone it found 1 of the 5. The other two records found the rest. I read all 136 sessions whose last start it left "loose" or "none"; I did not read the 2,261 starts it marked "read".

## What SEL-364 changed (2026-12-29)

The section "What the dispatcher does today" above is the state before it. The ruling is AD-034-R81.

**What the CLI does to its own Bash calls on SIGTERM** (`cli_sigterm.py`, output `cli_sigterm.txt`; a stand-in for the model on this
machine, so no tokens): it ends the whole tree of the call it is running, `setsid` runs too. A run started in an earlier call goes on.

| Child of the session, after the dispatcher's stop | Before | Now |
|---|---|---|
| plain child, and its own child | gone | gone |
| child in its own group | still runs | gone |
| child by the start line (`setsid`), its shell ended | still runs | gone |
| process of another session beside it, or of none | untouched | untouched |

`sel364_red.txt` holds the tests' failures before the change. `tree_test.py` calls `_reap_group` as it was: run it at commit `3129d853`.

## Run it again

From this folder, with `PYTHONPATH` at the seldon checkout. Each finishes in under a minute and changes nothing outside this folder and the temporary folder.
`python scan.py` first, then `python after_end.py events`, `python after_end.py runs`, `python said.py`, `python lost.py`, `python now.py <GitHub folder>`, `python tree_test.py`.
Session commands are not kept here, and arnold's sentences are left out: that repository is private.
