# SEL-248 hypothesis, written before the change (2026-12-13T20:25Z, base `a31b71e3`)

The task file's hypothesis, copied, with the one place this session decides a reading the task left open.

## Predictions

1. `docs/evidence/diag011/tools/reproduce.py seldon.yaml <scratch>` exits 1 after the change and 0 with `--fixed`:
   step 4 reads `on: False` and the `why` names `ANTHROPIC_API_KEY` and the project's `.env`. Steps 1 to 3 do not
   change: the pass still refuses.
2. On a copy of icsp_notebook's state as it was at 19:38:15Z (its `seldon.yaml`, a planted key line, a streak record
   with `dispatcher:api_key_present`, passes 5, notified, first seen 19:14:29Z): `off`, naming the criterion, the
   passes and the time first seen, with the remedy the pass itself prints.
3. For each repository on this machine with a dispatcher job, read before and after in the same minute: the same
   answer, unless that repository holds a `dispatcher:` streak whose alarm has rung or a key name in `.env` at that
   minute. Named in `replay.md`.
4. A key exported in the caller's shell and absent from `.env` does not change the answer.
5. No value of any variable appears in any output, event or test log.

Refuted by: a repository whose answer changes with no streak and no key name in `.env`; `reproduce.py` still
exiting 0; a value printed. If refuted, stop and report it with the record.

## The one reading decided here: which streak entries make the answer `off`

The task's step 3 says "a `dispatcher:` key in the project's streak record ... gives `on: False`". The before
reading (`before.md`, 20:23Z) found factory holding `dispatcher:environment_in_flight`, passes 1, not notified: a
wait on another project's lease that clears by itself (DIAG-011 section 5: 44 of 59 such episodes ended with the
dispatcher alone). For it the reader's question, "will a registered task here launch without a pasted line?"
(SEL-005), is answered yes. Saying `off` there would be the same kind of wrong answer this task removes, in the
other direction.

Decision: a `dispatcher:` streak makes the answer `off` once its alarm has rung (`notified: true`), the point at which
the dispatcher itself has declared the condition stuck (SEL-022; `advance_stuck`; the threshold is the project's own,
`stuck_threshold`). `api_key_present`'s threshold is 1, so its streak is `off` from the first pass. A streak whose
alarm has not rung leaves the answer `on` and is named in the `why`. Grounding: SEL-022's alarm is the machine's own
judgment of "will not clear by itself"; this reader adopts it rather than adding a second table of criteria.
The key name in `.env` is `off` at once, with no streak: it never clears by itself (DD-007, DIAG-011 condition 1).
