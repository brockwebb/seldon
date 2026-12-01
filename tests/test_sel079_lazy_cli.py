"""SEL-079: a git hook's interpreter loads the `hooks` command, not the whole CLI.

Every commit in a seldon repository runs three hooks (`.githooks/pre-commit`, `prepare-commit-msg`, `commit-msg`),
each `python -m seldon hooks <name>`. With every subcommand imported by `seldon/cli.py` at start, each hook paid
for the whole CLI (35 command modules and the Neo4j driver): measured 2026-11-30, `import seldon.cli` took 6.5 s at
load 35 against 0.4 to 1.0 s for `seldon.commands.hooks`, and one hooked commit of one store line took 8 to 13 s at
load 77 against 0.1 s for the same commit without hooks. The dispatcher makes such commits under the pass lease
(the merge round's journal commit, the finish's record commit), so under load a merged task held both leases for
tens of seconds of imports the hook never used (SEL-079 Part A; `tests/test_dispatch_parallel.py`'s timeouts).

The subcommands now load on first use (Click's documented "lazily loading subcommands" pattern). These tests run
`seldon` as `python -m seldon` runs it (`runpy.run_module`, in a fresh interpreter, as git does) and read
`sys.modules` at exit. `-X importtime` was tried first and is not used: it did not list the modules
`importlib.import_module` loaded.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

import click

from seldon.paths import distribution_root

REPO_ROOT = distribution_root()

_PROBE = """
import atexit, json, runpy, sys
out = sys.argv[1]
atexit.register(lambda: open(out, "w").write(json.dumps(sorted(sys.modules))))
sys.argv = ["seldon", *sys.argv[2:]]
runpy.run_module("seldon", run_name="__main__", alter_sys=True)
"""


def _imported(args, cwd) -> tuple[subprocess.CompletedProcess, set]:
    """Run `python -m seldon <args>` against this checkout in `cwd`; return the process and every module it had
    imported when it exited."""
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT)}
    out = cwd / "sel079_modules.json"
    proc = subprocess.run([sys.executable, "-c", _PROBE, str(out), *args], cwd=cwd, env=env,
                          capture_output=True, text=True, timeout=120)
    return proc, set(json.loads(out.read_text()))


def test_a_hook_command_imports_neither_the_other_commands_nor_the_graph_driver(tmp_path):
    proc, mods = _imported(["hooks", "--help"], tmp_path)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert "pre-commit" in proc.stdout
    assert "seldon.commands.hooks" in mods
    others = sorted(m for m in mods if m.startswith("seldon.commands.") and m != "seldon.commands.hooks")
    assert others == [], others
    assert not any(m == "neo4j" or m.startswith("neo4j.") for m in mods)


def test_the_pre_commit_hook_of_a_store_line_imports_no_graph_driver(tmp_path):
    """The commit the dispatcher makes most: one line appended to the event store, judged by the real hook."""
    def git(*a):
        subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    (tmp_path / "seldon_events.jsonl").write_text('{"event_id": "one"}\n')
    git("add", "seldon_events.jsonl")
    proc, mods = _imported(["hooks", "pre-commit"], tmp_path)
    assert proc.returncode == 0, proc.stderr[-2000:]
    assert not any(m == "neo4j" or m.startswith("neo4j.") for m in mods)
    assert not any(m.startswith("seldon.commands.") and m != "seldon.commands.hooks" for m in mods)


def test_every_command_still_resolves_by_its_name():
    """Lazy loading changes when a command is imported, not which commands exist or what they are called."""
    from seldon.cli import main
    ctx = click.Context(main)
    names = main.list_commands(ctx)
    assert {"hooks", "dispatch", "cc", "go", "verify", "mcp-call", "prior-art", "commit-governed"} <= set(names)
    for name in names:
        cmd = main.get_command(ctx, name)
        assert isinstance(cmd, click.Command), name
    assert main.get_command(ctx, "no-such-command") is None
