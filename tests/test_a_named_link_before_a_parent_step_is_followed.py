"""SEL-336: the session guard follows a link named before a `..`, when the word also holds a wildcard.

`cc_tasks/2026-12-27_SEL-336_the_session_guard_follows_a_named_link_before_the_parent_step_after_it.md`; governing
AD-038-R44 (ADDENDA 17, 20 and 33).

`other/dlink` is a link to `vault/dir`, so a shell in `other` opens `dlink/../secr*/x` as `vault/secrets/x` (POSIX.1-2017
XBD 4.13). The guard shortened the word as text first and judged `other/secr*/x`. The guard's functions are called with
text only: no command here is run.
"""
from __future__ import annotations

import pytest

from seldon.core import controls as C


@pytest.fixture
def tree(tmp_path):
    t = tmp_path.resolve()
    for d in ("vault/secrets", "vault/dir", "other/secrets", "other/plain", "clear/dir"):
        (t / d).mkdir(parents=True)
    (t / "other" / "dlink").symlink_to(t / "vault" / "dir")
    (t / "vault" / "out").symlink_to(t / "clear" / "dir")
    return t


def _refusal(command, cwd, tree):
    return C.refusal({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)},
                     [str(tree / "vault" / "secrets")])


@pytest.mark.parametrize("command", [
    "cat dlink/../secr*/x",
    "cat {t}/other/dlink/../secr*/x",
    "cat ./dlink/../secr*/x",
    "cat plain/../dlink/../secr*/x",
    "cat dlink/../../vault/secr*/x",
    "cat dlink/../s*/../secrets/x",        # the wildcard goes away when the word is shortened (SEL-322)
    "grep -r x dlink/../../v*",            # a recursive program is refused a folder above the guarded one too
])
def test_a_link_named_before_a_parent_step_is_followed(tree, command):
    root = str(tree / "vault" / "secrets")
    command = command.format(t=tree)
    assert C._command_reach(command, tree / "other", [root]) == root
    assert _refusal(command, tree / "other", tree) == C._reason("Bash", root)


def test_a_link_that_leads_away_from_the_guarded_folder_goes_through(tree):
    """`out` is a link to `clear/dir`, so `out/..` is `clear`, where nothing is guarded."""
    assert _refusal("cat out/../secr*/x", tree / "vault", tree) is None


def test_a_working_directory_that_is_itself_a_link_is_followed(tree):
    """The kernel opens `..` as the parent of the directory the link leads to."""
    assert _refusal("cat ../secr*/x", tree / "other" / "dlink", tree) == C._reason("Bash", str(tree / "vault" / "secrets"))


def test_a_folder_that_is_no_link_is_read_as_before(tree):
    root = str(tree / "vault" / "secrets")
    assert _refusal("cat dir/../secr*/x", tree / "vault", tree) == C._reason("Bash", root)
    assert _refusal("cat missing/../secr*/x", tree / "vault", tree) == C._reason("Bash", root)
    assert _refusal("cat plain/../secr*/x", tree / "other", tree) is None


def test_a_link_that_cannot_be_followed_falls_back_to_the_text(tree):
    """A link to itself: the word is judged as it was before, and the gate does not fail."""
    (tree / "vault" / "loop").symlink_to(tree / "vault" / "loop")
    assert _refusal("cat loop/../secr*/x", tree / "vault", tree) == C._reason("Bash", str(tree / "vault" / "secrets"))


def test_a_wildcard_that_expands_to_a_link_stays_the_known_gap(tree):
    """The guard does not expand wildcards on disk (PL-018)."""
    for command in ("cat d*/../secrets/x", "cat d*/../secr*/x"):
        assert _refusal(command, tree / "other", tree) is None, command
