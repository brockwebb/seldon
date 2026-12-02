import pytest
from pathlib import Path
from seldon.domain.loader import load_domain_config, validate_artifact_type, validate_relationship

RESEARCH_YAML = Path(__file__).parent.parent / "seldon" / "domain" / "research.yaml"


@pytest.fixture
def research_config():
    return load_domain_config(RESEARCH_YAML)


def test_load_domain_config(research_config):
    assert research_config.domain == "research"
    # 0.3 — AD-029 added the `precedes` relationship type.
    # 0.5 — AD-034-R48 (SEL-097) added `kind` (reads | writes | order) on `precedes`.
    # The exact value moves with every schema change; what this test is about is
    # that the config declares a parseable version at all, and at least the last one pinned.
    assert tuple(int(part) for part in research_config.version.split(".")) >= (0, 5)
    kind = research_config.get_relationship_properties("precedes")["kind"]
    assert kind.values == ["reads", "writes", "order"] and kind.default == "order"
    assert "Result" in research_config.artifact_types
    assert "ResearchTask" in research_config.artifact_types
    # AD-030: + Document, Section, Ruling, Passage. The count is pinned in
    # test_docs.py against the type NAMES, which says what changed when it moves;
    # a bare number here only ever says that something did.
    assert len(research_config.artifact_types) == 27  # AD-033 added Decision; AD-036-R22 ExternalReference


def test_validate_artifact_type_valid(research_config):
    # Must not raise
    validate_artifact_type(research_config, "Result")
    validate_artifact_type(research_config, "Script")
    validate_artifact_type(research_config, "DataFile")


def test_validate_artifact_type_invalid(research_config):
    with pytest.raises(ValueError, match="Unknown artifact type"):
        validate_artifact_type(research_config, "Unicorn")


def test_validate_relationship_valid(research_config):
    # PaperSection -[cites]-> Result is valid
    validate_relationship(research_config, "cites", "PaperSection", "Result")
    # Result -[generated_by]-> Script is valid
    validate_relationship(research_config, "generated_by", "Result", "Script")


def test_validate_relationship_invalid_type(research_config):
    with pytest.raises(ValueError, match="Unknown relationship type"):
        validate_relationship(research_config, "invented_rel", "Result", "Script")


def test_validate_relationship_invalid_from(research_config):
    with pytest.raises(ValueError, match="cannot originate"):
        # Script cannot cite (only PaperSection and Figure can)
        validate_relationship(research_config, "cites", "Script", "Result")


def test_validate_relationship_invalid_to(research_config):
    with pytest.raises(ValueError, match="cannot target"):
        # cites can only go to Result or Citation, not Script
        validate_relationship(research_config, "cites", "PaperSection", "Script")


def test_state_machine_loaded(research_config):
    assert "Result" in research_config.state_machines
    result_sm = research_config.state_machines["Result"]
    assert "proposed" in result_sm
    assert "verified" in result_sm["proposed"]


def test_get_initial_state(research_config):
    assert research_config.get_initial_state("Result") == "proposed"
    assert research_config.get_initial_state("ResearchTask") == "proposed"


def test_agent_role_required_properties(research_config):
    """AgentRole has name, display_name, system_prompt as required."""
    required = research_config.get_required_properties("AgentRole")
    assert "name" in required
    assert "display_name" in required
    assert "system_prompt" in required


def test_workflow_required_properties(research_config):
    """Workflow has name, display_name, description as required."""
    required = research_config.get_required_properties("Workflow")
    assert "name" in required
    assert "display_name" in required
    assert "description" in required


def test_agent_role_state_machine(research_config):
    """AgentRole state machine allows proposed -> active."""
    assert "AgentRole" in research_config.state_machines
    assert "active" in research_config.state_machines["AgentRole"]["proposed"]


def test_includes_role_relationship_exists(research_config):
    """includes_role relationship type is registered."""
    assert "includes_role" in research_config.relationship_types


def test_leads_relationship_exists(research_config):
    """leads relationship type is registered."""
    assert "leads" in research_config.relationship_types


