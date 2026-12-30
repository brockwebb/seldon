"""SEL-367 (AD-034-R82; `docs/evidence/declared_plugins/readings.md`): what a dispatched session loads beside the CLI.

The CLI loads every plugin the operator's settings and his claude.ai account turn on, and the account's connected
servers. `dispatch.session_plugins` names the plugins this project's sessions may load. The vendor has no "only these"
form (CLI 2.1.358), so the launch asks the CLI what is installed and turns off, for that launch alone, each one not
named. One that arrives between the asking and the start still loads: the finish compares the session's start record
with the list and records the difference. It is a record and changes no outcome.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

PLUGINS_KEY = "session_plugins"
#: `false` leaves the account's connected servers (`claude.ai ...`) out of a session. `true` or absent changes nothing.
ACCOUNT_SERVERS_KEY = "session_account_servers"
#: What the launch declared, on `dispatch_launched`; the finish is held to that and not to a list merged since.
DECLARED_FIELD = "session_loads_declared"
FIELD = "session_loads"
ERROR_FIELD = "session_loads_error"
#: `<plugin>@<where it comes from>`, the id the CLI's list, its settings and its start record all use.
_ID_RE = re.compile(r"^[^\s@]+@[^\s@]+$")
#: The CLI's own plugins. They come with the version the model lock pins, not from the account, so they always load.
BUILTIN = "@builtin"
#: The start record's `source` of a server that comes from the account.
ACCOUNT_SOURCE = "claudeai"
#: ASSUMPTION: the CLI prints its plugin list in 0.7 s here; a minute is a CLI that will not answer.
LIST_TIMEOUT_S = 60


def config_error(block: dict) -> str | None:
    """Why the `dispatch` block's two keys cannot be honoured, or None."""
    if PLUGINS_KEY in block:
        ids = block[PLUGINS_KEY]
        if not isinstance(ids, list) or not all(isinstance(i, str) and _ID_RE.match(i) for i in ids):
            return f"dispatch.{PLUGINS_KEY} must be a list of plugin ids, each `<name>@<marketplace>`, got {ids!r}"
        if own := [i for i in ids if i.endswith(BUILTIN)]:
            return f"dispatch.{PLUGINS_KEY} names {', '.join(own)}: the CLI's own plugins always load, so leave them out"
        names = [i.split("@")[0] for i in ids]
        if twice := sorted({n for n in names if names.count(n) > 1}):
            return f"dispatch.{PLUGINS_KEY} names {', '.join(twice)} twice: the CLI loads one plugin of a name"
    if ACCOUNT_SERVERS_KEY in block and type(block[ACCOUNT_SERVERS_KEY]) is not bool:
        return f"dispatch.{ACCOUNT_SERVERS_KEY} must be true or false, got {block[ACCOUNT_SERVERS_KEY]!r}"
    return None


def installed(cli_path: str) -> list[tuple[str, bool]]:
    """`(id, is it on)` of each plugin `claude plugin list --json` prints: installed, synced from the account and built
    in. One installed for several projects has a row for each, and is on when one row says so. Raises OSError,
    subprocess.SubprocessError or ValueError when there is no such list to read."""
    done = subprocess.run([cli_path, "plugin", "list", "--json"], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=LIST_TIMEOUT_S, check=True)
    rows = json.loads(done.stdout)
    if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("id"), str) for r in rows):
        raise ValueError("`claude plugin list --json` printed no list of plugins")
    on: dict = {}
    for r in rows:
        on[r["id"]] = on.get(r["id"], False) or r.get("enabled") is not False
    return list(on.items())


