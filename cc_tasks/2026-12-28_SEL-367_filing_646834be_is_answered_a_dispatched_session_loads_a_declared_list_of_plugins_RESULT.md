# RESULT: SEL-367, a session of seldon's loads only the plugins it declares, and a finish names any other

**Date:** 2026-12-30. **Outcome:** done, Parts A and B.

**Once this is merged and released, seldon's sessions load five named plugins, the CLI's own seven, and none of the servers connected to
the operator's account.** In a trial with seldon's own launch settings, plugins went from 39 to 12, skills from 223 to 72 and servers from 44 to 2.

**None of the operator's settings, plugins or skills changed in the trials.** Three small state files the CLI rewrites were rewritten: two sync
stamps and one of its own plugin's. I read those as normal and went on.

**What still gets in:**

- a plugin that arrives in the second between the launch's asking and the start. The finish names it, and the next launch turns it off;
- every plugin, if the CLI's list cannot be read. The launch says so and the finish names them;
- his plain skills, the skills synced from his account (`anthropic-skills:...`, 17 in the start record), and the hooks in his own settings.

**First call: 30,374 tokens with the list, 43,168 without, 30% fewer.** That is on Haiku. The primary model's saving will differ and was not measured.

Recall used: seldon:2026-12-14_SEL-254_filing_531b869c_is_answered_a_key_under_a_name_seldon_does_not_list_is_not_inherited_by_a_dispatched_session_RESULT, seldon:AD-035-R6, seldon:LESSON-003

**Failure class:** none (no class holds what a session loads from the account)

## What was found

- **`--settings` turns off any plugin by name for one launch,** synced or from his own settings, with its skills, hooks and servers.
- **There is no "only these" form.** So the launch asks the CLI what is installed (0.7 s) and names each plugin that is not on the list.
- **One setting leaves out all the account's servers.** The context manager's server stays.
- **The tool gate already refused calls to those servers,** with `Network: none` and with an allowlist that does not name them. Sessions could
  see his calendar's tools, but not use them.

Details, the three trials and the counts: `docs/evidence/declared_plugins/readings.md`.

## What was built

- **`dispatch.session_plugins`** lists plugin ids. **`dispatch.session_account_servers: false`** leaves the account's servers out. Without
  them nothing changes. A value that cannot be honoured is refused when the file is loaded.
- **The finish** carries `session_loads`: what loaded undeclared, and what was declared and did not load. It holds no task. It is judged by the
  list the session was launched with, so this task's own finish carries none.
- **Seldon's list:** `fixing-a-fault`, `short-form-reports`, `superpowers`, `wintermute`, `pyright-lsp`. `fixing-a-fault` is also held as a plain
  skill and both names are called, so both stay. `wintermute` and `pyright-lsp` were kept out of doubt: no session here called the first
  in 14 days, and the second's use cannot be counted.
- **The decision:** AD-034 ADDENDUM 69, AD-034-R82, with its pending record.

## Checked

- 30 new tests: 27 failed before the change, 3 hold what must not change. All pass now.
- 16 neighbouring test files on the launch, the finish, the configuration and the release: 318 passed, 1 skipped. The whole suite was not run.
- The release at `fe63db74` loads `seldon.yaml` with the new keys, so merging it does not stop the dispatcher.

- `seldon prior-art verify` on the addendum was not finished: it re-runs every receipt of AD-034 and I stopped waiting at five minutes. The
  addendum adds no receipt of its own; its outside sources are the vendor's pages. I removed the 111 lines that run left in the query log.

**Files outside Touches:** `seldon/core/session_loads.py` (new, holds the rule), `seldon/commands/dispatch_worktree.py` (one call, so a parallel
launch records its list), `docs/design/AD-034_ADDENDUM_69_a_session_loads_the_plugins_its_project_declares.md`.

**Not covered:** the OODA session gets the same settings but has no finish, so nothing records what it loaded.

**The number to watch:** finishes whose `session_loads.plugins_undeclared` is not empty. One or two after he turns something on is expected. The
same plugin on two launches in a row means the turning off does not work.

## For factory

**The filing is answered for seldon. Factory's own sessions change only when it adds the keys.**

1. Wait for a release of seldon that holds this change: `grep -q "def launch_settings" ~/.seldon/releases/<the running release>/seldon/core/session_loads.py`.
   Before that release the keys do nothing.
2. Add under `dispatch:` in factory's `seldon.yaml`:

   ```yaml
   session_plugins:
     - fixing-a-fault@synced
     - short-form-reports@synced
     - superpowers@claude-plugins-official
     - wintermute@wintermute
     - pyright-lsp@claude-plugins-official
   session_account_servers: false
   ```

3. **Check two things first.** My counts by plugin are for all repositories together, so run `docs/evidence/declared_plugins/used.py` (in seldon) for
   factory's own. In the 14 days, single sessions also called `mattpocock-skills` (two), `food-log` (one) and the account's `fsskg` server (one).
   I did not look up which repositories they were in.
4. **`session_account_servers` is all or none.** A repository whose tasks name `claude_ai_fsskg` in a Network header should leave it unset.
5. An id is `<name>@<where it comes from>`, as `claude plugin list --json` prints it. The CLI's own (`@builtin`) are refused in the list,
   because they always load.
