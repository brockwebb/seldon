# SEL-254: which `.env` names each project's dispatched sessions inherited before this change (names only)

Read 2026-12-14 by `/tmp/sel254_names.py` (python-dotenv `dotenv_values(...).keys()`, the parser
`seldon.config.load_project_config` loads the file with), over every `~/GitHub/*/seldon.yaml`. No value was read
into the output, printed or kept. Before SEL-254 every one of these names, in a project with a `dispatch:` block,
reached every dispatched session of that project except `ANTHROPIC_API_KEY` and `ANTHROPIC_AUTH_TOKEN`, which refuse
the pass (DD-007).

| project | dispatch | `.env` names |
|---|---|---|
| aacps-ai-policy | enabled | none |
| ai-readiness-kg | enabled | none |
| critical-thinking-ai | enabled | none |
| factory | enabled | none |
| hazbrief-mcp | enabled | CENSUS_API_KEY |
| icsp_notebook | enabled | FSSKG_ANTHROPIC_API_KEY, NEO4J_PASSWORD, NEO4J_USERNAME |
| seldon | enabled | NEO4J_PASSWORD, NEO4J_USERNAME |
| squiddy | enabled | OPENALEX_API_KEY |
| arnold | block, not enabled | ARNOLD_ANALYTICS_DSN, CENSUS_API_KEY, NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER, POLAR_ACCESS_TOKEN, POLAR_CLIENT_ID, POLAR_CLIENT_SECRET, POLAR_REDIRECT_URI, POLAR_REFRESH_TOKEN, POLAR_USER_ID, ULTRAHUMAN_AUTH_TOKEN, ULTRAHUMAN_USER_EMAIL |
| federal-survey-concept-mapper | none | ANTHROPIC_API_KEY, CENSUS_API_KEY, OPENAI_API_KEY |
| slosh-pipe (and its three `-wt-` copies) | none | ANTHROPIC_WORKSPACE_ID, ANTRHOPIC_KEY |
| usai-harness | none | USAI_API_KEY, USAI_BASE_URL |

Other projects with a `seldon.yaml` hold no `.env` names.

Two readings the decision rests on:

1. **slosh-pipe spells its key `ANTRHOPIC_KEY`.** A denylist of key names, or a pattern a person would write for
   "an Anthropic key" (`ANTHROPIC.*KEY`), misses it. That is sudoers(5)'s argument for `env_reset` over `env_delete`
   seen on this machine. Under the `.env` allowlist it is withheld without anyone predicting its spelling.
2. **Who reads what from the environment.** icsp_notebook's `kg/conflict_api_client.py` line 98 reads its key from
   `os.environ` only (no dotenv load in `kg/`), so withholding the name from the session's environment is what keeps
   it from a dispatched session. hazbrief-mcp's `src/hazbrief/config.py` loads its own dotenv files, so its sessions
   read `CENSUS_API_KEY` from the linked `.env` whatever the environment holds. Seldon's `tests/conftest.py` reads the
   Neo4j pair from the environment (`resolve_neo4j_credentials`), so seldon declares that pair.
