"""SEL-172: every child process a test starts imports the tree under test, so the gate tests the branch and not main.

`cc_tasks/2026-12-06_SEL-172_every_child_process_a_test_starts_imports_the_tree_under_test_so_the_gate_tests_the_branch_and_not_main.md`
and its ADDENDA 01 and 02. SEL-169's recording found 51 of 321 test files whose children ran the primary
checkout's `seldon` (`docs/evidence/sel163/data/reaches.json.gz`, `primary_files`). The cause was one thing.
A dispatched session's environment has no `PYTHONPATH` (`seldon.release.session_env`, SEL-114). So everything a
test's stand-in session started (the scratch project's git hooks, the launch's Stop hook line, `dispatch
part-complete`) resolved `seldon` through site-packages, and site-packages holds the editable install of the primary
checkout.

The fix is `tests/sel172_child_tree/sitecustomize.py`, which `tests/conftest.py` puts first on `PYTHONPATH`. It gives
the tree under test back to every child, including one started with an explicit environment. The same file is the
standing sensor: in a run where the tree under test is not the installed checkout, a child that imports the installed
`seldon` is written down, and the session fails, naming it (`tests/sel172_sensor.py`).

1. `test_a_dispatched_sessions_children_import_the_tree_under_test` (Part A step 1). It works even when the suite runs
   in the primary checkout, as R38's scheduled run does (ADDENDUM 02 item 2). It copies the tree to a scratch
   directory and adds one marker line to the copy's `seldon/__init__.py`. It then runs one dispatcher scenario there
   in a child pytest, and asserts that the session's children wrote the marker, so they imported the copy and not
   the installed checkout. There are three scenarios, for the three ways the 51 files start a session: the in-process
   pass with `write_stub` (git hooks, `part-complete`, Stop hook), the shell stub of `test_dispatch_launch`, and the
   supervisor of a parallel pass, a separate process that launches its session itself.
2. The sensor's controls, against a planted "installed" checkout. A child that imports it is named, and so is a
   submodule taken from it behind a scratch package (`test_sel176`'s case). A child, or a grandchild started with an
   explicit environment that lacks the hook, is given the tree and is not named.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SELDON_REPO = Path(__file__).resolve().parents[1]

#: What the copy's `seldon/__init__.py` gains: one JSON line per process that imports this copy, naming the command
#: (`python -m seldon <sub> ...` imports the package while `sys.argv` is still `['-m', <sub>, ...]`).
MARKER = '''
# SEL-172 marker (test copy only): each process that imports THIS copy of seldon says so.
import os as _sel172_os
if _sel172_os.environ.get("SEL172_MARK"):
    import json as _sel172_json, sys as _sel172_sys
    with open(_sel172_os.environ["SEL172_MARK"], "a", encoding="utf-8") as _sel172_fh:
        _sel172_fh.write(_sel172_json.dumps({"pid": _sel172_os.getpid(), "argv": _sel172_sys.argv[:4],
                                             "cwd": _sel172_os.getcwd(),
                                             "session": _sel172_os.environ.get("SELDON_SESSION_ID")}) + "\\n")
'''

#: One scenario per way the 51 files start a session, with the children OF THE SESSION each one must show in the
#: marker log: `python -m seldon <words>` commands run with the session's `SELDON_SESSION_ID` (the dispatcher sets it
#: on the session; the test's own commits run without it). A child that imported the installed checkout writes no line.
SCENARIOS = {
    "write_stub_in_process": (
        "tests/test_friction002_stop_hook_gate.py::test_a_session_let_go_with_its_gate_unpassed_is_never_merged"
        "[passing]",
        [("hooks", "pre-commit"), ("dispatch", "part-complete"), ("dispatch", "stop-gate")]),
    "shell_stub": (
        "tests/test_dispatch_launch.py::test_a_clean_task_is_claimed_launched_and_finished",
        [("hooks", "pre-commit")]),
    "supervisor": (
        "tests/test_dispatch_parallel.py::test_two_disjoint_non_exclusive_tasks_run_concurrently_and_both_merge",
        [("hooks", "pre-commit")]),
}


def copy_tree(dst: Path) -> Path:
    """The tree under test, copied (working files, not a commit), with the marker added to the copy's package."""
    # The package, its tests, and the small data directories the scaffold reads beside them (`models/registry.yaml`).
    for name in ("seldon", "tests", "models", "schemas", "templates", "ontology"):
        shutil.copytree(SELDON_REPO / name, dst / name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy2(SELDON_REPO / "pyproject.toml", dst / "pyproject.toml")
    init = dst / "seldon" / "__init__.py"
    init.write_text(init.read_text(encoding="utf-8") + MARKER, encoding="utf-8")
    return dst


def inner_env(copy: Path, mark: Path) -> dict:
    env = dict(os.environ)
    # The child is its own pytest session: its own database (tests/testdb.py), no xdist worker identity and no
    # runner options of this session (test_sel091's reasons).
    for var in ("SELDON_TEST_DATABASE", "PYTEST_XDIST_WORKER", "PYTEST_XDIST_WORKER_COUNT", "PYTEST_ADDOPTS"):
        env.pop(var, None)
    rest = [x for x in env.get("PYTHONPATH", "").split(os.pathsep)
            if x and Path(x).resolve() != SELDON_REPO.resolve()]
    env["PYTHONPATH"] = os.pathsep.join([str(copy), *rest])
    env["SEL172_MARK"] = str(mark)
    return env


def marked(mark: Path) -> list:
    if not mark.is_file():
        return []
    return [json.loads(x) for x in mark.read_text(encoding="utf-8").splitlines() if x.strip()]


def command(row: dict) -> tuple:
    argv = row["argv"]
    return tuple(argv[1:3]) if argv[:1] == ["-m"] else ()


@pytest.mark.usefixtures("neo4j_available")
@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_a_dispatched_sessions_children_import_the_tree_under_test(tmp_path, scenario):
    target, expected = SCENARIOS[scenario]
    copy = copy_tree(tmp_path / "tree")
    mark = tmp_path / "marks.jsonl"
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "-p", "no:xdist",
         target], cwd=copy, env=inner_env(copy, mark), capture_output=True, text=True)
    out = proc.stdout + proc.stderr
    assert proc.returncode == 0, out[-6000:]
    rows = marked(mark)
    seen = {command(r) for r in rows if r.get("session")}
    missing = [c for c in expected if c not in seen]
    assert not missing, (f"children that did not import the tree under test ({copy}): "
                         f"{[' '.join(c) for c in missing]}; the session's children that did: {sorted(seen)}; every process "
                         f"that did: {sorted({command(r) for r in rows})}")


