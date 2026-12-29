"""SEL-360 (REVIEW-026 F-04, F-05): two settings that one reader took and another did not.

F-04: a `dispatch:` block that is no mapping is refused in words by the loader, so the cut-over refuses it in one line.
F-05: a `shared_ontology.source` with no `vocabularies` names the default vocabulary for every command that reads it.

No Neo4j: each test works on a repository it makes.
"""
from __future__ import annotations

import pytest
import yaml
from click.testing import CliRunner

from seldon.commands.ontology import _resolve_vocabulary_paths
from seldon.commands.paper import paper_glossary
from seldon.commands.verify import check_glossary
from seldon.config import get_shared_ontology_sources, load_project_config
from seldon.core import dispatch as D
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


@pytest.mark.parametrize("value", [True, 3, "on", ["enabled"], []], ids=["bool", "number", "word", "list", "empty-list"])
def test_f04_the_loader_says_the_block_must_be_a_mapping_and_what_it_is(tmp_path, value):
    """A word or a list was told a key is missing, which is not what is wrong with it."""
    with pytest.raises(D.DispatchConfigError) as refused:
        D.load_dispatch_config(tmp_path, {"dispatch": value})
    said = str(refused.value)
    assert "must be a mapping" in said and repr(value) in said and "missing" not in said, said
    assert D.unreadable_keys(said) == ["dispatch"]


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


def test_f05_the_glossary_is_written_and_its_footer_names_the_file_read(tmp_path, monkeypatch):
    _without_vocabularies(tmp_path, monkeypatch)
    shown = CliRunner().invoke(paper_glossary, [])
    assert shown.exit_code == 0, shown.output
    assert "the folder that bans alphaword" in shown.output
    assert f"Source: ontology/{ONTOLOGY_MARKER}.*" in shown.output


def test_f05_a_project_that_names_no_source_is_told_what_it_was_told(tmp_path):
    cfg = {"shared_ontology": {"vocabularies": [ONTOLOGY_MARKER]}}
    assert get_shared_ontology_sources(cfg, tmp_path) == []
    assert "No shared_ontology configured" in check_glossary(tmp_path, cfg).summary
