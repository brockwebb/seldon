"""SEL-253 (filing 8e66065e, AD-021 ADDENDUM 01): every listing in `seldon go` has a bound read from config and,
past it, one line `N more: <the command that prints them all>`; a brief names the command reference instead of
printing it. No Neo4j: the listings are driven from the event log and from briefing data given directly."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from seldon.cli import main
from seldon.commands import go as G

MORE = " more: `seldon go --listing "


def _project(tmp_path: Path, bounds: dict | None = None, **go_block) -> Path:
    doc = {
        "event_store": {"path": "seldon_events.jsonl"},
        "neo4j": {"database": "t", "uri": "bolt://localhost:1"},
        "project": {"domain": "research", "name": "t", "slug": "t"},
        "dispatch": {"enabled": False, "branch": "main",
                     "standing_band_ref": "controls.yaml#spend.daily_tokens",
                     "poll_interval_s": 300, "permission_mode": "bypassPermissions",
                     "stop_file": ".seldon/DISPATCH_STOP", "log_dir": "logs/dispatch",
                     "lease_file": ".seldon/dispatch.lock"},
    }
    if bounds is not None or go_block:
        doc["go"] = {**({"listing_bounds": bounds} if bounds is not None else {}), **go_block}
    (tmp_path / "seldon.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    (tmp_path / "controls.yaml").write_text(yaml.safe_dump({"spend": {"daily_tokens": 1}}), encoding="utf-8")
    (tmp_path / "cc_tasks").mkdir(exist_ok=True)
    return tmp_path


def _event(root: Path, event_type: str, payload: dict) -> None:
    line = {"event_id": str(uuid.uuid4()), "event_type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "session_id": "s", "actor": "dispatcher", "authority": "accepted", "payload": payload}
    with open(root / "seldon_events.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(line) + "\n")


def _finish(root: Path, n: int, *, failed: frozenset = frozenset()) -> list[str]:
    ids = [f"{i:08d}-task" for i in range(n)]
    for i, tid in enumerate(ids):
        ok = i not in failed
        _event(root, "dispatch_launched", {"task_id": tid})
        _event(root, "dispatch_finished", {"task_id": tid, "exit_code": 0 if ok else 2, "ok": ok,
                                           "result_present": ok, "graph_state_observed": "completed",
                                           "log_path": f"logs/dispatch/{i}.log"})
    return ids


def _dispatch_rows(text: str) -> list[str]:
    block = text.split("**Last dispatch per task:**", 1)[1].split("\n\n", 1)[0]
    return [ln for ln in block.splitlines() if ln.startswith("- `")]


def _more_lines(text: str) -> list[str]:
    return [ln for ln in text.splitlines() if MORE in ln]


# --- the dispatcher's listing, from the event log ----------------------------------------------------------------

def test_a_listing_past_its_bound_prints_the_bound_and_one_more_line(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 3})
    _finish(root, 7)
    out = G._get_dispatch_section(str(root), G.listing_bounds(str(root)))
    assert len(_dispatch_rows(out)) == 3
    more = _more_lines(out)
    assert len(more) == 1 and more[0].startswith("- 4 more: `seldon go --listing last_dispatch`")


def test_the_command_the_more_line_names_exists_and_prints_every_row(tmp_path, monkeypatch):
    root = _project(tmp_path, {"last_dispatch": 3})
    ids = _finish(root, 7)
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, ["go", "--listing", "last_dispatch"])
    assert result.exit_code == 0, result.output
    assert all(f"`{tid[:8]}`" in result.output for tid in ids)
    assert MORE not in result.output


def test_a_listing_larger_than_one_result_is_paged_and_each_page_names_the_next(tmp_path, monkeypatch):
    """factory's whole `last_dispatch` was 148,042 characters, more than one tool result carries."""
    root = _project(tmp_path, {"last_dispatch": 3})
    ids = _finish(root, 7)
    page = G.listing_text(str(root), "last_dispatch", offset=0, limit=4)
    assert sum(1 for ln in page.splitlines() if ln.startswith("- `")) == 4
    assert "lines 1-4 of 7" in page and "`seldon go --listing last_dispatch --offset 4 --limit 4`" in page
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, ["go", "--listing", "last_dispatch", "--offset", "4", "--limit", "4"])
    assert result.exit_code == 0, result.output
    assert "lines 5-7 of 7" in result.output and "next:" not in result.output
    assert f"`{ids[0][:8]}`" in result.output   # the oldest is on the last page
    from seldon.mcp_server import RAW_TOOLS
    out = RAW_TOOLS["seldon_go"](project_dir=str(root), listing="last_dispatch", listing_offset=0, listing_limit=2)
    assert "lines 1-2 of 7" in out


