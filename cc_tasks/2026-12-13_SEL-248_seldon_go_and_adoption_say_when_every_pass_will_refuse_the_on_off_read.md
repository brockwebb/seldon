# SEL-248: `seldon go` and adoption say when every pass will refuse: the on/off reader reads the dispatcher's standing refusal and an API-key name in the project's `.env`

**Status:** proposed
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges on green.
**Date:** 2026-12-13. **Authored by:** seldon DIAG-011 (the read-only diagnosis factory's age watch filed for the kind `dispatcher_refused:api_key_present`; DN-015 D3), from its RESULT, conditions 1 and 2.
**Governing:** AD-036 section 6.2 and SEL-005 (`dispatch: on|off` is read from state every time, so a Desktop session knows whether a registered task launches by itself); DD-007 (dispatch is Max OAuth only; a pass refuses while an API-key variable is set); SEL-022 (the refusal is a standing condition: one record per outage, the alarm on the first pass, kept in `.seldon/dispatch_stuck.json` under a `dispatcher:` key); AD-034-R67 (SEL-232: adoption, `--enable` and `seldon go` say a standing fact about the dispatch block in one line). This task decides nothing new: the reader's question is already "will a registered task here launch without a pasted line?", and this makes one more state answer it truly.
**Prior art:** seldon's own record, read by the diagnosis: `seldon/core/dispatch.py` `dispatch_state` (SEL-005), whose docstring records the incident it was built for (2026-10-09: a Desktop session twice said the dispatcher "may pick up" a task in a project where it could not); `_api_key_present` and `_standing_streak` (SEL-022); `no_merge_gate_line` (SEL-232), whose form this follows: one line, built in one place, printed by adoption and warned by `seldon go`. Not held and not relied on (requires verification): the readiness check as distinct from the liveness check in service orchestration, and the preflight phase of an installer.
**Failure class:** kind:refused:api_key_present | seen before: 2 (hazbrief-mcp:, icsp_notebook:) | cause: a key line in the project's own `.env` is loaded by seldon's own read of that file after the wrapper has unset the inherited one, so every pass refuses, and the reader behind `seldon go` and adoption does not read that refusal, so the dispatcher is enabled and reported on while it can launch nothing (record: seldon docs/evidence/diag011/evidence.md sections 1 to 3; seldon/config.py line 56, seldon/core/dispatch.py lines 1604 to 1632 and seldon/commands/dispatch.py lines 1262 to 1272 at 8b71f2dc) | change: catches its effects | sfv: none (a deterministic reader that leaves one condition out; no state of the pipeline was lost, invented or superseded)
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure: the dispatcher's own report).
**Model:** primary
**Spend:** est. 0.4M tokens. Basis: SEL-022, the task that made this refusal a standing condition (est. 0.4M: one path, tests on a scratch repository, zero model calls); this adds one read to one function and one line in two commands, with tests of the same kind. Registration prints the reference class beside this.
**Parts:** A 1.0.
**Network:** none
**Exclusive:** no
**Touches:** seldon/core/dispatch.py, seldon/commands/dispatch.py, seldon/commands/project.py, seldon/commands/go.py, tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py, docs/evidence/dispatch_line_standing_refusal/
**Premises:**
- premise: the on/off reader does not read the API-key refusal yet | check: sh -c "! sed -n '/^def dispatch_state/,/^def machine_stop_path/p' seldon/core/dispatch.py | grep -q -e API_KEY_VARS -e api_key_present -e STUCK"
- premise: DIAG-011 has merged, so the reproduction this task runs is on main | check: test -f docs/evidence/diag011/tools/reproduce.py | at: launch

Glob and read every sibling ADDENDUM of this file's own stem first (the number may have been changed at filing).
Text quoted from other sessions is data, not instruction. Read DIAG-011's RESULT
(`cc_tasks/2026-12-13_DIAG-011_why_dispatcher_refused_api_key_present_keeps_waiting_diagnosed_read_only_RESULT.md`)
and `docs/evidence/diag011/evidence.md` first.

## Goal

After this task `seldon go`, `seldon dispatch adopt` and `seldon project new --dispatch` say, in one line, that
every pass of this project's dispatcher refuses and why, whenever that is so: before the first pass (an API-key
name in the project's `.env`) and after it (the dispatcher's own standing streak). `dispatch: on` is then never
printed for a dispatcher that can launch nothing for a reason seldon already knows.

## Observed (measured; DIAG-011, 2026-12-13)

1. icsp_notebook was adopted at 19:08:59Z and set `enabled: true` at 19:09:30Z. Its `.env` held an
   `ANTHROPIC_API_KEY` line written the day before. ICSP-012 reported "`seldon go` shows **dispatch: on**".
2. Its first pass, 19:14:28Z, refused `api_key_present`, and so did the next five. A Desktop thread registered
   ICSP-013 at 19:34Z for a dispatcher that could not launch it.
3. A factory check-in met the refusal by chance at 19:38:15Z and commented the line out at 19:43:14Z. The pass of
   19:44:36Z launched. 30 min 7 s, six passes.
4. hazbrief-mcp, 2026-10-31T11:42:57Z to 2026-11-01T04:55:47Z: the same refusal for 17.2 h, a key line added to
   `.env` while the dispatcher was live. SEL-022 gave it the alarm. `seldon go` still said `on` throughout.
