"""The sessions port (AD-041-R3), first slice: the controls' planted probe (SEL-184, plan item 1).

AD-041-R3 names four ports by purpose; the sessions port starts, watches, stops and probes child processes. This
module holds the one operation a pass needs from it so far, `try_limits(spec, scfg, cwd) -> dict`, with its real
adapter and its in-memory stand-in owned side by side (SWE ch. 13), both under the contract tests of
`tests/test_sel184_the_probes_stand_in_gives_the_real_probes_result.py`.

* **REAL** is today's `controls.try_limits`: every planted request goes to the launch line's hook command as a child
  process (AD-038-R45). It is looked up on `controls` at call time, so a test that patches `controls.try_limits`
  still reaches its patch.
* **STAND_IN** runs the same `controls.try_limits`, with the same plants and the same row logic. Only the delivery of a
  plant changes: a plant addressed to this interpreter's own `python -P -m seldon dispatch tool-gate` is handed to the
  tool gate's click command in process, with the stdin and environment the child would have had. A whole-pass test
  pays for the gate's decision and not for thirteen-plus Python starts (SEL-183: 40 % of the five costliest scaffold
  files). Any other hook line (a release's `env PYTHONPATH=<root> ...`, a foreign or broken command) is not the code
  in this process, so it goes to a real child exactly as REAL sends it.

How a pass receives the port (the choice AD-041 section 9 left to the first port seam): `for_project(project_dir)`.
It answers REAL for every project unless a test named that project with `use_stand_in`, which only the test scaffold
calls (`tests/dispatch_scaffold.py`, `tests/test_dispatch_launch.py`'s fixture); a test pins that nothing under
`seldon/` calls it. Keying by the project directory, rather than a process-wide switch, needs no teardown: each test's
project is its own temporary directory. No environment variable selects the stand-in, so nothing a production process
inherits can turn the real probe off (R8, AD-038-R45).
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class Sessions:
    """The sessions port as far as the pass uses it: `try_limits(spec, scfg, cwd)` returns `controls.try_limits`'s
    result for the launch line `spec` describes."""
    name: str
    try_limits: Callable[[dict, dict, Path], dict]


def _real_try_limits(spec: dict, scfg: dict, cwd: Path) -> dict:
    from seldon.core import controls as CT
    return CT.try_limits(spec, scfg, Path(cwd))


#: The subcommand a planted request is addressed to on the launch line (`_session_settings`'s PreToolUse hook).
TOOL_GATE_ARGV = ("dispatch", "tool-gate")


def own_tool_gate_args(argv: list) -> list | None:
    """The tool gate's own arguments when `argv` runs this interpreter's `seldon dispatch tool-gate` with no release
    prefix (`release.hook_argv` with no release running), else None."""
    head = [sys.executable, "-P", "-m", "seldon", *TOOL_GATE_ARGV]
    return list(argv[len(head):]) if list(argv[:len(head)]) == head else None


def split_runner(runner_class=None):
    """A Click test runner whose result keeps stderr off stdout, on any Click `pyproject.toml` admits (SEL-274,
    REVIEW-016 F-23). Click 8.0 and 8.1 need `mix_stderr=False` for that; 8.2 removed the argument and always splits (its
    `click/testing.py`: "versionchanged 8.2 ... `mix_stderr` has been removed"). Asked of the signature, so no version
    number is compared. `runner_class` is for the test of both."""
    import inspect
    if runner_class is None:
        from click.testing import CliRunner as runner_class
    splits = "mix_stderr" in inspect.signature(runner_class).parameters
    return runner_class(**({"mix_stderr": False} if splits else {}))


def in_process_run(argv, *, input=None, env=None, **kwargs) -> subprocess.CompletedProcess:
    """`subprocess.run` as `controls` calls it, with this interpreter's tool gate answered in process.

    The click command gets the stdin the child would have read and the environment it would have had (keys the
    child's `env` drops are unset for the call, then restored by the runner). Its stdout, stderr and exit code are
    returned as the child's would be."""
    args = own_tool_gate_args(argv)
    if args is None:
        return subprocess.run(argv, input=input, env=env, **kwargs)
    import os
    from seldon.commands.dispatch_stations import tool_gate_command
    overrides = None
    if env is not None:
        overrides = {k: None for k in os.environ if k not in env}
        overrides.update({k: v for k, v in env.items() if os.environ.get(k) != v})
    result = split_runner().invoke(tool_gate_command, args, input=input, env=overrides, catch_exceptions=True)
    return subprocess.CompletedProcess(list(argv), result.exit_code, result.stdout, result.stderr)


def _stand_in_try_limits(spec: dict, scfg: dict, cwd: Path) -> dict:
    from seldon.core import controls as CT
    return CT.try_limits(spec, scfg, Path(cwd), run=in_process_run)


REAL = Sessions("real", _real_try_limits)
STAND_IN = Sessions("stand_in", _stand_in_try_limits)

#: Resolved project directories a test asked to answer from the stand-in.
_STAND_IN_PROJECTS: set = set()


def _key(project_dir) -> str:
    return str(Path(project_dir).resolve())


def use_stand_in(project_dir) -> None:
    """Tests only: passes over `project_dir` reach the stand-in. Production never calls this."""
    _STAND_IN_PROJECTS.add(_key(project_dir))


def for_project(project_dir) -> Sessions:
    """The sessions port a pass over `project_dir` uses: REAL unless a test installed the stand-in for it."""
    return STAND_IN if _key(project_dir) in _STAND_IN_PROJECTS else REAL
