"""SEL-076 Part B: a verification's evidence is a tracked file (REVIEW-004 F-02), and only live Results' receipts are
checked (REVIEW-004 F-03).

`cc_tasks/2026-11-30_SEL-076_merge_evidence_is_an_allow_list_of_declared_commands_and_a_verifications_evidence_is_a_tracked_file.md`.
Findings: `docs/reviews/2026-11-30_REVIEW-004_review_884_changed_lines_of_seldon_code_merged_since_3b2d2be1/review.md#F-02`,
`#F-03`.

* F-02: `result.evidence_receipt` required only that the file be inside the project. An untracked or gitignored file
  sealed a receipt into the shared graph that every other checkout's `seldon verify` then reported missing. The
  evidence must now be tracked (`git ls-files --error-unmatch`), its working copy must be what the index holds, and
  the receipt records the file's git blob id beside its sha256, so any checkout can retrieve what was read.
* F-03: `verify.check_evidence_receipts` checked every Result with a receipt, in any state, so a `stale` Result whose
  evidence later changed kept `seldon verify` red. The Result state machine (`seldon/domain/research.yaml`,
  `state_machines.Result`) makes `verified` and `published` the live states; only those are checked, and a stale
  Result's receipt is reported as a note.

Prior art: git's content address (`git hash-object`, the blob id any clone resolves); Subresource Integrity's pinned
digest, as SEL-071 cited.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

import pytest
from click.testing import CliRunner

from seldon.commands import result as RS
from tests.testdb import TEST_DATABASE

DB = TEST_DATABASE
RESEARCH_YAML = Path(__file__).resolve().parent.parent / "seldon" / "domain" / "research.yaml"


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True)


def _repo(p: Path) -> Path:
    _git(p, "init", "-q", "-b", "main")
    _git(p, "config", "user.email", "t@t")
    _git(p, "config", "user.name", "t")
    (p / ".gitignore").write_text("ignored/\n", encoding="utf-8")
    _git(p, "add", ".gitignore")
    _git(p, "commit", "-q", "--no-verify", "-m", "init")
    return p


def _blob(p: Path, rel: str) -> str:
    return _git(p, "hash-object", "--", rel).stdout.strip()


# ================================================================== F-02: the evidence is tracked (no Neo4j)

def test_sel076_part_b_an_untracked_evidence_file_is_refused(tmp_path):
    p = _repo(tmp_path)
    (p / "report.json").write_text("{}")
    with pytest.raises(ValueError, match="not tracked"):
        RS.evidence_receipt(p, "report.json")


def test_sel076_part_b_a_gitignored_evidence_file_is_refused(tmp_path):
    p = _repo(tmp_path)
    (p / "ignored").mkdir()
    (p / "ignored" / "report.json").write_text("{}")
    with pytest.raises(ValueError, match="not tracked"):
        RS.evidence_receipt(p, "ignored/report.json")


def test_sel076_part_b_evidence_outside_any_repository_is_refused(tmp_path):
    (tmp_path / "report.json").write_text("{}")
    with pytest.raises(ValueError, match="not tracked"):
        RS.evidence_receipt(tmp_path, "report.json")


def test_sel076_part_b_evidence_edited_since_it_was_staged_is_refused(tmp_path):
    """The blob recorded must be one a checkout can retrieve: the working copy must be what the index holds."""
    p = _repo(tmp_path)
    (p / "report.json").write_text('{"v": 1}')
    _git(p, "add", "report.json")
    (p / "report.json").write_text('{"v": 2}')
    with pytest.raises(ValueError, match="differs from what git holds"):
        RS.evidence_receipt(p, "report.json")


@pytest.mark.parametrize("committed", [True, False], ids=["committed", "staged"])
def test_sel076_part_b_tracked_evidence_records_its_blob_id_and_sha256(tmp_path, committed):
    p = _repo(tmp_path)
    (p / "reports").mkdir()
    (p / "reports" / "rederive.json").write_text('{"gate": "PASS"}')
    _git(p, "add", "reports/rederive.json")
    if committed:
        _git(p, "commit", "-q", "--no-verify", "-m", "evidence")
    receipt = RS.evidence_receipt(p, "./reports/../reports/rederive.json")
    assert receipt == {
        RS.EVIDENCE_KEY: "reports/rederive.json",
        RS.EVIDENCE_SHA_KEY: hashlib.sha256(b'{"gate": "PASS"}').hexdigest(),
        RS.EVIDENCE_BLOB_KEY: _blob(p, "reports/rederive.json"),
    }


def test_sel076_part_b_the_research_domain_declares_the_blob_property():
    import yaml
    doc = yaml.safe_load((Path(__file__).resolve().parent.parent / "seldon" / "domain" / "research.yaml").read_text())
    props = doc["artifact_types"]["Result"]["properties"]
    assert RS.EVIDENCE_BLOB_KEY in props and "git" in props[RS.EVIDENCE_BLOB_KEY]["description"]


# ================================================================== the CLI and the verify check (Neo4j)

@pytest.fixture
def domain_config():
    from seldon.domain.loader import load_domain_config
    return load_domain_config(RESEARCH_YAML)


@pytest.fixture
def cli_project(tmp_path, monkeypatch):
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    username = os.getenv("NEO4J_USERNAME", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")
    (tmp_path / "seldon.yaml").write_text(
        f"project:\n  name: sel076-test\n  domain: research\n"
        f"neo4j:\n  uri: {uri}\n  username: {username}\n"
        f"  password: {password}\n  database: {DB}\n"
    )
    _repo(tmp_path)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _result(driver, project, domain_config, name):
    from seldon.core.artifacts import create_artifact
    return create_artifact(project_dir=project, driver=driver, database=DB, domain_config=domain_config,
                           artifact_type="Result",
                           properties={"name": name, "value": 5, "units": "count", "description": "d"},
                           actor="human", authority="accepted")


def _verify(project: Path, rid: str, rel: str, track: bool = True):
    from seldon.cli import main
    if track:
        _git(project, "add", rel)
    return CliRunner().invoke(main, ["result", "verify", rid, "--actor", "cc", "--evidence", rel])


@pytest.mark.usefixtures("neo4j_available")
def test_sel076_part_b_result_verify_refuses_untracked_evidence_and_writes_nothing(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.core.events import read_events
    from seldon.core.graph import get_artifact

    rid = _result(neo4j_driver, cli_project, domain_config, "r_untracked")
    (cli_project / "report.json").write_text("{}")
    before = len(read_events(cli_project))
    out = _verify(cli_project, rid, "report.json", track=False)
    assert out.exit_code != 0 and "not tracked" in out.output, out.output
    assert len(read_events(cli_project)) == before
    with neo4j_driver.session(database=DB) as s:
        assert get_artifact(s, rid)["state"] == "proposed"


@pytest.mark.usefixtures("neo4j_available")
def test_sel076_part_b_result_verify_stores_the_blob_id(neo4j_driver, clean_test_db, cli_project, domain_config):
    from seldon.core.graph import get_artifact

    rid = _result(neo4j_driver, cli_project, domain_config, "r_blob")
    (cli_project / "report.json").write_text('{"r": 1}')
    out = _verify(cli_project, rid, "report.json")
    assert out.exit_code == 0, out.output
    with neo4j_driver.session(database=DB) as s:
        node = get_artifact(s, rid)
    assert node[RS.EVIDENCE_BLOB_KEY] == _blob(cli_project, "report.json")


@pytest.mark.usefixtures("neo4j_available")
def test_sel076_part_b_verify_checks_live_results_and_notes_stale_ones(
        neo4j_driver, clean_test_db, cli_project, domain_config):
    """REVIEW-004 F-03: a stale Result whose evidence changed is a note, not a failure; a live one still fails."""
    from seldon.commands import verify as V
    from seldon.core.artifacts import transition_state

    live = _result(neo4j_driver, cli_project, domain_config, "r_live")
    retired = _result(neo4j_driver, cli_project, domain_config, "r_retired")
    for rid, name in ((live, "live.json"), (retired, "retired.json")):
        (cli_project / name).write_text(f'{{"r": "{name}"}}')
        assert _verify(cli_project, rid, name).exit_code == 0
    transition_state(cli_project, neo4j_driver, DB, domain_config, retired, "Result", "verified", "stale",
                     actor="human", authority="accepted")
    (cli_project / "retired.json").write_text('{"r": "changed"}')
    res = V.check_evidence_receipts(neo4j_driver, DB, cli_project)
    assert res.symbol == "pass", res.summary
    assert "retired.json" in res.summary and "stale" in res.summary, res.summary
    (cli_project / "live.json").write_text('{"r": "changed"}')
    res = V.check_evidence_receipts(neo4j_driver, DB, cli_project)
    assert res.symbol == "fail" and "live.json" in res.summary, res.summary
    assert "retired.json" not in [d for d in res.details if "changed since" in d], res.details


def test_sel076_part_b_the_live_states_are_the_result_machines_verified_and_published():
    """The scope is read against the state machine: every state the machine names is live or not, and the live ones
    are exactly those a verification leads to and that have not been retired."""
    import yaml
    doc = yaml.safe_load((Path(__file__).resolve().parent.parent / "seldon" / "domain" / "research.yaml").read_text())
    machine = doc["state_machines"]["Result"]
    assert set(RS.LIVE_RESULT_STATES) == {"verified", "published"}
    assert set(RS.LIVE_RESULT_STATES) <= set(machine)
    assert "stale" in machine and "stale" not in RS.LIVE_RESULT_STATES
