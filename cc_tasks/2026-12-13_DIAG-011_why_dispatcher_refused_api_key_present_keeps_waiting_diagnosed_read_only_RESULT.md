# RESULT: DIAG-011. A key line left in a project's own `.env` refuses every pass until a hand removes it. This one lasted 30 minutes and a check-in ended it before this diagnosis launched. `seldon go` said "on" throughout, and factory's watch first treated it as a hold, then diagnosed it

**What keeps producing this kind.** The record holds two episodes, six weeks apart: hazbrief-mcp on 2026-10-31
(17.2 h) and icsp_notebook on 2026-12-13 (30 min 7 s, six passes). Each is an `ANTHROPIC_API_KEY` line left in the
project's own `.env`. The launchd wrapper removes an inherited key, but seldon's own load of the project's `.env`
brings the file's line back, and the pass refuses before anything else (DD-007). The refusal is right, and it
never clears by itself.

This episode: icsp_notebook was adopted for dispatch at 19:08:59Z with the line already there from the day before.
Its first pass ever refused at 19:14:29Z. Factory check-in OODA-409 met the refusal by chance at 19:38:15Z and
commented the line out at 19:43:14Z. The pass of 19:44:36Z launched. This diagnosis was filed 47 s before that
edit and launched four minutes after the episode had ended.

Four readings made it wait, or read it wrongly:

1. **Nothing says so before the first pass.** `seldon go` printed `dispatch: on`, and adoption printed nothing.
   A Desktop thread then registered ICSP-013 for a dispatcher that could launch nothing.
2. **Factory's tick takes a key in `.env` for a hold a person placed.** So three ticks made no fact of it. The
   first fact came at 0.47 h, past a point to look borrowed from waits that do clear by themselves.
3. **The watch diagnoses any whole pass refused.** Its stated reason is that no check-in can run on a dispatcher
   that launches nothing. That holds for factory's own dispatcher. Here the refusing dispatcher was
   icsp_notebook's, and a check-in was already running.
4. **The count reads the episode as 5 minutes that ended by itself.** icsp_notebook's pass log is not in its
   list, and since SEL-022 the event store holds one refusal for the whole outage.

**What I am sure of** (each from a record, in `docs/evidence/diag011/evidence.md`).

- The mechanism, reproduced on main's code in a scratch directory: with the key unset in the environment, the
  config load brings it back from `.env`, the pass check names it, and the reader behind `seldon go` answers `on`
  (`docs/evidence/diag011/tools/reproduce.py`, exit 0).
- The timeline above, from icsp_notebook's pass log and commits, factory's tick log and OODA-409's session log.
- The kind's whole history: 180 refusals in hazbrief-mcp's store, 2 events in icsp_notebook's, none in the other
  20 stores on this machine.
- The rule that filed this diagnosis and the line that calls the refusal a hold, by file and line.
- This is the first diagnosis that rule has filed for any `dispatcher_refused` kind.

**What I am not sure of.**

- Who wrote the line into icsp_notebook's `.env` on 2026-12-12 at 17:49 local, and for what. No record shows it.
  That repository's own tasks forbid the name and take their key from a shell under another name.
- Whether a check-in editing another repository's `.env` is inside its lane. Factory's `CLAUDE.md` says to remove
  such a line when its run is over. I did not judge it, and FAC-435 writes no rule for it.
- hazbrief-mcp's episode was read from its event store and factory's friction log, not from its pass log.
- Whether the count's wrong row becomes a sample of a point to look. FAC-385 may leave it out.
- Whether anything else reads `dispatch_state` and relies on `on`. SEL-248's per-repository replay looks.
- The SFV code below is my reading. It rests on hazbrief-mcp's record; icsp_notebook's does not show the writer.

**The one observation that would settle the rest.** The next time a key name stands in a dispatched repository's
`.env` after SEL-248 and FAC-435 are in use: `seldon go` says `off` and names the variable; the first tick after
the first refused pass carries the fact (predicted within one tick, 0.108 h on this record, against 0.47 h); and
no diagnosis is filed. A `dispatch: on` over a standing refusal, or a diagnosis filed while factory's dispatcher
launches, means a condition is missing here. Sooner and smaller: each task's replay of 2026-12-13.

**SFV class:** kind:refused:api_key_present | sfv: T4

**Failure class:** kind:refused:api_key_present | seen before: 2 (hazbrief-mcp:, icsp_notebook:) | cause: an API-key line left in the project's own `.env` after the run it was for is loaded by seldon's own read of that file once the wrapper has unset any inherited key, so every pass refuses (DD-007) and never clears by itself; nothing says so before the first pass, because the reader behind `seldon go` and adoption does not read it; and factory's tick takes it for a placed hold, so no check-in is told until the dispatcher pool's point to look (record: seldon docs/evidence/diag011/evidence.md sections 1 to 5; seldon/config.py line 56, seldon/commands/dispatch.py lines 1262 to 1272 and seldon/core/dispatch.py lines 1604 to 1632 at 8b71f2dc; factory friction-log.md line 24 and scripts/coordinator_tick.yaml lines 280 and 281 at 4c4142b4) | change: catches its effects | sfv: T4

