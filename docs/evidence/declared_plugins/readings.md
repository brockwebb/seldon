# What one launch can say about plugins and the account's servers (SEL-367)

Read and tried 2026-12-30 on CLI 2.1.358. Vendor pages: code.claude.com/docs/en `settings-reference`, `plugins/loading`, `mcp`,
`headless`, `env-vars`.

**One launch can turn off any plugin by name, whoever turned it on, and can leave out all of the account's servers. There is no
"only these" form for plugins.**

## Plugins

| Question | Page | Tried |
|---|---|---|
| Does `enabledPlugins` in `--settings` turn off a `@synced` plugin for that launch alone? | Yes: `false` for its id; `--settings` reaches "this session only" and outranks user, project and local settings | Yes, 19 of them, with their skills, hooks and servers |
| One the operator's own settings turn on? | The same rule | Yes, 8 of them |
| Is there an "only these" form? | None found: no wildcard, no list. A key that is not named keeps its lower-ranked value | Not tried |
| A plugin his organization requires | Loads whatever the settings say | None here |

So a plugin that arrives tomorrow is on until it is named. The launch therefore asks the CLI what is there
(`claude plugin list --json`, 0.7 s; it also lists synced plugins that a plugin of the same name hides) and names each one. The CLI
syncs in the background as it starts, so one can still arrive between the asking and the loading. The finish's record is for that.

`true` for a plugin that is not on disk is not used: the pages describe enabling as a request to fetch it.

The seven `@builtin` plugins are part of the CLI version the model lock pins, and do not come from the account. They are left on.

**`syncClaudeAiPlugins: false`**, from the page only: it stops downloading and loading every synced plugin, and "in user or managed
settings, it also moves them to `~/.claude/plugins/.trash/`". Given in `--settings` it is not said to move them. It would also
drop the two synced plugins in use, so it was not needed and not tried. Neither was `syncClaudeAiSkills`.

## The account's servers

- **`disableClaudeAiConnectors: true` leaves all of them out,** and may stand in any settings, `--settings` included. Tried: 9 before, 0
  after. The context manager's server and Wintermute's stayed.
- `deniedMcpServers` blocks single ones by name. There is no "only these" here either. A server passed with `--mcp-config` is unaffected.
- **The tool gate already refuses them.** `controls.network_refusal` refuses any `mcp__*` call when the header is `none`, and under
  an allowlist unless it names that server. Run on the calendar's `create_event`: refused under `none` and under
  `code.claude.com`, admitted under `claude_ai_Google_Calendar`. So turning them off removes the listing, not a live hole.

## The trials

Three `claude -p` calls on Haiku 5.5, each in an empty folder, about $0.014 in all.

| | Nothing named | The list by hand | The list as seldon's launch writes it |
|---|---|---|---|
| Plugins (7 are the CLI's own) | 39 | 12 | 12 |
| Skills | 223 | 72 | 72 |
| Servers | 44 | 2 | 2 |
| SessionStart hooks | 3 | 2 | 2 |
| Tools | 107 | 52 | 52 |
| **First call, tokens in** | **43,168** | **30,374** | **30,374** |

**12,794 tokens fewer on the first call, 30%.** On Haiku. The primary model has a larger window, and the skill listing is cut to a share
of the window, so its saving will differ. It was not measured.

## Nothing of his moved

`~/.claude/settings.json`, `plugins/` and `skills/` were listed and hashed whole (75,820 files) before and after the trials. No file was
added or removed, and no setting, plugin or skill changed. Three small state files were rewritten: the time stamp of the last sync
(`.last-complete-round`), the synced list of marketplaces (`.marketplaces.json`) and the CLI's own `store/cc-plugin-agents-md_builtin-*.json`.
The first two also carry the start time of the session that did this work, before any trial.

## What sessions used

`used.py`, all repositories, the 14 days to 2026-12-30: sessions that called a plugin's skill or server at least once.

| Plugin | Sessions, by skill or tool | In seldon |
|---|---|---|
| `short-form-reports@synced` | 45 | 1 |
| `fixing-a-fault@synced` | 32 | 4 |
| `superpowers@claude-plugins-official` | 10 `test-driven-development`, 9 `systematic-debugging` | 3, 2 |
| `wintermute@wintermute` | 3 `search`, 1 `stats` | 0 |
| `mattpocock-skills@synced` | 1 `diagnosing-bugs`, 1 `resolving-merge-conflicts` | 0 |
| `food-log@synced` | 1 | 0 |
| The account's `fsskg` server | 1 | 0 |

`fixing-a-fault` is also held as a plain skill (`~/.claude/skills`), and that name was called in 140 sessions, 39 of them in seldon. The two texts
differ in wording. Among the skills and task files read, only `fixing-a-fault` and `short-form-reports` are named by their plugin name.
`pyright-lsp` has no skill and cannot be counted this way.
