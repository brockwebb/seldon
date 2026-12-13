"""SEL-248, read-only: `dispatch_state` for every repository on this machine with a dispatcher job, beside the two
conditions the change adds (a `dispatcher:` key in the streak record; an API-key NAME set by the project's `.env`).

Usage: PYTHONPATH=<a seldon tree> python read_repos.py <root, e.g. ~/GitHub> <launch agents dir> <label>

Prints one JSON line per repository whose `dispatch.launchd_label` has a plist in <launch agents dir>, then a summary.
`<label>` ("before" or "after") is copied into each line, with the minute it was read and the seldon tree imported.
Nothing is written. No value of any variable is read out: a `.env` is parsed with python-dotenv (the parser
`seldon.config.load_project_config` uses) and only the NAMES in `API_KEY_VARS` whose value is non-empty are kept.
It never calls `load_project_config`, so no `.env` is loaded into this process.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml


def env_key_names(project_dir: Path, names) -> object:
    from dotenv import dotenv_values
    path = project_dir / ".env"
    if not path.is_file():
        return []
    try:
        values = dotenv_values(path)
    except (OSError, UnicodeDecodeError) as exc:
        return f"unreadable: {type(exc).__name__}"
    return [n for n in names if values.get(n)]


def standing_keys(project_dir: Path, D, config: dict) -> object:
    try:
        cfg = D.load_dispatch_config(project_dir, config)
        path = D.stuck_state_path(project_dir, cfg)
    except Exception as exc:                                       # noqa: BLE001 - a reader: report, never stop
        return f"no path: {type(exc).__name__}"
    if not path.is_file():
        return []
    try:
        body = json.loads(path.read_text(encoding="utf-8") or "{}")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return f"unreadable: {type(exc).__name__}"
    return [{"key": k, "passes": (v or {}).get("passes"), "first_seen": (v or {}).get("first_seen")}
            for k, v in sorted(body.items()) if str(k).startswith(D.STANDING_KEY_PREFIX)]


def main(root: str, agents: str, label: str) -> int:
    import seldon
    from seldon.core import dispatch as D
    plists = {p.stem for p in Path(agents).expanduser().glob("*.plist")}
    rows = []
    for yml in sorted(Path(root).expanduser().glob("*/seldon.yaml")):
        project_dir = yml.parent
        try:
            config = yaml.safe_load(yml.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError) as exc:
            print(json.dumps({"repo": project_dir.name, "error": type(exc).__name__}))
            continue
        block = config.get("dispatch") or {}
        if block.get("launchd_label") not in plists:
            continue
        minute = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
        try:
            state = D.dispatch_state(project_dir, config)
        except Exception as exc:                                   # noqa: BLE001 - as `seldon go` renders it
            state = {"on": False, "why": f"dispatch state unreadable: {type(exc).__name__}"}
        row = {"label": label, "minute": minute, "repo": project_dir.name, "on": state["on"], "why": state["why"],
               "streak_standing": standing_keys(project_dir, D, config),
               "env_key_names": env_key_names(project_dir, D.API_KEY_VARS),
               "seldon_tree": str(Path(seldon.__file__).resolve().parent.parent)}
        rows.append(row)
        print(json.dumps(row, sort_keys=True))
    print(f"{label}: {len(rows)} repositories with a dispatcher job read")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*sys.argv[1:]))
