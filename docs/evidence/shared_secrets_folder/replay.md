# What a default would have refused, over five days of sessions

**SEL-320, 2026-12-26.** Every tool call of the 840 worktree transcripts written in the five days before it (35,160 calls, 33,195 of them Bash) was fed to
`seldon.core.controls.refusal` with each folder guarded. No text of a transcript is printed here.

    PYTHONPATH=. python docs/evidence/shared_secrets_folder/replay.py --days 5

## In short

- **`~/.secrets`: 71 calls refused, in 40 transcripts.** 7 read the file, 6 listed the folder, 10 searched the whole disk or home directory, and 48
  would have read nothing there.
- **Two thirds of the refusals are therefore a cost and stop nothing.** That is one call in about 700. So the refusal's words now give the way
  that works.
- **No session needs the default switched off.** The 13 calls that read or listed the folder were one-time work.
- **`~/.config/factory`: 29 refused, 25 of them the same calls.** Only 4 calls are refused for this folder alone.

## `~/.secrets`, the 71 calls

| What the call did | Calls | How it was told |
|---|---|---|
| Read the file's contents | 7 | Factory: a scan of repositories for leaked values (6) and one listing of the names it holds (1) |
| Listed the folder or read its mode | 6 | `ls` or `stat`: factory 5, arnold 1 |
| Searched from `/` or the home directory with `find` | 10 | It would have walked into the folder on its way |
| Only wrote the folder's name | 32 | 29 in a command with a heredoc (one of them names a folder whose name only starts the same); 3 in an argument or a search for the name |
| Was misread by the guard | 16 | See below |

The first two rows and the fourth were sorted by reading each call, masked. The third and fifth were sorted by the word that hit.

**The 16 misread calls** are the guard's known way of reading (AD-038 ADDENDUM 20), which now applies in every project:

- 7: a heredoc of Python holding `tree / "name"`, read as the program `tree` run on `/`.
- 5: `grep -r /Users/... <folder>`, where the pattern is read as a folder to search.
- 3: a glob such as `~/*/seldon.yaml`, which no shell would expand to a hidden folder.
- 1: an `rm -r` on a variable, read as run from `/`.

## By project

| Project | `~/.secrets` | `~/.config/factory` |
|---|---|---|
| factory | 49 | 12 |
| seldon | 6 | 5 |
| critical-thinking-ai | 5 | 5 |
| arnold | 5 | 2 |
| squiddy | 4 | 3 |
| red-green-button | 2 | 2 |

Factory's sessions were already refused `~/.config/factory` in these five days, so its 12 are refusals that happened. The other 17 are new.

## Does any session need to read the folder?

- **The leak scan** (6 calls) compared the file's values with what repositories hold. It was one task. A program that opens the file by itself is still
  not refused, which is the guard's stated limit, so the next scan needs no switch.
- **The listings** were mostly made while the shared settings were designed and built (factory FAC-638, FAC-651). The filing says that code runs
  outside any session.

## What this count cannot say

- Some transcripts of the five days may already have been removed.
- 11 further calls made `refusal` fail, and the tool gate refuses such a call whatever is guarded. That is unchanged.
- The filer's count, 36 calls in 8 sessions, was of calls that name `~/.secrets`. This count also holds searches that reach it without naming it.
