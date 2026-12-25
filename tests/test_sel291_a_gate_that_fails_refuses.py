"""SEL-291: two checks that read their own failure as a pass (REVIEW-018 F-05 and F-06).

`cc_tasks/2026-12-24_SEL-291_the_tool_gate_refuses_when_it_fails_and_an_unwatched_child_refuses_its_reach_row.md`.

- F-05: the CLI lets a tool call through when its PreToolUse hook exits with any code but 0 or 2, and `seldon dispatch
  tool-gate` exited 1 on an exception while it decided. Every failure to decide is now a refusal that names the error.
- F-06: a Python child given `-E`, `-I` or `-S` ignores the recorder's `PYTHONPATH` (`-S`: coverage.py's `.pth` too), and
  the hook read only its environment. A child whose code nothing measures now refuses the reach row.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys

import pytest
from click.testing import CliRunner

from seldon.commands import dispatch_stations as DS
from seldon.core import controls as C
from seldon.core import dispatch as D
from seldon.core import gate_reach as GR
from tests.dispatch_scaffold import SELDON_REPO, make_project
from tests.test_a_helper_that_runs_no_project_code_does_not_spoil_a_recording import UNIT, _record
from tests.test_sel175_the_scheduled_run_re_records_the_reach_table import _clean_env  # noqa: F401  (autouse fixture)

UNKNOWN_HOME = {"scriptPath": "~nosuchuser/x.js"}


# ============================================================================================ F-05: the tool gate

def _call(p, tool="Bash", tool_input=None) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(p),
                       "tool_input": {"command": "true"} if tool_input is None else tool_input})


def _gate(p, monkeypatch, text, *flags):
    monkeypatch.delenv("SELDON_SESSION_ID", raising=False)
    monkeypatch.delenv(D.NETWORK_ALLOWLIST_ENV, raising=False)
    return CliRunner().invoke(DS.dispatch_group, ["tool-gate", "--project", str(p), *flags], input=text)


def _reason(stdout: str) -> str | None:
    """The refusal's reason, or None when the call was admitted."""
    for line in stdout.splitlines():
        if line.startswith("{"):
            out = json.loads(line)["hookSpecificOutput"]
            assert out["permissionDecision"] == "deny"
            return out["permissionDecisionReason"]
    return None


def test_a_workflow_script_in_an_unknown_users_home_is_refused_by_the_command_itself(tmp_path):
    p = make_project(tmp_path)
    env = {k: v for k, v in os.environ.items() if k not in ("SELDON_SESSION_ID", D.NETWORK_ALLOWLIST_ENV)}
    env["PYTHONPATH"] = os.pathsep.join([str(SELDON_REPO), env.get("PYTHONPATH", "")])
    argv = [sys.executable, "-m", "seldon", "dispatch", "tool-gate", "--project", str(p), C.NETWORK_HELD_FLAG]
    r = subprocess.run(argv, input=_call(p, "Workflow", UNKNOWN_HOME), capture_output=True, text=True, env=env, cwd=p,
                       timeout=60)
    assert r.returncode == 0, r.stderr
    # Its own reason, not the gate's failure.
    assert "NETWORK" in _reason(r.stdout) and "cannot read (RuntimeError)" in _reason(r.stdout)


@pytest.mark.parametrize("name, flags", [("refusal", ("--deny-path", "/x")), ("network_refusal", (C.NETWORK_HELD_FLAG,)),
                                         ("allowlist_from_env", (C.NETWORK_HELD_FLAG,))])
def test_a_check_that_raises_refuses_the_call_and_names_the_error(tmp_path, monkeypatch, name, flags):
    p = make_project(tmp_path)
    # The planted control: the same ordinary call goes through while the check works.
    fine = _gate(p, monkeypatch, _call(p), *flags)
    assert (fine.exit_code, _reason(fine.stdout)) == (0, None), fine.output

    def broken(*_a, **_k):
        raise KeyError("planted fault")
    monkeypatch.setattr(C, name, broken)
    res = _gate(p, monkeypatch, _call(p), *flags)
    assert res.exit_code == 0 and "KeyError" in _reason(res.stdout) and "planted fault" in _reason(res.stdout)


