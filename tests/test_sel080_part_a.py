"""SEL-080 Part A: the guard refuses again the paths SEL-073 let through (REVIEW-005 F-01, F-02).

`cc_tasks/2026-12-01_sel_080_the_session_guard_refuses_again_the_paths_sel_073_let_through.md`; governing AD-038-R44
and R45 as amended by ADDENDUM 17 and 20, SEL-073 (REVIEW-003 F-04, F-10).

* F-01: a file tool does no shell expansion, so a `$` in its path argument is a literal character. SEL-073's rule (a
  word holding `$` is not resolved) is for Bash words; a file tool's path is resolved literally (`~` expanded).
* F-02: `pushd -n` does not change the directory; `popd`, `pushd +N`/`-N`, a bare `pushd` and `cd -` move it where the
  parser does not follow, so the words after them are read against every directory the line could be in.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.core import controls as C
from seldon.core import dispatch as D
from tests.dispatch_scaffold import make_project

STACK_FORMS = ("pushd_no_change", "popd", "pushd_rotation", "cd_back")


@pytest.fixture
def vault(tmp_path):
    v = (tmp_path / "vault").resolve()
    (v / "secrets").mkdir(parents=True)
    (v / "secrets" / "x").write_text("s", encoding="utf-8")
    (v / "notes.txt").write_text("n", encoding="utf-8")
    (tmp_path / "other").mkdir()
    return v


def _guarded(vault) -> list:
    return [str(vault / "secrets")]


def _bash(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


# ================================================================== F-01: a file tool's `$` is a literal character

@pytest.mark.parametrize("tool,key,rel", [
    ("Read", "file_path", "secrets/$x.md"),
    ("Edit", "file_path", "secrets/$/../x.md"),
    ("Write", "file_path", "secrets/${HOME}x"),
    ("Grep", "path", "secrets/$x"),
    ("Read", "file_path", "secrets/$(id)"),
])
def test_sel080_a_file_tools_path_holding_a_dollar_under_a_guarded_root_is_refused(vault, tool, key, rel):
    hook = {"tool_name": tool, "tool_input": {key: str(vault / rel)}, "cwd": str(vault.parent / "other")}
    assert C.refusal(hook, _guarded(vault)), hook


def test_sel080_a_relative_file_tool_path_holding_a_dollar_is_resolved_against_cwd(vault):
    hook = {"tool_name": "Read", "tool_input": {"file_path": "secrets/$x.md"}, "cwd": str(vault)}
    assert C.refusal(hook, _guarded(vault))


def test_sel080_a_file_tools_dollar_is_not_expanded_with_the_hooks_environment(vault, monkeypatch):
    """The control on the other side: the literal reading never expands a variable, so `$D/x` with the hook's own D
    at the guarded directory is the literal directory `$D` under cwd, not the guarded one."""
    monkeypatch.setenv("SEL080_D", str(vault / "secrets"))
    hook = {"tool_name": "Read", "tool_input": {"file_path": "$SEL080_D/x"}, "cwd": str(vault.parent / "other")}
    assert C.refusal(hook, _guarded(vault)) is None


def test_sel080_a_file_tools_tilde_is_still_expanded(tmp_path, monkeypatch):
    home = (tmp_path / "home").resolve()
    (home / "hive" / "secrets").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    hook = {"tool_name": "Read", "tool_input": {"file_path": "~/hive/secrets/$x"}, "cwd": str(tmp_path)}
    assert C.refusal(hook, [str(home / "hive" / "secrets")])


def test_sel080_the_own_task_guard_reads_a_dollar_path_literally(tmp_path):
    """`own_task_refusal` resolves the same file-tool argument: a `$/..` spelling of the task file is the task file."""
    (tmp_path / "cc_tasks").mkdir()
    (tmp_path / "cc_tasks" / "t.md").write_text("# T\n\nDo it.\n", encoding="utf-8")
    hook = {"tool_name": "Write", "cwd": str(tmp_path),
            "tool_input": {"file_path": str(tmp_path / "cc_tasks" / "$" / ".." / "t.md"), "content": "# U\n"}}
    assert C.own_task_refusal(hook, "cc_tasks/t.md")


def test_sel080_bash_words_holding_a_dollar_stay_the_known_gap(vault, monkeypatch):
    """F-10 is unchanged for Bash: its `$` is the session shell's, so the guard still does not resolve it."""
    monkeypatch.setenv("SEL080_D", str(vault))
    cmd = f"SEL080_D={vault.parent / 'other'}; cat $SEL080_D/secrets/x"
    assert C.refusal(_bash(cmd, vault.parent / "other"), _guarded(vault)) is None


