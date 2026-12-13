# DIAG-011 evidence: the kind `dispatcher_refused:api_key_present`

Read 2026-12-13T19:50Z to 20:05Z. Read-only over every repository. Commits read: seldon `8b71f2dc`, factory
`4c4142b4`, icsp_notebook `94c0998`. Times are UTC unless a line says local (EST, UTC-5). No key value and no
password is in this file; names of variables are.

Files beside this one:

- `silent_intervals_14d.md`, `.json`, `.csv`: factory `scripts/silent_intervals.py count --days 14`, re-run at
  2026-12-13T19:56:10Z (exit 0, 1,920 rows).
- `tools/`: seven read-only scripts. `reproduce.py` is the one that can go red or green (section 2).
- `drafts/`: the two tasks as filed: seldon SEL-248 (task `656ef337`) and factory FAC-435 (task `6e82e0ea`).

## 1. The episode, pass by pass

| time | what | record |
|---|---|---|
| 2026-12-12 17:49 local | icsp_notebook's `.env` last written: 261 bytes, one `ANTHROPIC_API_KEY` line. No writer on record | factory OODA-409's log line 53 (`ls -la .env`), read with `tools/env_calls.py` |
| 19:08:59 | `dispatch: adopt (AD-038-R11), ICSP-012 Part 7` | icsp_notebook commit `c1d20a7` |
| 19:09:30 | `dispatch: enabled true, launchd job ... loaded`, a hand edit of `seldon.yaml` | icsp_notebook commit `24cc6f2` |
| after 19:09:30 | ICSP-012 reports "`seldon go` shows **dispatch: on**" | icsp_notebook ICSP-012 task file line 94 |
| 19:14:28 | the dispatcher's first pass ever: `refused: ANTHROPIC_API_KEY is set`, pass 1; `STUCK`; `notify: sent` | icsp_notebook `logs/seldon_dispatch.log` lines 1 to 6; `seldon_events.jsonl` lines 2951, 2952; commit `e1adf9f` |
| 19:19:30 to 19:39:35 | passes 2 to 6 refused; each prints one line and writes nothing (SEL-022) | the same log |
| 19:34 | Desktop thread FCT-25 registers ICSP-013 for the dispatcher | icsp_notebook commits `ee43751`, `6aeb9e9` |
| 19:34:46 | factory's tick files check-in OODA-409 on seven changes; the refusal is not one of them | factory `state/tick_log.jsonl` line 2101 |
| 19:37:30 | factory's dispatcher launches OODA-409 | factory event `7aeb7b1d` (`dispatch_launched`, task `e9bdcfc9`) |
| 19:38:15 | OODA-409 reads the streak record (passes 5, notified) while looking for why ICSP-013 had not launched | OODA-409's log lines 52, 53 |
| 19:42:27 | factory's tick: the refusal is `aged` (0.47 h against 0.396 h). It files this diagnosis in seldon | `state/tick_log.jsonl` line 2102; `state/tick.json` `age_watch.raised`, `.filed`, `.diagnoses` |
| 19:43:14 | OODA-409 comments the key line out of icsp_notebook's `.env` (`sed -i`) | OODA-409's log line 185 |
| 19:44:36 | the next pass does not refuse; it takes the lease and launches ICSP-001 (`fc546228`) at 19:44:52 | icsp_notebook `.seldon/dispatch.lock`, `.seldon/dispatch_last_pass.json`; commit `c8a7d63` |
| 19:46:03 | OODA-409 rewrites its comment's time; the file's birth time is 19:46:04 | OODA-409's log line 209; `stat` of the file |
| 19:48:50 | seldon's dispatcher launches this diagnosis | seldon `logs/seldon_dispatch.log` lines 7160 to 7166 |
| 19:50:24 | the tick drops the `aged` change: ended `by: machine`, "the dispatcher launched ICSP-001 at 2026-12-13T19:44:55Z" | `state/tick_log.jsonl` line 2103; `state/tick.json` `age_watch.ended[127]` |

The episode ran from 19:14:29 to 19:44:36: 30 min 7 s, six refused passes. It ended 2 min 9 s after this diagnosis
was filed and 4 min 14 s before it launched.

