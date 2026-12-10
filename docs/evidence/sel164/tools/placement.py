"""SEL-164: where each AD-040 repository's event store lives.

Prints `event_store.placement`, whether `seldon_events.jsonl` is tracked, and the `refs/seldon/events` commit.
Repositories are siblings of seldon's primary checkout ($SELDON_PRIMARY_CHECKOUT, else the cwd's parent).
The list is AD-040 section 7's: seldon, then the seven consumers its filing 000205ed names.
"""
import os
import pathlib
import subprocess

import yaml

REPOSITORIES = ["seldon", "factory", "hazbrief-mcp", "squiddy", "critical-thinking-ai", "aacps-ai-policy",
                "ai-readiness-kg", "icsp_notebook"]


def main():
    root = pathlib.Path(os.environ.get("SELDON_PRIMARY_CHECKOUT") or pathlib.Path.cwd()).resolve().parent
    for name in REPOSITORIES:
        repo = root / name
        cfg_path = repo / "seldon.yaml"
        if not cfg_path.exists():
            print(f"{name}: no seldon.yaml at {cfg_path}")
            continue
        cfg = yaml.safe_load(cfg_path.read_text()) or {}
        placement = (cfg.get("event_store") or {}).get("placement")
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "seldon_events.jsonl"],
                                 capture_output=True, text=True, check=True).stdout.strip()
        ref = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", "refs/seldon/events"],
                             capture_output=True, text=True).stdout.strip()
        print(f"{name}: placement={placement!r} tracked={'yes' if tracked else 'no'} "
              f"refs/seldon/events={ref[:8] or 'none'}")


if __name__ == "__main__":
    main()