Why T4, as I read `docs/evidence/fac247/sfv_taxonomy_as_read.md` in factory: "A revision is acknowledged but the
superseded value persists in use." hazbrief-mcp's line was a one-day key whose run was over. Factory's rule says to
remove such a line then, and the line stayed in the file every pass reads. The readers in conditions 1 to 4 are
deterministic code, which the taxonomy's own boundary keeps out of T2, and both filed fixes code them `none`.

Recall used: seldon:2026-12-13_DIAG-010_why_waiting_queue_factory_keeps_waiting_diagnosed_read_only_RESULT, seldon:LESSON-002, seldon:LESSON-003, seldon:LESSON-004

- DIAG-010's RESULT gave the method (lay the wait beside what each pass printed and what each tick did), the form
  of these first lines and the two lists, and the filing helper (`docs/evidence/diag005/tools/file_fix.py`). Its
  condition 3 (the watch writes a session's or a hand's end as the machine's) is seen again here.
- LESSON-002 shaped every `check:` line of the two filed tasks. LESSON-003 named this file. LESSON-004 is why the
  compound reads here are scripts under `docs/evidence/diag011/tools/`.
- Not hits, and read: SEL-022's task file and RESULT (the alarm this kind already has), factory's `CLAUDE.md`,
  DN-015 D3 and D4, FAC-146's page section 7, OODA-409's RESULT and session log.
- The other recall hits were not opened. The held copy of superpowers' `systematic-debugging` in factory-kg was
  not read: `Network: none` gates the call. The installed `diagnosing-bugs` skill was read and followed to its
  phase 3.

Evidence, all under `docs/evidence/diag011/`: `evidence.md` (the timeline, the mechanism and its reproduction,
every event of the kind, what the watch did, what the count reads, the is / is not table, the hypotheses);
`silent_intervals_14d.md`, `.json` and `.csv` (the re-run of `scripts/silent_intervals.py count --days 14` at
2026-12-13T19:56:10Z); `tools/` (seven read-only scripts); `drafts/` (the two tasks as filed).

## The conditions

### 1. A key line in the project's `.env` refuses every pass, and never clears by itself

- `scripts/jobs/seldon_dispatch.sh` line 24 unsets an inherited key. `seldon/config.py` line 56 then loads the
  project's whole `.env`. `seldon/commands/dispatch.py` lines 1262 to 1272 refuse on the variable.
- hazbrief-mcp: 180 `dispatch_refused`, 2026-10-31T11:42:57Z to 2026-11-01T04:55:47Z. "the one-day API key had
  been added to hazbrief-mcp/.env" (factory `friction-log.md` line 24).
- icsp_notebook: `seldon_events.jsonl` lines 2951 and 2952; `logs/seldon_dispatch.log`, six refused passes.
- A launched session's own environment is built without the key (`seldon/commands/dispatch.py` lines 3833 and
  3834). The refusal protects the worktree, where `.env` is linked and project code would spend on the key.
- Where it could have been caught: at the write of the line, by nothing; a hand writes a `.env`.
- **Fix:** none filed for the refusal. Two records call it right (SEL-022's "The guard was right"; the lessons'
  disposition, "the refusal is the rule working"). The line is a hand's to remove.

### 2. Nothing says so before the first pass: `seldon go` and adoption say `on`

- `seldon/core/dispatch.py` lines 1604 to 1632, `dispatch_state`: "will a registered task here launch without a
  pasted line?" It reads four things, and neither the key nor the dispatcher's streak record.
- ICSP-012: "`seldon go` shows **dispatch: on**" (icsp_notebook, its task file line 94), five minutes before the
  first refusal. ICSP-013 was registered for that dispatcher at 19:34Z.
- `reproduce.py`: `{'on': True, 'why': 'enabled, launchd job com.brock.icsp-notebook-dispatch loaded'}`.
- Where it could have been caught: SEL-022, which made the refusal a standing record and did not join it to the
  reader SEL-005 had built.
- **Fix, in seldon:** SEL-248.

### 3. Factory's tick takes the refusal for a placed hold, so its first fact came at 0.47 h

- Factory `scripts/coordinator_tick.yaml` lines 280 and 281: "a hold (a stop file, dispatch disabled, a key in
  .env) ... raised again by the age watch past its point to look".
