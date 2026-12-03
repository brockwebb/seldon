# SEL-114 Part A step 5: every place the package derives a path from its own location, and its ruling

Read 2026-12-03 with `git grep -n "__file__" HEAD -- "seldon/*.py"` at this branch's base: 42 sites (the task said 43; the grep finds 42, every one below). A
release is code: a site that means "this package's files" (a domain YAML, a template, the recorder plugin, the
package's own modules) reads the release, which is the same commit as the code reading it, and is correct as it was.
A site that means "seldon's checkout" (data that changes without a code change: the model lock, the decision register
the opt-ins are read from, the kit, the ontology event log) reads `seldon.release.source_checkout()`, the `source`
recorded in the release's `RELEASE.json`, and the tree itself when it is not a release (a checkout, a worktree), so
nothing changes before the first promotion. `tests/test_sel114_release_pin.py::test_a_release_reads_the_checkouts_data_from_the_checkout`
runs the four from a copy of the package carrying a `RELEASE.json` and asserts they name the checkout.

| site | what it means | ruling |
|---|---|---|
| `seldon/models.py:180` (`models_home`) | the model lock and registry, `models/` | **checkout**: `source_checkout(...) / "models"`; `repin()` also exports `SELDON_MODELS_HOME` |
| `seldon/core/qc.py:405` (`SELDON_ROOT`) | seldon's register, which every project's parallel opt-in is read from | **checkout**: a release's register is frozen at its commit and would not see a record accepted after it (the 12-01 57-minute case was a change in how this record is read) |
| `seldon/core/adopt.py:38` (`_kit_dir`) | the kit's `seldon.yaml` and the wrapper every plist runs | **checkout** (then its primary, as before) |
| `seldon/commands/ontology.py:267` (`_seldon_repo_dir`) | the ontology event log ingest writes to | **checkout**: a release is read-only and is never written |
| `seldon/paths.py:58` | the `seldon/` package directory | package files: release |
| `seldon/mcp_server.py:43` (`_repo`) | the repository the MCP child runs (AD-038-R3, HEAD) | unchanged: the task excludes the MCP server (follow-up 1 moves it to the promoted release) |
| `seldon/mcp_server.py:140` | `seldon/domain/<name>.yaml` | package files: release |
| `seldon/paper/qc.py:36` | `templates/paper/` beside the package | code-shipped templates, versioned with the code that reads them: release |
| `seldon/paper/copyedit.py:31` | `templates/paper/` | as above: release |
| `seldon/core/controls.py:904` (`enforcing_files`) | the enforcing modules' bytes, for their digest | package files: release (the digest is of the code that enforces) |
| `seldon/core/moving.py:162` | domain YAML | package files: release |
| `seldon/core/gate_plan.py:668` (`RECORDER_SOURCE`) | the gate recorder plugin's source | package files: release |
| `seldon/core/events.py:96` | the store's writer modules, by import | package files: release |
| `seldon/core/decisions.py:48` (`SCHEMA_PATH`) | `domain/decision_register.yaml` | package files: release |
| `seldon/core/project_new.py:55` | `templates/graph_spec/squiddy_graph.yaml` in the package | package files: release |
| `seldon/templates/loader.py:36` | the package's templates | package files: release |
| `seldon/domain/units_vocabulary.py:51` | the package's vocabulary file | package files: release |
| `seldon/core/portfolio.py:191` | domain YAML | package files: release |
| `seldon/commands/link.py:15` | domain YAML | package files: release |
| `seldon/commands/cc.py:99` | domain YAML | package files: release |
| `seldon/commands/handoff.py:32` | domain YAML | package files: release |
| `seldon/commands/artifact.py:18` | domain YAML | package files: release |
| `seldon/commands/session.py:32` | domain YAML | package files: release |
| `seldon/commands/governed.py:32` | domain YAML | package files: release |
| `seldon/commands/docs.py:16` | domain YAML | package files: release |
| `seldon/commands/decision.py:35` | domain YAML | package files: release |
| `seldon/commands/prune.py:31` | domain YAML | package files: release |
| `seldon/commands/task.py:43` | domain YAML | package files: release |
| `seldon/commands/req.py:25` | domain YAML | package files: release |
| `seldon/commands/go.py:601` | domain YAML | package files: release |
| `seldon/commands/dispatch.py:125` | domain YAML | package files: release |
| `seldon/commands/cadence.py:284` | domain YAML | package files: release |
| `seldon/commands/verify.py:328` | domain YAML | package files: release |
| `seldon/commands/verify.py:814` | domain YAML | package files: release |
| `seldon/commands/paper.py:37` | domain YAML | package files: release |
| `seldon/commands/result.py:92` | domain YAML | package files: release |
| `seldon/commands/ontology.py:1623` | the ontology domain YAML | package files: release |
| `seldon/commands/issue.py:25` | domain YAML | package files: release |
| `seldon/commands/init.py:41` | `domain/research.yaml` | package files: release |
| `seldon/commands/dispatch_worktree.py:697` (`_start_claimed`) | the supervisor's `PYTHONPATH` root | the code root by design: the release root when the pass runs one (`supervisor_env`) |
| `seldon/commands/dispatch.py:3055` (`launcher_fingerprint`) | git's commit of the running code | the release's clone answers with the release's commit, unchanged (why a release is a clone and not an export) |
| `seldon/commands/mcp_call.py:98` (`code_line`) | git's commit of the code that answered | unchanged (MCP excluded); works in a clone unchanged |

Line numbers are those before this task's edits.