# ---------------------------------------------------------------------------
# OntologyTerm domain config tests (AD-017)
# ---------------------------------------------------------------------------


def test_ontology_term_required_properties(research_config):
    """OntologyTerm requires term_id, name, definition, category, source_vocabulary."""
    required = research_config.get_required_properties("OntologyTerm")
    for prop in ["term_id", "name", "definition", "category", "source_vocabulary"]:
        assert prop in required, f"'{prop}' should be required for OntologyTerm"


def test_ontology_term_state_machine(research_config):
    """OntologyTerm state machine: proposed -> active -> deprecated are valid transitions."""
    sm = research_config.state_machines["OntologyTerm"]
    assert "active" in sm["proposed"]
    assert "deprecated" in sm["active"]


def test_references_ontology_relationship_exists(research_config):
    """references_ontology is a registered relationship type."""
    assert "references_ontology" in research_config.relationship_types


# ---------------------------------------------------------------------------
# Table artifact type tests (AD-018 Part A)
# ---------------------------------------------------------------------------


def test_table_artifact_type_exists(research_config):
    """Table is a valid artifact type in domain config."""
    assert "Table" in research_config.artifact_types


def test_table_required_properties(research_config):
    """Table requires name and caption."""
    required = research_config.get_required_properties("Table")
    assert "name" in required
    assert "caption" in required


def test_table_state_machine(research_config):
    """Table state machine: proposed → draft → review → published → stale transitions valid."""
    sm = research_config.state_machines["Table"]
    assert "draft" in sm["proposed"]
    assert "review" in sm["draft"]
    assert "published" in sm["review"]
    assert "stale" in sm["published"]
    assert "draft" in sm["stale"]


# ---------------------------------------------------------------------------
# PaperSection and Figure property extension tests (AD-018 Part A)
# ---------------------------------------------------------------------------


def test_papersection_has_sequence_property(research_config):
    """PaperSection has a sequence property for document ordering."""
    props = research_config.get_all_schema_properties("PaperSection")
    assert "sequence" in props


def test_papersection_has_depth_property(research_config):
    """PaperSection has a depth property: 0=chapter, 1=section, 2=subsection."""
    props = research_config.get_all_schema_properties("PaperSection")
    assert "depth" in props


def test_figure_has_caption_property(research_config):
    """Figure has caption as a required property."""
    required = research_config.get_required_properties("Figure")
    assert "caption" in required


# ---------------------------------------------------------------------------
# New relationship type tests (AD-018 Part A)
# ---------------------------------------------------------------------------


def test_contains_section_relationship(research_config):
    """contains_section: PaperSection → PaperSection (document hierarchy)."""
    assert "contains_section" in research_config.relationship_types
    rel = research_config.relationship_types["contains_section"]
    assert "PaperSection" in rel.from_types
    assert "PaperSection" in rel.to_types


def test_appears_in_relationship(research_config):
    """appears_in: Figure or Table → PaperSection."""
    assert "appears_in" in research_config.relationship_types
    rel = research_config.relationship_types["appears_in"]
    assert "Figure" in rel.from_types
    assert "Table" in rel.from_types
    assert "PaperSection" in rel.to_types


def test_references_figure_relationship(research_config):
    """references_figure: PaperSection → Figure."""
    assert "references_figure" in research_config.relationship_types
    rel = research_config.relationship_types["references_figure"]
    assert "PaperSection" in rel.from_types
    assert "Figure" in rel.to_types


def test_references_table_relationship(research_config):
    """references_table: PaperSection → Table."""
    assert "references_table" in research_config.relationship_types
    rel = research_config.relationship_types["references_table"]
    assert "PaperSection" in rel.from_types
    assert "Table" in rel.to_types


def test_tabulates_relationship(research_config):
    """tabulates: Table → Result."""
    assert "tabulates" in research_config.relationship_types
    rel = research_config.relationship_types["tabulates"]
    assert "Table" in rel.from_types
    assert "Result" in rel.to_types


def test_generated_by_includes_table(research_config):
    """Table can be the source of a generated_by relationship."""
    rel = research_config.relationship_types["generated_by"]
    assert "Table" in rel.from_types
