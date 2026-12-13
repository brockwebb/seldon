"""SEL-246 step 9: one real launch's caller, with seldon.yaml's key set, against factory's unit (no session started).

Runs this worktree's code: `_context_for_launch` (the call the dispatcher makes), `context_event_fields` (what
`dispatch_launched.context` records), `_session_settings` (the settings the launch line carries), then the placed
reader fed one PostToolUseFailure payload, and `fold_pushes` (the `recall_pushed` payload).
"""
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

import yaml

wt = Path(sys.argv[1])
sys.path.insert(0, str(wt))
from seldon.commands import dispatch as S  # noqa: E402
from seldon.commands import dispatch_worktree as W  # noqa: E402
from seldon.core import dispatch as D  # noqa: E402
from seldon.core import recall as RC  # noqa: E402

config = yaml.safe_load((wt / "seldon.yaml").read_text())
cfg = D.load_dispatch_config(wt, config)
cfg = {**cfg, "log_dir": "/tmp/sel246_real/logs"}
rel = "cc_tasks/2026-12-13_SEL-246_the_context_managers_thin_callers_in_seldon.md"
child = str(uuid.uuid4())
t0 = time.monotonic()
ctx = S._context_for_launch(wt, config, cfg, rel, child)
wall = round(time.monotonic() - t0, 2)
print("## The launch event's `context` field\n")
print(f"Wall time of the call: {wall} s.\n")
print("```json\n" + json.dumps(RC.context_event_fields(ctx), indent=1) + "\n```\n")
print("## The launch prompt's head (sections after the Recall block)\n")
print("```\n" + W.worktree_prompt(rel, wt, None, context=ctx)[:1500] + "\n...\n```\n")
settings = S._session_settings(wt, cfg, reader_command=RC.reader_argv(ctx))
print("## The settings it built (`hooks`)\n")
print("```json\n" + json.dumps(settings["hooks"], indent=1) + "\n```\n")
hook = settings["hooks"]["PostToolUseFailure"][0]["hooks"][0]["command"]
payload = {"hook_event_name": "PostToolUseFailure", "session_id": "sel246-real", "tool_use_id": "tu1",
           "tool_name": "Bash", "error": "Exit code 1\nls: x: No such file or directory"}
print("## The placed reader, run as the CLI runs a command hook, fed two PostToolUseFailure payloads\n")
keyed = {**payload, "tool_use_id": "tu2",
         "error": "registration refused: check_needs_shell (the check holds shell syntax)"}
for name, pl in (("a plain failure, no indexed key", payload), ("an error holding `check_needs_shell`", keyed)):
    r = subprocess.run(hook, shell=True, input=json.dumps(pl), capture_output=True, text=True)
    print(f"- {name}: exit {r.returncode}; stdout {r.stdout.strip()[:300]!r}; stderr {r.stderr.strip()!r}")
print()
fold = RC.fold_pushes(ctx, task_id="34ab2540", child_session_id=child)
print("## The `recall_pushed` payload the finish would write\n")
print("```json\n" + json.dumps(fold, indent=1) + "\n```")
