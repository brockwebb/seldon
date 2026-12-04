The built-in `secondary_sweep` prompt now asks AD-020-R1's question, so the ruling has a machine consumer. The prompt is in `seldon/commands/audit_dispatch.py` `_system_prompt_for`, and the `seldon_audit` MCP tool and `audit-dispatch` both use it. The question is asked in the ruling's words, "Where does the reader commit to an answer or a prediction before being told?". Its findings are tagged `[prediction]`, and the prompt says the lens is reported and never blocks a section. The four earlier lenses are unchanged. AD-020-R1's register record now names the prompt and its test as its consumer, through a pending `seldon decision amend` that drops `review_only: none`. Issue `8adc41a5` is resolved, with trace links to this task.

# RESULT: SEL-118, the secondary_sweep fallback prompt carries AD-020-R1's prediction lens

Recall used: seldon:AD-033-R6. Its closed list is why the amend sets `consumer` and removes `review_only` (`review_only: null`), rather than changing the reason. The other hits (AD-020, AD-020-R1, AD-037-R4, the SEL-109 RESULT and the FRICTION-001 RESULT) were read and did not change the approach. FRICTION-001's `__wrapped__` note applies only to the MCP tool's tests, and the new tests call `_system_prompt_for` directly.

Spend: 74,630 tokens at Part A's `part_complete` (estimate 0.2M). Wall time 202.7 s. One Part. This task has no addendum (a glob for `*SEL-118*ADDENDUM*` found none). Network: none.

## Part A

1. **Read.** I read AD-020 ADDENDUM 01 (AD-020-R1, line 35), its register record `00502_seldon-ad-020-r1_accept.yaml` (`review_only: none`, reason "no consumer yet, Issue 8adc41a5"), and AD-033-R6 (record 51). I also read `_system_prompt_for` and its two callers: `audit_dispatch.py:50` and `mcp_server.py:2062`, which is the `seldon_audit` tool. Last, I read `tests/test_mcp_audit.py`.
2. **Test first.** I added two tests to `tests/test_mcp_audit.py`:
   - `test_secondary_sweep_prompt_asks_ad020r1_prediction_lens` checks four things: the ruling's question verbatim, the `[prediction]` tag, the four earlier lenses by name, and the words "report" and "never block".
   - `test_other_gate_prompts_do_not_carry_the_prediction_lens` enforces the task's "Not to do" for the other four gates.

   On the base commit, the first test failed: `1 failed, 1 passed`, with an AssertionError on the question. The second test passed there, as it should.
3. **Prompt.** I added the lens to the `secondary_sweep` built-in in AD-020-R1's wording. The prompt also carries the addendum's account of what the lens reports: where the reader is asked to commit before the answer is given, and which sections state conclusions the reader was never asked to reach first. A comment cites AD-020-R1 and AD-037-R4. No other gate's prompt changed, and no gate or tier was added.
4. **Consumer.** I ran `seldon decision amend seldon:AD-020-R1 --changes <file> --decided-by cc:ba8227a9`, with receipts for this task file and the new test. It wrote `docs/decisions/register/pending/00001_6863c373d6972359_seldon-ad-020-r1_amend.yaml`, which sets `consumer: [seldon/commands/audit_dispatch.py, tests/test_mcp_audit.py]` and `review_only: null`. Replay drops the key when its value is null (`seldon/core/decisions.py:818`). That is AD-033-R6's form: a record that names a consumer carries no `review_only`. `seldon decision check` reports `register: clean`. No numbered record was edited by hand. The record is numbered when it reaches main.

   I resolved Issue `8adc41a5-61d8-424e-a567-c98898b1df2c` (open → resolved) with these links:
   - `REMEDIATED_BY ba8227a9`
   - `VERIFIED_BY tests/test_mcp_audit.py::test_secondary_sweep_prompt_asks_ad020r1_prediction_lens`
   - `CHANGES seldon:AD-020-R1`
5. This RESULT.

AD-020's base note and ADDENDUM 01 were not edited. ADDENDUM 01's "Code not yet carrying it" paragraph is now out of date. It stays as written, because committed notes are not edited in place (AD-036-R7). This RESULT and the register amend record the change.

## Acceptance

- `python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest tests/test_mcp_audit.py -q -p no:cacheprovider`: 20 passed.
- `tests/test_mcp_audit.py` together with `tests/test_decision_register.py` at `-n 6`, run with the pending amend in place: 53 passed.
- `test -f` this RESULT: passes.
