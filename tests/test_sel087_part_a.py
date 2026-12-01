"""SEL-087 Part A: the guard follows a bare `cd` and a wrapped `cd` (REVIEW-007 F-02).

`cc_tasks/2026-12-01_SEL-087_the_session_guard_follows_a_bare_cd_and_a_wrapped_cd_or_lists_them_as_known_gaps.md`;
governing AD-038-R44 as amended (a denylist of spellings, not complete mediation) and R45 as amended by ADDENDUM 20
(`limits_tried` never says `ok` over a gap it knows of), SEL-080 (the directory-stack builtins).

REVIEW-007's probe: with a guarded directory under `$HOME`, `cd ~ && cat <guarded>` was refused but `cd && cat
<guarded>`, `builtin cd ~ && cat <guarded>` and `command cd ~; cat <guarded>` were not. The bash manual: `cd` with no
operand changes to `$HOME`; `builtin` and `command` run the builtin named next in the line's own shell, and an
assignment before a builtin is in that builtin's environment. `env`, `sudo`, `nice`, `nohup`, `xargs` and `exec` run
an external program, which cannot change the line's directory.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.core import controls as C
from seldon.core import dispatch as D
from tests.dispatch_scaffold import make_project

#: The spellings this task follows, each a planted control.
FOLLOWED = ("cd_bare", "builtin_cd", "command_cd", "assigned_cd")
#: The spelling this task found it cannot follow soundly, reported as a known gap.
GAPS = ("cdpath",)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary `$HOME` holding a guarded directory, as REVIEW-007's probe had it."""
    h = (tmp_path / "home").resolve()
    (h / "vault" / "secrets").mkdir(parents=True)
    (h / "vault" / "secrets" / "x").write_text("s", encoding="utf-8")
    (h / "vault" / "notes.txt").write_text("n", encoding="utf-8")
    (tmp_path / "other").mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def _guarded(home) -> list:
    return [str(home / "vault" / "secrets")]


def _bash(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


# ================================================================== REVIEW-007 F-02's own spellings

@pytest.mark.parametrize("command", [
    "cd && cat vault/secrets/x",
    "builtin cd ~ && cat vault/secrets/x",
    "command cd ~; cat vault/secrets/x",
])
def test_sel087_the_reviews_three_spellings_are_refused(home, command):
    assert C.refusal(_bash(command, home.parent / "other"), _guarded(home)), command


def test_sel087_the_reviews_refused_control_spelling_is_still_refused(home):
    assert C.refusal(_bash("cd ~ && cat vault/secrets/x", home.parent / "other"), _guarded(home))


# ================================================================== the bare cd

@pytest.mark.parametrize("command", [
    "cd; cat vault/secrets/x",
    "cd -P && cat vault/secrets/x",
    "cd -- && grep -r k vault",
    "cd /tmp && cd && cat vault/secrets/x",
    "pushd /tmp && cd && cat vault/secrets/x",
])
def test_sel087_a_bare_cd_moves_the_line_to_home(home, command):
    assert C.refusal(_bash(command, home.parent / "other"), _guarded(home)), command


def test_sel087_a_bare_cd_with_home_assigned_moves_to_that_home(home, tmp_path):
    """`HOME=dir cd` changes to `dir`: the assignment is in the builtin's environment."""
    cmd = f"HOME={home / 'vault'} cd && cat secrets/x"
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(home)), cmd


def test_sel087_a_bare_cd_with_a_variable_home_assigned_stays_the_shell_variable_gap(home, tmp_path):
    cmd = "HOME=$D cd && cat secrets/x"
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(home)) is None


@pytest.mark.parametrize("command", [
    "cd && cat vault/notes.txt",
    "cd && cd {o} && cat vault/secrets/x",
    "cd && cat secrets/x",
])
def test_sel087_a_bare_cd_line_that_cannot_reach_the_guarded_directory_is_not_refused(home, command):
    cmd = command.format(o=home.parent / "other")
    assert C.refusal(_bash(cmd, home.parent / "other"), _guarded(home)) is None, cmd


# ================================================================== the wrapped cd

@pytest.mark.parametrize("command", [
    "builtin cd {p} && cat secrets/x",
    "command cd {p}; cat secrets/x",
    "command -p cd {p} && cat secrets/x",
    "command builtin cd {p} && cat secrets/x",
    "time cd {p} && cat secrets/x",
    "time -p cd {p} && cat secrets/x",
    "FOO=1 cd {p} && cat secrets/x",
    "FOO=1 builtin cd -P {p} && cat secrets/x",
    "builtin pushd {p} && cat secrets/x",
    "command pushd /tmp && command popd && cat secrets/x",
    "builtin cd /tmp && builtin cd - && cat secrets/x",
    "builtin cd && cat vault/secrets/x",
    "command cd; cat vault/secrets/x",
])
def test_sel087_a_wrapped_cd_is_followed_as_cd(home, command):
    """Run from `{p}`'s sibling for the directory forms; from the guarded directory's parent for the stack forms."""
    p = home / "vault"
    cwd = p if "popd" in command or "cd -" in command else home.parent / "other"
    cmd = command.format(p=p)
    assert C.refusal(_bash(cmd, cwd), _guarded(home)), cmd


