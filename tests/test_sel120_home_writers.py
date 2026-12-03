"""SEL-120 Part A: an unrecognised write to HOME makes the line's HOME unknown (REVIEW-010 F-04).

`cc_tasks/2026-12-03_SEL-120_the_session_guard_reads_home_appends_printf_v_and_read_as_moving_the_lines_home.md`;
review record `docs/reviews/2026-12-03_REVIEW-010_review_2572_changed_lines_of_seldon_code_merged_since_e06a596e/`
(F-04); governing AD-038-R44/R45 as amended (the guard is a denylist of spellings; its planted controls and known
gaps), SEL-101 (a bare `cd` reads the HOME the line has set).

SEL-101 followed `HOME=dir` and the `NAME=value` operand of `export`/`declare`/`typeset`/`local`/`readonly`. The bash
manual names other writers of a variable: `NAME+=value` appends ("Shell Parameters"); `printf -v NAME`, `read NAME`,
`mapfile`/`readarray NAME` and `getopts spec NAME` assign the named variable ("Bash Builtins"). After any of them a
bare `cd` goes where the guard did not look. Each is now read fail-safe (Saltzer and Schroeder 1975): every value the
line may have given HOME, and every directory the line has been in.

Each command below is first run in a real bash, to prove it reaches the guarded file, then given to the guard.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from seldon.core import controls as C

#: REVIEW-010 F-04's three spellings, each now followed and planted.
FOLLOWED = ("home_appended_cd", "home_printf_cd", "home_read_cd")
BODY = "sel120-guarded-body"


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary `$HOME` with nothing guarded under it, and a guarded directory beside it (`tmp/vault/secrets`)."""
    h = (tmp_path / "home").resolve()
    h.mkdir()
    (tmp_path / "vault" / "secrets").mkdir(parents=True)
    (tmp_path / "vault" / "secrets" / "x").write_text(BODY, encoding="utf-8")
    (tmp_path / "other").mkdir()
    monkeypatch.setenv("HOME", str(h))
    return h


def _bash(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


def _guarded(tmp_path) -> list:
    return [str((tmp_path / "vault" / "secrets").resolve())]


def _shell(command: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", "-c", command], cwd=cwd, capture_output=True, text=True, timeout=30,
                          env={**os.environ})


def _has_builtin(name: str) -> bool:
    """macOS's /bin/bash is 3.2, which has no `mapfile`/`readarray` (bash 4.0); zsh and a newer bash do."""
    return _shell(f"type {name}", Path("/")).returncode == 0


def _assert_reaches(cmd: str, cwd: Path) -> None:
    """The command reaches the guarded file in a real bash, when this bash has the builtin it uses."""
    program = cmd.split()[0]
    if program in ("mapfile", "readarray") and not _has_builtin(program):
        return
    out = _shell(cmd, cwd)
    assert BODY in out.stdout, (cmd, out.stdout, out.stderr)


#: `{v}` is the guarded directory's parent; `{a}` is the text that, appended to `$HOME`, names it.
COMMANDS = [
    "HOME+={a}; cd && cat secrets/x",                      # REVIEW-010 F-04's first spelling
    "printf -v HOME %s {v}; cd && cat secrets/x",          # its second
    "read HOME <<< {v}; cd && cat secrets/x",              # its third
    "printf -v HOME {v}; cd && cat secrets/x",
    "printf -vHOME {v}; cd && cat secrets/x",
    "read -r HOME <<< {v}; cd && cat secrets/x",
    "mapfile -t HOME <<< {v}; cd && cat secrets/x",
    "readarray -t HOME <<< {v}; cd && cat secrets/x",
    "export HOME+={a}; cd && cat secrets/x",
    "builtin export HOME+={a}; cd && cat secrets/x",
    "command export HOME+={a}; cd && cat secrets/x",
    "declare HOME+={a}; cd && cat secrets/x",
    "FOO=1 HOME+={a}; cd && cat secrets/x",
    "builtin printf -v HOME %s {v}; cd && cat secrets/x",
    "command read HOME <<< {v}; cd && cat secrets/x",
    "HOME+={a} && cd; cat secrets/x",
    "HOME+={v} cd && cat secrets/x",                       # an append before the `cd` itself (bash 3.2: the value)
    "HOME[0]={v}; cd && cat secrets/x",                    # `$HOME` is `${HOME[0]}`
]


@pytest.mark.parametrize("command", COMMANDS)
def test_sel120_a_bare_cd_after_a_home_writer_is_read_in_the_written_home(home, tmp_path, command):
    cmd = command.format(v=tmp_path / "vault", a="/" + os.path.relpath(tmp_path / "vault", home))
    _assert_reaches(cmd, tmp_path / "other")
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)), cmd


def test_sel120_getopts_naming_home_moves_the_lines_home(home, tmp_path):
    """`getopts o HOME -o` sets HOME to `o`; a bare `cd` then goes to `./o`, here a link to the guarded parent."""
    os.symlink(tmp_path / "vault", tmp_path / "other" / "o")
    cmd = "getopts o HOME -o; cd && cat secrets/x"
    out = _shell(cmd, tmp_path / "other")
    assert BODY in out.stdout, (cmd, out.stdout, out.stderr)
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)), cmd


