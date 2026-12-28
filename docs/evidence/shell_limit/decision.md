# A dispatched session's shell calls may run five minutes by default (SEL-353)

**Decided 2026-12-28: `dispatch.session_shell_timeout_s`, 300 in seldon's own `seldon.yaml`.** The launch passes it to
the session as `BASH_DEFAULT_TIMEOUT_MS`. Where the key is absent nothing changes. The CLI's ten-minute maximum is not
raised, and the key refuses a value above it.

## 1. The setting works

`try_setting.sh`, CLI 2.1.358, two calls on `claude-haiku-5-5`, the same 20-second command in each:

| `BASH_DEFAULT_TIMEOUT_MS` | what the call returned | log |
|---|---|---|
| 5000 | `Exit code 143`, `Command timed out after 5s` | `with_5s_limit.log` |
| absent | `slept` | `without_limit.log` |

Prior art: Claude Code's headless page names the variable and uses 300000 as its example (held,
`factory/corpus/inbox/claudecode_headless_docs.md:130`).

## 2. What the stopped calls needed

277 calls in 197 sessions stopped at the two-minute default in the 14 days to 2026-12-27T23:00Z. `needed.py` pairs each
with the later calls of its session, `classify.py` sorts them (`classify.txt`; every call in `cases.tsv`).

| reading | calls |
|---|---|
| ended when run again in the foreground | 40 |
| ended when started detached | 56 |
| a fixed wait of 90 s or more, which ends by its own text | 46 |
| **shown to end** | **142** |
| run again and only timed out again | 1 |
| cannot be told | 134 |

How long the 142 can have needed at most: 124 within five minutes, 134 within 400 s, 139 within ten minutes. "At most" is
the two minutes a call had plus the whole of its later run; for a wait, the length its text asks for.

**How far to trust it.**

- I read 37 of the 277 by hand (random, seed 353). Of 16 sorted as ended by a later run, one had not been shown to end
  (case 136), and at least three times were wrong (55, 113, 136). So the counts are good and single times are rough.
- Of 16 sorted as "cannot be told", at least two had in fact ended (12 and 78, each under another form of the
  command). None was shown to hang; one was waiting on a stuck test (200).
- A session that stops asking says nothing about whether the call would have ended, so 134 stays 134.

## 3. Why five minutes

| limit | covers, of the 142 | a call that never ends holds its session |
|---|---|---|
| 2 min (now) | 0 | 2 min |
| 5 min | 124 (87%) | 3 min longer |
| 10 min | 139 (98%) | 8 min longer |

- Told calls ended 142 times in 143, so leaving the default alone is not supported.
- **Cost.** One call in 143 was not shown to end. At that share, three more minutes each is about six minutes over the
  14 days. If every call that cannot be told had hung (135 of 277), it is 6.8 hours at five minutes and 18 hours at ten.
- Ten minutes buys 15 more calls for more than twice that worst case. A call that needs longer can still ask for up to ten.

**What it may not fix.** 37 of the 46 waits were written to last 90 to 120 seconds, just under the limit, and were stopped
because of what ran before or after them. Sessions told of a five-minute default may write waits of just under five. The number below would
show it.

## 4. The number to watch

Among sessions with a timed-out call, the share with a second one: 71 of 229 (31%) in all repositories. The other is the
median length of a session. `baseline.py` prints both by CLI version (`baseline.txt`).

| CLI 2.1.358 | sessions | with a timeout | with a second | median length |
|---|---|---|---|---|
| seldon (limit set from its next release) | 58 | 26 | 4 (15%) | 35 min |
| the other repositories (not set) | 318 | 107 | 35 (33%) | 18 min |

**Refuted if** that share, or the median length, is not better in the 14 days after the release that carries this.

- **Compare on one CLI version only.** If the version has moved, compare seldon with the repositories that have not set
  the key, over the same days.
- **Seldon alone cannot settle it in 14 days.** It starts at 4 of 26, so one or two sessions either way decide the share.
  All repositories together had 133 sessions with a timeout on this version, enough to see a fall by half, so the reading
  is worth most if factory and the others set the key too.
- To read it: run factory's `count.py` for the new window, then `baseline.py` on its output.
