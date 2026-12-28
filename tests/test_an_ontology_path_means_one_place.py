"""SEL-348 (filing 2aa30e8a): a relative ``shared_ontology.source`` names one folder, whichever command reads it.

Before it, ``seldon ontology`` joined the source to the project and the readers behind ``seldon verify`` and ``seldon paper
glossary`` joined it to the directory the command was started in. None sent a ``../`` source to the primary checkout, so in
a dispatcher's worktree ``../seldon/ontology`` named a folder that does not exist.

Real git repositories and a real linked worktree; no Neo4j. The three commands are run, not only their resolvers.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands.ontology import _resolve_vocabulary_paths
from seldon.commands.paper import paper_glossary
from seldon.commands.verify import check_glossary
from seldon.config import get_shared_ontology_source, get_shared_ontology_sources, load_project_config
from seldon.paths import ONTOLOGY_MARKER, distribution_root

SIBLING = "../sibling/ontology"


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                   cwd=cwd, check=True, capture_output=True, text=True)


def _vocabulary(root: Path, banned: str) -> Path:
    """An ontology root whose one rule bans `banned`, so a check's output says which folder it read."""
    marker = root / ONTOLOGY_MARKER
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(f"# Vocabulary\n\n**Confabulation**\n: Read from the folder that bans {banned}.\n", encoding="utf-8")
    (marker.parent / "vocabulary_rules.yaml").write_text(
        yaml.safe_dump({"rules": {"Confabulation": {"banned": [{"phrase": banned, "reason": ""}], "exemptions": []}}}),
        encoding="utf-8")
    return root


def _project(where: Path, source: str) -> Path:
    where.mkdir(parents=True, exist_ok=True)
    (where / "seldon.yaml").write_text(yaml.safe_dump(
        {"project": {"name": "consumer"},
         "shared_ontology": {"source": source, "vocabularies": [ONTOLOGY_MARKER], "inheritance": "read-only"}}),
        encoding="utf-8")
    sections = where / "paper" / "sections"
    sections.mkdir(parents=True, exist_ok=True)
    (sections / "01.md").write_text("Confabulation, once called alphaword.\n", encoding="utf-8")
    return where


def _repository(root: Path) -> Path:
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "fixture")
    return root


def _worktree(primary: Path) -> Path:
    """Where the Claude Code CLI puts a dispatched session's worktree."""
    tree = primary / ".claude" / "worktrees" / "some-name"
    _git(primary, "worktree", "add", "-q", "-b", "side", str(tree))
    return tree


@pytest.fixture(autouse=True)
def _no_override(monkeypatch):
    monkeypatch.delenv("SELDON_ONTOLOGY_PATH", raising=False)


def _folders(project: Path, monkeypatch) -> dict[str, Path]:
    """The vocabulary file each command's reader names, for one project."""
    monkeypatch.chdir(project)
    config = load_project_config(project)
    return {"ontology": _resolve_vocabulary_paths()[0].resolve(),
            "verify, paper": get_shared_ontology_sources(config, project)[0].resolve(),
            "the first alone": get_shared_ontology_source(config, project).resolve()}


def test_a_sibling_source_is_the_primary_s_sibling_from_a_worktree_too(tmp_path, monkeypatch):
    wanted = (_vocabulary(tmp_path / "sibling" / "ontology", "alphaword") / ONTOLOGY_MARKER).resolve()
    primary = _repository(_project(tmp_path / "consumer", SIBLING))
    for tree in (primary, _worktree(primary)):
        assert set(_folders(tree, monkeypatch).values()) == {wanted}, tree


def test_verify_and_paper_enforce_a_sibling_vocabulary_in_a_worktree(tmp_path, monkeypatch):
    """The harm the filing names: in a worktree the glossary check dropped to a warning."""
    _vocabulary(tmp_path / "sibling" / "ontology", "alphaword")
    tree = _worktree(_repository(_project(tmp_path / "consumer", SIBLING)))
    monkeypatch.chdir(tree)

    result = check_glossary(tree, load_project_config(tree))
    assert result.symbol == "fail" and "1 violation" in result.summary, result.summary

    shown = CliRunner().invoke(paper_glossary, [])
    assert shown.exit_code == 0, shown.output
    assert "the folder that bans alphaword" in shown.output


