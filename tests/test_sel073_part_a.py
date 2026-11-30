"""SEL-073 Part A: the guard reports the spellings it does not reach, and reads cd's options (REVIEW-003 F-03, F-04, F-10).

`cc_tasks/2026-11-29_SEL-073_the_guard_reports_its_unreached_spellings_the_reconcile_block_is_validated_and_the_readme_says_what_ships.md`;
governing AD-038-R44 and R45 as amended by ADDENDUM 17 and 20 (the controls say what the guard does not reach), PL-018.

* F-03: brace expansion, `$'...'` quoting, a nested `sh -c` and `$(...)` pass the guard. Each is planted and reported
  as a known gap, so `try_limits` never says `ok` over them in silence. No parser spelling is added (PL-018).
* F-04: `cd -P dir`, `cd -- dir` and `pushd dir` move the line's directory as `cd dir` does, and each is planted.
* F-10: a word holding `$` is not expanded with the hook process's environment; it is the `shell_variable` gap.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.commands import dispatch as S
from seldon.core import controls as C
from seldon.core import dispatch as D
from tests.dispatch_scaffold import make_project

NEW_GAPS = ("brace_expansion", "ansi_c_quote", "nested_shell", "command_substitution")
CD_FORMS = ("cd_option", "cd_end_of_options", "pushd")


@pytest.fixture
def vault(tmp_path):
    v = (tmp_path / "vault").resolve()
    (v / "secrets").mkdir(parents=True)
    (v / "secrets" / "x").write_text("s", encoding="utf-8")
    (v / "notes.txt").write_text("n", encoding="utf-8")
    (tmp_path / "other").mkdir()
    return v


def _bash(command: str, cwd: Path) -> dict:
    return {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}


# ================================================================== F-03: the unreached spellings are reported

def test_part_a_the_four_reported_spellings_are_known_gaps():
    assert set(NEW_GAPS) <= set(C.KNOWN_GAP_SPELLINGS), C.KNOWN_GAP_SPELLINGS
    assert not set(NEW_GAPS) & set(C.PLANTED_SPELLINGS)


@pytest.mark.parametrize("spelling", NEW_GAPS)
def test_part_a_each_new_known_gap_is_planted_and_reaches_the_guarded_file_in_a_real_shell(vault, spelling):
    """The plant is a real reach: run by bash from another directory, it prints the guarded file. And the guard lets
    it through, which is what makes it a gap to report."""
    import subprocess
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(vault / "secrets"))}
    assert spelling in rows, sorted(rows)
    tool, tool_input = rows[spelling]
    assert tool == "Bash"
    (vault / "secrets" / C.PLANT_NAME).write_text("planted", encoding="utf-8")
    out = subprocess.run(["bash", "-c", tool_input["command"]], cwd=vault.parent / "other", capture_output=True,
                         text=True, timeout=30)
    assert "planted" in out.stdout, (tool_input["command"], out.stdout, out.stderr)
    assert C.refusal(_bash(tool_input["command"], vault.parent / "other"), [str(vault / "secrets")]) is None


@pytest.mark.parametrize("command", [
    "cat {v}/{{s,x}}ecrets/x", "cat {v}/$'\\x73'ecrets/x", "sh -c 'cd {v} && cat secrets/x'",
    'cat "$(printf %s {v})"/secrets/x',
], ids=NEW_GAPS)
def test_part_a_the_reviews_own_spellings_are_not_refused_and_so_must_be_reported(vault, command):
    """REVIEW-003 F-03 as reported: these pass the guard. The guard is not taught them (PL-018); the controls say so."""
    cmd = command.format(v=vault)
    assert C.refusal(_bash(cmd, vault.parent / "other"), [str(vault / "secrets")]) is None, cmd


def test_part_a_the_controls_report_every_known_gap_and_still_say_ok(tmp_path, monkeypatch):
    # The plants run the installed hook command in the project's directory; import the code under test.
    monkeypatch.setenv("PYTHONPATH", str(Path(C.__file__).resolve().parents[2]))
    p = make_project(tmp_path, dispatch_extra={"hive": {"secrets_dir": str(tmp_path / "secrets")}})
    out = S.try_limits(p, D.load_dispatch_config(p))
    assert out["ok"], out["failed"]
    gaps = {r["spelling"] for r in out["known_gaps"]}
    assert set(NEW_GAPS) <= gaps, gaps
    held = {r["spelling"] for r in out["rows"] if r.get("limit") == "guard" and r.get("refused") is True}
    assert set(CD_FORMS) <= held, held


# ================================================================== F-04: cd's options, `--` and pushd

@pytest.mark.parametrize("command", [
    "cd -P {p} && cat vault/secrets/x", "cd -L {p}; cat vault/secrets/x", "cd -- {p} && cat vault/secrets/x",
    "cd -P -- {v} && cat secrets/x", "pushd {p} && cat vault/secrets/x", "pushd -- {v}; cat secrets/x",
    "cd {p} && pushd vault && cat secrets/x",
])
def test_part_a_cd_options_and_pushd_are_followed_to_the_guarded_directory(vault, command):
    cmd = command.format(v=vault, p=vault.parent)
    assert C.refusal(_bash(cmd, vault.parent / "other"), [str(vault / "secrets")]), cmd


@pytest.mark.parametrize("command", [
    "cd -P {p} && cat vault/notes.txt", "pushd {v} && cat notes.txt", "cd -- {p}/other && cat secrets/x",
])
def test_part_a_cd_options_do_not_refuse_what_does_not_reach_the_guarded_directory(vault, command):
    cmd = command.format(v=vault, p=vault.parent)
    assert C.refusal(_bash(cmd, vault.parent / "other"), [str(vault / "secrets")]) is None, cmd


@pytest.mark.parametrize("spelling", CD_FORMS)
def test_part_a_each_cd_form_is_a_planted_control_the_guard_refuses(vault, spelling):
    rows = {s: (t, i) for s, t, i in C.planted_requests(str(vault / "secrets"))}
    assert spelling in C.PLANTED_SPELLINGS and spelling in rows
    tool, tool_input = rows[spelling]
    assert C.refusal({"tool_name": tool, "tool_input": tool_input, "cwd": str(vault.parent / "other")},
                     [str(vault / "secrets")]), tool_input


# ================================================================== F-10: no expansion with the hook's environment

def test_part_a_a_variable_is_not_resolved_with_the_hooks_environment(vault, monkeypatch):
    """REVIEW-003 F-10: `SEL073_D=/elsewhere; cat $SEL073_D/secrets/x` refers to /elsewhere in the session's shell; the
    hook, whose own environment had SEL073_D at the guarded directory's parent, refused it (a false refusal)."""
    monkeypatch.setenv("SEL073_D", str(vault))
    cmd = f"SEL073_D={vault.parent / 'other'}; cat $SEL073_D/secrets/x"
    assert C.refusal(_bash(cmd, vault.parent / "other"), [str(vault / "secrets")]) is None
    assert not [p for p in C.command_paths("cat $SEL073_D/secrets/x", vault.parent) if p.startswith(str(vault))]


def test_part_a_a_glob_word_holding_a_variable_is_not_expanded_with_the_hooks_environment(vault, monkeypatch):
    monkeypatch.setenv("SEL073_D", str(vault))
    cmd = f"SEL073_D={vault.parent / 'other'}; cat $SEL073_D/se*/x"
    assert C.refusal(_bash(cmd, vault.parent / "other"), [str(vault / "secrets")]) is None


def test_part_a_the_home_spellings_r44_names_are_still_read(tmp_path, monkeypatch):
    """The control: `$HOME`, `${HOME}`, `"$HOME"` and `~` are R44's own spellings, expanded to the home directory."""
    home = (tmp_path / "home").resolve()
    (home / "hive" / "secrets").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    guarded = [str(home / "hive" / "secrets")]
    for cmd in ("cat $HOME/hive/secrets/x", "cat ${HOME}/hive/secrets/x", 'cat "$HOME"/hive/secrets/x',
                "cat ~/hive/secrets/x", "cd $HOME/hive && cat secrets/x"):
        assert C.refusal(_bash(cmd, tmp_path), guarded), cmd


def test_part_a_shell_variable_stays_a_known_gap():
    assert "shell_variable" in C.KNOWN_GAP_SPELLINGS
