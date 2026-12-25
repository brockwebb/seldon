# What the guard would have done to the calls already made, 2026-10-10 to 2026-12-25

**Of 193 calls that signal by name, pattern or search, 8 were held to the session's own processes. The guard lets those 8 through and
refuses the other 185** (about 2.4 a day over all repositories). Another 393 logged calls hold the word `kill`, `pkill` or `killall`
and send no such signal: a `kill` of a pid, a `docker kill`, a search for the word, a note about it. All 393 go through.

| What the call reaches | Calls | Sessions | The rule | Guard |
|---|---|---|---|---|
| Only what the session started | 8 | 7 | Held by `-P`, `-g`, `-F`, a pid given to `ps`, or the session's own `TMPDIR` | all through |
| May reach others | 59 | 44 | A pattern with no path in it (`pytest tests/ -q`), more than one pattern, or a `ps` of everything | all refused |
| Cannot tell | 126 | 85 | Every pattern names a path or a script file. The text does not say whether another session runs it too | all refused |

## What it settles

- **The proposed form stands.** Nothing in the replay needed it wider or narrower.
- **"Cannot tell" is refused.** Those calls name things like `docs/evidence/hb196/tools/rebuild.sh`, probably the session's own. The path
  is the same in every worktree of that repository, and a gate may run it. The guard cannot check that from the text, and the pid can.
- **`kill -0` goes through**, also when a search feeds it. It asks whether a process is there and sends nothing.
- **Three refused calls were careful.** They took each pid from `pgrep` and killed it only if `lsof` put it in the session's own folder. The guard
  does not read that test. The refusal's last line gives them a way: look with `pgrep`, then `kill` the pid.
- **`kill` of what `lsof` finds on a port goes through.** The task names `pgrep` and `ps`, and a port is held by one server. It is stated
  as open in AD-038 ADDENDUM 33.

## How it was read

- `extract.py` reads the stream-json logs of the nine repositories that have any (4,867 logs) and keeps each Bash or Monitor call with one of the
  three words. `replay.py` hands each to `controls.signal_refusal` as text, with the scratch folder and worktree that session had. Nothing was run.
- This task's own session is left out. So are calls made inside a script file, which no log line shows.
- The task states 283 `pkill` or `killall` calls in 116 sessions, by a text match. Counted here once per tool call, 223 calls in 125 sessions hold either
  word, mentions among them. I did not reconcile the two.
- I read every refused call that holds no plain `pkill`, and every call let through that holds a `kill` beside a `pgrep` or `ps`. I found no wrong answer.
- A wider pass took every logged command with the letters `kill` in it anywhere, 1,936 of them. It found no further refusal and no error. The slowest took
  49 ms, on a machine at a load of about 60.
