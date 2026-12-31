# Every place in `seldon/` that makes a Neo4j driver or reads its password (SEL-383, step 1)

Searched on 2026-12-30, before the change, with
`grep -rnEi 'GraphDatabase|NEO4J_(PASS|USER|URI)|"password"|resolve_neo4j_cred' seldon` over `*.py`, `*.yaml`, `*.sh`
and `*.toml`, then `grep -rlni 'neo4j_pass\|bolt://' seldon` over every file.

| Place | What it does | Made-up password | Now |
|---|---|---|---|
| `config.py`, `get_neo4j_driver` | the shared driver; every other command calls it | no, since SEL-371 | unchanged |
| `config.py`, `resolve_neo4j_credentials` | reads the variables, gives no default | no | unchanged |
| `commands/ontology.py`, `_get_neo4j_driver` | made its own driver, for `ingest`, `sync`, `sync --all`, `list` | **yes** | calls `get_neo4j_driver` with the address from `NEO4J_URI` |
| `commands/init.py`, `initialize_project` (`seldon init`, `seldon project new`) | made its own driver | **yes** | calls `get_neo4j_driver` with the address it resolved |
| `commands/init.py`, the `.env` it writes | a commented line, `# NEO4J_PASSWORD=password` | **yes, once uncommented** | `# NEO4J_PASSWORD=`, as `.env.example` has it |
| `core/dispatch.py`, the evidence environment's allowed names | names the variables, reads no value | no | unchanged |

The new tests before the change: `red_sel383.txt`.
