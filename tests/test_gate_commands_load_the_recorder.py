"""seldon's own gate commands keep the per-test recorder loadable (found by SEL-094, the prior-art task, 2026-12-02).

The recorder (`gate_recorder_plugin`, loaded by `gate_plan.run` through `PYTHONPATH` and `PYTEST_ADDOPTS`) was
tested on scratch commands only. seldon.yaml's `dispatch.gate_command` and `dispatch.gate.test_command` start pytest
under `env PYTHONPATH=.`, which REPLACED the runner's `PYTHONPATH`, so every gate seldon ran stopped at pytest's
start-up with `ImportError: Error importing plugin "seldon_gate_recorder"` before a test ran. This runs each configured
command's own environment prefix (dotenv, env) through the real runner on a scratch repository and requires the
recorder to have recorded the run.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from seldon.core import gate_plan as GP

ROOT = Path(__file__).resolve().parents[1]
#: What replaces each command's pytest arguments: the scratch tests, with none of seldon's configuration.
SCRATCH_ARGS = " -q -p no:cacheprovider -o addopts= -p no:randomly tests"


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
    (r / "tests" / "test_one.py").write_text("def test_one():\n    pass\n", encoding="utf-8")
    (r / ".env").write_text("", encoding="utf-8")       # the commands read "$SELDON_PRIMARY_CHECKOUT/.env"
    (r / ".gitignore").write_text("__pycache__/\n.env\n", encoding="utf-8")
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "init")
    return r


@pytest.mark.parametrize("name", sorted(_commands()))
def test_each_configured_gate_command_runs_pytest_with_the_recorder_loaded(name, repo, tmp_path):
    command = _scratch(_commands()[name])
    gcfg = GP.load_gate_config(None, command)
    plan = GP.unplanned(repo, "main", "test: full by construction")
    res = GP.run(repo, plan, gcfg, gate_command=command, timeout_s=300, log_path=tmp_path / "logs" / "t.gate.log",
                 primary=repo)
    assert res["ok"], res["tail"]
    assert res["per_test"]["status"] == "recorded", res["per_test"]
