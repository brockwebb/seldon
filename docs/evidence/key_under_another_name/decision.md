# SEL-254 decision: what a dispatched session inherits from the project's `.env`

Answers filing `531b869c` (factory OODA-421). Governing: DD-007 (dispatch runs on Max OAuth only), AD-036-R17 (the
guard's design is seldon's). Task: `cc_tasks/2026-12-14_SEL-254_filing_531b869c_is_answered_a_key_under_a_name_seldon_
does_not_list_is_not_inherited_by_a_dispatched_session.md`.

## 1. The cause, as found

`seldon.config.load_project_config` (line 56) loads the project's `.env` into the dispatcher's own process
(`load_dotenv(..., override=False)`). `seldon/commands/dispatch.py` `_run` built the child's environment from that
process's (`_session_env(os.environ)`) and dropped only `API_KEY_VARS` (`seldon/core/dispatch.py` line 1013 before
this change: `ANTHROPIC_API_KEY`, `ANTHROPIC_AUTH_TOKEN`), the network allowlist and the board token. Every other
`.env` name reached every dispatched session. icsp_notebook's `FSSKG_ANTHROPIC_API_KEY` (its `.env` line 8 since
2026-12-14T03:00:50Z) reached ICSP-021's and ICSP-022's sessions. A guard whose list is narrower than what it guards.

## 2. Prior art read, and what each says

- **sudoers(5), `env_reset` with `env_keep` (and `env_delete`).** A privileged child starts from a reset environment
  and inherits only an allowlist of names (`env_keep`); `env_delete` is the denylist form, applied when `env_reset` is
  off. `env_reset` is sudo's default because a denylist misses the next dangerous name.
- **OWASP Secrets Management Cheat Sheet, "Environment variables".** A secret in a process's environment is
  inherited by every child it starts; scope secrets to the process that needs them.
- **systemd.exec(5), `PassEnvironment=`.** A unit inherits from the manager only the variable names it lists; the
  default passes none.

All three are the same rule: inheritance of the parent's environment is an allowlist, declared by the thing that
needs the name, and empty by default.

## 3. The decision

**Allowlist for the layer a project writes; denylist as a second layer for the one it does not. Strip, not refuse.**

1. **`.env` layer: `env_reset` + `env_keep` (implements sudoers(5) and systemd's `PassEnvironment=`).** Every name the
   project's `.env` sets (read with python-dotenv's `dotenv_values`, the parser that loaded it into the dispatcher)
   is withheld from a dispatched session unless `dispatch.session_env_keep` in the project's `seldon.yaml` names it.
   The default is an empty list: nothing passes by default. The survey (`survey.md`) shows why an allowlist and not
   a list of key names: slosh-pipe's key is spelled `ANTRHOPIC_KEY`, which no denylist written in advance matches.
2. **The dispatcher's own environment: `env_delete` (sudoers(5)'s denylist form).** A name in the dispatcher's
   environment that no `.env` set (launchd's, or a shell's on a hand-run pass, where the filing says icsp's key lived
   before 2026-12-14) is withheld when it matches a pattern in `dispatch.session_env_withhold`, default
   `anthropic.*(key|token|secret)` (re.search, case-insensitive), unless kept. **Departs from** a full `env_reset` of
   that layer: it holds what the CLI and the session's tools need to run at all (`PATH`, `HOME`, `TMPDIR`, the
   locale, the SSH agent socket, the Max OAuth credential) and is written by seldon's own launchd job
   (`scripts/jobs/`), which already unsets `API_KEY_VARS`; an allowlist there would be a list of the machine's
   ordinary variables that breaks the session when it misses one. The pattern does not match `CLAUDE_*` (the Max
   OAuth token DD-007 runs on), the model lock's `ANTHROPIC_DEFAULT_*_MODEL` ids, or `ANTHROPIC_BASE_URL`.
3. **Strip, not refuse.** sudoers(5) and systemd both start the child without the name; neither refuses to run. A
   project-named key is a project's own credential for its own interactive work, so a pass that refused on it would
   stop the whole queue for a key no session will see. `API_KEY_VARS` keep DD-007's refusal unchanged (`api_key_present`
   refuses the pass before any claim) and are stripped in `_run` as before.
4. **How a project declares a dispatched paid run.** It lists the name in `dispatch.session_env_keep`. That line is in
   the file an operator reads, reviewed in a diff. `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN` are refused there at
   load: DD-007 has no per-project opt-out. A project that keeps a key under another name has declared, in its own
   config, that its dispatched sessions may spend against it; that is the project's and the operator's choice to
   make on the record, which the filing's section 2 asked seldon to make possible.
5. **Names only, never values.** The session log gets one line, `seldon session_env: withheld <names> ...; passed on
   purpose by dispatch.session_env_keep: <names>`, only when a name is withheld or kept. Not an `=== ... |` header
   (the session-segment readers split on those) and not JSON (the stream readers skip it). No event carries it.

## 4. What a session's environment now holds

The dispatcher's environment, minus: `API_KEY_VARS`; the network allowlist (re-set from the task); the board token;
`PYTHONPATH` and the release markers (SEL-114); every name the project's `.env` sets that `session_env_keep` does not
name; every name matching `session_env_withhold` that `session_env_keep` does not name. Then seldon's own additions
(the headless flag, `SELDON_SESSION_ID`, the model lock's ids, the primary checkout's path, the board token minted for
it).

## 5. What it does not cover, said plainly

- **The `.env` file itself.** `dispatch.worktree_links` links `.env` into every worktree by default (FRICTION-002), so
  a process in the session that loads it itself (python-dotenv, pydantic-settings, seldon's own
  `load_project_config`) reads the key from the file. This change governs inheritance, which is what the filing
  reports and what icsp_notebook's client depends on (`kg/conflict_api_client.py` line 98 reads `os.environ` only).
  A project whose code loads its `.env` itself and holds a paid key there should keep that key out of the `.env` the
  worktree links, or drop `.env` from its `worktree_links`.
- **The merge gate's command** (`dispatch.gate_command`) runs in a gate worktree under the dispatcher's environment,
  not in a session; it is unchanged.

## 6. Effect on consumers (from `survey.md`)

- icsp_notebook: `FSSKG_ANTHROPIC_API_KEY`, `NEO4J_PASSWORD`, `NEO4J_USERNAME` withheld. A grep of its Python finds no
  reader of the Neo4j pair; if its sessions need it, it declares `session_env_keep: [NEO4J_USERNAME, NEO4J_PASSWORD]`.
- squiddy: `OPENALEX_API_KEY` withheld; it declares the name if its dispatched sessions call OpenAlex with the key.
- hazbrief-mcp: `CENSUS_API_KEY` withheld from the environment; its config loads its own dotenv files, so it reads the
  key from the linked `.env` as before.
- seldon: declares `NEO4J_USERNAME`, `NEO4J_PASSWORD` (its check lines and stop gate run the Neo4j tier, which reads
  them from the environment).
- Every other dispatched project has no `.env` names: no change.
