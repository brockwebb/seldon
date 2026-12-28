"""SEL-357 (Issue 12fba09a): a governed document whose file is gone is retired by `seldon governed sync`.

The seam is the real command, `seldon governed sync`, and what `seldon verify` says after it. A document the ledger
dropped used to stay `admitted`, so "File hashes" named its missing file for good.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.commands import verify as V
from seldon.commands.governed import governed_group
from seldon.config import load_project_config
from seldon.core import governed, graph
from seldon.core.artifacts import create_artifact
from seldon.core.state import validate_transition
from seldon.domain.loader import load_domain_config

from tests.test_governed import DOC_HASH, DOC_TEXT, _edge, _node, ledger_lines
from tests.testdb import TEST_DATABASE

pytestmark = pytest.mark.usefixtures("neo4j_available", "clean_test_db")

GONE_ID, GONE = "docs_design_ad_900_fixture", "docs/design/AD-900_fixture.md"
KEPT_ID, KEPT = "docs_design_ad_901_kept", "docs/design/AD-901_kept.md"


@pytest.fixture
def domain_config():
    return load_domain_config(Path(V.__file__).parent.parent / "domain" / "research.yaml")


def _document(doc_id, path, **props):
    return _node("Document", {"id": doc_id, "title": Path(path).stem, "path": path, "doc_kind": "design",
                              "manifest_state": "admitted", "content_hash": DOC_HASH, **props})


KEPT_LINES = [_document(KEPT_ID, KEPT), _edge("DependsOn", KEPT_ID, GONE_ID)]


@pytest.fixture
def project(project_dir, monkeypatch):
    """Two governed documents on disk and in the ledger; the one that stays depends on the one that goes."""
    (project_dir / "seldon.yaml").write_text(
        "project:\n  name: test\n  domain: research\n"
        f"neo4j:\n  database: {TEST_DATABASE}\n  uri: bolt://localhost:7687\n"
        "event_store:\n  path: seldon_events.jsonl\n")
    (project_dir / "governed" / "ledger").mkdir(parents=True)
    for rel in (GONE, KEPT):
        (project_dir / rel).parent.mkdir(parents=True, exist_ok=True)
        (project_dir / rel).write_text(DOC_TEXT)
    monkeypatch.chdir(project_dir)
    return project_dir


@pytest.fixture
def ledger(project):
    """Replace the ledger's lines."""
    def _write(*lines):
        (project / "governed" / "ledger" / "events.jsonl").write_text("".join(line + "\n" for line in lines))
    _write(*ledger_lines(), *KEPT_LINES)
    return _write


@pytest.fixture
def sync():
    """`seldon governed sync`, run as typed; returns its output."""
    def _sync(*args, exit_code=0):
        result = CliRunner().invoke(governed_group, ["sync", *args])
        assert result.exit_code == exit_code, result.output
        return result.output
    return _sync


@pytest.fixture
def read(neo4j_driver):
    def _read(cypher, **params):
        with neo4j_driver.session(database=TEST_DATABASE) as session:
            return session.run(cypher, **params).data()
    return _read


@pytest.fixture
def state(read):
    return lambda gid: read("MATCH (n:Artifact {governed_id: $g}) RETURN n.state AS s", g=gid)[0]["s"]


@pytest.fixture
def hashes(project, neo4j_driver):
    return lambda: V.check_file_hashes(neo4j_driver, TEST_DATABASE, project, load_project_config(project))


@pytest.fixture
def governed_docs(project, neo4j_driver):
    return lambda: V.check_governed(neo4j_driver, TEST_DATABASE, project, load_project_config(project))


@pytest.fixture
def gone(project, ledger, sync):
    """Both documents synced; then the one's file is removed and the ledger drops it. Not yet synced again."""
    sync()
    (project / GONE).unlink()
    ledger(*KEPT_LINES[:1])


def test_the_document_is_retired_with_its_node_and_edges_and_verify_stops_naming_it(
        gone, sync, read, state, hashes):
    edges = "MATCH (a:Artifact {governed_id: $g})-[r]-(b:Artifact) RETURN type(r) AS t, b.governed_id AS b ORDER BY b"
    before = read(edges, g=GONE_ID)
    assert {"t": "DEPENDS_ON", "b": KEPT_ID} in before
    out = sync()
    assert state(GONE_ID) == "retired" and state(KEPT_ID) == "admitted"
    assert read(edges, g=GONE_ID) == before
    assert f"Documents retired (dropped by the ledger, file gone): 1\n    {GONE}" in out
    result = hashes()
    assert result.symbol == "pass"
    assert result.summary == "All 1 tracked files in sync"
    assert "Documents retired" not in sync(), "the second run has nothing left to retire"


