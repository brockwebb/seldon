# Does the reason, note or description you give a task reach the store?

SEL-354, 2026-12-28. Every option of `seldon task` and every MCP task tool that takes free text. "Probed" means run against a scratch project and looked for in its event store; "read" means read in the code; "tested" names the test file.

## `seldon task`

| Option | Reaches the store | How it was checked |
|---|---|---|
| `create --description` | Yes, `description` | tested, `test_task_lifecycle.py` |
| `close --note` | **Now yes, `closing_note`.** Before SEL-354 it was printed and lost | tested, `test_a_closing_note_is_kept.py` |
| `withdraw --reason` | Yes, `terminal_reason` | tested, `test_task_lifecycle.py` |
| `supersede --reason` | Yes, `terminal_reason` | read; same function as `withdraw` |
| `update --reason` with `--state withdrawn`, `superseded` or `blocked` | Yes, `terminal_reason` or `block_reason` | tested, `test_sel008_cross_project_waits_and_block_reason.py` for `blocked`; the others read |
| `update --reason` with any other `--state` | No, and the command is refused with an error | probed |
| `update --reason` with `--kind` or `--dispatch` and no `--state` | **No, dropped in silence.** `--claimed-by` is dropped the same way | probed: exit 0, neither text in the store |
| `precede --reason`, `chain --reason`, new edge | Yes, `reason` on the edge | probed |
| `precede --reason`, `chain --reason`, edge already recorded | **No.** It prints "already recorded" and does not say the reason was not stored | probed for `precede`; `chain` read, same function |

`list`, `number`, `show`, `unprecede`, `unwait` and `wait-on` take no such text.

## MCP task tools

| Argument | Reaches the store | How it was checked |
|---|---|---|
| `seldon_task_create` `description` | Yes, `description` | read; same function as the CLI |
| `seldon_task_close` `note` | **Now yes, `closing_note`.** Before SEL-354 it was returned and lost | tested, `test_a_closing_note_is_kept.py` |
| `seldon_task_update` `note`, `state='completed'` | **Now yes, `closing_note`.** Before, returned and lost, as its description said | tested, same file |
| `seldon_task_update` `note`, any other state | No. The answer now says `note (not stored)` | tested, same file |
| `seldon_task_update` `reason`, `state='blocked'` | Yes, `block_reason` | tested, `test_sel008_cross_project_waits_and_block_reason.py` |
| `seldon_task_update` `reason`, any other state | No, and the call is refused with an error | probed |
| `seldon_task_withdraw` `reason` | Yes, `terminal_reason` | tested, `test_task_lifecycle.py` |
| `seldon_task_supersede` `reason` | Yes, `terminal_reason` | read; same function as withdraw |
| `seldon_task_precede`, `seldon_task_chain` `reason`, new edge | Yes, `reason` on the edge | read; same function as the CLI |
| the same, edge already recorded | **No**, as for the CLI | probed for `seldon_task_precede` |

`seldon_task_list`, `seldon_task_number`, `seldon_task_unprecede`, `seldon_task_unwait` and `seldon_task_wait_on` take no such text.

## Left as they are

The two silent drops are different changes. A reason on an existing edge needs a decision: replace what the edge holds, or refuse. A reason with no `--state` needs a refusal, not a place to store it.

## Why a property of its own

`terminal_reason` is declared in `seldon/domain/research.yaml` as why a task was withdrawn or superseded, and `plan_task_transition` refuses it for every other state. In seldon, one place reads it back: `seldon_task_list` prints it as `reason:`. In factory, one diagnosis script copies it into a timeline (`docs/evidence/diag032/tools/task_timeline.py`). Neither would break on a completed task that held one, but the declared meaning would be false for it, and a later reader could take the task for withdrawn. `closing_note` leaves it true.