# ------------------------------------------------------------------------------------------------ the sensor

def _child(code: str, env: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", code], env=env, cwd=cwd, capture_output=True, text=True)


@pytest.fixture
def sensor_env(tmp_path):
    """A minimal environment with the child-tree hook first on PYTHONPATH and the sensor on, for a tree that is NOT the
    installed checkout (a fresh copy), so the control means the same in the primary and in a worktree.

    The "installed checkout" the sensor watches is a planted one (`installed/seldon/`), so no control runs the real
    installed code. A first version imported the real one, and SEL-172's own recording then listed this file among
    those whose children ran the primary's code."""
    from tests import sel172_sensor as SN
    copy = copy_tree(tmp_path / "tree")
    installed = tmp_path / "installed"
    (installed / "seldon").mkdir(parents=True)
    (installed / "seldon" / "__init__.py").write_text("PLANTED_INSTALLED = True\n", encoding="utf-8")
    (installed / "seldon" / "sub.py").write_text("PLANTED_INSTALLED = True\n", encoding="utf-8")
    log = tmp_path / "imports.jsonl"
    env = {"PATH": os.environ.get("PATH", ""), "HOME": os.environ.get("HOME", ""),
           "PYTHONPATH": str(SN.HOOK_DIR), SN.TREE_ENV: str(copy), SN.LOG_ENV: str(log),
           SN.INSTALLED_ENV: str(installed.resolve())}
    return env, copy, log, installed.resolve()


def test_the_sensor_names_a_child_that_imports_the_installed_seldon(sensor_env, tmp_path):
    from tests import sel172_sensor as SN
    env, copy, log, installed = sensor_env
    # The planted fault: the installed checkout is found before the tree (as the editable install was found when the
    # tree was missing from the path).
    env = {**env, "PYTHONPATH": os.pathsep.join([env["PYTHONPATH"], str(installed)])}
    r = _child("import seldon; print(seldon.__file__)", env, tmp_path)
    assert r.returncode == 0, r.stderr
    assert Path(r.stdout.strip()).resolve().is_relative_to(installed)
    rows = SN.read_rows(log)
    assert [(x["kind"], x["module"]) for x in rows] == [("installed_import", "seldon")], rows
    assert rows[0]["file"] == str(installed / "seldon" / "__init__.py")


def test_the_sensor_names_a_submodule_taken_from_the_installed_checkout(sensor_env, tmp_path):
    """test_sel176's case: a scratch `seldon/__init__.py` is found first, and its submodules come from the installed
    checkout (setuptools' editable finder maps them there whatever `__path__` says; planted here by `__path__`)."""
    from tests import sel172_sensor as SN
    env, copy, log, installed = sensor_env
    stub = tmp_path / "stub"
    (stub / "seldon").mkdir(parents=True)
    (stub / "seldon" / "__init__.py").write_text(f"__path__.append({str(installed / 'seldon')!r})\n",
                                                 encoding="utf-8")
    env = {**env, "PYTHONPATH": os.pathsep.join([env["PYTHONPATH"], str(stub)])}
    r = _child("import seldon.sub; print(seldon.sub.__file__)", env, tmp_path)
    assert r.returncode == 0, r.stderr
    rows = SN.read_rows(log)
    assert [(x["kind"], x["module"]) for x in rows] == [("installed_import", "seldon.sub")], rows


def test_the_sensor_names_a_grandchild_started_with_an_explicit_environment(sensor_env, tmp_path):
    from tests import sel172_sensor as SN
    env, copy, log, installed = sensor_env
    # The child starts a grandchild with an environment of its own that carries neither the hook nor the tree (what
    # the dispatcher's session environment did). The hook gives both back, so the grandchild imports the copy, and
    # nothing is named.
    code = ("import subprocess, sys; r = subprocess.run([sys.executable, '-P', '-c', "
            "'import seldon; print(seldon.__file__)'], env={'PATH': '/usr/bin:/bin'}, capture_output=True, "
            "text=True); print(r.stdout.strip()); sys.exit(r.returncode)")
    r = _child(code, env, tmp_path)
    assert r.returncode == 0, r.stderr
    assert Path(r.stdout.strip()).resolve().is_relative_to(copy.resolve()), r.stdout
    assert SN.read_rows(log) == []


def test_a_child_with_the_hook_but_no_tree_on_its_path_is_given_the_tree(sensor_env, tmp_path):
    from tests import sel172_sensor as SN
    env, copy, log, installed = sensor_env
    r = _child("import seldon; print(seldon.__file__)", env, tmp_path)
    assert r.returncode == 0, r.stderr
    assert Path(r.stdout.strip()).resolve().is_relative_to(copy.resolve()), r.stdout
    assert SN.read_rows(log) == []


def test_the_session_fails_and_names_the_child(tmp_path):
    """The session-end report: rows in the log fail the session and are printed; no rows, no change."""
    from tests import sel172_sensor as SN
    log = tmp_path / "imports.jsonl"
    log.write_text(json.dumps({"kind": "installed_import", "pid": 1, "argv": ["-m", "hooks", "pre-commit"], "cwd": "/x",
                               "file": "/installed/seldon/__init__.py"}) + "\n", encoding="utf-8")
    text = SN.report(SN.read_rows(log), tree="/tree", installed="/installed")
    assert "1 child process" in text and "hooks pre-commit" in text and "/installed/seldon/__init__.py" in text
    assert SN.read_rows(tmp_path / "absent.jsonl") == []
