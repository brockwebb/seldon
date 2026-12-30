# Review: change span r15 of seldon (snapshot `piped-leaping-stream`)

## What was run

I ran no suite, lint, database, network or `seldon` CLI. Every command went through `review_run.py`, started from the snapshot with its work folder in `/tmp`. `git status --short` in the snapshot was empty afterwards.

All eight changed modules import alone in a fresh process: `core/session_loads`, `core/own_processes`, `core/prior_art`, `core/dispatch`, `models`, `commands/models`, `commands/dispatch`, `commands/dispatch_worktree`.

| Case I made up | Result |
|---|---|
| `launch_settings` with a fake CLI listing `a@m` (disabled), `b@m`, `c@builtin`; declared `a@m`, `zz@m` | `{'a@m': True, 'b@m': False}`; `zz@m` omitted; `disableClaudeAiConnectors: True` |
| `launch_settings` with no CLI | `{}` plus the `FileNotFoundError` text |
| `config_error` | Refuses `None`, two ids of one name, and `0` for the servers key; accepts `"a@b\n"` |
| `compare` on a start record with no `plugins` or `mcp_servers` | All lists empty, which reads as clean (L2-3) |
| `_launch_cmd` | One `--settings`; the lock's key is kept; nothing is added when neither key is set |
| `_loads_reading` for a finish with no launch | `{}` |
| `resolve_prompt` | Default, family and exact version chosen in the ruled order; an empty exact version, a missing prompt and an unknown role are refused; misspelt names listed |
| `models prompt` | Exit 0, prompt text printed, warnings for misspelt names |
| `Watch` with a damaged list, a file where the folder belongs, and an unwritable folder | Each is said and the look goes on; the next reader sees no fault for the unwritable one (L2-4) |
| `_end_supervisors_group` | Live leader with another start: refused. Own group and `None`: refused. **Stranger's group whose leader had exited: signalled and killed (L1-1)** |
| `_end_session_alone` | Wrong session refused; right session ended by SIGTERM |
| `_terminate_orphaned_session`, table lost after its SIGTERM | Session ended with -15, but the function returned `False` (L2-2) |
| `former_graphs_of`, `renamed_to`, `graph_now`, `library_graphs_of`, `refuse_shared_name` | Correct on a two-step rename, a loop, malformed rows and a shared name |
| `release_commit_at` in a scratch repository | Correct on a plain rename; wrong or empty in two others (L2-1) |

`ps` is refused in the sandbox, so I reviewed these by reading only:
- start-time matching against a real process table
- `own_processes.table()`
- the success path of `_process_started` (`_supervising()` returned `pgid_started: None` there)

I also reviewed by reading `library_plan`, `Libraries`, `_release_rows`, `_read_none`, `_supervise` and `_run`. They need graphs, squiddy's kit or a dispatcher.

## Guards removed or changed

| Before | What it guarded | Now |
|---|---|---|
| `isinstance(pgid, int) and pgid != os.getpgrp()` | Never signal a non-pid or this process's own group | Kept in `_end_supervisors_group`, `seldon/commands/dispatch_worktree.py:1175`; a start-time test is added at `:1177`, with a hole (L1-1) |
| `Watch.__init__` raised `TableUnread` on an unreadable list | A caller could not take a partial view for a whole one | `unread` is set at `seldon/core/own_processes.py:223`; only `dispatch_worktree.py:1256` reads it. `stop-own` relies on the stderr line |
| A failed list write raised | The failure reached the caller | Said once at `own_processes.py:258`; nothing carries it to the next reader (L2-4) |
| `forget()` raised on a failed unlink | Same | Said on stderr; harmless |
| `own.add` before `on_spawn` | The watch knew the session's pid before the lease did | Reversed at `seldon/commands/dispatch.py:4473`. If `on_spawn` fails, `_reap_group` falls to `_reap_alone`, so the session is still ended |
| Pid and start time written to the lease together | No reader saw one without the other | Two writes, `dispatch_worktree.py:1542-1543`. In between, the pid is judged by the session id in its environment (`:1195`, `:1240`) |
| `library_graphs_of` refused one graph listed twice | Ambiguous receipt names | One path listed twice is merged, `seldon/core/prior_art.py:569`; two paths with one name are still refused just below |
| `git log --reverse ... -- <path>`, first line | The oldest recording commit | `--follow`, last two lines, `prior_art.py:1689-1692` (L2-1) |
| `at_commit` took paths relative to the repository | No read outside the repository | `relative_to(repo)` still applies, in `at_commit`, `prior_art.py:1846` |
| `if settings:` on the launch's settings alone | One `--settings`, the lock's keys winning | Unchanged in effect; the lock's JSON is still merged last, after `dispatch.py:4333` |

