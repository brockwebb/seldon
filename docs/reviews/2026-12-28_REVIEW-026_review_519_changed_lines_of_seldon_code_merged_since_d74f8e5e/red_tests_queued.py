"""REVIEW-026: the tests that show the queued findings, each red on the reviewed code. The follow-up moves them into tests/.

    python -m dotenv -f .env run -- env PYTHONPATH=. python -m pytest <this file> -q -p no:cacheprovider -p tests.conftest

No Neo4j: each works on a repository it makes.
"""
from __future__ import annotations

import pytest
import yaml

from seldon.commands.ontology import _resolve_vocabulary_paths
from seldon.commands.verify import check_glossary
from seldon.config import get_shared_ontology_sources, load_project_config
from seldon.paths import ONTOLOGY_MARKER
from tests.dispatch_scaffold import git
from tests.test_an_ontology_path_means_one_place import _project, _repository, _vocabulary
from tests.test_sel103_cut_over import _cut, _tracked_project, _unchanged
from tests.test_the_cut_over_says_why_it_cannot_run import DRY, _edit, _head, _refused


# ------------------------------------------------ F-04: a `dispatch:` that is no mapping is refused in words, as any other

@pytest.mark.parametrize("dry", DRY, ids=["real", "dry-run"])
@pytest.mark.parametrize("value", [True, 3], ids=["bool", "number"])
def test_f04_a_dispatch_block_that_is_no_mapping_is_refused_with_a_reason(tmp_path, value, dry):
    p = _tracked_project(tmp_path)
    _edit(p, lambda cfg: cfg.update(dispatch=value))
    head = _head(p)
    line = _refused(_cut(p, *dry))
    assert "mapping" in line, line
    _unchanged(p, head)
    assert git(p, "status", "--porcelain").stdout == ""


# --------------------------------------------- F-05: a source with no `vocabularies` names the same file for every command

def _without_vocabularies(tmp_path, monkeypatch):
    monkeypatch.delenv("SELDON_ONTOLOGY_PATH", raising=False)
    p = _project(tmp_path / "consumer", "ontology")
    _vocabulary(p / "ontology", "alphaword")
    cfg = yaml.safe_load((p / "seldon.yaml").read_text(encoding="utf-8"))
    del cfg["shared_ontology"]["vocabularies"]
    (p / "seldon.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    _repository(p)
    monkeypatch.chdir(p)
    return p


def test_f05_the_readers_agree_on_the_file_a_source_names(tmp_path, monkeypatch):
    p = _without_vocabularies(tmp_path, monkeypatch)
    assert _resolve_vocabulary_paths() == [p / "ontology" / ONTOLOGY_MARKER], "ingest reads it"
    assert get_shared_ontology_sources(load_project_config(p), p) == [p / "ontology" / ONTOLOGY_MARKER]


def test_f05_verify_does_not_say_no_ontology_is_configured_when_one_is(tmp_path, monkeypatch):
    p = _without_vocabularies(tmp_path, monkeypatch)
    said = check_glossary(p, load_project_config(p))
    assert "No shared_ontology configured" not in said.summary, said.summary
    assert said.symbol == "fail" and "alphaword" in " ".join(said.details), said.summary