def test_a_listing_under_its_bound_prints_every_row_and_no_more_line(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 10})
    _finish(root, 4)
    out = G._get_dispatch_section(str(root), G.listing_bounds(str(root)))
    assert len(_dispatch_rows(out)) == 4
    assert _more_lines(out) == []


def test_the_bound_comes_from_config(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    _finish(root, 6)
    assert len(_dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))) == 2
    _project(tmp_path, {"last_dispatch": 5})
    assert len(_dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))) == 5


def test_a_failed_dispatch_is_kept_before_a_completed_one_and_the_newest_first(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    ids = _finish(root, 6, failed=frozenset({0}))
    rows = _dispatch_rows(G._get_dispatch_section(str(root), G.listing_bounds(str(root))))
    assert f"`{ids[0][:8]}`" in rows[0]        # the failed one, though oldest
    assert f"`{ids[5][:8]}`" in rows[1]        # then the newest


def test_the_assembled_brief_applies_the_project_bound(tmp_path):
    root = _project(tmp_path, {"last_dispatch": 2})
    _finish(root, 5)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert len(_dispatch_rows(text)) == 2
    assert any(ln.startswith("- 3 more: `seldon go --listing last_dispatch`") for ln in _more_lines(text))


# --- the project-state listings, from briefing data ---------------------------------------------------------------

def _briefing(n: int) -> dict:
    tasks = [f"{i:08d}-0000-0000-0000-000000000000" for i in range(2 * n)]
    states = {t: "proposed" for t in tasks}

    class _Chain:
        def __init__(self, a, b):
            self.nodes, self.pairs, self.is_simple_path = [a, b], [(a, b)], True
    return {
        "open_tasks": [{"description": f"task {i}", "state": "proposed"} for i in range(n)],
        "stale_artifacts": [{"artifact_id": f"stale{i:04d}", "value": i, "description": "d",
                             "_undecided_reason": "r"} for i in range(n)],
        "incomplete_provenance": [{"artifact_id": f"prov{i:05d}", "value": i, "description": "d"}
                                  for i in range(n)],
        "docs_health": {}, "graph_stats": {},
        "open_issues": [{"name": f"issue {i}", "state": "open", "importance": "high", "urgency": "high"}
                        for i in range(n)],
        "precedence": {
            "states": states, "descriptions": {}, "ready": tasks[:n],
            "chains": [_Chain(tasks[2 * i], tasks[2 * i + 1]) for i in range(n)],
            "external": {tasks[i]: [f"other:{i:08d}"] for i in range(n)},
            "external_states": {},
        },
    }


_STATE_KEYS = ("open_tasks", "next_ready", "chains", "waits_on_other_projects", "stale_artifacts",
               "incomplete_provenance", "open_issues")


def test_every_project_state_listing_past_its_bound_prints_one_more_line(tmp_path):
    root = _project(tmp_path, {k: 2 for k in _STATE_KEYS})
    out = G._format_project_state(_briefing(6), G.listing_bounds(str(root)))
    more = _more_lines(out)
    assert sorted(m.split("--listing ", 1)[1].split("`", 1)[0] for m in more) == sorted(_STATE_KEYS)
    assert all(m.startswith("- 4 more: ") for m in more)
    assert sum(1 for ln in out.splitlines() if ln.startswith("- ") and "prov0" in ln) == 2


def test_every_project_state_listing_under_its_bound_prints_every_row(tmp_path):
    root = _project(tmp_path, {k: 10 for k in _STATE_KEYS})
    out = G._format_project_state(_briefing(3), G.listing_bounds(str(root)))
    assert _more_lines(out) == []
    assert sum(1 for ln in out.splitlines() if ln.startswith("- ") and "prov0" in ln) == 3


def _branching_chain_briefing(members: int) -> dict:
    data = _briefing(0)
    nodes = [f"{i:08d}-0000-0000-0000-000000000000" for i in range(members)]

    class _Chain:
        def __init__(self):
            self.nodes, self.pairs, self.is_simple_path = nodes, [(nodes[0], n) for n in nodes[1:]], False
    data["precedence"] = {"states": {n: "proposed" for n in nodes},
                          "descriptions": {n: f"member {i}" for i, n in enumerate(nodes)},
                          "ready": [], "chains": [_Chain()], "external": {}, "external_states": {}}
    return data


def test_the_lines_of_one_chain_past_their_bound_end_with_one_more_line(tmp_path):
    """A chain is a whole component: one of hundreds of tasks is one row of `chains` and was printed whole."""
    root = _project(tmp_path, {"chain_lines": 5})
    out = G._format_project_state(_branching_chain_briefing(20), G.listing_bounds(str(root)))
    chain_rows = [ln for ln in out.splitlines() if ln.startswith("    - ")]
    assert len(chain_rows) == 6                     # 5 kept, one `more` line
    assert chain_rows[-1].startswith("    - 34 more line(s) of this row: `seldon go --listing chains`")


def test_the_chains_listing_prints_every_line_of_every_chain():
    unbounded = G.ListingBounds()
    G._format_project_state(_branching_chain_briefing(20), unbounded)
    assert len(unbounded.full["chains"]) == 1 + 19 + 20  # shape, edges, members
    assert "chain_lines" not in G.listing_names()


def test_the_prior_art_backlog_listings_are_bounded(tmp_path, monkeypatch):
    from seldon.core import filing_look as FL
    from seldon.core import prior_art as pa
    root = _project(tmp_path, {"prior_art_notes": 2, "prior_art_unanswered": 2})
    notes = [{"family": f"docs/design/n{i}.md", "members": [f"docs/design/n{i}.md"], "recorded": False,
              "why": "w"} for i in range(5)]
    filed = [{"source_file": f"cc_tasks/t{i}.md", "task_id": f"{i:08d}x", "hits": 1} for i in range(5)]
    monkeypatch.setattr(pa, "unverified_notes", lambda root, config: notes)
    monkeypatch.setattr(FL, "unanswered", lambda root: filed)
    monkeypatch.setattr(G, "_open_task_ids", lambda project_dir, ids: set(ids))
    out = G._get_prior_art_backlog_section(str(root), G.listing_bounds(str(root)))
    assert sorted(m.split("--listing ", 1)[1].split("`", 1)[0] for m in _more_lines(out)) == [
        "prior_art_notes", "prior_art_unanswered"]


# --- the command reference ----------------------------------------------------------------------------------------

def test_a_brief_names_the_command_reference_instead_of_printing_it(tmp_path):
    root = _project(tmp_path)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "## Available Seldon Commands" not in text
    assert "`seldon go --listing commands`" in text


def test_the_command_reference_command_prints_it(tmp_path, monkeypatch):
    monkeypatch.chdir(_project(tmp_path))
    result = CliRunner().invoke(main, ["go", "--listing", "commands"])
    assert result.exit_code == 0, result.output
    assert "## Available Seldon Commands" in result.output and "`seldon go`" in result.output


def test_an_unknown_listing_is_refused_naming_the_known_ones(tmp_path, monkeypatch):
    monkeypatch.chdir(_project(tmp_path))
    result = CliRunner().invoke(main, ["go", "--listing", "nope"])
    assert result.exit_code != 0
    assert "last_dispatch" in result.output and "commands" in result.output


# --- config validation and the ceiling ----------------------------------------------------------------------------

def test_a_malformed_bound_is_said_in_the_brief_and_the_default_used(tmp_path):
    root = _project(tmp_path, {"last_dispatch": "many", "no_such_listing": 3})
    b = G.listing_bounds(str(root))
    assert b.caps["last_dispatch"] == G.DEFAULT_LISTING_BOUNDS["last_dispatch"]
    assert any("last_dispatch" in p for p in b.problems) and any("no_such_listing" in p for p in b.problems)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "go.listing_bounds" in text


def test_a_brief_above_the_configured_ceiling_says_so_and_names_its_largest_sections(tmp_path):
    root = _project(tmp_path, ceiling_chars=1000)
    (root / "handoffs").mkdir()
    (root / "handoffs" / "2026-12-14_h.md").write_text("x" * 5000, encoding="utf-8")
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    line = next(ln for ln in text.splitlines() if ln.startswith("**Brief size:**"))
    assert "go.ceiling_chars" in line and "Latest Handoff" in line
    _project(tmp_path, ceiling_chars=10_000_000)
    assert "**Brief size:**" not in G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)


