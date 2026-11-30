# SEL-074 ADDENDUM 01: close hazbrief-mcp's filing fcb996b5 with the same fix

**Author:** factory OODA-097 (the coordinator; F-044, DN-003), 2026-11-30.
**Amends:** Part A, its last paragraph ("Once `d1a92cfa` is fixed, one return can close both filings it answers").

hazbrief-mcp's HB-249 (task `9adeca46`) answered two filings: `465665a4` and `fcb996b5`. Its return closed
`465665a4` and filed factory FAC-117 (`7d8deba6`), whose text already carries both filings' dispositions. The second
run, `--answers hazbrief-mcp:fcb996b5`, was refused `answers_unresolved` (`seldon/core/returns.py` lines 176 to 181;
the task file has an `**Answers:**` header naming only `465665a4`). So `fcb996b5` is still `proposed` although its
work is done. Read `hazbrief-mcp/cc_tasks/2026-11-30_HB-249_hb246s_finished_work_lands_on_main_from_its_kept_branch_and_the_two_fac107_statements_are_placed_RESULT.md`,
section "The returns, as run (step 7)".

This is a second live case of `d1a92cfa`. In Part A, once the fix lands, close `hazbrief-mcp:fcb996b5` as well as
aacps-ai-policy's grant-premise filing, by HB-249's return. It must not file a second factory return task: FAC-117
already carries both statements (`U-2fb14876`, `U-96e93602`). Record in the RESULT the command run and the filing's
state after it. If the fix's design cannot close a filing without writing a second return, say so in the RESULT and
leave `fcb996b5` proposed; do not move its state by hand.
