# SEL-136: the Network header holds the MCP resource tools

**Status:** proposed
**Author:** REVIEW-012 (a dispatched session that did not write the reviewed code), 2026-12-04, from its findings record.
**Repo:** seldon. L4: commit on the task branch; the dispatcher merges.
**After:** 2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625
**Found in:** seldon:docs/reviews/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625/review.md#F-04
**Failure class:** none (lookup of tests/test_sel115_network_gate.py: no class holds it) | seen before: first | cause: the gate recognises MCP by tool-name prefix only (record: seldon/core/controls.py:922) | change: removes the cause
**Governing:** AD-038-R44 as amended by AD-038 ADDENDUM 24 (SEL-115: the tool gate holds the Network header).
**Prior art:** Saltzer and Schroeder 1975 (complete mediation: every access to an object is checked, so a second name for the same reach must be checked too); Claude Code's tool list (`ReadMcpResourceTool` and `ListMcpResourcesTool` take a `server` argument and reach that MCP server).
**Spend:** est. 150k tokens.
**Network:** none
**Framework layer served (DN-005 §5 rule 1):** none (machine infrastructure).
**Exclusive:** no
**Touches:** seldon/core/controls.py, tests/test_sel136_mcp_resource_tools.py, docs/reviews/2026-12-04_REVIEW-012_review_1389_changed_lines_of_seldon_code_merged_since_6eb24625/
**Parts:** A 1.

REVIEW-012 F-04 is major and was confirmed by probe on 2026-12-04. `network_refusal` (`seldon/core/controls.py:929`) recognises MCP only by the `mcp__<server>__<tool>` name (`mcp_server`, `:922`). So `ReadMcpResourceTool` and `ListMcpResourcesTool` are admitted under a `none` header: `network_refusal({"tool_name": "ReadMcpResourceTool", "tool_input": {"server": "x", "uri": "a"}}, [])` is `None`. No planted control in `_NETWORK_PLANTS` tries them, so the controls report the gate whole.

## Part A: the MCP resource tools are MCP calls to the gate

1. Write the red tests first in `tests/test_sel136_mcp_resource_tools.py` and run them red on this code. Each case is a `network_refusal` call:
   - `ReadMcpResourceTool` and `ListMcpResourcesTool` under `none`: refused, naming the server from `tool_input["server"]`;
   - the same tools with their server on the allowlist: admitted;
   - `ListMcpResourcesTool` with no `server` (it lists every server): refused under any list.
2. Fix:
   - In `network_refusal`, read these two tool names as MCP calls keyed on `tool_input["server"]`. Keep the tool names as named constants beside `MCP_PREFIX`.
   - Add `none_mcp_resource` and `listed_mcp_resource` plants to `_NETWORK_PLANTS`.
   - Update any test that pins the plant count or the spellings.
3. Run the tests green. Then run the SEL-115 tests and the full suite.

**This task may not:** change the Network header's grammar (REVIEW-012 F-09 records that as a new decision), widen what any header admits, or touch another repository.

Acceptance:
- `check: python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/ -q -p no:cacheprovider -k "sel136 or sel115"` passes.
