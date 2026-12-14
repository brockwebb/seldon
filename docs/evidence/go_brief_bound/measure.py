"""SEL-253: measure `assemble_go_context(brief=True)` for every repository factory's `portfolio.repositories` lists.

Run from the seldon checkout whose code is measured, with Neo4j's credentials in the environment:

    PYTHONPATH=. python -m dotenv -f <seldon>/.env run -- python docs/evidence/go_brief_bound/measure.py \
        --portfolio ../factory/seldon.yaml --out docs/evidence/go_brief_bound/before.md --label before

The brief is assembled on the Desktop path (`in_claude_code=False`, the path the MCP tool takes and the filing
measured), so the project CLAUDE.md is embedded and the system one left out. Reads only: no handoff is named, so the
recall section (which commits a log line) does not run. Each top-level section (split on the brief's `---` separator)
and each bold-labelled listing inside one (`**Label:**` followed by its `- ` rows) is sized in characters.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from seldon.commands.go import assemble_go_context

#: A listing's label line: `**Last dispatch per task:**`, `**Chains:** 12`.
_LABEL = re.compile(r"^\*\*([^*]+?):?\*\*")
#: Rows of a listing: bullets and their indented continuations.
_ROW = re.compile(r"^(\s*- |\s{2,}\S)")


#: How each section `assemble_go_context` emits begins. A `---`-separated part that begins otherwise is a `---` line
#: inside the section before it (a handoff, a CLAUDE.md) and is counted with it.
_SECTION_STARTS = ("Moving:", "## Recall for this handoff", "**⚠ go.listing_bounds", "**Brief size:**",
                   "## Role & Behavioral Contract", "## Engineering Standards", "## Project Context",
                   "## Latest Handoff", "## Project State", "## Decision register", "## Prior-art own graphs",
                   "## Prior-art backlog", "## Event store lock", "## Audit Pipeline", "**dispatch:",
                   "## Agent Roles", "## Available Seldon Commands", "**Commands:**")


def sections(text: str) -> list[tuple[str, str]]:
    """(heading, body) per section; the heading is the first line."""
    out: list[tuple[str, str]] = []
    for part in text.split("\n\n---\n\n"):
        first = part.strip().splitlines()[0] if part.strip() else "(empty)"
        if out and not first.startswith(_SECTION_STARTS):
            head, body = out[-1]
            out[-1] = (head, body + "\n\n---\n\n" + part)
        else:
            out.append((first[:70], part))
    return out


def listings(text: str) -> list[tuple[str, int, int]]:
    """(label, rows, characters) for each bold-labelled listing with at least one row."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        m = _LABEL.match(lines[i])
        if not m:
            i += 1
            continue
        j, chars = i + 1, len(lines[i]) + 1
        rows = 0
        while j < len(lines) and _ROW.match(lines[j]):
            rows += 1 if lines[j].lstrip().startswith("- ") else 0
            chars += len(lines[j]) + 1
            j += 1
        if rows:
            out.append((m.group(1).strip(), rows, chars))
        i = max(j, i + 1)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--portfolio", required=True, help="a seldon.yaml whose portfolio.repositories to measure")
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", required=True)
    args = ap.parse_args(argv)
    portfolio_yaml = Path(args.portfolio).resolve()
    repos = (yaml.safe_load(portfolio_yaml.read_text()).get("portfolio") or {}).get("repositories") or {}
    if not repos:
        raise SystemExit(f"no portfolio.repositories in {portfolio_yaml}")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    summary = ["| Repository | Characters | Lines | Est. tokens (chars/4) | Seconds |", "|---|---|---|---|---|"]
    detail: list[str] = []
    for name, rel in repos.items():
        root = (portfolio_yaml.parent / rel).resolve()
        t0 = time.monotonic()
        try:
            text = assemble_go_context(project_dir=str(root), brief=True, in_claude_code=False)
        except Exception as exc:                                    # noqa: BLE001 -- recorded in the table
            summary.append(f"| {name} | error: {type(exc).__name__}: {exc} | | | |")
            continue
        secs = time.monotonic() - t0
        summary.append(f"| {name} | {len(text):,} | {len(text.splitlines()):,} | {len(text) // 4:,} | {secs:.1f} |")
        detail += ["", f"### {name} (`{root}`)", "", "| Section | Characters |", "|---|---|"]
        detail += [f"| {h.replace('|', '/')} | {len(b):,} |" for h, b in sections(text)]
        rows = sorted(listings(text), key=lambda r: -r[2])
        detail += ["", "| Listing | Rows | Characters |", "|---|---|---|"]
        detail += [f"| {lab.replace('|', '/')} | {n:,} | {c:,} |" for lab, n, c in rows]
    body = [f"# SEL-253: `seldon go --brief` size, {args.label}", "",
            f"Measured {stamp} by `docs/evidence/go_brief_bound/measure.py` over `{portfolio_yaml}`'s "
            f"`portfolio.repositories`, `assemble_go_context(brief=True, in_claude_code=False)` (the MCP tool's "
            f"path), the code at this checkout.", "", *summary, "", "## Per repository", *detail, ""]
    Path(args.out).write_text("\n".join(body))
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