def launch_settings(cfg: dict, cli_path: str) -> tuple:
    """`(settings, error)`: what this launch's `--settings` says of plugins and servers; `{}` when neither key is set.

    A named plugin that is not installed is left out: `true` for one that is not on disk asks the CLI to fetch it. So is
    a named one the operator has turned off: the list says what may load and does not undo his switch, and the finish
    says it did not load (REVIEW-030 F-02). When the list cannot be read no plugin is turned off and `error`
    says why; the finish then names what loaded."""
    out, error = {}, None
    if cfg.get(ACCOUNT_SERVERS_KEY) is False:
        out["disableClaudeAiConnectors"] = True
    if cfg.get(PLUGINS_KEY) is not None:
        try:
            out["enabledPlugins"] = {i: i in cfg[PLUGINS_KEY] for i, on in installed(cli_path)
                                     if not i.endswith(BUILTIN) and (on or i not in cfg[PLUGINS_KEY])}
        except (OSError, subprocess.SubprocessError, ValueError) as exc:
            error = f"{type(exc).__name__}: {str(exc)[:300]}"
    return out, error


def launch_fields(cfg: dict) -> dict:
    """What `dispatch_launched` records of the declaration; `{}` when neither key is set."""
    said = {k: cfg[k] for k in (PLUGINS_KEY, ACCOUNT_SERVERS_KEY) if cfg.get(k) is not None}
    return {DECLARED_FIELD: said} if said else {}


def start_record(log_path: Path) -> dict | None:
    """The `system/init` record of the last launch in the session log, or None when that launch wrote none.

    A task's launches share one log, and `_run` heads each with `=== <time> | dispatch | <command>`."""
    init = None
    with Path(log_path).open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("=== ") and " | dispatch | " in line:
                init = None
            elif init is None and line.startswith("{") and '"init"' in line:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("type") == "system" and row.get("subtype") == "init":
                    init = row
    return init


def _rows(init: dict, key: str) -> list:
    """The rows of a start record's list, each with the `source` it is judged by. Raises ValueError naming the field that is
    absent: an absent field says nothing of what loaded, and an empty list says that nothing did (REVIEW-030 F-04)."""
    rows = init.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"the session's start record has no list `{key}`")
    if not all(isinstance(r, dict) and isinstance(r.get("source"), str) and r["source"] for r in rows):
        raise ValueError(f"the session's start record has a row without `{key}[].source`")
    return rows


def compare(declared: dict, init: dict) -> dict:
    """What loaded that was not declared, and what was declared and did not load. Raises ValueError when the start record
    lacks a field the declaration needs; one it does not need is not asked for."""
    out = {}
    if declared.get(PLUGINS_KEY) is not None:
        want = set(declared[PLUGINS_KEY])
        have = {p["source"] for p in _rows(init, "plugins")}
        out["plugins_undeclared"] = sorted(i for i in have - want if not i.endswith(BUILTIN))
        out["plugins_missing"] = sorted(want - have)
    if declared.get(ACCOUNT_SERVERS_KEY) is False:
        out["account_servers_undeclared"] = sorted(s.get("name") or "?" for s in _rows(init, "mcp_servers")
                                                   if s["source"] == ACCOUNT_SOURCE)
    return out


def of_finish(project_dir: Path, events: list, payload: dict) -> dict | None:
    """`compare` for the launch this finish belongs to, or None when that launch declared nothing. Raises when the
    session's start record cannot be read."""
    from seldon.core import dispatch as D
    child = payload.get("child_session_id")
    launch = next((e.get("payload") or {} for e in reversed(events) if child
                   and e.get("event_type") == D.EVENT_LAUNCHED
                   and (e.get("payload") or {}).get("child_session_id") == child), {})
    declared = launch.get(DECLARED_FIELD)
    if not declared:
        return None
    log = payload.get("log_path") or launch.get("log_path")
    if not log:
        raise ValueError("neither the finish nor its launch names the session's log")
    init = start_record(D.config_path(project_dir, log))
    if init is None:
        raise ValueError(f"the session wrote no start record in {log}")
    return compare(declared, init)


def line(reading: dict) -> str | None:
    """The one line a finish prints, or None when what loaded is what was declared."""
    said = [f"{label} {', '.join(reading[key])}" for key, label in (
        ("plugins_undeclared", "loaded undeclared"), ("plugins_missing", "declared and not loaded"),
        ("account_servers_undeclared", "account servers loaded")) if reading.get(key)]
    return "; ".join(said) or None