## Findings

### Lens 1: scope and invariants

Where each cited ruling is enforced:
- **AD-034-R82, turning off:** `seldon/core/session_loads.py:70`.
- **AD-034-R82, recording at the finish:** `seldon/commands/dispatch.py:854`.
- **AD-035-R16:** `seldon/models.py:597`.
- **AD-036-R68, refusing a shared name:** `prior_art.py:776` and `:1590`.
- **AD-034-R81, "a pid whose start time is not the one recorded [is] never signalled":** enforced for the session, not for the supervisor's group.

**ID:** L1-1
**Severity:** major
**Location:** `seldon/commands/dispatch_worktree.py:1177`
**Evidence:**
```python
if D.pid_alive(pgid) and (not started or _process_started(pgid) != started):
    ... return False
try:
    os.killpg(pgid, signal.SIGTERM)
```
I started an unrelated group, let its leader exit and left one member running. I then passed a recorded start from 2001:
```
leader alive False member alive True
stranger's leaderless group, start time recorded = 2001: True
stranger's member alive after: False
```
**Why it matters:** The docstring says "a group whose leader is gone is still the supervisor's". That holds only while the supervisor's own group has never emptied. After a restart, or once its last member ends, the number can go to a stranger whose leader then exits, as happens in a shell pipeline whose first command ends early. The operator's process is then killed, which is the fault REVIEW-029 F-02 was meant to close.
**Fix:** Give the supervisor a marker in its environment, for example the child session id under its own variable, which its gates and gits inherit. With the leader gone, signal only members that carry it, read with the existing `own_processes._environment`. Also record the boot time in the lease and refuse when it differs. When no member shows the marker, name the group and leave it alone.

### Lens 2: correctness

**ID:** L2-1
**Severity:** minor
**Location:** `seldon/core/prior_art.py:1689`
**Evidence:** In a scratch repository, release 1 was recorded, a branch renamed the folder, release 2 was recorded on `main` at the old path, and the branch was merged:
```
release 1 -> ('r1', 'graphs/library/exports/EXPORT_VERSIONS.md')
release 2 -> None
release 3 -> ('r3', 'graphs/new/exports/EXPORT_VERSIONS.md')
```
A later rename that also rewrote most of the register gave `release 1 -> 'move+rewrite'`.
**Why it matters:** `git log --follow` switches path when it meets the rename, so it misses commits made on another branch at the old path. R68 says a receipt is judged from the commit that recorded its release. Here it is reported as having none, or is given the rename commit. The old command also returned nothing for release 2, so this is a gap in the fix and not a regression. Tasks here land by worktree merge, so the first case is realistic.
**Fix:** Search without `--follow` over every path the graph has had, taken from `former_graphs`: `git log -S... --name-only -- <present register> <former registers>`. Take the oldest commit, and skip one that only moves the register. Add both histories above as tests.

**ID:** L2-2
**Severity:** minor
**Location:** `seldon/commands/dispatch_worktree.py:1255`
**Evidence:** `return _end_session_alone(pid, started, child) or delivered`. With the table lost after the stop's first signals:
```
orphan stopped, table lost after SIGTERM -> False   session exit -15
```
**Why it matters:** `own.stop` had already signalled the session, so `_end_session_alone` finds it dead and returns `False`. The finish then records `orphaned_session_terminated: false` for a session the pass did end.
**Fix:** Have `Watch.stop` keep its `Stopped` record on the watch, and add `or bool(signalled)` to this return.

**ID:** L2-3
**Severity:** minor
**Location:** `seldon/core/session_loads.py:106` and `:110`
**Evidence:**
```
compare({"session_plugins": [], "session_account_servers": False}, {"type": "system"})
  -> {'plugins_undeclared': [], 'plugins_missing': [], 'account_servers_undeclared': []}
compare({"session_account_servers": False}, {"mcp_servers": [{"name": "claude.ai Gmail", "status": "connected"}]})
  -> {'account_servers_undeclared': []}
```
**Why it matters:** R82 requires the finish to say when what loaded could not be read. If a CLI release drops or renames `plugins`, `mcp_servers` or a server's `source`, the finish reports a clean session. The list exists to catch exactly that kind of arrival.
**Fix:** In `compare`, raise `ValueError` naming the field when a declared key's list is absent, or when a server row has no `source`. `_loads_reading` already turns that into `session_loads_error`.