## 2. The mechanism, and its reproduction

In the order a scheduled pass meets it:

1. `scripts/jobs/seldon_dispatch.sh` line 24: `unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN`. The wrapper removes
   an inherited key. It reads `NEO4J_*` names only from the project's `.env` (lines 30 to 41).
2. `seldon/config.py` line 56: `load_dotenv(base / ".env", override=False)`. Every `seldon` command that opens a
   project loads the whole of that project's `.env` into its own process. So the key the wrapper removed comes
   back from the file.
3. `seldon/commands/dispatch.py` lines 1262 to 1272: `D.api_key_present()` reads `os.environ`, and a set variable
   refuses the pass before the lease. Its comment says "an inherited API key". The key here was not inherited.
4. `seldon/commands/dispatch.py` lines 3833 and 3834: a launched session's environment is built without
   `API_KEY_VARS`. So the Claude Code process itself never gets the key. What the refusal protects is the
   worktree: `.env` is linked into it (factory `CLAUDE.md` line 48), so project code run by the session would load
   the key and spend on it.
5. `seldon/core/dispatch.py` lines 849, 850 and 855: the alarm rings on the first pass, because "a key in `.env`
   never leaves by itself". SEL-022 built that after hazbrief-mcp's 17 hours.
6. `seldon/core/dispatch.py` lines 1604 to 1632, `dispatch_state`: "will a registered task here launch without a
   pasted line?" It reads four things: the block loads, `enabled`, no stop file, the launchd job loaded. It does
   not read the key, nor the dispatcher's streak record. `seldon/commands/go.py` line 959 prints its answer as
   `dispatch: on|off`. `seldon dispatch adopt` (`seldon/commands/dispatch.py` lines 1748 to 1825) reads neither.

`tools/reproduce.py`, run on this worktree's code at `8b71f2dc`, in a scratch directory it makes and removes:

```
$ env -u ANTHROPIC_API_KEY PYTHONPATH=. /opt/anaconda3/bin/python docs/evidence/diag011/tools/reproduce.py \
    /Users/brock/GitHub/icsp_notebook/seldon.yaml /tmp/diag011_scratch_a
1. before the config is loaded, api_key_present() = None
2. load_project_config read /tmp/diag011_scratch_a/.env
3. after it, api_key_present() = 'ANTHROPIC_API_KEY'  (the pass refuses)
4. dispatch_state = {'on': True, 'why': 'enabled, launchd job com.brock.icsp-notebook-dispatch loaded'}  (dispatch.enabled in the copied config: True)
REPRODUCED: the reader says on while every pass would refuse
EXIT=0
```

It exits 0 while the reader says `on` over a planted key and 1 once it does not. The planted text is no key.
With `--fixed` the verdict is turned round for SEL-248's own check: 0 only when the pass still refuses and the
reader says `off` naming the variable. On `8b71f2dc` that form exits 1 ("NOT FIXED"), with seldon's own
`seldon.yaml` as with icsp_notebook's.

## 3. Every event of the kind, in every event store on this machine

`tools/key_events.py /Users/brock/GitHub`, over 22 stores:

| store | events | first | last | what |
|---|---:|---|---|---|
| hazbrief-mcp `seldon_events.jsonl` | 180 `dispatch_refused` | 2026-10-31T11:42:57Z | 2026-11-01T04:55:47Z | one per pass, before SEL-022. 17.2 h. No `dispatch_stuck` |
| icsp_notebook `seldon_events.jsonl` | 1 `dispatch_refused`, 1 `dispatch_stuck` | 2026-12-13T19:14:29Z | the same | one per outage, since SEL-022 |
| the other 20 | 0 | | | |

- hazbrief-mcp: "the one-day API key had been added to hazbrief-mcp/.env at 07:40" local; "HB-86 and HB-87R sat for
  17 hours with no alert. Line removed" (factory `friction-log.md` line 24). Its dispatcher had launched tasks for
  two days before that (hazbrief-mcp commits of 2026-10-30 and 2026-10-31). A hand removed the line.
