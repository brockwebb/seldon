# RESULT: SEL-384, the ring of a task whose model was refused says to get a usable model

1. **The ring now names the refused model and what to do:** "the vendor refused `<model>`, so make a usable model available for the task's role (`seldon models show` names each role's model), then `seldon dispatch redrive <id>`". It says this for `stop_gate_unpassed` and for `session_failed`.
2. **For `stop_gate_unpassed` it adds one clause:** if the kept branch already holds the committed RESULT, `seldon dispatch regate <id>` takes that up instead, with no session.
3. **Everything else stayed the same:** both outcomes without a refused model, and `merge_blocked`, `return_unfiled` and `usage_limit`, with or without one. When a ring is made, and who gets it, did not change.

**Task:** `cc_tasks/2026-12-30_SEL-384_the_ring_of_a_task_whose_model_was_refused_says_to_get_a_usable_model.md`. There were no addenda.
Recall used: seldon:2026-12-29_SEL-373_a_finish_names_every_test_that_went_and_the_model_that_was_refused_RESULT, seldon:AD-034-R10

## Part A

- **The change** is in `held_remedy`, `seldon/core/dispatch.py`. It reads the outcome and the model from the words `_finish_unmerged` writes, and uses `seldon.models.UNAVAILABLE`, which that module could already import. No outcome was added.
- **Why both commands are named (step 2).** The reason does not say whether a RESULT was committed. The regate accepts only a `stop_gate_unpassed` block with a kept tree and a committed RESULT (`regate_candidates`). A redrive of that outcome starts again from main (`interruption.resume_plan` resumes only `interrupted` and `merge_blocked`), so it would not use the kept work. A `session_failed` block cannot be regated, so its ring names the redrive only.
- **The tests** take each reason from `_finish_unmerged` itself, with its writes to the graph and git stood in, so there is no copy of the words to drift. The `return_unfiled` case uses its own writer, `unfiled_block_reason`.

## Evidence

| Check | Result |
|---|---|
| New tests before the change | 9 failed; the 7 that hold today's words passed |
| The task's check (five files) | 70 passed |
| Five more files: others that test the remedy or a refused model, and the unused-import check | 49 passed |

The whole suite was not run.

**Not covered:** a session stopped by the dispatcher (`hard_stopped`, `session_stopped`) whose model was also refused keeps the general words, "clear the cause, then redrive". Its reason still names the model.

**The number to watch:** `dispatch_held` events whose reason holds `model_unavailable`; each `remedy` should name the model. The task knew of none on the record.

**Files changed:** `seldon/core/dispatch.py` and `tests/test_a_refused_model_s_ring_names_the_model.py`, both in Touches.
