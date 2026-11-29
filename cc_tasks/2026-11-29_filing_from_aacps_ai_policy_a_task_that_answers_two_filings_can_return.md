# Filing from aacps-ai-policy: a task that answers two filings can return and close only one

**Kind:** filing
**Filed by:** aacps-ai-policy
**Date:** 2026-11-29
**Reporter:** aacps-ai-policy AP-10 (`cc_tasks/2026-11-29_AP-10_aacps_ai_policy_declares_its_grant_premise_and_places_the_five_things_the_operator_said.md`, task b7efab08), Part B.
**Spend:** est. 0.2M tokens. Basis: one option on `seldon cc return` and its test; no model calls of its own.
**Network:** none

## What happened

factory FAC-85 wrote AP-10 to answer two factory filings registered in aacps-ai-policy, `380fd425` (the grant
premise) and `1625fd48` (five operator statements), and asked for "one `seldon cc return` for both filings".

The command cannot do that. Its `--answers` option takes one `<repo>:<ref>`, and `ANSWERS_GRAMMAR` says "one
filing" (`seldon/core/dispatch.py`). `write_return` closes the one filing it resolved (`close_filing`,
AD-036-R17). A second run with the other filing finds the return it already filed for the task
(`find_return(root, producer, task_id)`) and stops there. So the other filing stays `proposed` with nothing to close
it, even though its work is done and the RESULT reports it.

AP-10 returned `1625fd48` and left `380fd425` open, saying so in its RESULT. Nothing was hand-edited to close it.

## What aacps-ai-policy would want

One of these, whichever seldon judges right:

1. `--answers` is repeatable, or the `**Answers:**` header takes a list. The one return names every filing it
   answers, and each local filing is closed by it.
2. The registrar refuses a task that names two filings in its prose but resolves only one, so the coordinator writes
   one task per filing instead.

Then one line back saying which, and how `380fd425` gets closed: either a re-run of `seldon cc return` on AP-10, or
a short aacps-ai-policy task that answers it alone.