def test_the_mcp_tool_says_what_brief_leaves_out_and_that_a_bound_applies():
    from seldon.mcp_server import RAW_TOOLS
    import inspect
    doc = inspect.getdoc(RAW_TOOLS["seldon_go"])
    assert "CLAUDE.md" in doc and "Available Seldon Commands" in doc and "bound" in doc and "listing" in doc
    assert "listing" in inspect.signature(RAW_TOOLS["seldon_go"]).parameters


@pytest.mark.parametrize("key", sorted(G.DEFAULT_LISTING_BOUNDS))
def test_seldon_declares_every_bound_in_its_own_config(key):
    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text())
    assert isinstance(cfg["go"]["listing_bounds"][key], int)


def test_seldon_declares_its_size_bounds():
    cfg = yaml.safe_load((Path(__file__).resolve().parents[1] / "seldon.yaml").read_text())
    assert isinstance(cfg["go"]["ceiling_chars"], int) and isinstance(cfg["go"]["handoff_chars"], int)


# --- the handoff (step 7: factory's brief was still over the ceiling, and its handoff held the rest) --------------

def _handoff(root: Path, lines: int) -> Path:
    (root / "handoffs").mkdir(exist_ok=True)
    path = root / "handoffs" / "2026-12-14_h.md"
    path.write_text("".join(f"line {i:04d} of the handoff\n" for i in range(lines)), encoding="utf-8")
    return path