def test_a_source_inside_the_repository_is_the_tree_s_own(tmp_path, monkeypatch):
    """A worktree can test a vocabulary edit: its own file is read, not the primary's."""
    primary = _project(tmp_path / "consumer", "ontology/")
    _vocabulary(primary / "ontology", "alphaword")
    _repository(primary)
    tree = _worktree(primary)
    assert set(_folders(primary, monkeypatch).values()) == {(primary / "ontology" / ONTOLOGY_MARKER).resolve()}
    assert set(_folders(tree, monkeypatch).values()) == {(tree / "ontology" / ONTOLOGY_MARKER).resolve()}


def test_the_folder_a_command_starts_in_does_not_matter(tmp_path, monkeypatch):
    project = _project(tmp_path / "consumer", "ontology")
    _vocabulary(project / "ontology", "alphaword")
    _repository(project)
    elsewhere = tmp_path / "elsewhere"
    _vocabulary(elsewhere / "ontology", "betaword")
    monkeypatch.chdir(elsewhere)

    config = load_project_config(project)
    assert get_shared_ontology_sources(config, project)[0].resolve() == (project / "ontology" / ONTOLOGY_MARKER).resolve()
    assert check_glossary(project, config).symbol == "fail"


def test_a_project_below_the_repository_s_root(tmp_path, monkeypatch):
    """`..` that stays inside the repository is the tree's; one that leaves it is counted from the same place in the primary."""
    outside = _vocabulary(tmp_path / "sibling" / "ontology", "alphaword")
    root = tmp_path / "mono"
    inside = _project(root / "apps" / "one", "../../shared")
    leaving = _project(root / "apps" / "two", "../../../sibling/ontology")
    _vocabulary(root / "shared", "alphaword")
    _repository(root)
    tree = _worktree(root)
    for top in (root, tree):
        assert set(_folders(top / inside.relative_to(root), monkeypatch).values()) == {
            (top / "shared" / ONTOLOGY_MARKER).resolve()}
        assert set(_folders(top / leaving.relative_to(root), monkeypatch).values()) == {
            (outside / ONTOLOGY_MARKER).resolve()}


def test_an_absolute_source_does_not_move(tmp_path, monkeypatch):
    named = _vocabulary(tmp_path / "anywhere" / "ontology", "alphaword")
    primary = _repository(_project(tmp_path / "consumer", str(named)))
    for tree in (primary, _worktree(primary)):
        assert set(_folders(tree, monkeypatch).values()) == {(named / ONTOLOGY_MARKER).resolve()}


def test_a_project_outside_git_reads_a_relative_source_from_its_own_folder(tmp_path, monkeypatch):
    wanted = _vocabulary(tmp_path / "sibling" / "ontology", "alphaword") / ONTOLOGY_MARKER
    assert set(_folders(_project(tmp_path / "consumer", SIBLING), monkeypatch).values()) == {wanted.resolve()}


# --- a named folder that is not there ------------------------------------------------------------------------------------

def test_a_check_reads_no_other_vocabulary_and_names_the_missing_folder(tmp_path, monkeypatch):
    project = _repository(_project(tmp_path / "consumer", SIBLING))
    missing = str((tmp_path / "sibling" / "ontology").resolve())
    monkeypatch.chdir(project)

    result = check_glossary(project, load_project_config(project))
    assert result.symbol == "warn"
    assert missing in result.summary and "does not exist" in result.summary

    shown = CliRunner().invoke(paper_glossary, [])
    assert shown.exit_code == 1
    assert missing in shown.output and "does not exist" in shown.output


def test_ingest_s_reader_says_so_when_it_reads_the_vocabulary_shipped_with_seldon(tmp_path, monkeypatch, capsys):
    project = _repository(_project(tmp_path / "consumer", SIBLING))
    monkeypatch.chdir(project)

    shipped = distribution_root() / "ontology"
    assert _resolve_vocabulary_paths() == [shipped / ONTOLOGY_MARKER]
    said = capsys.readouterr().err
    assert str((tmp_path / "sibling" / "ontology").resolve()) in said and str(shipped) in said


def test_nothing_is_said_when_the_named_folder_is_read(tmp_path, monkeypatch, capsys):
    _vocabulary(tmp_path / "sibling" / "ontology", "alphaword")
    monkeypatch.chdir(_repository(_project(tmp_path / "consumer", SIBLING)))
    _resolve_vocabulary_paths()
    assert capsys.readouterr().err == ""


def test_a_project_with_no_shared_ontology_gets_no_shared_check(tmp_path):
    assert get_shared_ontology_sources({}, tmp_path) == []
    assert get_shared_ontology_source({}, tmp_path) is None
    assert "No shared_ontology" in check_glossary(tmp_path, {}).summary
