# SEL-269: the brief's size and its Project Context, before and after

Measured 2026-12-20 on the Desktop path, `assemble_go_context(brief=True, in_claude_code=False)` (the MCP tool's
path), with this branch's code on `PYTHONPATH`, read in each repository's primary checkout (`~/GitHub/<repo>`) and
never copied. Script: `/tmp/sel269_sizes.py` (reproduced below). "Before" ran on the branch before `go.py` was changed;
"after" ran on the change. None of the three sets `go.claude_md_chars`, so each gets the default, 30,000.

| run | repository | brief chars | Project Context chars | CLAUDE.md chars | printed |
|---|---|---|---|---|---|
| before | seldon | 72,621 | 2,527 | 2,527 | whole |
| before | factory | 55,558 | 22,055 | 22,055 | whole |
| before | hazbrief-mcp | 56,069 | 17,698 | 17,698 | whole |
| after | seldon | 72,621 | 2,527 | 2,527 | whole |
| after | factory | 55,558 | 22,055 | 22,055 | whole |
| after | hazbrief-mcp | 56,069 | 17,698 | 17,698 | whole |

Before and after are equal, as predicted: every CLAUDE.md measured is under the default, so each prints whole, byte
for byte. The filing's 22,074 for factory (FAC-484, `docs/evidence/fac484/sections_after.md` in factory) is 19 more
than today's 22,055; the file has changed by that much since. Factory's CLAUDE.md before FAC-484 (32,601) would now be
cut at about 30,000.

## The cut on a real file

The same read with `claude_md_chars` set to 10,000 in memory only (no seldon.yaml edited; `/tmp/sel269_demo.py`),
to show the cut on real text:

| repository | bound | brief chars | Project Context chars | the cut line |
|---|---|---|---|---|
| factory | 10,000 | 43,633 | 10,130 | **Project CLAUDE.md cut at 9,913 of 22,055 characters (go.claude_md_chars 10,000).** The rest: read `/Users/brock/GitHub/factory/CLAUDE.md` or `seldon go --listing claude_md` (MCP: `seldon_go(listing="claude_md")`). |
| hazbrief-mcp | 10,000 | 48,509 | 10,138 | **Project CLAUDE.md cut at 9,916 of 17,698 characters (go.claude_md_chars 10,000).** The rest: read `/Users/brock/GitHub/hazbrief-mcp/CLAUDE.md` or `seldon go --listing claude_md` (MCP: `seldon_go(listing="claude_md")`). |

## The script

```python
import sys
from pathlib import Path
from seldon.commands import go as G

label = sys.argv[1]
for repo in sys.argv[2:]:
    text = G.assemble_go_context(project_dir=repo, brief=True, in_claude_code=False)
    ctx = text.split("## Project Context\n\n", 1)[1].split("\n\n---\n\n", 1)[0] if "## Project Context" in text else ""
    claude = Path(repo, "CLAUDE.md")
    whole = len(claude.read_text()) if claude.exists() else 0
    cut = "cut" if "**Project CLAUDE.md cut at" in ctx else "whole"
    print(f"| {label} | {Path(repo).name} | {len(text):,} | {len(ctx):,} | {whole:,} | {cut} |")
```

Run as `PYTHONPATH=<worktree> python /tmp/sel269_sizes.py before ~/GitHub/seldon ~/GitHub/factory ~/GitHub/hazbrief-mcp`
from `/tmp`.