@pytest.mark.parametrize("text", ["not json", "", "[]", '"Bash"', "null", "{}"],
                         ids=["text", "empty", "list", "string", "null", "no_call"])
@pytest.mark.parametrize("flags", [(), (C.NETWORK_HELD_FLAG,)], ids=["no_header", "held"])
def test_input_that_names_no_call_is_refused(tmp_path, monkeypatch, text, flags):
    res = _gate(make_project(tmp_path), monkeypatch, text, *flags)
    assert res.exit_code == 0 and "GUARD" in _reason(res.stdout), res.output


def test_the_workflow_form_is_a_planted_control():
    (plant,) = [x for x in C._NETWORK_PLANTS if x[0] == "none_workflow_unknown_home"]
    _name, allow, tool, tool_input, admit = plant
    assert (tool, admit) == ("Workflow", False) and tool_input["scriptPath"].startswith("~")
    assert "RuntimeError" in C.network_refusal({"tool_name": tool, "tool_input": tool_input}, allow)["reason"]


# ============================================================================================ F-06: the reach row

STARTS = {
    "popen": "import subprocess\nsubprocess.run(['{py}', *F, 'pkg/core.py'], check=True)\n",
    "shell": "import subprocess\nsubprocess.run(' '.join(['true && {py}', *F, 'pkg/core.py']), shell=True, check=True)\n",
    "through_env": "import subprocess\nsubprocess.run(['/usr/bin/env', '{py}', *F, 'pkg/core.py'], check=True)\n",
    "exec": "import os\nos.execv('{py}', ['{py}', *F, 'pkg/core.py'])\n",
    "posix_spawn": "import os\nos.waitpid(os.posix_spawn('{py}', ['{py}', *F, 'pkg/core.py'], dict(os.environ)), 0)\n",
    "system": "import os\nassert os.system(' '.join(['{py}', *F, 'pkg/core.py'])) == 0\n",
}


def _tool(tmp_path, start: str, flags: list) -> tuple:
    """Record a unit whose helper, without coverage.py, starts a second one with `flags` on a project file."""
    return _record(tmp_path, ["{out}/tool.py"], files={"{out}/tool.py": f"F = {flags!r}\n" + start})


@pytest.mark.parametrize("start, flags", [
    *[(s, f) for s in STARTS for f in (["-E"], ["-I"])],
    ("popen", ["-S"]), ("popen", ["-IS"]), ("popen", ["-X", "dev", "-W", "ignore", "-bE"]),
], ids=lambda x: x if isinstance(x, str) else "".join(x))
def test_a_child_that_ignores_the_recorder_refuses_the_row(tmp_path, start, flags):
    got, row, make_table = _tool(tmp_path, STARTS[start], flags)
    assert row["no_coverage"] == [sys.executable] and got["failures"] == 1, row
    assert any("not watched" in x for x in row["no_coverage_ran"]), row["no_coverage_ran"]
    with pytest.raises(GR.RecordError, match=GR.NO_COVERAGE):
        make_table()


@pytest.mark.parametrize("start", list(STARTS))
def test_the_plain_form_still_names_the_file_it_ran(tmp_path, start):
    _got, row, _table = _tool(tmp_path, STARTS[start], [])
    assert row["no_coverage_ran"] == ["pkg/core.py"], row