- icsp_notebook: the line was in `.env` the day before the repository had a dispatcher. Its own tasks forbid the
  name: "never read from `.env`", and paid calls use `FSSKG_ANTHROPIC_API_KEY` from a shell (icsp_notebook ICSP-006
  task file line 18). A check-in commented the line out.
- Factory's rule was already written: "No API key is ever ... put in another repository's `.env`" and "Remove the
  key line as soon as its run is over" (factory `CLAUDE.md` lines 40, 41, 48, 49).
- The class register: `kind:refused:api_key_present`, 2 instances in 2 tasks, 2026-10-31 to 2026-12-13, fixes 0,
  cause not stated; `kind:stuck:api_key_present`, 1 instance (`scripts/failure_classes.py lookup api_key_present`,
  register built 2026-12-13T19:50:24Z). SEL-022 predates the register's line and carries none.

## 4. What factory's watch did

- The tick's rule table calls this refusal a hold: "a hold (a stop file, dispatch disabled, a key in .env) ...
  shown on the home page, and raised again by the age watch past its point to look" (factory
  `scripts/coordinator_tick.yaml` lines 280 and 281). So the first tick after the first refusal (19:20:59Z) made
  no fact of it, nor did the two after.
- The class register holds the lessons' disposition of the 2026-10-31 instance: "rule: the dispatcher refuses a
  pass while an API key is in .env (DD-007; factory CLAUDE.md); the refusal is the rule working"
  (`scripts/failure_classes.py lookup kind:refused:api_key_present`).
- The point to look was 0.396 h: the 80th percentile of 60 dispatcher-level episodes that ended with no person
  (`state/age_watch.json` `by_pool.dispatcher`, computed 2026-12-13T13:57:05Z). 53 of the 60 are
  `environment_in_flight`, a wait on a producer's merge window that does clear by itself (`by_category`).
- The first tick past the point was 19:42:27Z. `scripts/age_watch.yaml` lines 174 and 175:
  "A whole-pass refusal is diagnosed at its first look: the dispatcher can launch nothing, so no check-in can run
  there. `always_diagnose_kinds: [dispatcher_refused_every_pass]`". `scripts/age_watch.py` lines 2539 and 2540 apply
  it before the line that holds a kind whose fix is open (2541 and 2542).
- The reason is DN-015-D3's third case: "a whole pass refused (no check-in can run on a dispatcher that launches
  nothing)" (factory DN-015 lines 109 to 118). It was written for factory's own 57-minute refusal of 2026-12-01.
  Here the refusing dispatcher was icsp_notebook's. Check-ins run on factory's dispatcher, which had launched
  OODA-409 five minutes before.
- The task file's words "it is filed in seldon because factory's build queue has not moved since
  2026-12-13T19:13:27Z" are `cannot_launch` (`scripts/age_watch.py` lines 2243 to 2253). OODA-409 found that queue
  holds only dated waits (its RESULT, item 7).
- This is the first diagnosis the rule has filed for any `dispatcher_refused` kind (`state/tick.json`
  `age_watch.diagnoses`: 33 keys, one of this kind).
- The end is recorded `by: machine`, "the dispatcher launched ICSP-001". The act that ended it was a session's
  edit of a file.

## 5. What the count reads for this episode

`tools/refused_rows.py silent_intervals_14d.csv`:

| criterion | n | hours | median h | p80 h | max h | ended by |
|---|---:|---:|---:|---:|---:|---|
| environment_in_flight | 59 | 12.42 | 0.11 | 0.26 | 1.13 | dispatcher (by itself) 44; the tick 9; a Desktop thread 2; a task session 1; a check-in 3 |
| usage_limit | 4 | 31.48 | 7.91 | 13.56 | 13.56 | dispatcher (by itself) 4 |
| database_unavailable | 2 | 0.30 | 0.15 | 0.15 | 0.15 | dispatcher (by itself) 2 |
| parallel_not_opted_in | 1 | 0.94 | 0.94 | 0.94 | 0.94 | dispatcher (by itself) 1 |
| api_key_present | 1 | 0.08 | 0.08 | 0.08 | 0.08 | dispatcher (by itself) 1 |

