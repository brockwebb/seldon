"""seldon's gate commands put the tested worktree on PYTHONPATH by its absolute path (SEL-147).

`dispatch.gate_command` and `dispatch.gate.test_command` started pytest under `env PYTHONPATH=".:<runner's>"`. A
relative entry is resolved against the current directory of whichever process reads it (`site.removeduppaths` makes
each `sys.path` entry absolute against that process's own cwd), so in a subprocess started elsewhere `.` names that
other directory. The launch line's hooks run `python -P -m seldon` in each scenario's project directory, so they
imported the installed (primary, main) seldon instead of the branch's: SEL-136's new network plant `none_mcp_resource`
went through main's gate and every launch in its merge gate was refused `limit_control_failed` (154 failed; record
logs/dispatch/2026-12-04_SEL-136_the_network_header_holds_the_mcp_resource_tools.gate.log; reproduction in
docs/evidence/gate_pythonpath/reproduction.md).

Each configured command's environment prefix is run through the real runner (`gate_plan.run`: `/bin/sh -c` in the
tree) on a scratch repository that holds its own `seldon` package, with the runner's inherited `PWD` naming another
directory (as the dispatcher's does). The scratch test it runs requires: the first PYTHONPATH entry is the tree's
absolute path; the runner's own PYTHONPATH is still on it after that, and the recorder's scratch directory is not
(the recorder drops only its own entry, SEL-147; it restored PYTHONPATH whole, which dropped the tree too); and a
`python -P` subprocess started in another directory imports `seldon` from the tree, not the installed copy.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.core import gate_plan as GP

ROOT = Path(__file__).resolve().parents[1]
#: What replaces each command's pytest arguments: the scratch test, with none of seldon's configuration.
SCRATCH_ARGS = " -q -p no:cacheprovider -o addopts= -p no:randomly tests"
#: The scratch repository's own `seldon` package names itself, so an import from the installed copy is told apart.
MARKER = "SEL147_SCRATCH_TREE_SELDON"

SCRATCH_TEST = f'''
import os, subprocess, sys

def test_pythonpath_names_the_tree_absolutely(tmp_path):
    tree = os.path.realpath(os.getcwd())
    parts = os.environ["PYTHONPATH"].split(os.pathsep)
    assert os.path.isabs(parts[0]), parts
    assert os.path.realpath(parts[0]) == tree, (parts, tree)
    # The runner's own PYTHONPATH is kept after it; the recorder's scratch directory (which the runner put first, and
    # which the recorder drops at configure) is not, so a pytest a test starts does not load the recorder.
    assert os.environ["SEL147_RUNNER_ENTRY"] in parts[1:], parts
    assert not any(os.path.isfile(os.path.join(p, "{GP.RECORDER_MODULE}.py")) for p in parts if p), parts
    # A subprocess started elsewhere, as the launch line's hooks are (`python -P -m seldon`), imports the tree's code.
    other = tmp_path / "elsewhere"
    other.mkdir()
    r = subprocess.run([sys.executable, "-P", "-c", "import seldon; print(seldon.MARKER, seldon.__file__)"],
                       cwd=other, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("{MARKER} "), r.stdout
'''


def _commands() -> dict:
    d = yaml.safe_load((ROOT / "seldon.yaml").read_text(encoding="utf-8"))["dispatch"]
    return {"gate_command": d["gate_command"], "gate.test_command": d["gate"]["test_command"]}


def _scratch(command: str) -> str:
    """The configured command up to and including `python -m pytest`, then the scratch arguments."""
    head, sep, _ = command.partition("python -m pytest")
    assert sep, f"no `python -m pytest` in {command!r}"
    return head + sep + SCRATCH_ARGS


def _git(cwd: Path, *args: str) -> None:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, (args, r.stderr)


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "repo"
    (r / "tests").mkdir(parents=True)
    (r / "seldon").mkdir()
    (r / "seldon" / "__init__.py").write_text(f'MARKER = "{MARKER}"\n', encoding="utf-8")
    (r / "tests" / "test_path.py").write_text(SCRATCH_TEST, encoding="utf-8")
    (r / ".env").write_text("", encoding="utf-8")       # the commands read "$SELDON_PRIMARY_CHECKOUT/.env"
    (r / ".gitignore").write_text("__pycache__/\n.env\n", encoding="utf-8")
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "init")
    return r


@pytest.mark.parametrize("name", sorted(_commands()))
def test_each_gate_command_puts_the_tree_first_on_pythonpath_by_its_absolute_path(name, repo, tmp_path, monkeypatch):
    # The dispatcher's own PWD is inherited by the runner's shell and names another directory.
    away = tmp_path / "dispatcher_cwd"
    away.mkdir()
    monkeypatch.setenv("PWD", str(away))
    # The runner's own PYTHONPATH, which the command keeps after the tree.
    runner_entry = tmp_path / "runner_pythonpath"
    runner_entry.mkdir()
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(x for x in (str(runner_entry), os.environ.get("PYTHONPATH")) if x))
    monkeypatch.setenv("SEL147_RUNNER_ENTRY", str(runner_entry))
    command = _scratch(_commands()[name])
    gcfg = GP.load_gate_config(None, command)
    plan = GP.unplanned(repo, "main", "test: full by construction")
    res = GP.run(repo, plan, gcfg, gate_command=command, timeout_s=300, log_path=tmp_path / "logs" / "t.gate.log",
                 primary=repo)
    assert res["ok"], res["tail"]
    assert res["tests_run"] == 1, res
    assert res["per_test"]["status"] == "recorded", res["per_test"]