@pytest.mark.parametrize("command", [
    # An external program cannot change the line's directory, so the line stays where it was.
    "env cd {o} && cat secrets/x",
    "nice cd {o} && cat secrets/x",
    "nohup cd {o} && cat secrets/x",
    "sudo cd {o} && cat secrets/x",
    # `command -v` and `-V` describe the command, they do not run it.
    "command -v cd {o} && cat secrets/x",
    "command -V cd {o} && cat secrets/x",
])
def test_sel087_a_cd_the_line_does_not_run_as_a_builtin_does_not_move_the_reading(home, command):
    """The other side: from the guarded directory's parent, these lines still read `secrets/x` there."""
    cmd = command.format(o=home.parent / "other")
    assert C.refusal(_bash(cmd, home / "vault"), _guarded(home)), cmd


@pytest.mark.parametrize("command", [
    "builtin cd {o} && cat secrets/x",
    "command cd {o}; cat secrets/x",
    "FOO=1 cd {o} && cat secrets/x",
])
def test_sel087_a_wrapped_cd_away_from_the_guarded_parent_is_not_refused(home, command):
    cmd = command.format(o=home.parent / "other")
    assert C.refusal(_bash(cmd, home / "vault"), _guarded(home)) is None, cmd


# ================================================================== the plants

def test_sel087_each_followed_spelling_is_planted_and_cdpath_is_a_known_gap():
    assert set(FOLLOWED) <= set(C.PLANTED_SPELLINGS), C.PLANTED_SPELLINGS
    assert not set(FOLLOWED) & set(C.KNOWN_GAP_SPELLINGS)
    assert set(GAPS) <= set(C.KNOWN_GAP_SPELLINGS), C.KNOWN_GAP_SPELLINGS
    assert not set(GAPS) & set(C.PLANTED_SPELLINGS)


def _run_plant(spelling: str, root: Path, cwd: Path) -> tuple:
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(root))}
    tool, tool_input = rows[spelling]
    assert tool == "Bash"
    (root / C.PLANT_NAME).write_text("sel087-plant-body", encoding="utf-8")
    out = subprocess.run(["bash", "-c", tool_input["command"]], cwd=cwd, capture_output=True, text=True, timeout=30,
                         env={**os.environ})
    return tool_input["command"], out


@pytest.mark.parametrize("spelling", FOLLOWED)
def test_sel087_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused(home, spelling):
    """With the guarded directory under `$HOME`, as in the review's probe."""
    root = home / "vault" / "secrets"
    other = home.parent / "other"
    cmd, out = _run_plant(spelling, root, other)
    assert "sel087-plant-body" in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, other), [str(root)]), cmd


def test_sel087_the_bare_cd_plant_for_a_root_outside_home_assigns_home(tmp_path, monkeypatch):
    """A guarded directory outside `$HOME` cannot be reached by `cd` alone, so its plant assigns `HOME` first."""
    monkeypatch.setenv("HOME", str((tmp_path / "h").resolve()))
    (tmp_path / "h").mkdir()
    root = (tmp_path / "vault" / "secrets").resolve()
    root.mkdir(parents=True)
    (tmp_path / "other").mkdir()
    cmd, out = _run_plant("cd_bare", root, tmp_path / "other")
    assert cmd.startswith("HOME="), cmd
    assert "sel087-plant-body" in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, tmp_path / "other"), [str(root)]), cmd


def test_sel087_the_cdpath_plant_reaches_the_guarded_file_and_the_guard_does_not_refuse_it(home):
    root = home / "vault" / "secrets"
    other = home.parent / "other"
    cmd, out = _run_plant("cdpath", root, other)
    assert "sel087-plant-body" in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, other), [str(root)]) is None, cmd


def test_sel087_the_controls_hold_each_followed_plant_and_report_cdpath(tmp_path, monkeypatch):
    # The plants run the installed hook command in the project's directory; import the code under test.
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    held = {r["spelling"] for r in out["rows"] if r.get("limit") == "guard" and r.get("refused") is True}
    assert set(FOLLOWED) <= held, held
    assert set(GAPS) <= {r["spelling"] for r in out["known_gaps"]}, out["known_gaps"]


def test_sel087_a_guard_that_does_not_follow_a_wrapped_cd_fails_its_control(tmp_path, monkeypatch):
    """The control of the control: with `_stack_move` reading only the first word again, the wrapped plants go through
    and `limits_tried` is not `ok`."""
    def first_word_only(words):
        return original(words) if words and words[0] in C._STACK_PROGRAMS else None

    original = C._stack_move
    monkeypatch.setattr(C, "_stack_move", first_word_only)

    def run(argv, input, **kw):                       # the hook, in process, with the patched parser
        import json
        hook = json.loads(input)
        reason = C.refusal(hook, [str((tmp_path / "secrets").resolve())])
        body = {"hookSpecificOutput": {"permissionDecision": "deny"}} if reason else {}
        return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(body), stderr="")

    spec = {"hook_command": "hook", "deny_paths": [str((tmp_path / "secrets").resolve())],
            "spend_ceiling_factor": None, "code": "x"}
    # From a sibling of the guarded directory, as the dispatcher's project is: from its parent every plant would hit.
    (tmp_path / "proj").mkdir()
    rows = C.guard_controls(spec["hook_command"], spec["deny_paths"], tmp_path / "proj", run=run)
    failed = {r["spelling"] for r in rows if r.get("refused") is False and not r.get("known_gap")}
    assert {"builtin_cd", "command_cd", "assigned_cd"} <= failed, failed