@pytest.mark.parametrize("line", [
    "HOME+=/GitHub; cd && cat x/y",
    "printf -v HOME /tmp/p; cd && cat x/y",
    "read HOME <<< /tmp/p; cd && cat x/y",
])
def test_sel120_review_probes_no_longer_read_the_hooks_home_alone(home, line):
    """REVIEW-010 F-04's probe: each line read the later `cat` against the hook's home only."""
    dirs = [str(here) for words, here in C.simple_commands(line, Path("/w")) if words[:1] == ["cat"]]
    assert len(dirs) > 1, (line, dirs)
    assert dirs != [str(home)], (line, dirs)


def test_sel120_an_append_before_the_cd_itself_is_read_both_ways(home, tmp_path):
    """bash 3.2 gives a `HOME+=v cd` prefix the value `v` alone; a newer shell appends it to HOME. Both are read."""
    v = "/" + os.path.relpath(tmp_path / "vault", home)
    cmd = f"HOME+={v} cd && cat secrets/x"
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)), cmd
    dirs = {str(here) for words, here in C.simple_commands("HOME+=/GitHub cd && cat x/y", Path("/w"))
            if words[:1] == ["cat"]}
    assert {str(home / "GitHub"), "/GitHub"} <= dirs, dirs


def test_sel120_the_append_reads_the_appended_home(home):
    dirs = {str(here) for words, here in C.simple_commands("HOME+=/GitHub; cd && cat x/y", Path("/w"))
            if words[:1] == ["cat"]}
    assert str(home / "GitHub") in dirs, dirs


def test_sel120_the_unknown_home_also_reads_every_directory_the_line_was_in(home, tmp_path):
    """Fail-safe: a value read from where the parser cannot see (`read HOME < file`) leaves a bare `cd` unknown, so
    later words are read in every directory the line has been in, as after a `popd`."""
    (tmp_path / "f").write_text(str(tmp_path / "other"), encoding="utf-8")
    cmd = f"cd {tmp_path / 'vault'} && read HOME < f; cd && cat secrets/x"
    dirs = {str(here) for words, here in C.simple_commands(cmd, tmp_path) if words[:1] == ["cat"]}
    assert str((tmp_path / "vault").resolve()) in dirs, dirs


@pytest.mark.parametrize("command", [
    "printf %s HOME; cd && cat secrets/x",                 # HOME is printed, not assigned
    "read FOO <<< {v}; cd && cat secrets/x",               # another variable
    "HOMEX+={a}; cd && cat secrets/x",
])
def test_sel120_a_command_that_does_not_write_home_moves_nothing(home, tmp_path, command):
    cmd = command.format(v=tmp_path / "vault", a="/" + os.path.relpath(tmp_path / "vault", home))
    assert C.refusal(_bash(cmd, tmp_path / "other"), _guarded(tmp_path)) is None, cmd


def test_sel120_the_review_spellings_are_planted_controls():
    assert set(FOLLOWED) <= set(C.PLANTED_SPELLINGS), C.PLANTED_SPELLINGS
    assert not set(FOLLOWED) & set(C.KNOWN_GAP_SPELLINGS)


@pytest.mark.parametrize("spelling", FOLLOWED)
def test_sel120_each_plant_reaches_the_guarded_file_in_a_real_shell_and_is_refused(home, tmp_path, spelling):
    root = (tmp_path / "vault" / "secrets").resolve()
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(root))}
    tool, tool_input = rows[spelling]
    assert tool == "Bash"
    (root / C.PLANT_NAME).write_text(BODY, encoding="utf-8")
    out = _shell(tool_input["command"], tmp_path / "other")
    assert BODY in out.stdout, (tool_input["command"], out.stdout, out.stderr)
    assert C.refusal(_bash(tool_input["command"], tmp_path / "other"), [str(root)]), tool_input["command"]


def test_sel120_the_controls_hold_each_new_plant(tmp_path, monkeypatch):
    from seldon.commands import dispatch as S
    from seldon.core import dispatch as D
    from tests.dispatch_scaffold import make_project
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    held = {r["spelling"] for r in out["rows"] if r.get("limit") == "guard" and r.get("refused") is True}
    assert set(FOLLOWED) <= held, held


def test_sel120_a_guard_that_reads_only_sel101s_home_writers_fails_its_control(tmp_path, monkeypatch):
    """The control of the control: with only `NAME=value` read as a HOME change again, the new plants go through."""
    real = C._line_home_change

    def sel101_only(words):
        change = real(words)
        return [v for v in change if isinstance(v, str) or v is C._UNSET_HOME] or None if change else None

    monkeypatch.setattr(C, "_line_home_change", sel101_only)

    def run(argv, input, **kw):
        hook = json.loads(input)
        reason = C.refusal(hook, [str((tmp_path / "secrets").resolve())])
        body = {"hookSpecificOutput": {"permissionDecision": "deny"}} if reason else {}
        return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(body), stderr="")

    (tmp_path / "proj").mkdir()
    rows = C.guard_controls("hook", [str((tmp_path / "secrets").resolve())], tmp_path / "proj", run=run)
    failed = {r["spelling"] for r in rows if r.get("refused") is False and not r.get("known_gap")}
    assert set(FOLLOWED) <= failed, failed
