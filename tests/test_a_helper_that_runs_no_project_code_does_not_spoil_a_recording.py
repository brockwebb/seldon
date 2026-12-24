"""SEL-280: a process without coverage.py spoils a unit's row only when it runs the recorded project's code.

`cc_tasks/2026-12-23_SEL-280_a_helper_process_that_runs_none_of_the_project_s_code_no_longer_refuse.md`. Factory's Hive
tests start the interpreter a third-party package is installed in. It has no coverage.py, so SEL-267's `no_coverage`
line refused the whole reach table, though the process runs none of factory's code and its row lacks nothing.

These tests record, for real, a SEL-175 scaffold project with one more unit that starts such an interpreter:

- a helper that runs only code outside the recorded tree: the row is accepted, names the helper, and makes a table;
- a process that runs the project's code, however it comes to it, or that starts one that does, or that starts one the
  recorder cannot watch: the row is refused by name, as SEL-267 ruled.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from seldon.core import gate_reach as GR
from tests import test_sel175_the_scheduled_run_re_records_the_reach_table as S175
from tests.test_sel175_the_scheduled_run_re_records_the_reach_table import _clean_env  # noqa: F401  (autouse fixture)
from tests.test_sel267_the_recorder_runs_under_the_declared_interpreter import wrapper

UNIT = "tests/test_helper.py"


def _record(tmp_path: Path, args: list, *, files: dict | None = None, copies: dict | None = None, setup: str = "",
            **over) -> tuple:
    """Record a unit whose test runs `<an interpreter without coverage.py> *args` in the project's root. In `args`,
    `{py}` is that interpreter and `{out}` a directory outside the project. Returns `(result, row, make_table)`."""
    py = wrapper(tmp_path, "bare", block_coverage=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    repo = S175.make_repo(tmp_path)
    args = [a.replace("{py}", str(py)).replace("{out}", str(outside)) for a in args]
    for rel, text in (files or {}).items():
        p = Path(rel.replace("{out}", str(outside)))
        p = p if p.is_absolute() else repo / p
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text.replace("{py}", str(py)).replace("{out}", str(outside)), encoding="utf-8")
    (repo / UNIT).write_text(
        "import os, shutil, subprocess, sys\n\n\ndef test_helper():\n"
        f"    out = {str(outside)!r}\n{setup}"
        f"    r = subprocess.run({[str(py), *args]!r}, capture_output=True, text=True)\n"
        "    assert r.returncode == 0, r.stderr\n", encoding="utf-8")
    S175.git(repo, "add", "-A")
    S175.git(repo, "commit", "-qm", "helper")
    cfg, copies, out = S175.rcfg(retries=0, **over), copies or {}, tmp_path / "rec"
    got = GR.record(repo, out, cfg, copies, primary=None, env_primary=repo, only=[UNIT], say=lambda m: None)
    (row,) = [json.loads(x) for x in (out / GR.CHECKPOINT).read_text().splitlines()]
    said = (out / "cov" / UNIT.replace("/", "__") / "pytest.out").read_text()
    assert row["exit"] == 0, said

    def make_table() -> GR.Table:
        return GR.table_from_checkpoint(out / GR.CHECKPOINT, tmp_path / "t.json.gz", units=got["units"],
                                        commit=got["commit"], rcfg=cfg, copies=copies, source="test")
    return got, row, make_table


def _refused(tmp_path: Path, recorded: tuple) -> dict:
    got, row, make_table = recorded
    assert row["no_coverage"] == [sys.executable] and got["failures"] == 1, row
    with pytest.raises(GR.RecordError, match=GR.NO_COVERAGE):
        make_table()
    assert not (tmp_path / "t.json.gz").exists()
    return row


# ============================================================================================ accepted

@pytest.mark.parametrize("args, files", [
    (["-c", "import importlib.metadata as m; m.version('pytest')"], {}),
    (["{out}/tool.py"], {"{out}/tool.py": "import json, helper_mod\nprint(helper_mod.f())\n",
                         "{out}/helper_mod.py": "def f():\n    return 1\n"}),
    # What it starts is watched too, and runs none of the project's code either.
    (["{out}/tool.py"], {"{out}/tool.py": "import subprocess\nsubprocess.run(['{py}', '-c', 'pass'], check=True, "
                                          "env={'PATH': '/usr/bin:/bin'})\n"}),
], ids=["one_line", "script_outside_the_tree", "starts_another_helper"])
def test_a_helper_that_runs_only_code_outside_the_tree_is_accepted(tmp_path, args, files):
    got, row, make_table = _record(tmp_path, args, files=files)
    assert (row["no_coverage"], row["hook_errors"], got["failures"]) == ([], 0, 0), row
    # The row still says that such a process ran.
    assert row["helpers"] == [sys.executable]
    assert UNIT in make_table().units


def test_a_unit_with_no_such_process_names_no_helper(tmp_path):
    repo = S175.make_repo(tmp_path)
    out = tmp_path / "rec"
    GR.record(repo, out, S175.rcfg(retries=0), {}, primary=None, env_primary=repo, only=["tests/test_b.py"],
              say=lambda m: None)
    (row,) = [json.loads(x) for x in (out / GR.CHECKPOINT).read_text().splitlines()]
    assert (row["helpers"], row["no_coverage"]) == ([], [])


# ============================================================================================ refused

def test_a_project_file_run_as_a_script_is_refused(tmp_path):
    row = _refused(tmp_path, _record(tmp_path, ["pkg/__init__.py"]))
    assert row["no_coverage_ran"] == ["pkg/__init__.py"]


def test_a_project_module_run_with_dash_m_is_refused(tmp_path):
    row = _refused(tmp_path, _record(tmp_path, ["-m", "pkg.child"]))
    assert {"pkg/child.py", "pkg/core.py"} <= set(row["no_coverage_ran"])


@pytest.mark.parametrize("setup", [
    "",
    # The import is made once before, so the helper loads `pkg/__pycache__/core.*.pyc` and compiles nothing.
    "    subprocess.run([sys.executable, '-c', 'import pkg.core'], check=True,\n"
    "                   env={k: v for k, v in os.environ.items() if k != 'PYTHONDONTWRITEBYTECODE'})\n"
    "    from pathlib import Path\n    assert list(Path('pkg/__pycache__').glob('core.*.pyc'))\n",
], ids=["from_source", "from_a_cached_pyc"])
def test_an_imported_project_module_is_refused(tmp_path, setup):
    row = _refused(tmp_path, _record(tmp_path, ["-c", "import pkg.core"], setup=setup))
    assert "pkg/core.py" in row["no_coverage_ran"]


def test_a_project_module_reached_through_a_symlink_outside_the_tree_is_refused(tmp_path):
    row = _refused(tmp_path, _record(
        tmp_path, ["-c", "import sys; sys.path.insert(0, '{out}'); import core"],
        setup="    os.symlink(os.path.abspath('pkg/core.py'), out + '/core.py')\n"))
    assert row["no_coverage_ran"] == ["pkg/core.py"]


def test_a_copy_named_in_copies_is_refused(tmp_path):
    row = _refused(tmp_path, _record(tmp_path, ["{out}/renamed_core.py"], copies={"renamed_core.py": "pkg/core.py"},
                                     setup="    shutil.copy('pkg/core.py', out + '/renamed_core.py')\n"))
    assert row["no_coverage_ran"] == ["pkg/core.py"]


def test_a_copy_of_a_copy_roots_package_is_refused(tmp_path):
    row = _refused(tmp_path, _record(
        tmp_path, ["-c", "import sys; sys.path.insert(0, '{out}'); import pkg.core"], copy_roots=["pkg"],
        files={"{out}/pkg/__init__.py": "", "{out}/pkg/core.py": S175.FILES["pkg/core.py"]}))
    assert "pkg/core.py" in row["no_coverage_ran"]


@pytest.mark.parametrize("start", [
    "import subprocess\nsubprocess.run(['{py}', '-m', 'pkg.child'], check=True)\n",
    # An explicit environment without the recorder: the hook gives it back to this child as to any other.
    "import subprocess\nsubprocess.run(['{py}', '-m', 'pkg.child'], check=True, env={'PATH': '/usr/bin:/bin'})\n",
    "import os\nos.execv('{py}', ['{py}', '-m', 'pkg.child'])\n",
], ids=["inherited_environment", "explicit_environment", "exec"])
def test_a_second_process_without_coverage_that_runs_project_code_is_refused(tmp_path, start):
    row = _refused(tmp_path, _record(tmp_path, ["{out}/tool.py"], files={"{out}/tool.py": start}))
    assert "pkg/core.py" in row["no_coverage_ran"]


@pytest.mark.parametrize("start", [
    "import os\nos.execve('{py}', ['{py}', '-m', 'pkg.child'], {'PATH': '/usr/bin:/bin'})\n",
    "import os\nos.waitpid(os.posix_spawn('{py}', ['{py}', '-m', 'pkg.child'], {'PATH': '/usr/bin:/bin'}), 0)\n",
    "import os, subprocess\nfor k in list(os.environ):\n    if k.startswith('SELDON_REACH_'):\n        del os.environ[k]\n"
    "subprocess.run(['{py}', '-m', 'pkg.child'], check=True)\n",
], ids=["execve", "posix_spawn", "own_environment_cleared"])
def test_a_helper_that_starts_a_process_the_recorder_cannot_watch_is_refused(tmp_path, start):
    # What that process runs is unknown, so the row is not believed.
    row = _refused(tmp_path, _record(tmp_path, ["{out}/tool.py"], files={"{out}/tool.py": start}))
    assert any("not watched" in x for x in row["no_coverage_ran"]), row["no_coverage_ran"]


def test_project_code_run_while_another_thread_holds_the_hook_busy_is_seen(tmp_path):
    # The read recorder drops events that arrive while it handles one (its `busy` flag); this watch must not.
    tool = ("import sys, threading, os\nstop = []\n\ndef churn():\n    while not stop:\n        os.listdir('.')\n\n"
            "ts = [threading.Thread(target=churn) for _ in range(4)]\n[t.start() for t in ts]\n"
            "sys.path.insert(0, '.')\nimport pkg.core\nstop.append(1)\n[t.join() for t in ts]\n")
    _refused(tmp_path, _record(tmp_path, ["{out}/tool.py"], files={"{out}/tool.py": tool}))


def test_a_no_coverage_line_that_does_not_say_what_ran_is_refused(tmp_path):
    # A line the driver cannot read as "ran this file" is not read as "ran nothing".
    log = tmp_path / "reads.jsonl"
    log.write_text(json.dumps({"k": "no_coverage", "p": "/x/python"}) + "\n", encoding="utf-8")
    got = GR._reads(log, tmp_path, S175.rcfg(), [(tmp_path, "tree")], {})
    assert got["no_coverage"] == ["/x/python"] and got["no_coverage_ran"]


def test_the_hook_does_nothing_new_when_it_is_not_recording(tmp_path):
    # The hook on PYTHONPATH with none of the recorder's variables set, and no coverage.py: it starts and says nothing.
    py = wrapper(tmp_path, "bare", block_coverage=True)
    # The child names the recorder's variables it was started with: with any set, this is not the case under test.
    say = "import os, sys; print('ran', [k for k in sys.argv[1:] if k in os.environ])"
    # Taken off inside the child's own process, as `GR.coverage_probe` does (SEL-277): while this file is itself recorded,
    # the outer hook gives them back to a child whose `env` leaves them out, and that child spoils this file's row.
    r = subprocess.run(["/bin/sh", "-c", GR._UNMEASURED_SH, str(py), "-c", say, *GR.MEASURE_ENV],
                       env={**os.environ, "PYTHONPATH": str(GR.HOOK_DIR)}, capture_output=True, text=True, timeout=60)
    assert (r.returncode, r.stdout.strip(), r.stderr) == (0, "ran []", "")
