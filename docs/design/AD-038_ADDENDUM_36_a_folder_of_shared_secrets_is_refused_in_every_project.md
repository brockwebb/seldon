# AD-038 ADDENDUM 36: a folder of shared secrets is refused in every project

**Date:** 2026-12-26. **Status:** Accepted. Decided in the task that builds it, SEL-320
(`cc_tasks/2026-12-26_SEL-320_filing_68103a00_is_answered_the_folder_of_shared_secrets_is_refused_to.md`), from factory's filing `68103a00`. The
operator may override it afterwards.
**Amends:** AD-038-R44 (Amendment 36.1). No new ruling. AD-038-R45 is unchanged: it already tries every guarded path.
**Code:** `seldon/core/guard_defaults.yaml` (new), `seldon/core/controls.py` (`default_deny_paths`, `guard_paths`, `_reason`, `guard_controls`),
`seldon/commands/dispatch.py` (`try_limits`).
**Tests:** `tests/test_shared_secrets_are_refused_by_default.py`. **Evidence:** `docs/evidence/shared_secrets_folder/`.

## 1. Why

- Factory keeps the settings that projects share in one file, `~/.secrets/master.env`. Code copies named values into each project's own file, so a
  session needs its project's copy and never the source.
- The guard refused only what a project listed. Of eleven registered projects one listed anything, so ten could forget and nothing said so.

## 2. Prior art

### External

- **Fail-safe defaults** (Saltzer and Schroeder 1975, already the ground of ADDENDA 24, 31 and 33): protection should not depend on each party
  remembering to ask for it. *Followed.*
- saved receipt: 789183e7eaf4b1d0

  The hits it printed are about access to data in general. None is about a default list that a project adds to.

### Internal

- ADDENDUM 33 section 4 rejected a per-project list for the signal rule, because "one that forgot the key would have no guard". *Followed:* the same
  reason, for paths.
- Factory FAC-144 put its folder of short-term keys in its own list, after finding that a session could read it. *Followed*, for every project.
- `seldon/core/gate_defaults.yaml` is how seldon already ships a default as a file. *Followed.*
- saved receipt: bf2de134145f5aa0
- saved receipt: ec597a845609bad6

## 3. The ruling, as amended

<a id="AD-038-R44-SEL-320"></a>Amendment 36.1, of AD-038-R44: The session guard refuses the folders seldon lists in `seldon/core/guard_defaults.yaml` to every dispatched session, in every project, with nothing written in the project's `seldon.yaml`. They are `~/.secrets` and `~/.config/factory`. A project's own `dispatch.guard.deny_paths` and `dispatch.hive.secrets_dir` add to that list; no key shortens it. A default file that cannot be read or names no folder is refused when the configuration loads. The refusal says whether seldon's list or the project's named the folder, and gives the ways to write about it and to search for its name. The guard stays what R44 says it is, a stop to a session's ordinary reach and not a wall: a program a session runs can still read the files.

## 4. What was decided, and why

- **The folder of short-term keys is in the default too.** Only factory's tools use it. In five days four calls were refused for that folder alone,
  and all four were factory's.
- **No key switches the default off.** The replay found no session that needs it. A switch nobody needs is one more way to have no guard.
- **The refusal carries the way that works.** Of 71 calls the default would have refused for `~/.secrets`, 32 only wrote its name (`replay.md`).
- **Two planted calls run at once.** The default adds 64 child processes before a launch. Two at a time took half as long, and four at a time was
  tried and loaded the machine (`plants.md`).
- **`try_limits` in the dispatcher now goes through the sessions port**, as a pass does. Production still gets the real probe. Tests that did not ask for
  the real probe no longer start a process for each planted call.
- **Rejected: narrowing how the guard reads a command.** 16 of the 71 were misread, for example a `grep` pattern taken for a folder. That is a change
  to the guard's reading with its own risk, and it is named in the RESULT.

## 5. What this does not cover

- **What R44 already leaves open:** a path built in a variable or an interpreter, and a program that opens the file by itself.
- **The board's secrets directory** is still refused only where a project declares `dispatch.hive`, which five of the eleven do.
- **A session launched by hand**, which has no tool gate.

## 6. What it should do, and what would refute it

About 14 refusals a day on `~/.secrets` across all projects at the replay's rate, most of them followed by the same work done with Write or Edit. It is
wrong if a session ends blocked because it needed the folder. Then the folder is not one that no session needs, and the list is what changes.

## 7. How it is undone

Remove a line from `guard_defaults.yaml`, or revert the SEL-320 commits. No stored record needs changing.
