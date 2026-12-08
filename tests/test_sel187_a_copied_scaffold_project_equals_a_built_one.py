"""SEL-187 (AD-041-R5, R8, plan item 2): a whole-pass test's scaffold project is copied from a template built once per
process, and the copy equals a project built from nothing.

`make_project` copies a template; `build_project` is today's build, kept as the reference and as the path for any
option the template does not cover. For the default options and each option the template covers, a copied project and
a built one must have:
- the same tracked files, byte for byte, with the same modes;
- the same commits as a test can see them: count, messages, trees, authors, and the same reflog messages;
- the same hooks (the tracked `.githooks/`, `core.hooksPath` and `seldon.python`), working at the copy's own path;
- the same configuration, with each project's own paths in it and no path of the template's;
- the same untracked files (the stub `claude` naming its own spec), and the models home at its own path;
- a working origin at its own path, holding the same `main`.

ADDENDUM 01: the stand-in for the controls' probe is registered by the project's own resolved path, so a copy must be
registered itself. A missed registration changes no outcome (SEL-184's contract test), so it is asserted here directly,
on the copy's path and not on the template's.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from seldon.core import sessions_port as SP
from tests import dispatch_scaffold as S

#: Each option the template covers, and the default. `real_probe` changes no byte on disk (ADDENDUM 01 section 1).
COVERED = {
    "default": {},
    "real_probe": {"real_probe": True},
    "no_union_store": {"union_store": False},
    "untracked_store": {"track_store": False},
    "common_dir_store": {"placement": "common_dir"},
    "parallel": {"dispatch_extra": {"max_parallel": 2, "worktree_per_task": True}},
    "no_gate": {"dispatch_extra": {"gate_command": None}},
}


def _git(p: Path, *a) -> str:
    return S.git(p, *a).stdout


def _norm(text: str, root: Path) -> str:
    for form in sorted({str(root.resolve()), str(root)}, key=len, reverse=True):
        text = text.replace(form, "<ROOT>")
    return text


def _view(root: Path, p: Path) -> dict:
    """Everything a test can see of a scaffold project, with its own root written `<ROOT>`."""
    view = {
        "tracked": _git(p, "ls-files", "-s"),
        "log": _git(p, "log", "--format=%T%x00%P%x00%an <%ae>%x00%cn <%ce>%x00%B", "main"),
        "commits": _git(p, "rev-list", "--count", "main"),
        "reflog": _git(p, "reflog", "--format=%gs", "main"),
        "config": _norm(_git(p, "config", "--list", "--show-scope"), root),
        "hooks_path": _norm(_git(p, "config", "--get", "core.hooksPath"), root),
        "status": _git(p, "status", "--porcelain=v1", "--branch", "--untracked-files=all"),
        "origin": _norm(_git(p, "remote", "get-url", "origin"), root),
        "origin_main": _git(p, "ls-remote", "origin", "refs/heads/main").split()[0],
        "head": _git(p, "rev-parse", "HEAD").strip(),
    }
    files = {}
    for f in sorted(p.rglob("*")):
        if ".git" in f.relative_to(p).parts or not f.is_file():
            continue
        files[str(f.relative_to(p))] = (_norm(f.read_text(encoding="utf-8"), root), os.access(f, os.X_OK))
    view["files"] = files
    home = Path(os.environ["SELDON_MODELS_HOME"])
    view["models_home"] = _norm(str(home), root)
    view["lock_cli"] = _norm(str(yaml.safe_load((home / "models.lock.yaml").read_text())["cli"]["path"]), root)
    return view


def _template_paths_left(p: Path, origin: Path) -> list[str]:
    """Any file of the copy, its `.git` or its origin that still names a template directory."""
    roots = {str(t) for t in S._template_roots()} | {str(t.resolve()) for t in S._template_roots()}
    left = []
    for top in (p, origin):
        for f in top.rglob("*"):
            if f.is_file() and "objects" not in f.relative_to(top).parts:
                data = f.read_bytes()
                left += [f"{f}: {r}" for r in roots if r.encode() in data]
    return left


@pytest.mark.parametrize("opts", list(COVERED.values()), ids=list(COVERED))
def test_a_copied_project_equals_a_built_one(tmp_path, opts):
    built_root, copied_root = tmp_path / "built", tmp_path / "copied"
    built = S.build_project(built_root, **opts)
    built_view = _view(built_root, built)
    copied = S.make_project(copied_root, **opts)
    assert S.template_covers(copied_root, **opts), "this option must be copied, not built"
    copied_view = _view(copied_root, copied)

    assert copied == copied_root / "proj"
    # A commit's sha carries its time, which differs between any two builds; each origin must hold its own HEAD.
    for view in (built_view, copied_view):
        assert view.pop("origin_main") == view.pop("head")
    assert copied_view == built_view
    assert _template_paths_left(copied, copied_root / "origin.git") == []


def test_each_copy_has_its_own_fresh_init_commit_and_the_template_is_untouched(tmp_path):
    """A built project's `init` commit carries the time it was built, so two tests never share it. A copy gets the same:
    its commit is the template's with the copy's own time, in the copy and in its origin."""
    a = S.make_project(tmp_path / "a")
    time.sleep(1.1)
    b = S.make_project(tmp_path / "b")
    tpl = S._template_for(tmp_path / "b")
    sha = {p: S.git(p, "rev-parse", "HEAD").stdout.strip() for p in (a, b, tpl / "proj")}
    assert len(set(sha.values())) == 3, sha
    now = int(time.time())
    for p in (a, b):
        when = int(S.git(p, "show", "-s", "--format=%ct", "HEAD").stdout)
        assert now - 5 <= when <= now, (p, when, now)
        assert S.git(p, "fsck", "--no-dangling").returncode == 0
        assert S.git(p.parent / "origin.git", "rev-parse", "main").stdout.strip() == sha[p]
        assert S.git(p, "cat-file", "-t", sha[tpl / "proj"], check=False).returncode != 0, "template commit left"
    # Writing to one copy reaches neither the other nor the template.
    S.add_task(a, "only_in_a")
    assert not (b / "cc_tasks" / "only_in_a.md").exists()
    assert not (tpl / "proj" / "cc_tasks" / "only_in_a.md").exists()
    assert S.git(tpl / "proj", "rev-parse", "HEAD").stdout.strip() == sha[tpl / "proj"]


def test_a_copy_commits_through_its_own_hooks_and_pushes_to_its_own_origin(tmp_path):
    p = S.make_project(tmp_path)
    rel = S.add_task(p, "hooked")      # commits through the three hooks, then pushes
    assert S.git(p, "log", "-1", "--format=%s").stdout.strip() == "task hooked"
    assert S.git(tmp_path / "origin.git", "rev-parse", "main").stdout == S.git(p, "rev-parse", "HEAD").stdout
    # Both scopes the scaffold writes (`.git/config` absolute, `config.worktree` relative) name the copy's own hooks.
    for scope in ("--local", "--worktree"):
        hooks = Path(S.git(p, "config", scope, "--get", "core.hooksPath").stdout.strip())
        assert (p / hooks).resolve() == (p / ".githooks").resolve(), (scope, hooks)
    assert (p / rel).is_file()


def test_the_stand_in_is_registered_on_the_copys_own_path(tmp_path):
    """ADDENDUM 01 section 1: by default a copy answers from the stand-in, with `real_probe=True` from the real probe,
    for a copy and a built project alike; the template's own directory is never registered."""
    copied = S.make_project(tmp_path / "copied")
    built = S.build_project(tmp_path / "built")
    assert SP.for_project(copied) is SP.STAND_IN
    assert SP.for_project(copied.resolve()) is SP.STAND_IN
    assert SP.for_project(built) is SP.STAND_IN
    assert SP.for_project(S._template_for(tmp_path / "copied") / "proj") is SP.REAL
    real_copied = S.make_project(tmp_path / "real_copied", real_probe=True)
    real_built = S.build_project(tmp_path / "real_built", real_probe=True)
    assert S.template_covers(tmp_path / "real_copied", real_probe=True)
    assert SP.for_project(real_copied) is SP.REAL
    assert SP.for_project(real_built) is SP.REAL


