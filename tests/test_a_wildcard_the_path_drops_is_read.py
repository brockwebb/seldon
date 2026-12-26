"""SEL-322: the session guard reads a word whose wildcard goes away when its path is shortened.

`cc_tasks/2026-12-26_SEL-322_the_session_guard_reads_a_word_whose_wildcard_goes_away_when_its_path_is_shortened.md`;
governing AD-038-R44 (ADDENDA 17, 20 and 33) and SEL-291 (a gate that fails refuses the call).

`cat a[1]/../b` made `_command_reach` raise `min() iterable argument is empty`: the word was tested for a wildcard, the
path was shortened, and the wildcard was then looked for in what was left. The guard's functions are called with text
only: no command here is run.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from seldon.core import controls as C

#: The two words of factory OODA-601's report, and its inline Python script.
DROPPED = {
    "bracket": "cat a[1]/../b",
    "star": "ls d*/../x",
    "inline_python": """python -c "print(x['K']+'/../y')" """,
}


@pytest.fixture
def vault(tmp_path):
    v = (tmp_path / "vault").resolve()
    (v / "secrets").mkdir(parents=True)
    (v / "secrets" / "x").write_text("s", encoding="utf-8")
    (tmp_path / "other").mkdir()
    return v


def _refusal(command: str, cwd: Path, vault: Path) -> str | None:
    return C.refusal({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}, [str(vault / "secrets")])


@pytest.mark.parametrize("command", DROPPED.values(), ids=DROPPED)
def test_a_word_that_loses_its_wildcard_is_read_and_goes_through(vault, command):
    guarded = [str(vault / "secrets")]
    assert C._command_reach(command, vault.parent / "other", guarded) is None
    assert _refusal(command, vault.parent / "other", vault) is None


@pytest.mark.parametrize("word", [
    "{v}/d*/../secrets", "{v}/d*/../secrets/x", "{v}/a[1]/../secrets/x", "{v}/d?/e*/../../secrets/x",
    "../vault/d*/../secrets/x", "d*/../../vault/secrets/x",
])
def test_a_shortened_path_that_is_or_lies_in_a_guarded_folder_is_refused(vault, word):
    """By `_command_reach` itself, not only by `command_paths` before it, and with the guard's own words."""
    command, other = "cat " + word.format(v=vault), vault.parent / "other"
    root = str(vault / "secrets")
    assert C._command_reach(command, other, [root]) == root
    assert _refusal(command, other, vault) == C._reason("Bash", root)


def test_a_shortened_path_above_a_guarded_folder_is_refused_to_a_recursive_program_only(vault):
    """The parent rule `_command_reach` already has: `grep -r` reads below its operand, `ls` does not."""
    other, root = vault.parent / "other", str(vault / "secrets")
    assert _refusal(f"grep -r x {vault}/d*/..", other, vault) == C._reason("Bash", root)
    assert _refusal(f"ls {vault}/d*/..", other, vault) is None


def test_a_shortened_path_through_a_link_to_a_guarded_folder_is_refused(vault):
    """The control for resolving the shortened path: a link the word names in plain text is followed."""
    other, root = vault.parent / "other", str(vault / "secrets")
    (other / "link").symlink_to(vault)
    assert C._command_reach("cat d*/../link/secrets/x", other, [root]) == root


def test_a_wildcard_that_stays_is_read_as_before(vault):
    other, root = vault.parent / "other", str(vault / "secrets")
    assert _refusal(f"cat {vault}/d*/../secr*/x", other, vault) == C._reason("Bash", root)
    assert _refusal(f"cat {vault}/secr*/x", other, vault) == C._reason("Bash", root)
    assert _refusal("ls d*/y", other, vault) is None


# ================================================================== the same shape elsewhere in the file (item 4)

def test_a_wildcard_word_in_a_directory_whose_own_name_holds_a_bracket_is_read(tmp_path):
    """The word is tested for a wildcard, and its place is then looked for in the working directory and the word joined.
    A directory really named `a[1]` was read as a pattern, which does not match its own name."""
    v = (tmp_path / "a[1]" / "vault").resolve()
    (v / "secrets").mkdir(parents=True)
    root = str(v / "secrets")
    for command in ("cat secr*/x", f"cat '{v}'/secr*/x"):
        assert _refusal(command, v, v) == C._reason("Bash", root), command
    assert _refusal("cat note*", v, v) is None


def test_a_glob_pattern_that_climbs_after_its_wildcard_is_read(vault):
    """`_glob_root` cuts the pattern at its wildcard, and a `..` after that leaves the directory it cut to."""
    other, root = vault.parent / "other", str(vault / "secrets")

    def glob(pattern):
        return C.refusal({"tool_name": "Glob", "tool_input": {"pattern": pattern, "path": str(other)},
                          "cwd": str(other)}, [root])

    assert glob(f"{other}/d*/../../vault/secrets/*") == C._reason("Glob", root)
    assert glob(f"{vault}/secrets/d*/../../../other/*") == C._reason("Glob", root)
    assert glob(f"{other}/d*/../e/*") is None