def test_verify_names_the_sync_that_clears_it_and_keeps_its_words_for_the_other_kinds(
        project, gone, neo4j_driver, domain_config, hashes):
    create_artifact(project_dir=project, driver=neo4j_driver, database=TEST_DATABASE, domain_config=domain_config,
                    artifact_type="DataFile", actor="test", authority="accepted",
                    properties={"name": "d", "path": "data/d.txt", "content_hash": "0"})
    summary = hashes().summary
    assert "1 missing: AD-900_fixture.md — run `seldon governed sync`" in summary
    assert "1 missing: d.txt — no command clears a missing file" in summary


def test_a_missing_file_the_ledger_still_holds_is_not_sent_to_the_sync(project, ledger, sync, state, hashes):
    sync()
    (project / GONE).unlink()
    assert hashes().summary == "1 missing: AD-900_fixture.md — no command clears a missing file"
    sync()
    assert state(GONE_ID) == "admitted"


def test_a_partial_sync_and_a_dry_run_retire_nothing(gone, sync, state):
    assert "Documents retired" not in sync(KEPT)
    assert state(GONE_ID) == "admitted"
    out = sync("--dry-run")
    assert out.startswith("[dry-run]") and GONE in out
    assert state(GONE_ID) == "admitted"


@pytest.mark.parametrize("current", ["cataloged", "held", "admitted", "stale", "declined"])
def test_every_state_a_document_can_be_in_reaches_retired(domain_config, current):
    validate_transition(domain_config, "Document", current, "retired")
    assert set(domain_config.state_machines["Document"]) == {
        "cataloged", "held", "admitted", "stale", "declined", "retired"}


def test_a_document_nobody_governs_is_never_retired(project, gone, neo4j_driver, domain_config, sync, read):
    """squiddy and hazbrief-mcp hold Documents made by hand: no governed id, and no ledger ever held them."""
    create_artifact(project_dir=project, driver=neo4j_driver, database=TEST_DATABASE, domain_config=domain_config,
                    artifact_type="Document", actor="test", authority="accepted",
                    properties={"name": "by hand", "path": "docs/nowhere.md", "content_hash": "0"})
    sync()
    assert read("MATCH (d:Document {name: 'by hand'}) RETURN d.state AS s") == [{"s": "cataloged"}]


# --- a bad ledger ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("absent", [True, False])
@pytest.mark.parametrize("dry_run", [True, False])
def test_a_ledger_with_nothing_in_it_retires_nothing_and_is_refused(
        project, gone, neo4j_driver, domain_config, state, absent, dry_run):
    path = project / "governed" / "ledger" / "events.jsonl"
    path.unlink() if absent else path.write_text("")
    with pytest.raises(ValueError, match="holds no events.* 2 governed document"):
        governed.sync(project_dir=project, config=load_project_config(project), driver=neo4j_driver,
                      database=TEST_DATABASE, domain_config=domain_config, dry_run=dry_run)
    assert state(GONE_ID) == state(KEPT_ID) == "admitted"
    assert state(GONE_ID + "!ad_900_r1") == "admitted"


def test_the_command_says_so_and_verify_does_not_send_him_to_it(gone, ledger, sync, hashes):
    ledger()
    assert "holds no events" in sync(exit_code=1)
    assert "seldon governed sync" not in hashes().summary


def test_a_project_that_never_ran_the_ingest_still_has_nothing_to_sync(project, neo4j_driver, domain_config):
    report = governed.sync(project_dir=project, config=load_project_config(project), driver=neo4j_driver,
                           database=TEST_DATABASE, domain_config=domain_config)
    assert report.documents_seen == 0


