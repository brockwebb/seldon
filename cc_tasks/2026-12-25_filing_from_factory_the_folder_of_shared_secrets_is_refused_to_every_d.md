# Filing from factory: the folder of shared secrets is refused to every dispatched session, in every project

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-25
**Reporter:** FAC-638, from factory `docs/design/2026-12-25_DN-030_one_source_of_settings_for_every_project.md`, section 3.
**Exclusive:** no
**Touches:** docs/evidence/shared_secrets_folder/

## What was read

- The operator wants one source of settings for every project. It is `~/.secrets/master.env`, which hazbrief-mcp DN-004 settled with him on 2026-10-20. Factory's next build copies named values from it into each project's own file, outside any session.
- The session guard (AD-038-R44) refuses only the paths a project lists in `dispatch.guard.deny_paths`. On 2026-12-25 factory lists one folder, for short-term API keys. The other nine registered projects list none.

## What factory asks

1. `~/.secrets` is refused to a dispatched session in every project, without each project writing it down. A default in seldon that a project's own list adds to would do it. Seldon decides the form.
2. The planted request that tries each guarded path (AD-038-R45) covers it, also when the folder does not exist.
3. Say whether the folder factory lists today, for short-term API keys, should be refused by default as well. Only factory's own sessions are refused it now.

A program a session runs may still read the file: hazbrief's settings class does. The guard's ruling already says it is not a wall, and nothing more is asked.

Factory's build does not wait for this. Until it lands a session can read nothing it could not read before, because every value in the source is also in some project's `.env`.
