"""SEL-198 (filing 6414b62a, SEL-152 ruling "Filing 5"): registration in a project whose event store is sealed outside
the working tree (`event_store.placement: common_dir`, SEL-096, AD-040-R1) prints no c7 warning.

`cc._commit_registration_lines` returns `store_not_in_tree` by design under that placement: no store line is in the
tree, so nothing can dirty it and c7 has nothing to refuse. Before SEL-198 the CLI (`cc.py`) and MCP
(`mcp_server.py`) registration replies excluded only `untracked`, `nothing_to_commit` and `clean` from their warning,
so every registration in a sealed-store project said "the dispatcher refuses every task on c7 until they are", which
is false. The same false consequence was printed by MCP write tools (`_commit_append`: "the standing dispatcher's
next pass commits it"), which `commit_journal_append` answers with the same reason.

Real git and real Neo4j, the DESK-002 fixture with the placement switched.
"""
from __future__ import annotations

import os
import subprocess

import pytest
from click.testing import CliRunner

from seldon.commands import cc
from seldon.core import governed
from seldon.domain.loader import load_domain_config
from seldon.mcp_server import _commit_append, seldon_cc_register
from tests.test_governed import RESEARCH_YAML, ledger_lines
from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

TASK = "cc_tasks/2026-12-09_SEL-T_sealed.md"
#: The one line the reply gives instead of the warning (SEL-152's design, verbatim).
SEALED_LINE = "event lines: in the sealed store (AD-040-R1), nothing to commit"


def _git(root, *args, check=True):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(root), *args], check=check, capture_output=True, text=True, env=env)


@pytest.fixture
def project(tmp_path, neo4j_driver):
    """A git project with `event_store.placement: common_dir` and one ruling synced (so registration writes lines)."""
    root = tmp_path / "proj"
    (root / "governed" / "ledger").mkdir(parents=True)
    (root / "governed" / "ledger" / "events.jsonl").write_text("\n".join(ledger_lines()) + "\n")
    (root / "cc_tasks").mkdir()
    (root / ".gitignore").write_text(".seldon/\n")      # as seldon's own: the CLI's session state is not tracked
    (root / "seldon.yaml").write_text(
        "project:\n  name: t\n  domain: research\n"
        f"neo4j:\n  database: {TEST_DATABASE}\n  uri: {os.getenv('NEO4J_URI', 'bolt://localhost:7687')}\n"
        "event_store:\n  placement: common_dir\n"
        "governed:\n  graph_dir: governed\n  ruling_match_threshold: 0.18\n")
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@t")
    _git(root, "config", "user.name", "t")
    # A common-dir store's first append asks HEAD's history whether the store lived elsewhere (REVIEW-010 F-01).
    _git(root, "commit", "-q", "--allow-empty", "-m", "init")
    from seldon.config import load_project_config
    from seldon.core.events import store_in_tree
    config = load_project_config(root)
    governed.sync(project_dir=root, config=config, driver=neo4j_driver,
                  database=TEST_DATABASE, domain_config=load_domain_config(RESEARCH_YAML))
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init: the ruling, synced; the store is sealed outside the tree")
    assert not store_in_tree(root, config), "the fixture's store is in the tree"
    (root / TASK).write_text("# SEL-T: sealed\n\n**Governing:** AD-900-R1 (per-set RPE is never "
                             "recorded).\n**Model:** primary\n\nA task constrained by one ruling.\n")
    return root


def _assert_no_false_warning(out: str) -> None:
    assert "refuses every task on c7" not in out, out
    assert "NOT committed" not in out, out
    assert SEALED_LINE in out, out


def test_cli_registration_in_a_sealed_store_project_prints_no_c7_warning(project, monkeypatch):
    monkeypatch.chdir(project)
    res = CliRunner().invoke(cc.cc_group, ["register", TASK, "--allow-untracked"])
    assert res.exit_code == 0, res.output
    assert "Registered" in res.output, res.output
    _assert_no_false_warning(res.output)
    assert _git(project, "status", "--porcelain", "--untracked-files=all").stdout == ""


def test_mcp_registration_in_a_sealed_store_project_prints_no_c7_warning(project):
    out = seldon_cc_register(TASK, project_dir=str(project), allow_untracked=True)
    assert out.startswith("Registered:"), out
    _assert_no_false_warning(out)
    assert _git(project, "status", "--porcelain", "--untracked-files=all").stdout == ""


def test_mcp_write_tool_note_in_a_sealed_store_project_promises_no_commit(project):
    """`_commit_append` (every decorated MCP write tool) is silent when there is nothing to commit, as for `clean`."""
    assert _commit_append(str(project), "seldon_test_tool") is None