def test_a_ledger_that_withdrew_its_last_document_is_not_a_bad_one(project, ledger, sync, state):
    """arnold's catalog job drops a gone document with a `retract` line: such a ledger is empty of documents, not of
    events, and it says what it means."""
    sync()
    for rel in (GONE, KEPT):
        (project / rel).unlink()
    held = [json.loads(line) for line in (*ledger_lines(), *KEPT_LINES)]
    ledger(*map(json.dumps, held), *(json.dumps({**e, "kind": "retract", "payload": {"type": e["type"], **e["payload"]}})
                                     for e in held))
    sync()
    assert state(GONE_ID) == state(KEPT_ID) == "retired"


# --- the document comes back ----------------------------------------------------------------------------------------

def test_a_document_that_comes_back_is_admitted_again_and_said(
        project, gone, ledger, sync, state, read, hashes, governed_docs):
    sync()
    (project / GONE).write_text(DOC_TEXT)
    ledger(*ledger_lines(), *KEPT_LINES)
    stale = governed_docs()
    assert stale.symbol == "fail" and stale.fixable and GONE in " ".join(stale.details)
    out = sync()
    assert f"Documents restored (retired, and in the ledger again): 1\n    {GONE}" in out
    assert state(GONE_ID) == "admitted"
    assert read("MATCH (d:Document {governed_id: $g}) RETURN count(d) AS n", g=GONE_ID) == [{"n": 1}]
    assert governed_docs().symbol == "pass" and hashes().symbol == "pass"
    # Its sections and rulings keep their rule: `retired` is terminal for them, and the sync says so.
    assert state(GONE_ID + "!ad_900_r1") == "retired"
    assert "2 child artifact(s) the ledger holds again are `retired`" in out
    assert "Documents restored" not in sync()


def test_a_dry_run_says_a_document_would_be_restored_and_leaves_it(gone, ledger, sync, state):
    sync()
    ledger(*ledger_lines(), *KEPT_LINES)
    assert "Documents restored" in sync("--dry-run")
    assert state(GONE_ID) == "retired"


# --- the ledger dropped it and the file is still there --------------------------------------------------------------

def test_a_document_whose_file_is_still_there_is_kept_and_named(project, ledger, sync, state, hashes):
    sync()
    ledger(*KEPT_LINES[:1])
    out = sync()
    assert state(GONE_ID) == "admitted"
    assert "Documents retired" not in out
    assert f"1 document(s) the ledger dropped whose file is still there, not retired:\n    {GONE}" in out
    assert "make -C governed catalog && make -C governed sweep" in out
    (project / GONE).unlink()
    assert "Documents retired" in sync()


# --- the readers ----------------------------------------------------------------------------------------------------

def test_a_retired_document_gives_up_its_name(project, gone, ledger, sync, read, neo4j_driver):
    """The document moved: the same identifier, a new path, so a new governed id. Whoever asks for AD-900 gets the one
    that is there, in the same run that retires the other."""
    moved_id, moved = "docs_requirements_ad_900_fixture", "docs/requirements/AD-900_fixture.md"
    (project / moved).parent.mkdir(parents=True)
    (project / moved).write_text(DOC_TEXT)
    ledger(_document(KEPT_ID, KEPT, identifiers=["AD-900"]), _document(moved_id, moved))
    sync()
    assert read("MATCH (:Document {governed_id: $k})-[:MENTIONS]->(d) RETURN d.governed_id AS g", k=KEPT_ID) == [
        {"g": moved_id}]
    with neo4j_driver.session(database=TEST_DATABASE) as session:
        assert graph.find_any_artifact_by_name(session, "AD-900")["governed_id"] == moved_id


def test_a_name_only_a_retired_document_holds_resolves_to_nothing_new(gone, ledger, sync, read, neo4j_driver):
    ledger(_document(KEPT_ID, KEPT, identifiers=["AD-900"]))
    assert "Abstained on" in sync()
    assert read("MATCH (:Document {governed_id: $k})-[r:MENTIONS]->() RETURN r", k=KEPT_ID) == []
    with neo4j_driver.session(database=TEST_DATABASE) as session:
        assert graph.find_any_artifact_by_name(session, "AD-900") is None
        assert graph.resolve_any_artifact_by_name(session, "AD-900")["state"] == "retired"


def test_status_counts_the_retired_apart(gone, sync):
    sync()
    out = CliRunner().invoke(governed_group, ["status"]).output
    assert "Graph:   1 Document artifact(s), and 1 retired" in out