The one row of this kind: start 19:14:29Z, end 19:19:29Z, 0.083 h, "1 refused passes; end = last refusal + one
poll (no pass log)", ended by "dispatcher (by itself)".

- The true episode is 0.50 h and six passes, and a check-in ended it.
- Since SEL-022 the store holds one refusal for the whole outage. The pass log holds the rest.
- Factory `scripts/silent_intervals.yaml` lines 20 to 28 (`pass_logs`) list eight repositories. icsp_notebook is
  not one. Factory `registry.md` line 9 still says of it "make targets; no seldon dispatcher".
- Whether this row becomes a sample of a point to look was not verified. The points were last computed at
  13:57:05Z, before the episode, and FAC-385 leaves out a wait the watch itself raised (`raised_out` in
  `state/age_watch.json`). If it is taken, it is taken as 0.083 h ended by itself, the first of the three the kind
  needs for a point of its own (`min_samples: 3`).

## 6. Is / is not

| | Is | Is not |
|---|---|---|
| What | a key line in the project's own `.env`, read by seldon's own load of that file | a key inherited from launchd or a shell: the wrapper unsets it |
| Where | hazbrief-mcp (2026-10-31), icsp_notebook (2026-12-13) | the other 7 repositories with a dispatcher job; factory keeps its key in `~/.config/factory/api.env` |
| When it starts | the pass after the line is there: hazbrief-mcp mid-run, icsp_notebook on its first pass ever | at the write of the line; at adoption; at `enabled: true` |
| Who is told, when | the operator's screen, on pass 1 (`notify` is `osascript`) | a machine reader, until the tick's point to look: 0.47 h here |
| What `seldon go` says | `dispatch: on` | the refusal, or the streak record that holds it |
| What ends it | a hand removing the line (hazbrief-mcp); a check-in commenting it out (icsp_notebook) | by itself, ever |
| What the count reads | 0.083 h, by itself | the pass log, where the other five passes are |
| What the raise did | filed a diagnosis, 47 s before the fix | waited for the open check-in, as it does for every other kind |

## 7. Hypotheses, one at a time

1. The key was inherited from the launchd or shell environment. Refuted: wrapper line 24 unsets it;
   `reproduce.py` step 1 reads None before the config is loaded and the variable after.
2. The key reaches the pass through seldon's own load of the project's `.env`. Confirmed: `reproduce.py` steps 2
   and 3; OODA-409's check after its edit (`dotenv_values` no longer holds the name) and the next pass launching.
3. Adoption or `seldon go` could have said so before the first pass. Confirmed that neither does: `reproduce.py`
   step 4, and ICSP-012's "`seldon go` shows dispatch: on".
4. The episode would have cleared by itself. Refuted: no pass changes `.env`; hazbrief-mcp's ran 17.2 h.
5. Nothing was acting on it when the diagnosis was filed. Refuted: OODA-409 had read the streak at 19:38:15Z and
   edited the file at 19:43:14Z. But it met the refusal by chance, following ICSP-013. No fact had named it.
6. No check-in could run, as the rule that filed the diagnosis says. Refuted for this episode: factory's
   dispatcher launched OODA-409 at 19:37:30Z.
7. The count reads the episode as it was. Refuted: 0.083 h by itself against 0.50 h ended by a session.

## 8. Three things read on the way, each stated once

- OODA-409's RESULT says "icsp_notebook's dispatcher unblocked so ICSP-013 launched". The pass of 19:44:36Z
  launched ICSP-001 (`fc546228`, filed 2026-12-02). At 20:00Z it held the lease in phase `gate`. ICSP-013 waits
  behind it.
- OODA-409's log, line 186, holds icsp_notebook's two `NEO4J_*` lines whole: its own `cut -c1-60 .env` printed
  them, and its `sed` replaced only the key's shape. The log is under factory's ignored `logs/`. It holds no
  string of an API key's shape (`grep -c`, 0).
- My first reading of that log used a pattern that stopped at a quote character and printed the last nine
  characters of that password into this session's own log, under seldon's ignored `logs/dispatch/`.
  `tools/env_calls.py` now replaces a value to the end of its line; its re-run shows every value replaced.
