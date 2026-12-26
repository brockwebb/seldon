"""SEL-324 (AD-037-R15): the gate's runner starts its test command under the project's declared interpreter at every call
site, and the `gate_run` record names it.

`cc_tasks/2026-12-26_SEL-324_the_scoped_gate_runs_its_tests_under_the_project_s_declared_interprete.md`, from factory
DIAG-044. Before: `gate_plan.run` built its steps' environment from the calling process's alone, so squiddy's
`python -m pytest` was its own python in a session (whose PATH leads with the project's `bin`) and the dispatcher's in
the merge round, where four merges failed on modules that python does not have.

The declared interpreter here is a real virtual environment, and PATH leads with another python (`caller`), as the
dispatcher's does. The test command is a probe that writes which python it is, which python a child of it finds on PATH,
PATH's first entry and VIRTUAL_ENV. Each caller of the runner is driven, not the runner alone.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import venv
from pathlib import Path

import pytest

from seldon.commands import dispatch_gate as GATE
from seldon.commands import dispatch_stations as DS
from seldon.commands import dispatch_worktree as W
from seldon.commands.dispatch import dispatch_group
from seldon.commands.gate import gate_group
from seldon.core import dispatch as D
from seldon.core import gate_plan as GP
from seldon.core import stations as Q
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

TEST = "tests/test_a.py"
#: Writes one row per run, then fails naming the test file when the tree holds BREAK (a red for the alone runs).
PROBE = '''import json, os, subprocess, sys
child = subprocess.run(["python", "-c", "import sys; print(sys.executable)"], capture_output=True, text=True)
with open(os.environ["SEL324_LOG"], "a") as fh:
    fh.write(json.dumps({"python": sys.executable, "child": child.stdout.strip(),
                         "path0": os.environ["PATH"].split(os.pathsep)[0],
                         "virtual_env": os.environ.get("VIRTUAL_ENV"), "args": sys.argv[1:]}) + "\\n")
if os.path.exists("BREAK"):
    print("FAILED tests/test_a.py::test_a - BREAK")
    sys.exit(1)
'''
COMMAND = "python probe.py {tests}"
FULL = "python probe.py full"


@pytest.fixture(scope="module")
def declared(tmp_path_factory) -> str:
    """A project's own environment: a virtual environment that sees this python's packages, so a session's checks
    still find pytest and seldon under it."""
    root = tmp_path_factory.mktemp("sel324") / "venv"
    venv.EnvBuilder(system_site_packages=True, with_pip=False, symlinks=True).create(root)
    return str(root / "bin" / "python")


@pytest.fixture(autouse=True)
def caller(tmp_path, monkeypatch) -> Path:
    """The caller's PATH leads with another python, as `scripts/jobs/*_dispatch.sh` leads the dispatcher's."""
    d = tmp_path / "caller" / "bin"
    d.mkdir(parents=True)
    (d / "python").write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    (d / "python").chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(d), os.environ["PATH"]]))
    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    monkeypatch.setenv("SEL324_LOG", str(tmp_path / "ran.jsonl"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    return d


def ran(tmp_path: Path) -> list:
    p = tmp_path / "ran.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def assert_declared(rows: list, declared: str, n: int = 1) -> None:
    bin_dir = Path(declared).parent
    assert len(rows) == n, rows
    for r in rows:
        assert r["python"] == declared, r
        assert r["child"] == declared, r
        assert r["path0"] == str(bin_dir) and r["virtual_env"] == str(bin_dir.parent), r


def gate_runs(repo: Path) -> list:
    return [e["payload"] for e in read_events(repo) if e["event_type"] == GP.EVENT_GATE_RUN]


@pytest.fixture
def repo(tmp_path) -> Path:
    r = tmp_path / "proj"
    for rel, text in {"probe.py": PROBE, TEST: "def test_a():\n    assert True\n", "src/s.txt": "s\n",
                      ".gitignore": ".seldon/\nlogs/\n__pycache__/\nseldon_events.jsonl\n"}.items():
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    for args in (("config", "user.email", "t@t"), ("config", "user.name", "t"), ("add", "-A"),
                 ("commit", "-q", "-m", "init"), ("checkout", "-q", "-b", "feat")):
        assert git(r, *args).returncode == 0
    (r / "src/s.txt").write_text("changed\n", encoding="utf-8")
    assert git(r, "commit", "-aqm", "a change").returncode == 0
    return r


def gate_block() -> dict:
    return {"slices": [{"name": "src", "paths": ["src/**"], "tests": [TEST]}], "test_command": COMMAND}


def config(interpreter: str | None, tmp_path: Path) -> dict:
    return {"branch": "main", "gate_command": FULL, "log_dir": "logs/dispatch", "gate_timeout_s": 120,
            "worktree_links": [], "lease_file": None, "notify_timeout_s": 30, "shared_paths": [],
            "notify": f"echo \"$SELDON_NOTIFY_OUTCOME\" >> {tmp_path / 'notes.txt'}",
            "gate": GP.load_gate_config(gate_block(), FULL),
            **({"stations": {"interpreter": interpreter}} if interpreter else {})}


def merge_gate(repo: Path, cfg: dict) -> dict:
    return W._gate(repo, cfg, repo, "t", call_site="merge_gate", base="main", branch="feat")


# ================================================================================================ the merge round

def test_the_merge_gate_runs_under_the_declared_interpreter_and_records_it(repo, declared, tmp_path):
    out = merge_gate(repo, config(declared, tmp_path))
    assert out["ok"] and out["tier"] == GP.TIER_SCOPED, out
    assert_declared(ran(tmp_path), declared)
    (rec,) = gate_runs(repo)
    assert rec["interpreter"] == declared


def test_undeclared_the_merge_gate_and_its_record_are_what_they_were(repo, caller, tmp_path):
    """The negative control (AD-038-R6): the same gate, with nothing declared, is the caller's python."""
    out = merge_gate(repo, config(None, tmp_path))
    assert out["ok"], out
    (row,) = ran(tmp_path)
    assert row["python"] == row["child"] == sys.executable and row["path0"] == str(caller), row
    assert row["virtual_env"] is None
    (rec,) = gate_runs(repo)
    assert "interpreter" not in rec and rec["steps"][0]["command"] == f"python probe.py {TEST}"


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.mark.usefixtures("neo4j_available")
def test_a_whole_merge_round_runs_its_gate_and_its_two_alone_runs_under_the_declared_interpreter(
        tmp_path, declared, neo4j_driver, dc):
    p = scaffold(tmp_path, declared, red_alone={"timeout_s": 60})
    add_task(p, "a")
    register(p, neo4j_driver, dc, "a", "2026-12-26T00:00:01Z")
    write_stub(p, {"a": {"write": {"BREAK": "x\n"}, "worktree_name": "a"}})
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    fin = [e["payload"] for e in read_events(p) if e["event_type"] == D.EVENT_FINISHED][-1]
    assert fin["outcome"] == "merge_blocked" and fin["merge"]["reason"] == "regate_red", fin
    runs = {}
    for q in gate_runs(p):
        runs.setdefault(q["call_site"], []).append(q)
    assert len(runs["merge_gate"]) == 1 and len(runs[GP.CALL_SITE_RED_ALONE]) == 2, sorted(runs)
    assert {q.get("interpreter") for q in runs["merge_gate"] + runs[GP.CALL_SITE_RED_ALONE]} == {declared}
    assert_declared(ran(tmp_path), declared, n=len(gate_runs(p)))


