# AD-034 ADDENDUM 69: a session loads the plugins its project declares

**Date:** 2026-12-30. **Status:** Accepted. Decided in the task that builds it, SEL-367
(`cc_tasks/2026-12-28_SEL-367_filing_646834be_is_answered_a_dispatched_session_loads_a_declared_list_of_plugins.md`), from factory's filing
`646834be`. The operator may override it afterwards.
**Adds:** AD-034-R82.
**Reads, does not amend:** AD-034 ADDENDUM 02 (what a dispatched session is allowed); AD-035-R6 (one `--settings` per launch).
**Code:** `seldon/core/session_loads.py`; `seldon/core/dispatch.py` (`_load_session_env_config`); `seldon/commands/dispatch.py`
(`_launch_cmd`, `_loads_reading`).
**Tests:** `tests/test_a_session_loads_a_declared_list_of_plugins.py`.
**Evidence:** `docs/evidence/declared_plugins/readings.md`.

## 1. What was wrong

An unattended build loaded whatever the operator had turned on in his chat app. On 2026-12-25 seven plugins arrived that way, with
their hooks, and nobody decided it.

## 2. Prior art

Internal: SEL-254, where a session inherits only the environment names its project lists. *Followed*, with one difference: a name
that is not listed can be withheld, while a plugin can only be turned off by name. External, read 2026-12-30:
code.claude.com/docs/en `settings-reference` (`enabledPlugins`, `syncClaudeAiPlugins`, `disableClaudeAiConnectors`), `plugins/loading`, `mcp`.

## 3. The ruling

**AD-034-R82.** Where a project's `dispatch.session_plugins` names the plugins its sessions may load, each launch shall turn off, for that launch alone, every plugin the CLI lists as installed that is neither named nor built into the CLI, and shall never ask for one that is not installed. Where `dispatch.session_account_servers` is false, the launch shall leave out the servers connected to the operator's account. The launch record shall carry what was declared, and the finish shall record what the session's start record shows loaded undeclared and declared but not loaded, or that it could not be read. Neither the record nor a plugin list that cannot be read shall hold or fail a task. Without the keys nothing changes, and the operator's own settings, plugins and skills are never written.

## 4. What still gets in

- A plugin that arrives between the launch's asking and the session's start. The finish names it; the next launch turns it off.
- Every plugin, when the CLI's list cannot be read. The launch says so and the finish names them.
- The CLI's own plugins, a plugin an organization requires, and any server Anthropic keeps on.
- The operator's plain skills, the skills synced from his account (`anthropic-skills:...`), and the hooks and servers in his own settings.
- An OODA session is launched with the same settings, but has no finish and so no record.

## 5. What to watch

`dispatch_finished` records with a non-empty `session_loads.plugins_undeclared`. Expected: one or two after he turns something on, then
none. **Refuted** if the same plugin is named on two launches that started one after the other.
