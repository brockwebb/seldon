"""Registration prints a task's reference class beside its own estimate, from a command the project declares
(SEL-066, factory filing 9ba1d312).

    # seldon.yaml
    registration:
      reference_class:
        command: ["{python}", "../factory/scripts/estimate.py", "{task}", "--from-state"]
        timeout_s: 30          # optional

**Why a declared command.** factory owns the rules that class a task and the record of actuals they are read
against (`factory/scripts/estimate.py`, `lessons.yaml`); seldon owns no copy of them, and its code neither imports nor
names factory. The command is opaque, exactly as `dispatch.premises` checks and `desktop_commit.scan.command` are:
the project's configuration says what to run, and seldon runs it with the task file's absolute path in place of
`{task}`, from the primary checkout. Its words resolve as the hive's commands do (`hive.resolve_argv`; SEL-071,
REVIEW-002 F-17): `{python}` is the interpreter running seldon, and a relative path (`../factory/...`, as the program
or as a `./` / `../` argument) names a sibling of the primary checkout, so the tracked block names no machine's
paths.

**Printing only.** factory's ask, and reference class forecasting's own caution (Flyvbjerg 2006, "From Nobel Prize
to project management"; from memory and unverified): the class's figures are shown beside the author's estimate and
never replace it. Nothing is refused on them. A command that exits 2 (factory's "cannot read"), any other non-zero
exit, a timeout or a program that cannot start is printed as `not read`, with its reason, and registration goes on.
A malformed block is printed as such, never raised: a typo in a printing aid must not stop a task being filed.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

#: `seldon.yaml` keys.
BLOCK_KEY = "registration"
KEY = "reference_class"
#: The placeholder replaced by the task file's absolute path.
TASK_PLACEHOLDER = "{task}"
#: How long the command may run. **No measured basis beyond one reading**: factory's `--from-state` read is a file
#: parse; its live build is "about five seconds" (estimate.py's docstring). Thirty seconds leaves room for both.
TIMEOUT_S_DEFAULT = 30
#: The longest output printed; the class table is a dozen lines.
OUTPUT_MAX_CHARS = 2000

HEADER = "Reference class (printed beside the task's own Spend; the estimate stays the author's, nothing is refused):"


def settings(project_dir: Path, config: dict) -> dict | None:
    """`{command, timeout_s}` or None when no command is declared. Raises ValueError on a malformed block."""
    block = ((config or {}).get(BLOCK_KEY) or {}).get(KEY)
    if block is None:
        return None
    if not isinstance(block, dict):
        raise ValueError(f"{BLOCK_KEY}.{KEY} must be a mapping {{command, timeout_s}}, got {block!r}")
    command = block.get("command")
    if not isinstance(command, list) or not command or not all(isinstance(c, str) and c for c in command):
        raise ValueError(f"{BLOCK_KEY}.{KEY}.command must be a non-empty list of strings, got {command!r}")
    if TASK_PLACEHOLDER not in command:
        raise ValueError(f"{BLOCK_KEY}.{KEY}.command must carry {TASK_PLACEHOLDER} where the task file's path goes")
    timeout = block.get("timeout_s", TIMEOUT_S_DEFAULT)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError(f"{BLOCK_KEY}.{KEY}.timeout_s must be a positive number of seconds, got {timeout!r}")
    # Against the PRIMARY checkout (`worktree.anchor`), as the hive's commands are (SEL-063 F-29): `../factory` names
    # the sibling checkout beside the primary, and a worktree under `.claude/worktrees/` has no such sibling. One
    # resolver (`hive.resolve_argv`, lexical, so a venv interpreter's symlink is kept) for `{python}`, the program word
    # and `./` / `../` arguments (SEL-071 F-17); before, only the program word was resolved.
    from seldon.core import hive as HV
    from seldon.core import worktree as WT
    base = WT.anchor(Path(project_dir))
    return {"command": HV.resolve_argv(command, base, f"{BLOCK_KEY}.{KEY}.command"), "timeout_s": timeout,
            "cwd": str(base)}


def render(project_dir: Path, config: dict, task_path: Path, run=subprocess.run) -> str | None:
    """The lines registration prints, or None when the project declares no command."""
    try:
        s = settings(Path(project_dir), config)
    except ValueError as exc:
        return f"Reference class: not read: configuration invalid: {exc}"
    if s is None:
        return None
    task = str(Path(task_path).resolve())
    argv = [task if c == TASK_PLACEHOLDER else c for c in s["command"]]
    try:
        r = run(argv, cwd=s["cwd"], capture_output=True, text=True, timeout=s["timeout_s"])
    except subprocess.TimeoutExpired:
        return f"Reference class: not read: `{' '.join(argv)}` ran past {s['timeout_s']} s"
    except OSError as exc:
        return f"Reference class: not read: `{argv[0]}` could not start: {exc}"
    if r.returncode != 0:
        why = (r.stderr or r.stdout or "").strip().splitlines()
        return f"Reference class: not read (exit {r.returncode}): {why[-1][:300] if why else 'no output'}"
    body = (r.stdout or "").strip()[:OUTPUT_MAX_CHARS]
    return HEADER + ("\n" + "\n".join(f"  {ln}" for ln in body.splitlines()) if body else " (the command printed "
                                                                                          "nothing)")
