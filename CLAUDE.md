# Seldon — Research Operating System

The graph is the mind. The agents are the hands. Vision and the guaranteed properties (-ilities): `README.md`.

Orient with `seldon go`; it lists every command and MCP tool from the code. Every gate (`cc register`, `verify`,
`handoff`, the dispatcher, the hooks) states its own rule when it refuses; this file does not repeat them.

## Environment

**Neo4j credentials are in `.env`.** CC: you have the password. Load it with `dotenv` or read `.env` directly. Do NOT skip Neo4j-dependent tests. Do NOT ask for the password. Run the suite via python-dotenv: `python -m dotenv -f .env run -- python -m pytest tests/ -v`. Do NOT use `source .env && pytest` — line 4 of `.env` does not `source` cleanly in zsh, so the credentials go unresolved (recorded in `cc_tasks/2026-09-02_snapshot_artifacts_verify_RESULT.md`), and every DB test then fails, not skips, unless `SELDON_TESTS_ALLOW_NEO4J_SKIP=1` excuses the tier (`tests/conftest.py`). Passing `NEO4J_PASSWORD` explicitly also works. Tests that need a sibling checkout or squiddy installed are listed in `README.md`.

**Python:** Seldon is pip-installed in the active environment; `seldon` is on PATH.

**MCP default project:** `SELDON_DEFAULT_PROJECT=/path/to/project` in the `seldon-mcp` env block of
`claude_desktop_config.json`; `seldon_go` without `project_dir` falls back to it.

**A new consumer project is one command (SEL-019).** `seldon project new <path> [--graph <name>] [--dispatch
--enable]` runs init, hooks, environment, `dispatch adopt`, plist load and, with `--graph`, `squiddy init`. Never
start a consumer repository's work before it has run there. The consumers made this way or by hand: squiddy,
hazbrief-mcp, aacps-ai-policy, factory (SEL-020, the first made by the command alone). A consumer whose Desktop writes
are not seldon's layout declares `desktop_commit.paths` in its `seldon.yaml` (factory does).

**Filing into another repository (AD-036-R12).** Register a task file written into another repository's `cc_tasks/`
in the same step: `seldon cc register --project <that repo> --allow-untracked <file>`, which commits it. An
unregistered filing dirties that tree, and its dispatcher then refuses every task.

**Review findings are Issues (SEL-021, factory F-010).** File each one as `--type review_finding` with `found_in`
in the graph of the repository that fixes it. Trace it to its fix, its test and any decision it changes, and check
with `seldon issue orphans`. See `docs/conventions/review_findings.md`.