- `state/tick_log.jsonl` lines 2099 to 2101: no fact at 19:20:59Z, 19:27:54Z or 19:34:46Z. Line 2102: `aged` at
  19:42:27Z, 0.47 h against 0.396 h.
- That point is the dispatcher pool's: 60 episodes, 53 of them `environment_in_flight` (`state/age_watch.json`).
- seldon's alarm rang on pass 1, to the operator's screen (`notify` is `osascript`). OODA-409, filed at
  19:34:46Z, was not told. It found the refusal while asking why ICSP-013 had not launched.
- Where it could have been caught: FAC-188, which sorted the criteria by whether the record showed each clearing
  by itself. This one had no episode under the tick then.
- **Fix, in factory:** FAC-435, step 4.

### 4. The watch diagnoses any whole pass refused, on a reason that holds only for factory's own dispatcher

- Factory `scripts/age_watch.yaml` lines 174 and 175; `scripts/age_watch.py` lines 2539 and 2540; DN-015 D3:
  "a whole pass refused (no check-in can run on a dispatcher that launches nothing)".
- Factory's dispatcher launched OODA-409 at 19:37:30Z (event `7aeb7b1d`). The diagnosis was filed at 19:42:27Z
  and OODA-409 edited the file at 19:43:14Z.
- The branch sits ahead of the line that holds a kind whose fix is open (2541 and 2542). So with SEL-248 and
  FAC-435 open, the next episode of this kind past its point would be diagnosed again.
- Where it could have been caught: FAC-163, by the watch's own header the task that coded D3, which applied its
  third case to every repository.
- **Fix, in factory:** FAC-435, step 5.

### 5. The count reads the episode as 0.083 h that ended by itself

- `docs/evidence/diag011/silent_intervals_14d.csv`, the one `api_key_present` row: "1 refused passes; end = last
  refusal + one poll (no pass log)", ended by "dispatcher (by itself)". The episode was 0.50 h and six passes.
- Factory `scripts/silent_intervals.yaml` lines 20 to 28 list eight repositories' pass logs, not icsp_notebook's.
  `registry.md` line 9 still says "make targets; no seldon dispatcher".
- `state/tick.json` `age_watch.ended[127]`: `by: machine`, "the dispatcher launched ICSP-001". A session's edit
  ended it. DIAG-010's condition 3 is the same reading.
- Where it could have been caught: at adoption. ICSP-012 Part 7 ran in icsp_notebook and could not write
  factory's list; nothing in factory names a dispatched repository it does not read.
- **Fix, in factory:** FAC-435, step 6.

## Is / is not

The full table is `docs/evidence/diag011/evidence.md` section 6. Its lines that matter:

| | Is | Is not |
|---|---|---|
| What | a key line in the project's own `.env`, read by seldon's own load of that file | a key inherited from launchd or a shell: the wrapper unsets it |
| Where | hazbrief-mcp, icsp_notebook | the other seven repositories with a dispatcher job |
| What ends it | a hand removing the line; a check-in commenting it out | by itself, ever |
| What `seldon go` says | `dispatch: on` | the refusal, or the streak record that holds it |
| Who is told, when | the operator's screen, on pass 1 | a check-in, until 0.47 h |
| What the raise did | filed a diagnosis, 47 s before the fix | waited for the open check-in, as for every other kind |

## Hypotheses, one at a time

1. The key was inherited from launchd or a shell. Refuted: the wrapper unsets it; `reproduce.py` step 1.
2. It reaches the pass through seldon's own load of `.env`. Confirmed: `reproduce.py` steps 2 and 3; the next
   pass launched once the line was a comment.
3. Adoption or `seldon go` could have said so first, and neither does. Confirmed: `reproduce.py` step 4.
4. The episode would have cleared by itself. Refuted: no pass changes `.env`; hazbrief-mcp's ran 17.2 h.
5. Nothing was acting on it when the diagnosis was filed. Refuted: OODA-409 was, though by chance.
6. No check-in could run. Refuted for this episode: factory's dispatcher had launched one five minutes before.
7. The count reads the episode as it was. Refuted: 0.083 h by itself against 0.50 h ended by a session.

## Not filed, and why

- **DD-007, or how `.env` reaches a pass.** Loading no key from `.env`, or linking a `.env` without its key into a
  worktree, would change what dispatch may spend on. That is a rule of his, and both records call the refusal
  right. A diagnosis does not move it.
- **A machine reader for seldon's alarm.** Factory's tick already reads the streak record. FAC-435 makes it a
  fact at first read. seldon needs no change for it.
- **Adoption or `--enable` refusing.** SEL-248 adds a line, not a stop: the pass already refuses.
- **arnold's row of factory's `registry.md`** says "no seldon dispatcher", yet a job
  `com.brock.arnold-dispatch` is installed and the count lists its pass log. Seen, not checked. FAC-435's read
  error will name any dispatched repository the count does not read; it does not check the registry's wording.

