"""SEL-338 (factory filing eeccf165): `seldon verify` names, for each changed file, the command that updates its hash.

The seam is the "File hashes" line and `verify --fix`. `--fix` runs the real `seldon paper sync` here, so "offered to
--fix" is held against what the command does to the graph and not against a stand-in.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from seldon.commands import verify as V
from seldon.config import load_project_config
from seldon.core import governed
from seldon.core.artifacts import create_artifact
from seldon.domain.loader import load_domain_config

from tests.test_governed import DOC_HASH, DOC_TEXT, ledger_lines
from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

DOC_ID = "docs_design_ad_900_fixture"
DOC_PATH = "docs/design/AD-900_fixture.md"
PAPER = "run `seldon paper sync`"
ADMIT = "run `make -C governed admit ID=<the id shown>` for each, then `seldon governed sync`"


@pytest.fixture
def domain_config():
    return load_domain_config(Path(V.__file__).parent.parent / "domain" / "research.yaml")


@pytest.fixture
def project(project_dir, monkeypatch):
    (project_dir / "seldon.yaml").write_text(
        "project:\n  name: test\n  domain: research\n"
        f"neo4j:\n  database: {TEST_DATABASE}\n  uri: bolt://localhost:7687\n"
        "event_store:\n  path: seldon_events.jsonl\n")
    monkeypatch.chdir(project_dir)
    return project_dir


@pytest.fixture
def register(project, neo4j_driver, domain_config):
    """Write a file and register it as `kind` with the hash it has now; returns the file."""
    def _register(kind, rel, text="as registered\n", key="path", **props):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        create_artifact(project_dir=project, driver=neo4j_driver, database=TEST_DATABASE, domain_config=domain_config,
                        artifact_type=kind, actor="test", authority="accepted",
                        properties={"name": path.stem, "title": path.stem, key: rel,
                                    "content_hash": hashlib.sha256(path.read_bytes()).hexdigest(), **props})
        return path
    return _register


@pytest.fixture
def section(register):
    return lambda rel="paper/sections/intro.md", **props: register("PaperSection", rel, key="file_path", **props)


@pytest.fixture
def document(project, neo4j_driver, domain_config):
    """A governed document whose file, ledger and graph agree."""
    path = project / DOC_PATH
    path.parent.mkdir(parents=True)
    path.write_text(DOC_TEXT)
    _write_ledger(project, DOC_HASH)
    governed.sync(project_dir=project, config=load_project_config(project), driver=neo4j_driver,
                  database=TEST_DATABASE, domain_config=domain_config)
    return path


def _write_ledger(project, content_hash):
    ledger = project / "governed" / "ledger" / "events.jsonl"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("\n".join(ledger_lines(content_hash=content_hash)) + "\n")


@pytest.fixture
def check(project, neo4j_driver):
    return lambda: V.check_file_hashes(neo4j_driver, TEST_DATABASE, project, load_project_config(project))


@pytest.fixture
def fix(project, neo4j_driver, domain_config, capsys):
    """`verify --fix` over the File hashes and Governed docs results: (what it printed, the results after it)."""
    def _fix():
        config = load_project_config(project)
        before = V._run_all_checks(neo4j_driver, TEST_DATABASE, config, project)
        before = [r for r in before if r.name in ("File hashes", "Governed docs")]
        after = V._apply_fixes(before, neo4j_driver, TEST_DATABASE, project, domain_config, config, quiet=False)
        return capsys.readouterr().out, {r.name: r for r in after}
    return _fix


def test_a_changed_paper_section_names_paper_sync_and_fix_updates_it(section, check, fix):
    section().write_text("edited\n")
    result = check()
    assert result.summary == f"1 modified: intro.md — {PAPER}"
    assert result.fixable
    printed, after = fix()
    assert "Fixing: File hashes (intro.md)" in printed
    assert after["File hashes"].symbol == "pass"


def test_a_changed_governed_document_names_what_reads_it_again(document, check, fix):
    document.write_text(DOC_TEXT + "edited\n")
    result = check()
    assert result.symbol == "fail"
    assert result.summary == f"1 modified: AD-900_fixture.md (ID={DOC_ID}) — {ADMIT}"
    assert not result.fixable
    printed, after = fix()
    assert "Fixing" not in printed
    assert after["File hashes"].symbol == "fail"


def test_a_mix_names_each_command_beside_its_own_files_and_fix_names_only_what_it_touches(
        section, document, register, check, fix):
    section().write_text("edited\n")
    document.write_text(DOC_TEXT + "edited\n")
    register("DataFile", "data/live.txt").write_text("edited\n")
    result = check()
    assert set(result.summary.split("; ")) == {
        f"1 modified: intro.md — {PAPER}",
        f"1 modified: AD-900_fixture.md (ID={DOC_ID}) — {ADMIT}",
        "1 modified: live.txt (DataFile) — no command updates the hash recorded for these"}
    assert sorted(result.details) == ["AD-900_fixture.md", "intro.md", "live.txt"]
    printed, after = fix()
    assert "Fixing: File hashes (intro.md)..." in printed
    assert sorted(after["File hashes"].details) == ["AD-900_fixture.md", "live.txt"]
    assert not after["File hashes"].fixable


@pytest.mark.parametrize("kind", ["DataFile", "Script"])
def test_a_kind_with_no_command_says_so_and_names_none(register, check, kind):
    register(kind, "src/live.txt").write_text("edited\n")
    result = check()
    assert result.symbol == "fail"
    assert "no command updates the hash recorded for these" in result.summary
    assert "`" not in result.summary
    assert not result.fixable


@pytest.mark.parametrize("rel, name", [
    ("notes/elsewhere.md", "elsewhere"),              # outside the folder paper sync reads
    ("paper/sections/chapter-03.md", "chapter_03"),   # in it, under a name paper sync does not look for
])
def test_a_paper_section_paper_sync_does_not_pair_is_not_offered_to_fix(section, check, rel, name):
    section(rel, name=name).write_text("edited\n")
    result = check()
    assert result.symbol == "fail"
    assert "paper sync" not in result.summary
    assert not result.fixable


def test_the_configured_sections_folder_is_the_one_read(project, section, check):
    with (project / "seldon.yaml").open("a") as f:
        f.write("paths:\n  sections: chapters\n")
    section("chapters/one.md").write_text("edited\n")
    assert check().summary == f"1 modified: one.md — {PAPER}"


def test_a_missing_file_names_no_command_and_is_not_offered_to_fix(section, check, fix):
    section().unlink()
    section("paper/sections/kept.md")
    result = check()
    assert result.summary == "1 missing: intro.md — no command clears a missing file"
    assert not result.fixable
    printed, after = fix()
    assert "Fixing" not in printed
    assert after["File hashes"].symbol == "fail"


def test_a_document_the_ledger_has_read_again_is_reported_once_by_governed_docs(
        project, document, neo4j_driver, check, fix):
    document.write_text(DOC_TEXT + "edited\n")
    _write_ledger(project, hashlib.sha256(document.read_bytes()).hexdigest())
    result = check()
    assert result.symbol == "pass"
    assert result.summary == "0 of 1 tracked files in sync — 1 changed governed document reported by Governed docs"
    other = V.check_governed(neo4j_driver, TEST_DATABASE, project, load_project_config(project))
    assert other.symbol == "fail" and other.fixable
    assert DOC_PATH in " ".join(other.details)
    printed, after = fix()
    assert "Fixing: Governed docs..." in printed and "Fixing: File hashes" not in printed
    assert after["File hashes"].summary == "All 1 tracked files in sync"


def test_a_document_the_ledger_dropped_names_the_catalog(project, document, check):
    document.write_text(DOC_TEXT + "edited\n")
    (project / "governed" / "ledger" / "events.jsonl").write_text("")
    assert ("run `make -C governed catalog && make -C governed sweep`, then `seldon governed sync`"
            in check().summary)


def test_a_ledger_that_does_not_read_is_said_and_the_file_stays_reported(project, document, check):
    document.write_text(DOC_TEXT + "edited\n")
    (project / "governed" / "ledger" / "events.jsonl").write_text("not json\n")
    result = check()
    assert result.symbol == "fail" and result.details == ["AD-900_fixture.md"]
    assert "the governed ledger cannot be read, see Governed docs" in result.summary
