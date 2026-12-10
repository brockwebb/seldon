"""SEL-212: `seldon project new`'s ignore step writes a tracked rule for `.DS_Store`, as it does for `.seldon/`.

macOS Finder leaves `.DS_Store` in any folder it opens. In a primary checkout with no rule for it, the file is an
untracked path the reconciler names in no class, and c7 refuses every task until a person acts (DIAG-005 P10:
critical-thinking-ai, 2026-12-08, six passes, 1,580 s). The rule belongs in the tracked `.gitignore` (gitignore(5),
"Which file to place a pattern in"; SEL-020's `_tracked_ignore_rule`), never in `.git/info/exclude`.

The fixtures are SEL-020's: a scratch repository made with real git, the step called directly.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from seldon.core import project_new as PN
from seldon.core import reconcile as R

PLANTED = (".DS_Store", "docs/.DS_Store")


def _git(d, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                          cwd=d, capture_output=True, text=True, check=True).stdout


def _repo(tmp_path, gitignore: str | None = None) -> Path:
    d = tmp_path / "p"
    d.mkdir()
    _git(d, "init", "-q", "-b", "main")
    _git(d, "config", "core.hooksPath", "/dev/null")      # no hook of the machine's runs in a scratch repository
    (d / "README.md").write_text("x\n")
    if gitignore is not None:
        (d / ".gitignore").write_text(gitignore)
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", "init")
    return d


def _plant(d: Path) -> None:
    for rel in PLANTED:
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(b"\x00\x00\x00\x01Bud1")


def _ignore_source(d: Path, rel: str) -> str:
    out = subprocess.run(["git", "check-ignore", "-v", "--no-index", rel], cwd=d, capture_output=True, text=True)
    assert out.returncode == 0, f"{rel} is not ignored: {out.stderr}"
    return out.stdout.split(":", 1)[0]


def test_a_project_without_the_rule_gains_it_in_its_tracked_gitignore(tmp_path):
    d = _repo(tmp_path, ".env\n")
    step = PN.ignore_step(d)
    assert step.status == "changed" and step.wrote == [".gitignore"]
    lines = (d / ".gitignore").read_text().splitlines()
    assert lines[0] == ".env" and ".DS_Store" in lines and ".seldon/" in lines
    for rel in PLANTED:
        assert _ignore_source(d, rel) == ".gitignore"
    # The step converges: a second run writes nothing.
    text = (d / ".gitignore").read_text()
    assert PN.ignore_step(d).status == "ok"
    assert (d / ".gitignore").read_text() == text


def test_a_rule_only_in_info_exclude_still_gains_the_tracked_line(tmp_path):
    d = _repo(tmp_path, ".seldon/\n")
    (d / ".git" / "info").mkdir(parents=True, exist_ok=True)
    (d / ".git" / "info" / "exclude").write_text(".DS_Store\n")
    step = PN.ignore_step(d)
    assert step.status == "changed"
    assert ".DS_Store" in (d / ".gitignore").read_text().splitlines()
    for rel in PLANTED:
        assert _ignore_source(d, rel) == ".gitignore"


def test_a_tracked_rule_in_any_form_is_left_byte_for_byte(tmp_path):
    for i, existing in enumerate((".seldon/\n**/.DS_Store\n", ".seldon\n.DS_Store\n", "# x\n.seldon/\n*.DS_Store\n")):
        (tmp_path / str(i)).mkdir()
        d = _repo(tmp_path / str(i), existing)
        step = PN.ignore_step(d)
        assert step.status == "ok", (existing, step)
        assert (d / ".gitignore").read_bytes() == existing.encode()


def test_the_reconciler_lists_the_planted_files_before_and_not_after(tmp_path):
    d = _repo(tmp_path, ".seldon/\n")
    _plant(d)
    before = {u["path"] for u in R.classify(d, {}, set())["unreconciled"]}
    assert set(PLANTED) <= before
    step = PN.ignore_step(d)
    assert step.status == "changed"
    diff = _git(d, "status", "--porcelain", "-uall").splitlines()
    assert diff == [" M .gitignore"], diff        # the step changed one file and nothing else
    _git(d, "commit", "-q", "-m", "ignore", "--", ".gitignore")
    assert R.classify(d, {}, set())["unreconciled"] == []
