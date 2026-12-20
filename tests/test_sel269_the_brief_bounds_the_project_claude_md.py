"""SEL-269 (filing 097aa1f9, AD-021 ADDENDUM 02): on the Desktop path the brief's Project Context (the project's own
CLAUDE.md) is cut at `go.claude_md_chars`, at a line end, with one line naming the file and `seldon go --listing
claude_md`, which prints it whole. The Claude Code path embeds nothing, as before. No Neo4j."""
from __future__ import annotations

from pathlib import Path

import yaml
from click.testing import CliRunner

from seldon.cli import main
from seldon.commands import go as G

CUT = "**Project CLAUDE.md cut at"


def _project(tmp_path: Path, **go_block) -> Path:
    doc = {
        "event_store": {"path": "seldon_events.jsonl"},
        "neo4j": {"database": "t", "uri": "bolt://localhost:1"},
        "project": {"domain": "research", "name": "t", "slug": "t"},
    }
    if go_block:
        doc["go"] = go_block
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    (tmp_path / "cc_tasks").mkdir(exist_ok=True)
    return tmp_path


def _claude_md(root: Path, lines: int) -> Path:
    path = root / "CLAUDE.md"
    path.write_text("".join(f"rule {i:04d} of the project\n" for i in range(lines)), encoding="utf-8")
    return path


def _context(text: str) -> str:
    return text.split("## Project Context\n\n", 1)[1].split("\n\n---\n\n", 1)[0]


def test_the_default_bound_is_named_and_a_project_that_sets_nothing_gets_it(tmp_path):
    root = _project(tmp_path)
    assert G.DEFAULT_CLAUDE_MD_CHARS == 30_000
    assert G.listing_bounds(str(root)).claude_md_chars == G.DEFAULT_CLAUDE_MD_CHARS


def test_a_claude_md_under_the_bound_is_embedded_whole_byte_for_byte(tmp_path):
    root = _project(tmp_path, claude_md_chars=100_000)
    path = _claude_md(root, 100)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=False)
    assert CUT not in text
    assert _context(text) == path.read_text(encoding="utf-8")


def test_a_claude_md_over_the_bound_is_cut_at_a_line_end_with_the_pointer_line(tmp_path):
    root = _project(tmp_path, claude_md_chars=500)
    path = _claude_md(root, 100)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=False)
    context = _context(text)
    assert "rule 0000 of the project" in context and "rule 0099 of the project" not in context
    head = context.split(f"\n\n{CUT}", 1)[0]
    assert len(head) <= 500 and head.endswith("of the project")
    assert path.read_text(encoding="utf-8").startswith(head)
    line = next(ln for ln in text.splitlines() if ln.startswith(CUT))
    assert "go.claude_md_chars" in line and str(path.resolve()) in line
    assert "`seldon go --listing claude_md`" in line and "seldon_go(listing=\"claude_md\")" in line


def test_the_claude_md_listing_prints_it_whole(tmp_path, monkeypatch):
    root = _project(tmp_path, claude_md_chars=500)
    path = _claude_md(root, 100)
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, ["go", "--listing", "claude_md"])
    assert result.exit_code == 0, result.output
    assert result.output == path.read_text(encoding="utf-8").rstrip("\n") + "\n"
    assert "claude_md" in G.listing_names()


def test_the_claude_md_listing_without_a_claude_md_says_so(tmp_path):
    root = _project(tmp_path)
    assert G.listing_text(str(root), "claude_md") == "*No CLAUDE.md found in project directory.*"


def test_the_mcp_dict_path_is_bounded_the_same_way(tmp_path):
    root = _project(tmp_path, claude_md_chars=500)
    _claude_md(root, 100)
    data = G.assemble_go_context_as_dict(project_dir=str(root), brief=True, in_claude_code=False)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=False)
    assert data["project_context"] == _context(text)
    assert CUT in data["project_context"]


def test_the_claude_code_path_still_embeds_nothing(tmp_path):
    root = _project(tmp_path, claude_md_chars=500)
    _claude_md(root, 100)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "## Project Context" not in text and "rule 0000 of the project" not in text
    data = G.assemble_go_context_as_dict(project_dir=str(root), brief=True, in_claude_code=True)
    assert data["project_context"] is None


def test_a_bad_bound_is_said_in_the_brief_and_never_raised(tmp_path):
    root = _project(tmp_path, claude_md_chars="lots")
    _claude_md(root, 100)
    b = G.listing_bounds(str(root))
    assert b.claude_md_chars == G.DEFAULT_CLAUDE_MD_CHARS
    assert any("go.claude_md_chars" in p for p in b.problems)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=False)
    assert "go.claude_md_chars" in text.split("## Project Context", 1)[0]
    assert "rule 0099 of the project" in text


def test_the_mcp_tool_no_longer_says_the_claude_md_is_printed_whole():
    import inspect
    from seldon.mcp_server import RAW_TOOLS
    doc = inspect.getdoc(RAW_TOOLS["seldon_go"])
    assert "go.claude_md_chars" in doc and "printed whole either way" not in doc