def test_a_handoff_past_its_bound_is_cut_at_a_line_and_names_the_whole(tmp_path):
    root = _project(tmp_path, handoff_chars=500)
    path = _handoff(root, 100)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "line 0000 of the handoff" in text and "line 0099 of the handoff" not in text
    cut = next(ln for ln in text.splitlines() if ln.startswith("**Handoff cut at"))
    assert "go.handoff_chars" in cut and str(path.resolve()) in cut and "`seldon go --listing handoff`" in cut
    head = text.split("## Latest Handoff\n\n", 1)[1].split("\n\n**Handoff cut", 1)[0]
    assert len(head) <= 500 and head.endswith("of the handoff")


def test_a_handoff_under_its_bound_is_printed_whole(tmp_path):
    root = _project(tmp_path, handoff_chars=100_000)
    _handoff(root, 100)
    text = G.assemble_go_context(project_dir=str(root), brief=True, in_claude_code=True)
    assert "line 0099 of the handoff" in text and "**Handoff cut at" not in text


def test_the_handoff_listing_prints_it_whole(tmp_path, monkeypatch):
    root = _project(tmp_path, handoff_chars=500)
    _handoff(root, 100)
    monkeypatch.chdir(root)
    result = CliRunner().invoke(main, ["go", "--listing", "handoff"])
    assert result.exit_code == 0, result.output
    assert "line 0099 of the handoff" in result.output and "Handoff cut" not in result.output