**ID:** L2-4
**Severity:** minor
**Location:** `seldon/core/own_processes.py:220` and `:258`
**Evidence:** With a list folder that cannot be written:
```
supervisor saw {(999999, ...): 'x'}  _unwritten True
pass that reads it: known {}  unread None
stale list read back: {(5, 'a'): 'old'}  unread None
```
**Why it matters:** The failed write is said only on the supervisor's stderr. If that supervisor then dies, the pass reads no list, or an old one, as sound. Its finish can say `left_running: []` with no error, although R81 says a look that failed says so.
**Fix:** Record in the lease that the list is in use when the watch starts, and flag it there when a write fails. `_terminate_orphaned_session` should set `left_running_error` when the list is flagged or missing.

**ID:** L2-5
**Severity:** minor
**Location:** `seldon/core/session_loads.py:70`
**Evidence:** `{i: i in cfg[PLUGINS_KEY] for i in installed(cli_path) ...}`. A declared plugin the CLI listed as `"enabled": false` came back as `'a@m': True`.
**Why it matters:** The launch turns on a plugin the operator has switched off. R82 authorises only turning plugins off, and calls the list what a session "may" load. Turning off a misbehaving plugin would not reach unattended sessions.
**Fix:** Write only the `False` entries, so a declared plugin keeps the operator's own state; the finish already reports it under `plugins_missing`. If turning it on is intended, say so in R82.

### Lens 3: security and egress

**ID:** L3-1
**Severity:** minor
**Location:** `seldon/core/session_loads.py:52`
**Evidence:** `subprocess.run([cli_path, "plugin", "list", "--json"], ...)` passes no `env`, so the child inherits everything. `scripts/jobs/seldon_dispatch.sh:28-41` exports the Neo4j credentials into that environment.
**Why it matters:** SEL-254 withholds the project's `.env` names from the session unless the project lists them. This new call to the same vendor program skips that filter, in every project that sets the key.
**Fix:** Pass `installed` the environment `_run` builds, without the withheld names.

Settings values are JSON-encoded and commands are argument lists, so I found no injection path. The `former_names` parts are held to a directory-name pattern, and `..` is refused.

### Lens 4: tests

**ID:** L4-1
**Severity:** major
**Location:** `tests/test_an_orphaned_session_is_ended_whatever_cannot_be_read.py:146`
**Evidence:** The control test's docstring reads "its leader gone, the group's number cannot have been given again while a member lives". It passes with `pgid_started: "Mon Jan 1 00:00:00 2001"`, a start that is not the leader's.
**Why it matters:** The test fixes the hole in L1-1 as wanted behaviour. The refusal test at `:138` covers only a stranger whose leader is alive.
**Fix:** Add a stranger's group with a dead leader and require that it is not signalled. Give the control's surviving member the marker from L1-1.

**ID:** L4-2
**Severity:** minor
**Location:** `tests/test_a_session_loads_a_declared_list_of_plugins.py`, `_init`
**Evidence:** The start record is written by hand with `source` on every plugin and server. A search of `tests/` found no other start record that carries `plugins` or `mcp_servers`.
**Why it matters:** The suite proves the comparison against an assumed format, so it would stay green if the real CLI stopped sending those fields.
**Fix:** Add a start record captured from the pinned CLI, with names redacted, and the absent-field cases from L2-3.

`tests/test_a_renamed_graph_keeps_its_receipts.py` tests only a straight-line history. L2-1 names the two cases to add.

### Lens 5: provenance and evidence

**ID:** L5-1
**Severity:** minor
**Location:** `seldon/commands/dispatch_worktree.py:1356` and `:1525`
**Evidence:** `_launch_cmd` runs once in the pass, for the `command` written to `dispatch_launched` (`:1371`), and again in the supervisor, for the command that is run. Each call now asks the CLI for its plugin list (`seldon/commands/dispatch.py:4333`).
**Why it matters:** The command used to depend on config and lock alone. The recorded one can now show plugins turned off while the supervisor's own read failed and nothing was. The launch record has no field for that failure. Each worktree launch also pays for two calls, each allowed up to 60 s.
**Fix:** Ask once in `_start_claimed`, put the resulting settings and any error in the lease and the launch record, and have `_supervise` use them, as it already does for `context` and `model_spec`.

**ID:** L5-2
**Severity:** note
**Location:** `seldon/core/session_loads.py:129`
**Evidence:** With two launches in one log, `of_finish` for launch A returned launch B's plugins.
**Why it matters:** The reader takes the log's last launch, whichever launch the finish names. I found no current path that writes an older launch's finish after a newer launch, so this is latent.
**Fix:** Record the log offset at launch and read from there.

