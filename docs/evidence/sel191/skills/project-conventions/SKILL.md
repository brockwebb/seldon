---
name: project-conventions
description: The standard layout of a project under ~/GitHub and its naming conventions. Use when creating a project or one of its standard directories, or naming a CC task file, handoff, architectural decision (AD-NNN), parking-lot item (PL-NNN) or branch.
---

# Configuration Over Convention

Moved from `~/GitHub/CLAUDE.md` section 6 (SEL-191). Section 6.1 (cc_tasks/ and handoffs/ are tracked) and Git Hygiene
stay there.

A new consumer project is made by `seldon project new <path>` (seldon `CLAUDE.md`, SEL-019), which runs init, hooks,
environment and dispatch adoption.

Every project follows the same structural conventions:

```
project/
├── CLAUDE.md              # Project-specific context for AI assistants
├── README.md              # Human-readable project overview
├── docs/
│   ├── design/            # Architectural decisions, design docs
│   └── requirements/      # Specs, SRS docs
├── cc_tasks/              # Claude Code task specs: TRACKED (see ~/GitHub/CLAUDE.md 6.1)
├── handoffs/              # Session handoff notes: TRACKED (see ~/GitHub/CLAUDE.md 6.1)
├── tests/                 # Test suite
├── pyproject.toml         # Python project config (not setup.py)
└── .env                   # Credentials (gitignored, ALWAYS)
```

## Naming Conventions

- CC task files: `YYYY-MM-DD_<descriptive_slug>.md`
- Handoff files: `YYYY-MM-DD_<descriptive_slug>.md`
- Architectural decisions: `AD-NNN` with sequential numbering
- Parking lot items: `PL-NNN` — ideas captured but not committed
- Branch names: `fix/<slug>`, `feat/<slug>`, `spike/<slug>`
