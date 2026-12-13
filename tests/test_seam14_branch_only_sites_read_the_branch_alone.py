"""SEL-245 (AD-041 seam 14, the workspace port's second slice): the seven call sites that read only
`tree_state(...)["branch"]` ask the branch alone, and run no `git status` they would discard.

The seven, confirmed by reading them (`docs/evidence/seam14_branch_only_reads/prediction.md`): `_reconcile`,
`_record_own_lines`, `_record_journals`, `_push` (`seldon/commands/dispatch.py`), `_commit_shared`, `_merge`
(`seldon/commands/dispatch_worktree.py`) and `commit_journal_append` (`seldon/core/dispatch.py`).

What is pinned, on the scaffold (`tests/dispatch_scaffold.make_project`):
- **The answer is the same.** `D.current_branch` returns what `tree_state(...)["branch"]` returns, on a branch, on a
  detached HEAD, on a dirty tree and outside a repository, and it asks git one question (`tree_state`'s own first).
- **Each site keeps its outcome and runs no status.** Six sites are called directly with the primary on a branch that
  is not the configured one: each returns the same `wrong_branch` outcome as before and no `git status` reaches
  `subprocess.run`.
- **`_merge`, and the six in their real place.** One stub launching pass runs to its merge. No `git status` is asked
  by a `tree_state` that one of the seven called. `tree_state` and its callers that read `dirty` keep their status
  read, so status calls from other callers are not counted here.

Git calls are counted by wrapping `subprocess.run`, SEL-192's test's form.
"""
from __future__ import annotations

import subprocess
import sys

import pytest
import yaml

from seldon.commands import dispatch as CD
from seldon.commands import dispatch_worktree as DW
from seldon.commands.dispatch import dispatch_group
from seldon.core import dispatch as D
from seldon.core.events import read_events
from seldon.domain.loader import load_domain_config
from tests.dispatch_scaffold import RESEARCH_YAML, add_task, git, make_project, register, run_cli, write_stub

SITES = frozenset({"_reconcile", "_record_own_lines", "_record_journals", "_push", "_commit_shared", "_merge",
                   "commit_journal_append"})
BRANCH_READ = ("rev-parse", "--abbrev-ref", "HEAD")


def _is_status(argv) -> bool:
    return bool(argv) and argv[0] == "git" and "status" in argv and "--porcelain" in argv


@pytest.fixture
def asked(monkeypatch):
    """Every git call that reaches `subprocess.run`: `(argv after git, the calling tree_state's caller or None)`."""
    seen = []
    real = subprocess.run

    def run(argv, *a, **k):
        if isinstance(argv, (list, tuple)) and argv and argv[0] == "git":
            via = None
            f = sys._getframe(1)
            while f is not None:
                if f.f_code.co_name == "tree_state" and f.f_back is not None:
                    via = f.f_back.f_code.co_name
                    break
                f = f.f_back
            seen.append((tuple(argv[1:]), via))
        return real(argv, *a, **k)

    monkeypatch.setattr(subprocess, "run", run)
    return seen


@pytest.fixture
def dc():
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture(autouse=True)
def _no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)


def _config(p):
    return yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------- the answer is the same

def test_the_branch_alone_equals_tree_states_branch_in_every_state(tmp_path, asked):
    p = make_project(tmp_path)
    outside = tmp_path / "not_a_repo"
    outside.mkdir()

    def same(where, expect):
        asked.clear()
        alone = D.current_branch(where)
        assert asked == [(BRANCH_READ, None)], "the branch alone is one git call, tree_state's own first"
        assert alone == D.tree_state(where)["branch"] == expect

    same(p, "main")
    (p / "untracked.txt").write_text("x\n", encoding="utf-8")
    (p / "seldon.yaml").write_text((p / "seldon.yaml").read_text(encoding="utf-8") + "# edit\n", encoding="utf-8")
    assert D.tree_state(p)["dirty"] is True
    same(p, "main")
    git(p, "switch", "-q", "-c", "side")
    same(p, "side")
    git(p, "checkout", "-q", "--detach")
    same(p, "HEAD")
    # A failed read: tree_state's branch is rev-parse's stdout whatever its exit, and so is the branch alone.
    assert D.tree_state(outside).get("read_error")
    same(outside, "")


# ------------------------------------------------------------------- six sites, called on the wrong branch, directly

def test_six_sites_keep_their_wrong_branch_outcome_and_run_no_status(tmp_path, asked):
    p = make_project(tmp_path)
    config = _config(p)
    cfg = D.load_dispatch_config(p, config)
    git(p, "switch", "-q", "-c", "elsewhere")
    calls = {
        "_reconcile": (lambda: CD._reconcile(p, config, cfg, None, None),
                       {"commits": [], "unreconciled": [], "skipped": "wrong_branch"}),
        "_record_own_lines": (lambda: CD._record_own_lines(p, config, cfg),
                              {"committed": False, "reason": "wrong_branch"}),
        "_record_journals": (lambda: CD._record_journals(p, config, cfg),
                             [{"committed": False, "reason": "wrong_branch"}]),
        "_push": (lambda: CD._push(p, cfg), {"pushed": False, "reason": "wrong_branch"}),
        "_commit_shared": (lambda: DW._commit_shared(p, cfg), None),
        "commit_journal_append": (lambda: D.commit_journal_append(p, config, by="test"),
                                  {"committed": False, "reason": "wrong_branch"}),
    }
    for name, (call, expect) in calls.items():
        asked.clear()
        assert call() == expect, name
        assert [a for a, _ in asked if _is_status(("git", *a))] == [], f"{name} ran a git status it discards"
        assert (BRANCH_READ, None) in asked, f"{name} did not ask the branch"


# --------------------------------------------------------------------- the whole launching pass, to its merge

@pytest.mark.usefixtures("neo4j_available")
def test_a_launching_pass_asks_no_status_for_a_branch_only_site(tmp_path, asked, neo4j_driver, dc):
    p = make_project(tmp_path)
    add_task(p, "s14")
    register(p, neo4j_driver, dc, "s14", "2026-12-13T00:00:00Z")
    write_stub(p, {"s14": {"complete": True, "stop_hook": True, "exit": 0}})
    asked.clear()
    res = run_cli(p, dispatch_group, ["once"])
    assert res.exit_code == 0, res.output
    events = [e["event_type"] for e in read_events(p)]
    assert D.EVENT_LAUNCHED in events and D.EVENT_FINISHED in events, res.output
    statuses = [via for a, via in asked if _is_status(("git", *a))]
    assert statuses, "the pass reads its tree: tree_state's own callers keep their status"
    discarded = sorted(v for v in statuses if v in SITES)
    assert discarded == [], f"git status run for a branch-only site and discarded: {discarded}"