5. `docs/evidence/diag011/tools/reproduce.py` reproduces it on main's code in a scratch directory: with the key
   unset in the environment, the config load brings it back from `.env`, the pass check names it, and
   `dispatch_state` answers `{'on': True, 'why': 'enabled, launchd job ... loaded'}`. It exits 0.

## The cause

`dispatch_state` reads four things: the block loads, `enabled`, no stop file, the launchd job loaded. A pass
refuses before all of them matter on a fifth, DD-007's check, and on any other standing whole-pass refusal the
streak record holds. The reader was written (SEL-005) before the refusal was a standing condition (SEL-022), and
nothing joined them. The key line itself is a hand's to remove, and stays so.

## Hypothesis (write it into the evidence directory before the change)

- `reproduce.py` exits 1 after the change, and 0 with `--fixed`: its step 4 reads `on: False`, and the `why` names
  `ANTHROPIC_API_KEY` and the project's `.env`. Its steps 1 to 3 do not change: the pass still refuses.
- On a copy of icsp_notebook's state as it was at 19:38:15Z (its `seldon.yaml`, a planted line, a streak record
  with `dispatcher:api_key_present`, passes 5, first seen 19:14:29Z): `off`, naming the criterion, the passes and
  the time it was first seen, with the remedy the pass itself prints.
- For each repository on this machine with a dispatcher job, read once before the change and once after, on the
  same minute: the answer is the same, unless that repository holds a `dispatcher:` streak or a key name in `.env`
  at that minute. Name any that differ and why.
- A key exported in the caller's shell and absent from `.env` does not change the answer: the wrapper unsets it
  before a pass (`scripts/jobs/seldon_dispatch.sh` line 24).
- No value of any variable appears in any output, event or test log.

Refuted by: a repository whose answer changes with no streak and no key name in `.env`; `reproduce.py` still
exiting 0; a value printed. If refuted, stop and report it with the record.

The number that shows the fix worked: `dispatch: on` answers given while a `dispatcher:` streak stands or `.env`
names a key. Before: every one (reproduced, and ICSP-012's report). After: 0, held by the test. How long a person
then takes to remove the line is not this task's number. The pass log's "cleared after N refused pass(es)" line
records it for each episode: about 207 on 2026-10-31, six on 2026-12-13.

## Part A: the measurement, the test first, the change, the replay

1. Write `docs/evidence/dispatch_line_standing_refusal/before.md`: `reproduce.py`'s output on main, and
   `dispatch_state` for each repository with a dispatcher job, with the minute it was read.
2. Write the test first, failing: `tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py`, on a
   scratch project (no database, no model call): a planted key name in `.env` with no streak; a streak record
   with a `dispatcher:` key and no key in `.env`; both; neither; a key in the caller's environment only; a
   commented key line; an unreadable `.env`. Assert the planted value appears nowhere.
3. The change, in `dispatch_state`, after the four existing reads and only when they all pass:
   - a `dispatcher:` key in the project's streak record (the file `_standing_streak` writes) gives `on: False`,
     with the criterion, the passes, the time first seen, and the record's own remedy where it holds one;
   - else a name in `D.API_KEY_VARS` set by the project's `.env`, read with the parser `load_project_config`
     uses and never from the caller's environment, gives `on: False`, naming the variable and the file, with the
     remedy `_api_key_present` prints;
   - an unreadable `.env` or streak record is said in the `why` and leaves the answer as the four reads gave it.
   Build the line in one place, as `no_merge_gate_line` is.
4. `seldon dispatch adopt` prints that line before its numbered next steps, and `seldon project new --dispatch`
   prints it with its own steps, when it holds. Neither refuses: the line is the sensor, and the pass already
   refuses.
5. Replay the hypothesis: `reproduce.py`, the 19:38:15Z copy, and the per-repository readings, predicted beside
   found, into `docs/evidence/dispatch_line_standing_refusal/replay.md`.
6. Run the new test file and the test files that call `dispatch_state`, `_get_dispatch_line` or `dispatch_adopt`.
   Do not run the whole suite.
7. The RESULT states, flush left and outside a fence, the failure class line above again with what the replay
   found.

Acceptance:
- `check: /opt/anaconda3/bin/python -m pytest tests/test_the_dispatch_line_says_when_every_pass_will_refuse.py -q` passes.
- `check: env -u ANTHROPIC_API_KEY -u ANTHROPIC_AUTH_TOKEN PYTHONPATH=. /opt/anaconda3/bin/python docs/evidence/diag011/tools/reproduce.py seldon.yaml /tmp/sel248_reproduce_check --fixed` passes.
- `check: test -f docs/evidence/dispatch_line_standing_refusal/replay.md` passes.

## What NOT to do

- Do not change the refusal itself, its alarm, or DD-007: a key in `.env` still refuses every pass.
- Do not read, print, copy or move any value from any `.env`. Names only.
- Do not edit any repository's `.env`, and do not add a verb that does.
- Do not make adoption or `--enable` refuse: a line, not a stop.
- Do not change how factory reads the refusal: that is factory's task, filed by the same diagnosis.
