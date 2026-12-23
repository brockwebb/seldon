"""SEL-136: the Network header holds the MCP resource tools (REVIEW-012 F-04).

Governing: AD-038-R44 as amended by AD-038 ADDENDUM 24 (SEL-115). Prior art: complete mediation (Saltzer and
Schroeder 1975): every access to an object is checked, so a second name for the same reach is checked too. Claude
Code's `ReadMcpResourceTool` and `ListMcpResourcesTool` take a `server` argument and reach that MCP server without the
`mcp__<server>__<tool>` name the gate used to recognise MCP by; `ListMcpResourcesTool` with no `server` reaches every
server, which no list can name.
"""
from __future__ import annotations

import pytest

from seldon.core import controls as C

RESOURCE_TOOLS = C.MCP_RESOURCE_TOOLS


def _input(tool: str, server: str | None) -> dict:
    out = {"server": server} if server is not None else {}
    if tool in (C.READ_MCP_RESOURCE, C.READ_MCP_RESOURCE_DIR):
        out["uri"] = "planted://resource"
    return out


def test_the_resource_tool_names_are_claude_codes():
    assert C.READ_MCP_RESOURCE == "ReadMcpResourceTool"
    assert C.READ_MCP_RESOURCE_DIR == "ReadMcpResourceDirTool"
    assert C.LIST_MCP_RESOURCES == "ListMcpResourcesTool"


@pytest.mark.parametrize("tool", RESOURCE_TOOLS)
def test_a_resource_tool_under_none_is_refused_naming_its_server(tool):
    got = C.network_refusal({"tool_name": tool, "tool_input": _input(tool, "x")}, [])
    assert got is not None
    assert got["server"] == "x"
    assert got["network_kind"] == "none"
    assert "'x'" in got["reason"]


@pytest.mark.parametrize("tool", RESOURCE_TOOLS)
def test_a_resource_tool_whose_server_is_listed_is_admitted(tool):
    assert C.network_refusal({"tool_name": tool, "tool_input": _input(tool, "x")}, ["x"]) is None


@pytest.mark.parametrize("tool", RESOURCE_TOOLS)
def test_a_resource_tool_whose_server_is_not_listed_is_refused(tool):
    got = C.network_refusal({"tool_name": tool, "tool_input": _input(tool, "other")}, ["x"])
    assert got is not None and got["server"] == "other"


@pytest.mark.parametrize("allow", [[], ["x"], ["x", "docs.planted.example"]])
def test_listing_every_server_is_refused_under_any_list(allow):
    got = C.network_refusal({"tool_name": C.LIST_MCP_RESOURCES, "tool_input": {}}, allow)
    assert got is not None
    assert got["server"] is None
    assert "every MCP server" in got["reason"]


@pytest.mark.parametrize("server", ["", "  ", 7, ["x"]])
def test_a_read_naming_no_readable_server_is_refused(server):
    """A `server` that is not a non-empty string names nothing the list can hold; refuse rather than guess."""
    got = C.network_refusal({"tool_name": C.READ_MCP_RESOURCE, "tool_input": {"server": server, "uri": "a"}}, ["x"])
    assert got is not None


def test_the_plants_try_the_resource_tools():
    plants = {p[0]: p for p in C._NETWORK_PLANTS}
    assert {"none_mcp_resource", "listed_mcp_resource"} <= set(C.NETWORK_PLANTED_SPELLINGS)
    _, allow, tool, tool_input, admit = plants["none_mcp_resource"]
    assert allow == [] and tool in RESOURCE_TOOLS and admit is False
    assert C.network_refusal({"tool_name": tool, "tool_input": tool_input}, allow) is not None
    _, allow, tool, tool_input, admit = plants["listed_mcp_resource"]
    assert allow and tool in RESOURCE_TOOLS and admit is True
    assert C.network_refusal({"tool_name": tool, "tool_input": tool_input}, allow) is None


def test_every_plant_reads_as_its_admit_says():
    for spelling, allow, tool, tool_input, admit in C._NETWORK_PLANTS:
        refused = C.network_refusal({"tool_name": tool, "tool_input": tool_input}, allow) is not None
        assert refused is (not admit), spelling