# ================================================================================================ the other callers

def test_the_stop_gate_does_not_lean_on_the_sessions_path(repo, declared, tmp_path):
    cfg = config(declared, tmp_path)
    out = DS._stop_gate_plan(repo, cfg, Q.load_stations_config(cfg, repo), {"cwd": str(repo), "branch": "feat"},
                             {"task_id": "t", "source_file": None}, [])
    assert out["outcome"] == GP.OUTCOME_PASS, out
    assert_declared(ran(tmp_path), declared)
    assert gate_runs(repo)[0]["interpreter"] == declared


def test_the_scheduled_run_on_main(repo, declared, tmp_path):
    out = GATE.run_scheduled(repo, config(declared, tmp_path), "due: test")
    assert out["ok"], out
    assert_declared(ran(tmp_path), declared)
    assert gate_runs(repo)[0]["interpreter"] == declared


def test_a_release_trials_gate(repo, declared, tmp_path):
    root = tmp_path / "release"
    root.mkdir()
    out = GATE.trial_gate(repo, config(declared, tmp_path), root, "0" * 40)
    assert out["ok"] and out["interpreter"] == declared, out
    assert_declared(ran(tmp_path), declared)


def scaffold(tmp_path: Path, declared: str, **gate) -> Path:
    p = make_project(tmp_path, dispatch_extra={"gate_command": FULL, "stations": {"interpreter": declared},
                                               "gate": {"test_command": COMMAND, **gate}})
    (p / "probe.py").write_text(PROBE, encoding="utf-8")
    (p / TEST).parent.mkdir(exist_ok=True)
    (p / TEST).write_text("def test_a():\n    assert True\n", encoding="utf-8")
    git(p, "add", "-A")
    assert git(p, "commit", "-q", "-m", "the probe").returncode == 0
    return p


@pytest.mark.parametrize("argv", [["run"], ["run", "--full"]])
def test_seldon_gate_run(tmp_path, declared, argv):
    p = scaffold(tmp_path, declared)
    git(p, "checkout", "-q", "-b", "side")
    (p / TEST).write_text("def test_a():\n    assert 1\n", encoding="utf-8")
    git(p, "commit", "-aqm", "a changed test file")
    res = run_cli(p, gate_group, argv)
    assert res.exit_code == 0, res.output
    assert_declared(ran(tmp_path), declared)
    assert gate_runs(p)[-1]["interpreter"] == declared


def test_seldon_gate_alone(tmp_path, declared):
    p = scaffold(tmp_path, declared, red_alone={"timeout_s": 60})
    main = git(p, "rev-parse", "HEAD").stdout.strip()
    git(p, "checkout", "-q", "-b", "side")
    (p / "BREAK").write_text("x\n", encoding="utf-8")
    git(p, "add", "-A")
    git(p, "commit", "-qm", "a break")
    res = run_cli(p, gate_group, ["alone", TEST, "--base", main])
    assert res.exit_code == 0 and "class: branch" in res.output, res.output
    assert_declared(ran(tmp_path), declared, n=2)


# ================================================================================================ the first word

@pytest.mark.parametrize("command, want", [
    ("python -m pytest {t}", "/v/bin/python -m pytest {t}"),
    ("python3 x.py", "/v/bin/python x.py"),
    ("pytest -m \"not slow\" $T", "/v/bin/python -m pytest -m \"not slow\" $T"),
    # Any other first word is the shell's to resolve, on a PATH the interpreter's `bin` now leads.
    ("PYTHONPATH=\"$(pwd -P)/src\" python -m pytest", "PYTHONPATH=\"$(pwd -P)/src\" python -m pytest"),
    ("/abs/python -m pytest", "/abs/python -m pytest"),
    ("make test && python x.py", "make test && python x.py"),
    ("", ""),
])
def test_only_the_first_word_is_replaced_and_the_rest_of_the_shell_line_is_kept(command, want):
    assert GP.under_interpreter(command, "/v/bin/python") == want
    assert GP.under_interpreter(command, None) == command
