"""SEL-301 step 1: closed ResearchTasks whose graph node has neither `completed_at` nor `updated_at`. Read only.

Usage: python -m dotenv -f .env run -- python docs/evidence/moving_line_undated/count.py <factory seldon.yaml>

The registered repositories are the factory's `portfolio.repositories`. Every session is opened with READ access, so
the server refuses a write. For each task found, the time of its last state change in the repository's event store is
printed beside the node's own `created_at`: a node written live is created when its creation event is, a node written
by a replay (`seldon rebuild`) is created at the replay (`seldon/core/sync.py` `_apply_event` carries no event time).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml
from neo4j import READ_ACCESS

from seldon.config import get_neo4j_driver
from seldon.core.artifacts import open_states
from seldon.core.timestamps import parse_ts
from seldon.domain.loader import load_domain_config

import seldon

QUERY = ("MATCH (t:ResearchTask) WHERE NOT t.state IN $open "
         "RETURN t.artifact_id AS id, t.state AS state, t.completed_at AS completed_at, "
         "t.updated_at AS updated_at, t.created_at AS created_at ORDER BY id")


def store_times(store: Path, ids: set) -> dict:
    """`{task id: {"created": ts, "closed": ts of its last state change}}` from the event store."""
    out: dict = {i: {} for i in ids}
    if not ids or not store.is_file():
        return out
    for line in store.read_text(encoding="utf-8").splitlines():
        if not any(i in line for i in ids):
            continue
        event = json.loads(line)
        payload = event.get("payload") or {}
        task = payload.get("artifact_id")
        if task in out and event["event_type"] == "artifact_created":
            out[task]["created"] = event["timestamp"]
        elif task in out and event["event_type"] == "artifact_state_changed":
            out[task]["closed"] = event["timestamp"]
    return out


def main() -> None:
    factory_yaml = Path(sys.argv[1])
    repositories = yaml.safe_load(factory_yaml.read_text())["portfolio"]["repositories"]
    details = []
    print("| repository | closed tasks | neither time | updated_at only | unreadable time |")
    print("|---|---|---|---|---|")
    for name, rel in repositories.items():
        root = (factory_yaml.parent / rel).resolve()
        config = yaml.safe_load((root / "seldon.yaml").read_text())
        domain = load_domain_config(Path(seldon.__file__).parent / "domain" / f"{config['project']['domain']}.yaml")
        driver = get_neo4j_driver(config)
        try:
            with driver.session(database=config["neo4j"]["database"], default_access_mode=READ_ACCESS) as s:
                rows = s.run(QUERY, open=sorted(open_states(domain, "ResearchTask"))).data()
        finally:
            driver.close()
        none = [r for r in rows if not r["completed_at"] and not r["updated_at"]]
        only = [r for r in rows if not r["completed_at"] and r["updated_at"]]
        unreadable = [r for r in rows if (r["completed_at"] or r["updated_at"])
                      and parse_ts(r["completed_at"] or r["updated_at"]) is None]
        print(f"| {name} | {len(rows)} | {len(none)} | {len(only)} | {len(unreadable)} |")
        store = root / (config.get("event_store") or {}).get("path", "seldon_events.jsonl")
        times = store_times(store, {r["id"] for r in none})
        details += [(name, r, times[r["id"]]) for r in none]
    replayed = [1 for _, r, t in details if t.get("closed") and parse_ts(r["created_at"]) > parse_ts(t["closed"])]
    print(f"\nNodes created after their own task closed (written by a replay): {len(replayed)} of {len(details)}.")
    print("\n| repository | task | state | node created_at | store: created | store: last state change |")
    print("|---|---|---|---|---|---|")
    for name, r, t in details:
        print(f"| {name} | {r['id'][:8]} | {r['state']} | {r['created_at']} | {t.get('created')} | {t.get('closed')} |")


if __name__ == "__main__":
    main()