def test_an_option_the_template_does_not_cover_builds_as_today(tmp_path):
    """A `dispatch_extra` naming the test's own directory cannot be the same bytes in a template, so it is built."""
    extra = {"hive": {"secrets_dir": str(tmp_path / "secrets")}}
    assert not S.template_covers(tmp_path, dispatch_extra=extra)
    p = S.make_project(tmp_path, dispatch_extra=extra)
    cfg = yaml.safe_load((p / "seldon.yaml").read_text())
    assert cfg["dispatch"]["hive"]["secrets_dir"] == str(tmp_path / "secrets")
    assert _template_paths_left(p, tmp_path / "origin.git") == []
    assert SP.for_project(p) is SP.STAND_IN


def test_a_failed_template_build_fails_every_asking_test_with_its_own_cause(tmp_path, monkeypatch):
    """Found by the step-5 seeds: a template build that fails is not kept, and the next test's attempt fails with the
    same cause, not with the first attempt's half-built directory (`FileExistsError`), so each failing test still
    names the break. Once the break is gone, the next call builds the template and copies it."""
    opts = {"dispatch_extra": {"merge_attempts": 7}}
    assert S.template_covers(tmp_path, **opts)

    def broken(p):
        raise RuntimeError("SEL187_BROKEN_BUILD")
    monkeypatch.setattr(S, "install_commit_gate", broken)
    for n in (1, 2):
        with pytest.raises(RuntimeError, match="SEL187_BROKEN_BUILD"):
            S.make_project(tmp_path / f"broken{n}", **opts)
    monkeypatch.undo()
    p = S.make_project(tmp_path / "mended", **opts)
    assert S.git(p, "log", "--format=%s").stdout == "init\n"
    assert S._template_for(tmp_path / "mended", **opts).exists()


def test_the_template_is_built_once_per_process_for_each_covered_option(tmp_path):
    S.make_project(tmp_path / "a")
    first = S._template_for(tmp_path / "a")
    S.make_project(tmp_path / "b")
    assert S._template_for(tmp_path / "b") == first
    S.make_project(tmp_path / "c", union_store=False)
    assert S._template_for(tmp_path / "c", union_store=False) != first
    assert re.fullmatch(r"t\d+", first.name), first