## Three things for the next check-in to read, none asking anything of him

- OODA-409's RESULT says ICSP-013 launched. The pass of 19:44:36Z launched ICSP-001 (`fc546228`, filed
  2026-12-02) and at 20:00Z held the lease in its gate. ICSP-013 waits behind it.
- OODA-409's session log, line 186, holds icsp_notebook's two `NEO4J_*` lines whole. Its own command printed
  them. The log is under factory's ignored `logs/`. It holds no string of an API key's shape.
- My first read of that log printed the last nine characters of that password into this session's own log, under
  seldon's ignored `logs/dispatch/`: a redaction pattern stopped at a quote character. The pattern is corrected
  (`docs/evidence/diag011/tools/env_calls.py`), and nothing committed holds any value. The same password is in
  clear in icsp_notebook's `.env` on this disk, so neither log widens who can read it.

## Earlier work on this kind, which fixes no condition named above

- SEL-022 (seldon, 2026-11-01, closed) gave this refusal its alarm and its once-per-outage record.
- FAC-385 (factory) leaves a wait the watch itself raised out of a point's samples. It bears on condition 5's
  last question only.

## Fixes already filed by others

- none

## Filed

- seldon: cc_tasks/2026-12-13_SEL-248_seldon_go_and_adoption_say_when_every_pass_will_refuse_the_on_off_read.md
- factory: cc_tasks/2026-12-13_FAC-435_another_repository_s_whole_pass_refused_goes_to_the_check_in_and_not_t.md

## About the two filed

- **SEL-248** (seldon task `656ef337`, est. 0.4M, `Exclusive: no`). `dispatch_state` says `off`, with the
  reason and the remedy, when the dispatcher's streak record holds a whole-pass refusal or the project's `.env`
  sets an API-key name. Adoption and `project new --dispatch` print the same line. Names only, never a value. Its
  check is `reproduce.py --fixed`, which passes only when the pass still refuses and the reader says `off` for
  the key. One premise waits `at: launch` for this branch to merge, because registration refused it as false.
- **FAC-435** (factory task `6e82e0ea`, est. 0.7M, `Exclusive: no`). Three changes with one replay of
  2026-12-13: a `dispatcher:api_key_present` streak is a fact for the check-in at the first tick that reads it;
  the always-diagnose rule applies to factory's own dispatcher, and another repository's whole pass refused takes
  the ordinary path; icsp_notebook's pass log is counted, its registry line corrected, and a dispatched
  repository with no pass log listed is a read error. It moves no point to look and adds no stop.
- Both lines say `change: catches its effects`. Neither removes the key line, so neither launches ahead of other
  work, and neither should: the kind has two episodes in six weeks.
- Each draft was read by factory's `touches_lint` (OK) and `failure_classes.parse_line` before it was filed.
  Registration printed that the estimates are 2.19 and 3.83 times the build class's median actual (183k). They
  stand as filed: each names the task of its own shape as its basis.
- Neither is built, so no hypothesis here has been tested beyond the reproduction. Each task's replay is its
  first test. FAC-435 changes the scripts that FAC-385, FAC-391, FAC-404 and FAC-407 also change; its step 1 says
  to read those first.

## Not done, and not mine to do

- No code, configuration or other task's file was changed. No `.env` was read for a value, written or restored.
- icsp_notebook's key line stays commented out, as OODA-409 left it. Its tasks take their key from a shell under
  another name, so nothing here needs the line back.
- Nothing is asked of him.

## Checks

Run from this worktree, 2026-12-13T20:11Z to 20:14Z, on the commits that hold the evidence and this file:

- `sh -c "ls cc_tasks/*DIAG-011_*_RESULT.md"`: exit 0, this file.
- `sh -c "! git diff --name-only main... | grep -v -E '^(cc_tasks|docs|handoffs)/|^seldon_events[.]jsonl$' | grep -q ."`:
  exit 0. The branch changes only `docs/evidence/diag011/` and this file.
- `coordinator_tick.py verify-diag ... --home seldon --root /Users/brock/GitHub/factory`: first run exit 1. It
  refused two lines of prose I had put under `## Fixes already filed by others`, which holds list lines only. The
  prose is now under its own heading. Second run, exit 0: "2 new task(s): OK" (SEL-248 400k, FAC-435 700k) and
  "1 cc_tasks/ file(s) changed: OK" (this file).
- `squiddy.secret_scan` over the 14 files this branch commits: exit 0.

No test suite was run: the branch holds no code of seldon's. `reproduce.py` was run five times in scratch
directories under `/tmp`, each removed by the script.

## Spend

295,920 tokens at Part A's `part_complete` record (wall 1,271 s) against an estimate of 450k: 66 percent.