### Lens 6: adopter readiness

**ID:** L6-1
**Severity:** note
**Location:** `README.md`
**Evidence:** A search of `README.md`, `docs/conventions/` and `docs/scripts_reference.md` finds no mention of `session_plugins`, `former_names` or `seldon models`.
**Why it matters:** A consumer project learns of the plugin keys only from seldon's own `seldon.yaml` or a design addendum. Without them its sessions load every plugin the operator has on.
**Fix:** Add the two dispatch keys, with their defaults, to the `seldon.yaml` that `seldon project new` writes.

### Lens 7: brittleness

**ID:** L7-1
**Severity:** note
**Location:** `seldon/commands/dispatch_worktree.py:816`, `:1177`, `:1195`, `:1240`
**Evidence:** Four places decide "is this process still ours", each with its own mix of pid, start time and environment. They give different answers when the start time is missing: `:816` and `:1177` refuse, while `:1195` and `:1240` fall back to the environment.
**Why it matters:** The root cause is that a bare number stands for a process, and each review has patched one site. L1-1 is the next instance.
**Fix:** Write one function, `is_ours(pid, started, marker)`, returning yes, no or unknown, and make every signal go through it. The known pattern is a process handle that pairs the pid with an identity that cannot be reused.

### Lens 8: configuration keys

Code reads every key this change declares:
- `prior_art.graphs.former_names` (`seldon.yaml:157`), at `prior_art.py:453`.
- `dispatch.session_plugins` (`seldon.yaml:632`) and `dispatch.session_account_servers` (`seldon.yaml:640`), in `session_loads.launch_settings`, validated at `seldon/core/dispatch.py:1259`.

I did not trace the older keys.

**ID:** L8-1
**Severity:** note
**Location:** `seldon/core/dispatch.py:1259`
**Evidence:** `load_dispatch_config` accepted a block with `session_plugin: [a@b]` (missing the `s`) and raised nothing.
**Why it matters:** A misspelt key turns the plugin limit off without a word, and the finish records nothing because nothing was declared. AD-036 ADDENDUM 38 relies on older releases ignoring a key they do not know, so a refusal would be wrong.
**Fix:** Warn on each pass about any `dispatch` key the running release does not know.

## Synthesis

**Executive summary**

1. The change adds four things: a declared plugin list, prompt versions per model, former names for renamed graphs, and fixes to ending orphaned sessions.
2. There are no blockers. The two majors are one fault and the test that approves it.
3. A dead supervisor's group is still signalled by its bare number when the group's leader is gone. I killed an unrelated process that way.
4. The F-01 fix works on the cases I ran: an orphan is ended although the process table cannot be read.
5. That path can still record that nothing was signalled when something was.
6. The finish's plugin reading reports a clean session when the CLI's record lacks the fields it reads.
7. The launch also turns on a declared plugin that the operator has switched off, which R82 does not authorise.
8. The recorded launch command and the one that runs now come from two separate reads of the plugin list.
9. Finding an older release across a rename fails when the release was recorded on another branch, or when the rename also rewrote the register.
10. Prompt selection and the former-name rules behaved as ruled in every case I ran.

**Fix first**

1. L1-1 with L4-1: identify the supervisor's group by more than its number, and correct the test.
2. L2-3: a start record without the expected fields must read as "could not be read".
3. L5-1: read the plugin list once per launch, and record that reading and its failure.

**What the suite should add**

- A stranger's group whose leader has exited.
- A process table lost partway through a stop, checking `orphaned_session_terminated`.
- A process list that could not be written, read back by the next pass.
- A captured start record from the pinned CLI, and ones with `plugins`, `mcp_servers` or `source` missing.
- A declared plugin that the operator has disabled.
- A release recorded on `main` while the rename is on a branch, and a rename that rewrites the register.

**Verdict**

For the parts this change touches, the repository mostly does what its rulings say. AD-035-R16 held in every case I ran. AD-036-R68 holds for names and for a straight-line history, but not for every merged one. AD-034-R82 turns off undeclared plugins as ruled, but it can also turn one on, and its finish can call an unreadable record clean. AD-034-R81's promise never to signal a process whose start time is not the recorded one is not kept for a dead supervisor's group. That should be fixed before the F-02 finding is treated as closed. This verdict does not cover the suite, the live dispatcher or real graphs, none of which I ran.
