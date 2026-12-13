# SEL-246: one real launch's caller against factory's unit

Run 2026-12-13 at about 17:06 UTC from this task's worktree (branch `worktree-fluttering-humming-micali`), with `seldon.yaml`'s `recall.context_command` set to factory's `scripts/context_manager.py launch`, by `real_launch.py` (beside this file): `python -m dotenv -f .env run -- python -P docs/evidence/context_manager_callers/real_launch.py <worktree>`. No session is started: it runs the dispatcher's own call (`_context_for_launch`), the record `dispatch_launched.context` carries, the prompt head, the `--settings` hooks `_session_settings` builds, the placed reader as the CLI would run it, and the `recall_pushed` payload the finish writes. The log directory is `/tmp/sel246_real/logs` in place of `logs/dispatch`.

The unit read the registers under `~/GitHub` (its `repos_root`), that is the primary checkout's, so it still lists `seldon:LESSON-001`: this branch's LESSON-004 and the supersession of LESSON-001 reach it when this branch merges. The call took 10.8 s while this task's test files ran beside it (8.6 s alone, the hand run at step 1); the timeout is 30 s.

Exit: 0.

## The launch event's `context` field

Wall time of the call: 10.77 s.

```json
{
 "context_command": "/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager.py launch",
 "session_log_dir": "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9",
 "exit": 0,
 "wall_s": 10.752,
 "source_ids": [
  "seldon:LESSON-001",
  "seldon:LESSON-002",
  "seldon:LESSON-003"
 ],
 "reader_command": [
  "/opt/anaconda3/bin/python",
  "/Users/brock/GitHub/factory/scripts/context_manager_reader.py",
  "--index",
  "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_index.json",
  "--pushes",
  "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_pushes.jsonl"
 ],
 "index": "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_index.json",
 "pushes": "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_pushes.jsonl"
}
```

## The launch prompt's head (sections after the Recall block)

```
Lessons (AD-036-R54): active lessons in the decision register that apply to this session, recorded from earlier sessions. Each is a fact with its source; its id may be named in `Recall used:`.
  seldon:LESSON-001 (2026-12-12): In a session launched in a git worktree, the Claude Code CLI's worktree isolation refuses a Bash command it cannot verify stays inside the worktree, with the text 'too complex to verify': a compound command naming git, a heredoc (even one whose body only mentions git), a 'cd ... &&' chain, and a path outside the worktree in a chain. It refused 3,998 calls in 1,086 of 1,177 dispatched sessions from 2026-11-24 to 2026-12-07, and 77% of the sessions refused once were refused again. The forms that run: edit and create files with the Edit or Write tool; one plain git command per call; compound shell written to a /tmp script with the Write tool and run as one plain command. (source: docs/evidence/sel185/demand.md; why: applies to every session)
  seldon:LESSON-002 (2026-12-12): A check: line in a task file runs by exec with no shell (seldon.core.stations.check_argv): a $NAME, an operator (&&, |, >, ;) or an unquoted glob is passed through unexpanded, so registration refuses such a check as check_needs_shell (SEL-110), and a check registered before that refusal fails at the stop gate as check_unrunnable (for example missing_file for an unexpanded glob). The forms that run: one plain command per check, or sh -c with the whole command quoted. (source: cc_tasks/2
...
```

## The settings it built (`hooks`)

```json
{
 "Stop": [
  {
   "hooks": [
    {
     "type": "command",
     "command": "/opt/anaconda3/bin/python -P -m seldon dispatch stop-gate --project /Users/brock/GitHub/seldon/.claude/worktrees/fluttering-humming-micali",
     "timeout": 3600
    }
   ]
  }
 ],
 "PermissionDenied": [
  {
   "hooks": [
    {
     "type": "command",
     "command": "/opt/anaconda3/bin/python -P -m seldon dispatch classifier-denied --project /Users/brock/GitHub/seldon/.claude/worktrees/fluttering-humming-micali"
    }
   ]
  }
 ],
 "PreToolUse": [
  {
   "matcher": "*",
   "hooks": [
    {
     "type": "command",
     "command": "/opt/anaconda3/bin/python -P -m seldon dispatch tool-gate --project /Users/brock/GitHub/seldon/.claude/worktrees/fluttering-humming-micali --network-held --deny-path /Users/brock/.factory/hive/secrets"
    }
   ]
  }
 ],
 "PostToolUse": [
  {
   "matcher": "*",
   "hooks": [
    {
     "type": "command",
     "command": "/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/hive.py notices --hook"
    }
   ]
  }
 ],
 "PostToolUseFailure": [
  {
   "matcher": "*",
   "hooks": [
    {
     "type": "command",
     "command": "/opt/anaconda3/bin/python /Users/brock/GitHub/factory/scripts/context_manager_reader.py --index /tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_index.json --pushes /tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_pushes.jsonl"
    }
   ]
  }
 ]
}
```

## The placed reader, run as the CLI runs a command hook, fed two PostToolUseFailure payloads

- a plain failure, no indexed key: exit 0; stdout ''; stderr ''
- an error holding `check_needs_shell`: exit 0; stdout '{"hookSpecificOutput": {"hookEventName": "PostToolUseFailure", "additionalContext": "Context manager (DN-029): the failure just reported contains text a lesson in the decision register is keyed on. The lesson, recorded from earlier sessions:\\n- seldon:LESSON-002 (2026-12-12): A check: line in a task'; stderr ''

## The `recall_pushed` payload the finish would write

```json
{
 "task_id": "34ab2540",
 "child_session_id": "eb11427d-e09a-45b5-9ea9-63aa76be23f9",
 "pushes_file": "/tmp/sel246_real/logs/context/eb11427d-e09a-45b5-9ea9-63aa76be23f9/context_pushes.jsonl",
 "pushes_file_present": true,
 "pushed": 1,
 "lessons": [
  {
   "lesson_id": "seldon:LESSON-002",
   "at": "2026-12-13T17:06:08.455+00:00",
   "hook_event": "PostToolUseFailure",
   "key": "check_needs_shell",
   "session_id": "sel246-real",
   "tool_name": "Bash",
   "tool_use_id": "tu2"
  }
 ],
 "failures": {}
}
```
