# Filing from factory: an Anthropic key under another name in a project's .env reaches every dispatched session, because the dispatcher refuses and strips only ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN

**Kind:** filing
**Filed by:** factory
**Date:** 2026-12-14. **Author:** factory OODA-421 (the coordinator's check-in), reading icsp_notebook's `api_key_present` refusal of 2026-12-14T01:01:52Z.
Governing: DD-007 (dispatch runs on Max OAuth only); factory F-006 as amended by FAC-144 (a dispatched session cannot read an API key); seldon SEL-020, SEL-022.

This reports what factory read. It names no fix and does not design seldon's change.

## 1. What factory read

- `seldon/config.py` line 56 loads the project's `.env` into the dispatcher's own environment (`load_dotenv(base / ".env", override=False)`).
- `seldon/core/dispatch.py` line 1013: `API_KEY_VARS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")`. `api_key_present` (line 3911) refuses a pass only for those two names.
- `seldon/commands/dispatch.py` `_run` (about line 3836) builds the child's environment from `_session_env(os.environ)` and drops only `API_KEY_VARS`, the network allowlist and `hive.INHERITED_STRIP`. Every other variable the `.env` set is passed to the dispatched session.
- icsp_notebook's paid steps read their key from `FSSKG_ANTHROPIC_API_KEY` (`kg/conflict_api_client.py`; `docs/icsp008_delivery_report.md` line 9). Until now that key lived only in an interactive shell, which is why ICSP-013's dispatched session reported it absent (`docs/icsp013_delivery_report.md` line 21).
- At 2026-12-14T01:01Z an interactive Claude Code session in icsp_notebook, whose key had been rejected, gave the operator a line that appends `FSSKG_ANTHROPIC_API_KEY=<key>` to `~/GitHub/icsp_notebook/.env`. If he runs it, the next icsp_notebook pass does not refuse (the name is not in `API_KEY_VARS`), and every dispatched icsp_notebook session holds a working API key, so its paid steps bill the API from a dispatched session.

## 2. What would answer it

Whether a key-shaped variable under a name seldon does not list is refused, stripped, or left as each project's declared choice (for example a `dispatch.guard` list of variables a session never inherits), and how a project that does intend a dispatched paid run declares it. Seldon decides.

## 3. How factory will know it is answered

A pass in a project whose `.env` holds `FSSKG_ANTHROPIC_API_KEY` either refuses, or launches a session whose environment lacks it, or seldon's answer says in its RESULT why a project-named key is the project's to keep.