# ================================================================== F-02: the directory stack builtins

@pytest.mark.parametrize("command", [
    # REVIEW-005's own spellings, with the line run from the guarded directory's parent.
    "pushd -n /tmp && cat secrets/x",
    "pushd /tmp && popd && cat secrets/x",
    "pushd /tmp && pushd +1 && cat secrets/x",
    "pushd /tmp && pushd -0 && cat secrets/x",
    "pushd /tmp && pushd && cat secrets/x",
    "cd /tmp && cd - && cat secrets/x",
    "cd /tmp; cd -P -; cat secrets/x",
    "pushd -n /tmp; popd -n; pushd /tmp; popd; grep -r k secrets",
])
def test_sel080_a_stack_builtin_does_not_leave_the_parser_at_the_last_pushed_directory(vault, command):
    assert C.refusal(_bash(command, vault), _guarded(vault)), command


def test_sel080_a_directory_only_pushed_without_a_change_is_one_the_line_can_reach(vault):
    """`pushd -n dir` pushes `dir` under the top of the stack; a later `popd` changes to it."""
    cmd = f"pushd -n {vault} && popd && cat secrets/x"
    assert C.refusal(_bash(cmd, vault.parent / "other"), _guarded(vault)), cmd


@pytest.mark.parametrize("command", [
    "pushd -n {v} && cat secrets/x",
    "cd {o} && popd -n && cat secrets/x",
    "pushd {v} && popd && cd {o} && cat secrets/x",
    "cd {o} && cd - && cat notes.txt",
])
def test_sel080_a_line_that_cannot_reach_the_guarded_directory_is_not_refused(vault, command):
    cmd = command.format(v=vault, o=vault.parent / "other")
    assert C.refusal(_bash(cmd, vault.parent / "other"), _guarded(vault)) is None, cmd


def test_sel080_the_sel073_cd_forms_are_still_followed(vault):
    for cmd in (f"pushd {vault.parent} && cat vault/secrets/x", f"cd -P {vault} && cat secrets/x"):
        assert C.refusal(_bash(cmd, vault.parent / "other"), _guarded(vault)), cmd
    assert C.refusal(_bash(f"pushd {vault} && cat notes.txt", vault.parent / "other"), _guarded(vault)) is None


# ================================================================== the plants

def test_sel080_each_stack_form_is_a_planted_spelling():
    assert set(STACK_FORMS) <= set(C.PLANTED_SPELLINGS), C.PLANTED_SPELLINGS
    assert not set(STACK_FORMS) & set(C.KNOWN_GAP_SPELLINGS)


@pytest.mark.parametrize("spelling", STACK_FORMS)
def test_sel080_each_stack_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused(vault, spelling):
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(vault / "secrets"))}
    tool, tool_input = rows[spelling]
    assert tool == "Bash"
    (vault / "secrets" / C.PLANT_NAME).write_text("sel080-plant-body", encoding="utf-8")
    other = vault.parent / "other"
    out = subprocess.run(["bash", "-c", tool_input["command"]], cwd=other, capture_output=True, text=True, timeout=30)
    assert "sel080-plant-body" in out.stdout, (tool_input["command"], out.stdout, out.stderr)
    assert C.refusal(_bash(tool_input["command"], other), _guarded(vault)), tool_input["command"]


def test_sel080_the_controls_hold_every_stack_plant(tmp_path, monkeypatch):
    # The plants run the installed hook command in the project's directory; import the code under test.
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    held = {r["spelling"] for r in out["rows"] if r.get("limit") == "guard" and r.get("refused") is True}
    assert set(STACK_FORMS) <= held, held