@pytest.mark.parametrize("start", [
    "import subprocess\nsubprocess.run(['grep', '-E', 'python', '{out}/tool.py'], check=True)\n",
    "import subprocess\nsubprocess.run(\"printf '%s' x | grep -E x\", shell=True, check=True)\n",
    # The option belongs to the program Python runs, not to Python.
    "import subprocess\nsubprocess.run(['{py}', '-c', 'pass', '-E'], check=True)\n",
    "import subprocess\nsubprocess.run(['{py}', '-W', 'ignore', '{out}/none.py', '-I'], check=True)\n",
], ids=["grep", "grep_in_a_shell", "after_dash_c", "after_the_script"])
def test_an_option_that_is_not_pythons_does_not_refuse_the_row(tmp_path, start):
    got, row, make_table = _record(tmp_path, ["{out}/tool.py"], files={"{out}/tool.py": start, "{out}/none.py": ""})
    assert (row["no_coverage"], row["hook_errors"], got["failures"]) == ([], 0, 0), row
    assert UNIT in make_table().units


@pytest.mark.parametrize("flag", ["-E", "-I"])
def test_a_measured_process_may_start_its_own_python_isolated(tmp_path, flag):
    # coverage.py's `.pth` starts it there (`-E` and `-I` leave `site` on), so the row holds the code it ran. SEL-172's
    # session wiring makes such a call in every test session of this suite.
    got, row, _table = _record(tmp_path, ["-c", "pass"],
                               setup=f"    subprocess.run([sys.executable, {flag!r}, 'pkg/core.py'], check=True)\n")
    assert (row["no_coverage"], got["failures"]) == ([], 0), row
    assert "pkg/core.py" in row["reach"]


@pytest.mark.parametrize("child", [
    "[sys.executable, '-S', 'pkg/core.py']", "[sys.executable, '-IS', 'pkg/core.py']",
    # Another interpreter may have no coverage.py, and a child that ignores the hook cannot say so.
    "[{py!r}, '-E', 'pkg/core.py']",
], ids=["no_site", "isolated_no_site", "another_interpreter"])
def test_a_measured_process_that_starts_an_unmeasured_one_refuses_the_row(tmp_path, child):
    py = str(tmp_path / "bare" / "bin" / "python")      # what `_record` makes
    got, row, _table = _record(tmp_path, ["-c", "pass"],
                               setup=f"    subprocess.run({child.format(py=py)}, check=True)\n")
    assert got["failures"] == 1 and any("not watched" in x for x in row["no_coverage_ran"]), row


def _hook():
    """The hook's module, loaded beside the one this process may be running (its recording needs environment names this
    process may have, so they are off while it loads)."""
    spec = importlib.util.spec_from_file_location("_sel291_hook", GR.HOOK_DIR / "sitecustomize.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("argv, flag", [
    (["python3.12", "-E", "x.py"], "-E"), (["/usr/bin/python3", "-sIB", "x.py"], "-sIB"), (["python", "-IS"], "-IS"),
    (["python", "--check-hash-based-pycs", "always", "-S", "x.py"], "-S"),
    (["python", "-WE", "x.py"], None), (["python", "-XE", "x.py"], None), (["python", "-mE"], None),
    (["python", "x.py", "-E"], None), (["python", "-", "-E"], None), (["python"], None), ([], None),
    (["nohup", "nice", "python", "-I", "x.py"], "-I"), (["env", "A=1", "python3", "-E", "x.py"], "-E"),
    (["bash", "-lc", "cd /x; python3 -E x.py"], "-E"), (["sh", "-c", 'exec "$0" "$@"', "python", "-I", "x.py"], "-I"),
    (["sh", "-c", "sh -c 'python -S x.py'"], "-S"), (["sh", "-c", "python x.py && grep -E a b"], None),
    (["sh", "-c", "python -E 'an unbalanced quote"], "-E"), (["git", "commit", "-m", "python -E"], None),
    (["pythonic", "-E"], None),
])
def test_the_flags_are_read_as_python_reads_them(monkeypatch, argv, flag):
    for k in GR.MEASURE_ENV:
        monkeypatch.delenv(k, raising=False)
    assert [f[1] for f in _hook()._ignores_recorder(argv)] == ([flag] if flag else [])
